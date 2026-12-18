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
    await page.route("**/*", async route => {
      const req = route.request(), path = new URL(req.url()).pathname;
      if (!req.url().startsWith(url)) return route.abort();
      if (!path.startsWith("/api/")) return route.continue();
      if (req.method() === "POST") writes++;
      if (mode === "offline" || (mode === "failed" && path === "/api/inventory")) return route.abort();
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
    for (const width of [390,1440]) {
      await page.setViewportSize({width,height:880});
      await page.goto(url+"#incidents");
      await page.getByText("Estimate needs").focus();
      await page.keyboard.press("Enter");
      await click("Estimate shortage");
      await see("Target 80 · Shortage 60");
      await click("Preview transfer");
      await see("Remaining gap 15");
      await see("WH-B 105 · WH-A 65");
      await fit();
      await fill("capacity","60");
      await click("Preview transfer");
      await see("Remaining gap 0");
      await see("WH-B 90 · WH-A 80");
      await fill("reserve","150");
      await click("Preview transfer");
      await see("No feasible transfer");
      await page.locator('[name=row]').selectOption("WH-B");
      await click("Estimate shortage");
      await see("Target 70 · No replenishment");
      assert.equal(await page.getByText("Preview transfer").count(),0);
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
    for (const [warehouse_id,quantity,minimum_stock] of [["WH-A",20,50],["WH-B",150,40]])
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
    assert.equal(await page.getByText("Preview transfer").count(),0);
    await fill("usage","10");
    mode = "live";
    await click("Estimate shortage");
    await see("Target 80 · Shortage 60");
    await click("View recent activity");
    await see("prediction shortage");
    const other = await create("incidents",{title:"Second shelter",latitude:30,longitude:78});
    await page.reload();
    await see("prediction shortage");
    await page.goto(url+"#predictions?review="+incident.id);
    await click("Estimate shortage");
    await see("Target 80 · Shortage 60");
    await page.getByLabel("Saved incident").selectOption(other.id);
    await page.getByText("Preview transfer").waitFor({state:"detached"});
    await click("Try sample");
    await page.getByLabel("Saved incident").selectOption("INC-018");
    await click("Estimate shortage");
    await see("Target 80 · Shortage 60");
    assert.equal(writes,4);
    console.log("Passed offline, responsive, empty, failed, stale, retry and memory API activity checks");
  } finally {
    api.kill();
    await browser?.close();
    server.httpServer.close();
  }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
