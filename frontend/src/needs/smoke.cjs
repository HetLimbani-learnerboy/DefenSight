// Run from frontend with Playwright on NODE_PATH and CHROME_PATH set.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");

async function run() {
  const { preview } = await import("vite");
  const server = await preview({preview:{host:"127.0.0.1", port:5197}});
  const url = server.resolvedUrls.local[0];
  const api = spawn(process.env.TEST_PYTHON || "python", ["-m","uvicorn","app.main:app","--port","0"], {
    cwd:"../backend", env:{...process.env, STORAGE_MODE:"memory"}, windowsHide:true
  });
  let browser;
  try {
    let log = "";
    api.stderr.on("data", data => log += data);
    await Promise.race([
      new Promise(resolve => api.stderr.on("data", () => {
        if (log.includes("Uvicorn running")) resolve();
      })),
      once(api, "exit").then(() => { throw Error(log); })
    ]);
    const base = log.match(/http:\/\/127\.0\.0\.1:\d+/)[0];
    browser = await chromium.launch({executablePath:process.env.CHROME_PATH});
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    let mode = "offline", writes = 0;
    let pending;
    await page.route("**/*", async route => {
      const req = route.request(), path = new URL(req.url()).pathname;
      if (!req.url().startsWith(url)) return route.abort();
      if (!path.startsWith("/api/")) return route.continue();
      if (req.method() === "POST") writes++;
      if (mode === "offline" || (mode === "failed" && path === "/api/inventory")) return route.abort();
      if (path.endsWith("/recommend")) {
        const payload = req.postDataJSON();
        assert.deepEqual(payload, {item_name:"Medical Kit",source_warehouse:"WH-B",destination_warehouse:"WH-A",
          source_quantity:150,destination_quantity:20,destination_required:80,minimum_reserve:mode === "reserve" ? 150 : 40,
          transport_capacity:payload.transport_capacity});
        if (mode === "transferError") return route.fulfill({status:503,json:{}});
        if (mode === "transferSlow") {
          const current = pending;
          current.started();
          await current.release;
          return route.fulfill({status:current.status,json:{recommended_quantity:99}});
        }
      }
      if (path === "/api/inventory" && mode === "reserve") {
        const rows = await (await route.fetch({url:base+path})).json();
        return route.fulfill({json:rows.map(row => row.warehouse_id === "WH-B" ? {...row, minimum_stock:150} : row)});
      }
      if (path.endsWith("/shortage")) {
        assert.deepEqual(req.postDataJSON(), {item_name:"Medical Kit",current_stock:20,minimum_stock:50,average_daily_use:10,lead_time_days:3});
        if (mode === "error") return route.fulfill({status:500,json:{}});
        if (mode === "slow") {
          await new Promise(resolve => setTimeout(resolve,700));
          return route.fulfill({json:{recommended_replenishment:99}});
        }
      }
      await route.fulfill({response:await route.fetch({url:base+path})});
    });
    const see = value => page.getByText(value).first().waitFor();
    const click = name => page.getByRole("button",{name,exact:true}).click();
    const fill = (name,value) => page.locator('[name="'+name+'"]').fill(value);
    const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const capacity = value => page.getByLabel("Transport capacity").fill(value);
    const result = text => page.locator(".needs-form-result").filter({hasText:text}).waitFor();
    const recommend = () => click("Get recommendation");
    const projected = async (offer, balances) => {
      await see(offer+" units suggested");
      assert.deepEqual(await page.locator(".opt-projections strong").allTextContents(),balances);
      await fit();
    };
    for (const width of [390,1440]) {
      await page.setViewportSize({width,height:880});
      await page.goto(url+"#simulation");
      await click("Play");
      await see("In transit");
      await click("Simulate WH-B closure");
      await see("WH-B · Blocked");
      assert.match(await page.locator('.sim-depots [aria-pressed="true"]').innerText(), /WH-C/);
      assert.equal(await page.getByLabel("Delivery timeline").inputValue(), "0");
      await fit();
      await click("Reopen WH-B");
      await page.goto(url+"#incidents");
      await page.getByText("Estimate needs").focus();
      await page.keyboard.press("Enter");
      await fill("usage","-1");
      await click("Estimate shortage");
      assert.equal(await page.locator(".needs-form-result").count(),0);
      await fill("usage","10.5");
      await click("Estimate shortage");
      await see("whole-unit target");
      await fill("usage","10");
      await click("Estimate shortage");
      await result("Target 80 · Shortage 60");
      await recommend();
      await projected(45,["105","65","15"]);
      await capacity("60");
      await recommend();
      await projected(60,["90","80","0"]);
      await page.locator('[name=row]').selectOption("WH-B");
      await click("Estimate shortage");
      await result("Target 70 · No replenishment");
      assert.equal(await page.locator(".optimization").count(),0);
    }
    assert.equal(writes,0);
    mode = "live";
    await page.reload();
    await see("Register an incident to estimate needs");
    const create = async (path,data) => {
      const response = await page.request.post(base+"/api/"+path,{data});
      assert(response.ok());
      return response.json();
    };
    const incident = await create("incidents",{title:"Test shelter", latitude:30,longitude:78});
    await page.goto(url+"#predictions?review="+incident.id);
    await page.reload();
    await see("No inventory records");
    for (const [warehouse_id,quantity,minimum_stock] of [["WH-A",20,50],["WH-B",150,40],["WH-C",10,10]])
      await create("inventory",{warehouse_id,quantity,minimum_stock,item_name:"Medical Kit"});
    mode = "failed";
    await page.reload();
    await see("Could not load current records");
    mode = "error";
    await click("Retry");
    await click("Estimate shortage");
    await see("Estimate unavailable");
    mode = "slow";
    await click("Estimate shortage");
    await see("Estimating");
    await fill("usage","12");
    await page.waitForTimeout(900);
    assert.equal(await page.locator(".optimization").count(),0);
    await fill("usage","10");
    mode = "live";
    await click("Estimate shortage");
    await result("Target 80 · Shortage 60");
    const read = async path => (await page.request.get(base+"/api/"+path)).json();
    const stock = await read("inventory");
    const auditCount = async () => (await read("audit")).filter(row => row.action === "optimization.recommendation_created").length;
    assert.equal(await auditCount(),0);
    mode = "transferSlow";
    const source = page.getByLabel("Source warehouse");
    for (const status of [200,503]) {
      const started = Promise.withResolvers(), gate = Promise.withResolvers();
      pending = {started:started.resolve,release:gate.promise,status};
      await recommend();
      await see("Calculating recommendation");
      await started.promise;
      if (status === 200) await capacity("60");
      else await source.selectOption({index:1});
      const finished = page.waitForEvent("requestfinished",req => req.url().endsWith("/recommend"));
      gate.resolve();
      await finished;
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      assert.equal(await page.locator(".opt-result, .optimization [role=alert]").count(),0);
      await source.selectOption({index:0});
      await capacity("45");
    }
    mode = "transferError";
    await capacity("45");
    await recommend();
    await see("Recommendation unavailable");
    mode = "live";
    await click("Retry");
    await projected(45,["105","65","15"]);
    assert.equal(await auditCount(),1);
    await capacity("60");
    await recommend();
    await projected(60,["90","80","0"]);
    assert.equal(await auditCount(),2);
    await click("View activity");
    await see("optimization recommendation created");
    await see("prediction shortage");
    mode = "reserve";
    await page.setViewportSize({width:390,height:880});
    await page.goto(url+"#incidents?review="+incident.id);
    await page.reload();
    await page.getByText("Estimate needs").click();
    await click("Estimate shortage");
    await recommend();
    await see("No feasible transfer");
    await fit();
    assert.equal(await auditCount(),2);
    assert.deepEqual(await read("inventory"),stock);
    mode = "live";
    const other = await create("incidents",{title:"Second shelter",latitude:30,longitude:78});
    await page.reload();
    await page.getByLabel("Saved incident").waitFor();
    await page.goto(url+"#predictions?review="+incident.id);
    await click("Estimate shortage");
    await result("Target 80 · Shortage 60");
    await recommend();
    await projected(45,["105","65","15"]);
    await click("View activity");
    await see("optimization recommendation created");
    await fit();
    await page.goto(url+"#predictions?review="+incident.id);
    await click("Estimate shortage");
    await result("Target 80 · Shortage 60");
    await page.getByLabel("Saved incident").selectOption(other.id);
    await page.locator(".optimization").waitFor({state:"detached"});
    const beforeSample = writes;
    await click("Try sample");
    await page.getByLabel("Saved incident").selectOption("INC-018");
    await click("Estimate shortage");
    await result("Target 80 · Shortage 60");
    await recommend();
    await projected(45,["105","65","15"]);
    await click("View activity");
    await see("Incident reported");
    assert.equal(writes,beforeSample);
    console.log("Passed offline, responsive, empty, failed, estimate invalidation, retry and memory API activity checks");
  } finally {
    api.kill();
    await browser?.close();
    server.httpServer.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
