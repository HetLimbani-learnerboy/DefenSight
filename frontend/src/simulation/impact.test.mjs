import test from "node:test";
import assert from "node:assert/strict";
import {impact} from "./impact.ts";
test("convoy unloads once and preserves reserve",()=>{
  for(const eta of [12,16]){
    assert.equal(impact(eta-.01,eta).delivered,0);
    assert.equal(impact(eta,eta).delivered,60);
    assert.equal(impact(24,eta).stock,53);
    assert.equal(impact(24,eta).unmet,0);
  }
});
test("blocked route misses stockout",()=>{
  assert.equal(impact(18,30).stock,0);
  assert.equal(impact(24,30).unmet,7);
});
