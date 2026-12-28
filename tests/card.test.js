import assert from "node:assert/strict";
import {test} from "node:test";

// Minimal DOM double: catches missing template nodes and exercises real render().
globalThis.HTMLElement = class {
  dispatchEvent(event) { this.lastEvent=event; return true; }
  attachShadow() {
    const nodes = new Map();
    this.shadowRoot = {
      set innerHTML(html) {
        for (const match of html.matchAll(/id="([^"]+)"/g)) {
          const classes = new Set();
          nodes.set(match[1], {id:match[1], textContent:"", hidden:false, value:"", children:[],
            replaceChildren(...children) {this.children=children;}, classList:{
            toggle(name, on) { if(on) classes.add(name); else classes.delete(name); },
            contains(name){ return classes.has(name); },
          }});
        }
      },
      getElementById(id) { return nodes.get(id) || null; },
      addEventListener(name, callback) { this[name]=callback; },
    };
  }
};
const registry = new Map();
globalThis.customElements = { get(name){return registry.get(name);}, define(name, cls){registry.set(name, cls);} };
const {numberOf, collect, balanceStatus, buildCardViewModel} = await import("../custom_components/balance_neto_mejorado/www/card.js");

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

test("converts every supported display unit and distinguishes zero from missing data",()=>{
  for (const [unit,raw,target,expected] of [
    ["W","1250","W",1250],["kW","1.25","W",1250],["MW","0.00125","W",1250],
    ["Wh","1250","kWh",1.25],["kWh","1.25","kWh",1.25],["MWh","0.00125","kWh",1.25],
  ]) {
    assert.equal(numberOf(state(raw,unit),target),expected);
    assert.equal(numberOf(state("0",unit),target),0);
    for(const bad of ["unknown","unavailable"," ","NaN","Infinity","-Infinity"])
      assert.equal(numberOf(state(bad,unit),target),null);
  }
  assert.equal(numberOf(state("1e308","MW"),"W"),null);
  assert.equal(numberOf(state("1000","Wh"),"W"),null);
});

const cardEntity = (entry, key, value, unit, id=key) => ({
  entity_id:id, state:String(value), attributes:{
    balance_neto_mejorado_entry:entry, balance_neto_mejorado_key:key, unit_of_measurement:unit,
  }
});

test("card switches between import, export, equilibrium and missing without stale colors",()=>{
  const Card=registry.get("balance-neto-mejorado-card"), card=new Card();
  const values={
    quality:cardEntity("a","quality","complete"),
    daily_quality:cardEntity("a","daily_quality","complete"),
    house_power:cardEntity("a","house_power",500,"W"),
    solar_power:cardEntity("a","solar_power",0,"W"),
    grid_power:cardEntity("a","grid_power",500,"W"),
    daily_balance:cardEntity("a","daily_balance",-.12,"kWh"),
    yesterday_balance:cardEntity("a","yesterday_balance",-.5,"kWh"),
  };
  card.setConfig({entity:"quality"});
  const refresh=language=>{card.hass={language,states:values};};
  const checkColor=(id,expected)=>{
    for (const c of ["positive","negative","neutral"])
      assert.equal(card.node(id).classList.contains(c),c===expected,id+" "+c);
  };
  refresh("es");
  assert.equal(card.node("house").textContent,"500 W");
  assert.equal(card.node("solar").textContent,"0 W");
  assert.equal(card.node("direction").textContent,"Importación");
  assert.equal(card.node("balance").textContent,"-0,12 kWh");
  checkColor("grid","negative"); checkColor("balance","negative"); checkColor("last","negative");
  values.grid_power.state="-750"; values.daily_balance.state="3.2"; values.yesterday_balance.state="1";
  refresh("es");
  assert.equal(card.node("direction").textContent,"Vertido");
  assert.equal(card.node("status").textContent,"Excedente neto");
  checkColor("grid","positive"); checkColor("balance","positive"); checkColor("last","positive");
  values.grid_power.state="0"; values.daily_balance.state="-.004"; values.yesterday_balance.state="0";
  refresh("en");
  assert.equal(card.node("direction").textContent,"No exchange");
  assert.equal(card.node("balance").textContent,"0.00 kWh");
  assert.equal(card.node("status").textContent,"Balanced");
  checkColor("grid",null); checkColor("balance","neutral"); checkColor("last","neutral");
  values.grid_power.state="unavailable"; values.daily_balance.state="unknown"; values.yesterday_balance.state="unavailable";
  refresh("en");
  assert.equal(card.node("grid").textContent,"—");
  assert.equal(card.node("balance").textContent,"—");
  assert.equal(card.node("status").textContent,"");
  checkColor("grid",null); checkColor("balance",null); checkColor("last",null);
});

test("card discovers its anchor, isolates entries, preserves title and prompts on a missing anchor",()=>{
  const Card=registry.get("balance-neto-mejorado-card"),card=new Card();
  const values={
    "sensor.renamed":cardEntity("one","quality","complete",undefined,"sensor.renamed"),
    "sensor.one_day":cardEntity("one","daily_balance",2,"kWh"),
    "sensor.two_quality":cardEntity("two","quality","complete",undefined,"sensor.two_quality"),
    "sensor.two_day":cardEntity("two","daily_balance",-7,"kWh"),
  };
  const hass={language:"en",states:values};
  assert.deepEqual(Card.getStubConfig(hass),{entity:"sensor.renamed"});
  assert.deepEqual(Card.getStubConfig({states:{}}),{entity:""});
  card.setConfig({entity:"sensor.renamed",title:"House A"});
  card.hass=hass;
  assert.equal(card.node("title").textContent,"House A");
  assert.equal(card.node("balance").textContent,"+2.00 kWh");
  card.setConfig({entity:"sensor.two_quality",title:"House B"});
  assert.equal(card.node("title").textContent,"House B");
  assert.equal(card.node("balance").textContent,"-7.00 kWh");
  card.setConfig({entity:"sensor.missing"});
  assert.equal(card.node("body").hidden,true);
  assert.equal(card.node("prompt").hidden,false);
  assert.match(card.node("prompt").textContent,/Balance quality entity/);
  card.setConfig({entity:"sensor.renamed"});
  assert.equal(card.node("body").hidden,false);
  assert.equal(card.node("prompt").hidden,true);
});

test("rejects an unsupported target unit",()=>{
  assert.equal(numberOf(state("123","W"),"V"),null);
});

test("editor lists only balance quality anchors and emits config changes without dropping legacy keys",()=>{
  const oldDocument=globalThis.document;
  const oldCustomEvent=globalThis.CustomEvent;
  globalThis.document={createElement(tag){
    if(registry.has(tag)) return new (registry.get(tag))();
    return {value:"",textContent:""};
  }};
  globalThis.CustomEvent=class {
    constructor(type, options) {this.type=type; Object.assign(this,options);}
  };
  try {
    const Card=registry.get("balance-neto-mejorado-card"), editor=Card.getConfigElement();
    const config={entity:"sensor.renamed",title:"House",max_kwh:4};
    editor.setConfig(config);
    editor.hass={language:"en",states:{
      "sensor.renamed":cardEntity("a","quality","complete",undefined,"sensor.renamed"),
      "sensor.other":cardEntity("b","quality","partial",undefined,"sensor.other"),
      "sensor.daily_quality":cardEntity("b","daily_quality","complete",undefined,"sensor.daily_quality"),
    }};
    const select=editor.shadowRoot.getElementById("entity");
    assert.deepEqual(select.children.map(option=>option.value),["","sensor.renamed","sensor.other"]);
    assert.equal(select.value,"sensor.renamed");
    select.value="sensor.other";
    editor.shadowRoot.change({target:select});
    assert.equal(editor.lastEvent.type,"config-changed");
    assert.equal(editor.lastEvent.bubbles,true);
    assert.equal(editor.lastEvent.composed,true);
    assert.deepEqual(editor.lastEvent.detail.config,{...config,entity:"sensor.other"});
    const title=editor.shadowRoot.getElementById("title");
    title.value="New title";
    editor.shadowRoot.change({target:title});
    assert.deepEqual(editor.lastEvent.detail.config,{...config,entity:"sensor.other",title:"New title"});
    editor.setConfig({...config,entity:"sensor.removed"});
    assert.equal(select.children.at(-1).value,"sensor.removed");
  } finally {
    globalThis.document=oldDocument;
    globalThis.CustomEvent=oldCustomEvent;
  }
});

test("view model computes the card without DOM mutation or changing source states",()=>{
  const states={
    "sensor.anchor":cardEntity("a","quality","partial"),
    "sensor.daily_quality":cardEntity("a","daily_quality","partial"),
    "sensor.balance":cardEntity("a","daily_balance",-.004,"kWh"),
    "sensor.grid":cardEntity("a","grid_power",-.75,"kW"),
    "sensor.solar":cardEntity("a","solar_power",0,"W"),
  };
  const old=JSON.stringify(states);
  const model=buildCardViewModel({language:"es",states},{entity:"sensor.anchor"});
  assert.equal(model.hasData,true);
  assert.equal(model.values.grid,"750 W");
  assert.equal(model.values.direction,"Vertido");
  assert.equal(model.values.balance,"0,00 kWh");
  assert.equal(model.values.solar,"0 W");
  assert.equal(model.values.house,"—");
  assert.equal(model.colors.balance,"neutral");
  assert.equal(model.colors.grid,"surplus");
  assert.equal(model.qualityWarning,true);
  assert.equal(JSON.stringify(states),old);
});

test("rejects inherited, malformed, missing and scientifically incompatible unit names",()=>{
  for (const unit of ["__proto__","constructor","toString",undefined,null,["W"],"V"]) {
    assert.equal(numberOf(state("123",unit),"W"),null);
  }
  for (const unit of ["__proto__","constructor","toString",undefined,null,["W"],"V"]) {
    assert.equal(numberOf(state("123","W"),unit),null);
  }
});
