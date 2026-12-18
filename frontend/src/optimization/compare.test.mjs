import test from "node:test";
import assert from "node:assert/strict";
import {compare} from "./compare.ts";

const kit = (id, quantity, minimum_stock=40) => Object.freeze({
  id, warehouse_id:"WH-"+id, item_name:"Medical Kit", quantity, minimum_stock
});
const a = kit("A",20,50), b = kit("B",150), c = kit("C",120);
const rank = (rows, capacity=60, reserves={}, target=80) =>
  compare(rows, rows[0], target, capacity, reserves, "2026-12-19");

test("ties, capacity, fog, reserve override and unchanged stock", () => {
  for (const rows of [[a,c,b],[a,b,c]]) {
    const best = rank(rows).options[0];
    assert.equal(best.row,b);
    assert.equal(best.offer,60);
    assert.equal(best.limits,"Transport capacity + Destination target gap");
    assert.equal(rank(rows,60,{B:"150"}).options[0].row,c);
    assert.equal(rank(rows,60,{B:"39"}).options[1].offer,0);
    const fog = rank(rows,45,{},100).options[0];
    assert.equal(100-a.quantity-fog.offer,35);
    assert.equal(b.quantity-fog.offer,105);
  }
  for (const capacity of [0,-1,1.5,NaN]) assert.equal(rank([a,b],capacity).options[0].offer,0);
  assert.equal(rank([a,b],60,{B:"150"}).options[0].offer,0);
  assert.equal(rank([a,b],60,{},20).options[0].offer,0);
});

test("expiry, ambiguous rows and item eligibility", () => {
  const expired = {expiry_date:"2026-12-18"};
  const result = rank([{...a,...expired},{...c,...expired},b,{...b,id:"other",item_name:"Food"}],90);
  assert.equal(result.usable,0);
  assert.deepEqual(result.options.map(o => o.offer),[80,0]);
  assert.match(result.options[1].reason,/Expired/);
  assert.match(rank([a,{...a,id:"a2"},b]).blocked,/duplicate/);
  assert.equal(rank([a,b,{...b,id:"b2"}]).options[0].offer,0);
  assert.equal(rank([a]).options.length,0);
});
