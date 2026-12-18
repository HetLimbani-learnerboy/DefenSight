import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { balances, stockMetrics, inventoryDate } from "./stock.ts";

const rows = JSON.parse(readFileSync(new URL("../../../sample-data/inventory.json", import.meta.url)));
const today = "2026-12-18";

test("the selected warehouse never contributes to spare stock", () => {
  const list = balances(rows, "Medical Kit", today);
  const [a,b,c] = list;
  assert.deepEqual(list.map(row => row.usable), [20,150,90]);
  assert.deepEqual(stockMetrics(list,a), {deficit:30, spare:170, donors:[b,c]});
  assert.equal(stockMetrics(list,b).spare,60);
  assert.equal(stockMetrics(list,c).deficit,0);
});

test("combine batches, exclude invalid and elapsed dates, preserve the largest reserve", () => {
  const batch = (expiry_date, minimum_stock=40) => ({...rows[0], expiry_date, minimum_stock});
  const list = balances([batch("2026-12-17"),batch(today),batch("2026-02-30"),
    batch(undefined,50),{...rows[0],item_name:"Blanket"}], " medical KIT ",today);
  assert.equal(list.length,1);
  assert.deepEqual(list[0], {warehouse:"WH-A",usable:40,minimum:50,excluded:40,nextExpiry:today});
  assert.equal(stockMetrics(list,list[0]).deficit,10);
});

test("expiry uses the India calendar day regardless of browser timezone", () => {
  assert.equal(inventoryDate(new Date("2026-12-18T18:30:00Z")), "2026-12-19");
  assert.deepEqual(balances([], "Medical Kit", today), []);
});
