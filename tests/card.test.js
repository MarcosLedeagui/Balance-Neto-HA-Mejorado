import assert from "node:assert/strict";
import {test} from "node:test";

globalThis.HTMLElement = class {};
globalThis.customElements = { get(){}, define(){} };
const {numberOf, collect, gaugeAngle, periodClock} = await import("../custom_components/balance_neto_mejorado/www/card.js");

const state = (state, unit) => ({state, attributes:{unit_of_measurement:unit}});

test("normalizes Home Assistant's display unit instead of assuming W or kWh",()=>{
  assert.equal(numberOf(state("1.8","kW"),"W"),1800);
  assert.equal(numberOf(state("300","Wh"),"kWh"),.3);
  assert.equal(numberOf(state("unknown","W"),"W"),null);
  assert.equal(numberOf(state("","W"),"W"),null);
  assert.equal(numberOf(state("1800","V"),"W"),null);
});

test("groups only matching integration entries, even if entity IDs are renamed",()=>{
  const entry=(id,key)=>({attributes:{balance_neto_mejorado_entry:id,balance_neto_mejorado_key:key}});
  const states={"sensor.renamed":entry("one","balance"),"sensor.house":entry("one","house_power"),"sensor.other":entry("two","balance")};
  assert.deepEqual(Object.keys(collect(states,"sensor.renamed")).sort(),["balance","house_power"]);
  assert.deepEqual(collect(states,"sensor.absent"),{});
});

test("gauge saturates symmetrically without altering the measured value",()=>{
  assert.equal(gaugeAngle(.3,4),6.75);
  assert.equal(gaugeAngle(-10,4),-90);
  assert.equal(gaugeAngle(10,4),90);
});

test("countdown uses timestamps and handles expired or invalid periods",()=>{
  const a="2026-01-01T12:00:00Z",b="2026-01-01T13:00:00Z";
  assert.deepEqual(periodClock(a,b,Date.parse("2026-01-01T12:45:00Z")),{seconds:900,progress:.75});
  assert.deepEqual(periodClock(a,b,Date.parse("2026-01-01T13:30:00Z")),{seconds:0,progress:1});
  assert.equal(periodClock("unavailable",b,0),null);
});
