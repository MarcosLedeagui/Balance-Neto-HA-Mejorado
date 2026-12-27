import assert from "node:assert/strict";
import {test} from "node:test";

// Minimal DOM double: catches missing template nodes and exercises real render().
globalThis.HTMLElement = class {
  attachShadow() {
    const nodes = new Map();
    this.shadowRoot = {
      set innerHTML(html) {
        for (const match of html.matchAll(/id="([^"]+)"/g)) {
          const classes = new Set();
          nodes.set(match[1], {textContent:"", hidden:false, classList:{
            toggle(name, on) { if(on) classes.add(name); else classes.delete(name); },
            contains(name){ return classes.has(name); },
          }});
        }
      },
      getElementById(id) { return nodes.get(id) || null; },
    };
  }
};
const registry = new Map();
globalThis.customElements = { get(name){return registry.get(name);}, define(name, cls){registry.set(name, cls);} };
const {numberOf, collect, balanceStatus} = await import("../custom_components/balance_neto_mejorado/www/card.js");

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

test("daily balance status agrees with the visible two-decimal value",()=>{
  assert.equal(balanceStatus(3.2),"surplus");
  assert.equal(balanceStatus(-.03),"deficit");
  assert.equal(balanceStatus(-.004),"neutral");
  assert.equal(balanceStatus(0),"neutral");
  assert.equal(balanceStatus(null),"missing");
});


test("renders daily values with legacy config, handles partial and missing data",()=>{
  const Card = registry.get("balance-neto-mejorado-card"), card = new Card();
  const entity = (key, value, unit) => ({state:String(value),attributes:{
    balance_neto_mejorado_entry:"test",balance_neto_mejorado_key:key,unit_of_measurement:unit}});
  const values = {
    quality:entity("quality","complete"), daily_quality:entity("daily_quality","complete"),
    house_power:entity("house_power",1350,"W"), solar_power:entity("solar_power",2100,"W"),
    grid_power:entity("grid_power",-750,"W"), daily_balance:entity("daily_balance",3.2,"kWh"),
    daily_imported:entity("daily_imported",2.8,"kWh"), daily_exported:entity("daily_exported",6,"kWh"),
    yesterday_balance:entity("yesterday_balance",1.85,"kWh"), balance:entity("balance",-9,"kWh"),
  };
  card.setConfig({entity:"quality",max_kwh:4,deadband_kwh:.2});
  card.hass={language:"es",states:values};
  assert.equal(card.node("balance").textContent,"+3,20 kWh");
  assert.equal(card.node("last").textContent,"+1,85 kWh");
  assert.equal(card.node("grid").textContent,"750 W");
  assert.equal(card.node("direction").textContent,"Vertido");
  assert.equal(card.node("gauge"),null);
  assert.equal(card.node("forecast"),null);
  values.daily_quality.state="partial"; values.yesterday_balance.state="unavailable";
  card.hass={language:"es",states:values};
  assert.match(card.node("quality").textContent,/Día parcial/);
  assert.equal(card.node("last").textContent,"—");
  values.daily_quality.state="missing"; values.daily_balance.state="unavailable";
  card.hass={language:"en",states:values};
  assert.equal(card.node("balance").textContent,"—");
  assert.equal(card.node("quality").textContent,"No valid energy readings.");
  delete values.daily_quality;
  card.hass={language:"es",states:values};
  assert.match(card.node("quality").textContent,/Actualiza la integración/);
});
