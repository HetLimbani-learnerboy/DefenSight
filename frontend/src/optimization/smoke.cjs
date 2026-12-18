// Run from frontend with Playwright on NODE_PATH and CHROME_PATH set.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function run() {
  const {createServer} = await import("vite");
  const server = await createServer({server:{host:"127.0.0.1", port:5198}});
  await server.listen();
  let browser;
  try {
    browser = await chromium.launch({executablePath:process.env.CHROME_PATH});
    for (const width of [390,1440]) {
      const page = await browser.newPage({viewport:{width,height:900}});
      page.on("pageerror", console.error);
      page.setDefaultTimeout(4000);
      const url = server.resolvedUrls.local[0] + "src/optimization/preview.html";
      let calls = 0, saved, first, reviews = 0, conflict = true, release;
      const delayed = new Promise(resolve => release = resolve);
      let recommendations = 0;
      await page.route("**/api/**", async route => {
        calls++;
        const req = route.request();
        const path = new URL(req.url()).pathname;
        const body = req.postDataJSON();
        if (path.endsWith("/recommend")) {
          if (++recommendations === 1) await delayed;
          if (recommendations === 2) return route.fulfill({status:422});
          return route.fulfill({json:{recommended_quantity:body.transport_capacity,
            source_remaining:150-body.transport_capacity,destination_after_transfer:20+body.transport_capacity,
            source_warehouse:"WH-B",destination_warehouse:"WH-A",requires_human_approval:true,reason:"OK"}});
        }
        if (req.method() === "GET") return route.fulfill({json:saved ? [saved] : []});
        if (path.endsWith("/review")) {
          if (conflict) { conflict=false; return route.fulfill({status:409}); }
          reviews++;
          saved.status = body.status;
        } else if (!first) {
          first = body;
          saved = {...body,id:"P1",status:"pending",created_at:new Date().toISOString(),
            offer:60,target:80,source_after:90,destination_after:80,remaining_gap:0};
          return route.abort();
        } else assert.deepEqual(body,first);
        return route.fulfill({json:saved});
      });
      const click = name => page.getByRole("button",{name,exact:true}).click();
      const see = text => page.getByText(text).first().waitFor();
      const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.goto(url);
      await click("Get recommendation");
      await see("45 units suggested");
      assert.deepEqual(await page.locator(".opt-projections strong").allTextContents(),["105","65","15"]);
      await click("Save proposal");
      await click("Approve");
      await see("45 units · approved");
      await fits();
      await page.getByLabel("Reserve for WH-B").fill("150");
      await see("No feasible transfer");
      assert.equal(await page.locator(".opt-projections").count(),0);
      await page.getByLabel("Include WH-C").check();
      await page.getByLabel("Fog adds 2 days").check();
      await click("Get recommendation");
      assert.deepEqual(await page.locator(".opt-projections strong").allTextContents(),["75","65","35"]);
      assert.equal(calls,0);

      // Replace only the test entry point. Every API request is intercepted above.
      await page.route("**/preview.tsx*", async route => {
        const original = await (await route.fetch()).text();
        const dependency = name => original.match(new RegExp('"([^"]*/' + name + '\\.js[^"]*)"'))[1];
        return route.fulfill({contentType:"application/javascript",body:`
        import React from "${dependency("react")}";
        import ReactDOM from "${dependency("react-dom_client")}";
        import Optimization from "/src/optimization/index.tsx";
        const root = ReactDOM.createRoot(document.getElementById("root"));
        window.render = (demo=false, inventory=[
          {id:"a",warehouse_id:"WH-A",quantity:20,minimum_stock:50,item_name:"Kit"},
          {id:"c",warehouse_id:"WH-C",quantity:120,minimum_stock:40,item_name:"Kit"},
          {id:"b",warehouse_id:"WH-B",quantity:150,minimum_stock:40,item_name:"Kit"}
        ]) => root.render(React.createElement(Optimization,{demo,inventory,incidentId:"I1",destinationId:"a",
          target:80,scenario:{dailyUse:10,days:3},onViewActivity:()=>{}}));
        window.render();
      `}); });
      await page.reload();
      const source = page.getByLabel("Source warehouse");
      assert.equal(await source.inputValue(),"b");
      await source.selectOption("c");
      assert.equal(await source.inputValue(),"c");
      await click("Use recommended source");
      await click("Get recommendation");
      await see("Calculating recommendation");
      await page.getByLabel("Transport capacity").fill("60");
      const finished = page.waitForEvent("requestfinished",r => r.url().endsWith("/recommend"));
      release();
      await finished;
      assert.equal(await page.locator(".opt-projections").count(),0);
      await click("Get recommendation");
      await click("Retry");
      await see("60 units suggested");
      await click("Save proposal");
      await see("Retry Save proposal");
      await click("Save proposal");
      await see("60 units · pending");
      assert.equal(first.expected_offer,60);
      assert.equal(first.source_id,"b");
      await page.reload();
      await click("Reject");
      await see("figures or decision changed");
      await click("Reload proposals");
      await page.locator("button:enabled").filter({hasText:"Reject"}).evaluate(button => {button.click(); button.click()});
      await see("60 units · rejected");
      assert.equal(reviews,1);
      await fits();
      const before = calls;
      await page.evaluate(() => window.render(true,[]));
      await see("Destination inventory row is unavailable");
      assert.equal(calls,before);
      console.log(width,"passed");
      await page.close();
    }
  } finally {
    await browser?.close();
    await server.close();
  }
}
run().catch(error => {console.error(error); process.exitCode=1});
