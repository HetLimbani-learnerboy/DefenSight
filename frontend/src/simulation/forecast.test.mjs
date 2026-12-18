import test from "node:test";
import assert from "node:assert/strict";
import { forecast } from "./forecast.ts";

const shelter = {quantity:20, minimum_stock:50};
const depot = {quantity:150, minimum_stock:40};
test("capacity limits the load and the early shortage is part of the gap", () => {
  assert.deepEqual(forecast(3,10,45,shelter,depot),
    {required:60,load:45,gap:15,bridge:10,remaining:105,coverage:2});
});
test("full reserve at arrival still requires earlier supply", () => {
  const plan = forecast(3,10,60,shelter,depot);
  assert.equal(plan.gap,0);
  assert.equal(plan.bridge,10);
});
test("protect depot reserve even during long delays", () => {
  assert.equal(forecast(10,30,150,shelter,depot).remaining,40);
  assert.equal(forecast(3,10,60,shelter,{...depot,quantity:0}).load,0);
});
test("zero daily use leaves only the reserve gap", () => {
  assert.equal(forecast(3,0,45,shelter,depot).required,30);
});
