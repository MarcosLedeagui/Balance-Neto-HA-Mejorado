/* Balance Neto HA Mejorado dashboard card. MIT. No external dependencies. */
const ENTRY = "balance_neto_mejorado_entry";
const KEY = "balance_neto_mejorado_key";
const TAG = "balance-neto-mejorado-card";
const EDITOR = "balance-neto-mejorado-editor";
const empty = "—";

const words = {
  es: { title: "Gestión energética", house: "Consumo total de la vivienda", instantaneous: "Potencia instantánea",
    solar: "Producción solar", grid: "Red eléctrica", importing: "Importación", exporting: "Vertido", balanced: "Sin intercambio",
    balance: "Balance energético de hoy", surplus: "Excedente neto", deficit: "Déficit neto", neutral: "Equilibrio",
    imported: "Energía importada hoy", exported: "Energía exportada hoy", last: "Balance de ayer (día completo)",
    partial: "Día parcial: los datos disponibles no abarcan toda la jornada.", missing: "Sin lecturas válidas de energía.",
    complete: "Acumulado desde las 00:00 · estimado", configure: "Selecciona la entidad Calidad del balance de la integración.",
    anchor: "Entidad Calidad del balance", heading: "Título", noSource: "Sin sensor o lectura no disponible",
    options: "Selecciona una entidad", lastMissing: "Sin resultado completo",
    update: "Actualiza la integración a la versión que incorpora el balance diario." },
  en: { title: "Energy management", house: "Total house consumption", instantaneous: "Instantaneous power",
    solar: "Solar production", grid: "Electric grid", importing: "Import", exporting: "Export", balanced: "No exchange",
    balance: "Today's energy balance", surplus: "Net surplus", deficit: "Net deficit", neutral: "Balanced",
    imported: "Energy imported today", exported: "Energy exported today", last: "Yesterday's balance (full day)",
    partial: "Partial day: available readings do not cover the whole day.", missing: "No valid energy readings.",
    complete: "Accumulated since 00:00 · estimated", configure: "Select the integration's Balance quality entity.",
    anchor: "Balance quality entity", heading: "Title", noSource: "No sensor or reading unavailable",
    options: "Select an entity", lastMissing: "No complete result",
    update: "Update the integration to the version that includes the daily balance." }
};
const language = hass => (hass?.language || "es").startsWith("es") ? "es" : "en";
export function numberOf(state, unit) {
  if (!state || typeof state.state !== "string" || !state.state.trim()) return null;
  let value = Number(state.state);
  if (!Number.isFinite(value)) return null;
  const from = state.attributes?.unit_of_measurement;
  if (unit === "W") {
    const factor = {W:1,kW:1000,MW:1e6}[from];
    if (!factor) return null;
    value *= factor;
  } else if (unit === "kWh") {
    const factor = {Wh:.001,kWh:1,MWh:1000}[from];
    if (!factor) return null;
    value *= factor;
  }
  return Number.isFinite(value) ? value : null;
}
export function collect(states, anchor) {
  const entry = states?.[anchor]?.attributes?.[ENTRY];
  if (!entry) return {};
  const result = {};
  for (const entity of Object.values(states)) {
    if (entity.attributes?.[ENTRY] === entry && entity.attributes?.[KEY]) {
      result[entity.attributes[KEY]] = entity;
    }
  }
  return result;
}
export function balanceStatus(value) {
  if (value == null || !Number.isFinite(value)) return "missing";
  // Use the same two-decimal precision as the number shown on the card.
  return Math.abs(value) < .005 ? "neutral" : value > 0 ? "surplus" : "deficit";
}
function format(value, locale, precision=0, signed=false) {
  if (value == null) return empty;
  return new Intl.NumberFormat(locale, {minimumFractionDigits:precision, maximumFractionDigits:precision,
    signDisplay:signed ? "exceptZero" : "auto"}).format(value);
}
// Keep accepting legacy max_kwh/deadband_kwh YAML keys without using them.
const validConfig = config => ({...config});
const styles = `
:host{display:block;color:var(--primary-text-color);font-family:var(--primary-font-family,system-ui,sans-serif)}
ha-card{display:block;overflow:hidden;padding:18px;box-sizing:border-box}
*{box-sizing:border-box}
[hidden]{display:none!important}
h2,h3,p{margin:0} h2{font-size:20px;font-weight:650;line-height:1.35} h3{font-size:15px;font-weight:600}
.top{display:flex;align-items:center;gap:10px;margin-bottom:16px}
.top ha-icon{color:var(--primary-color,#58a6d9)}
.hero{border:1px solid var(--divider-color,#454545);background:var(--secondary-background-color,rgba(127,127,127,.09));border-radius:16px;text-align:center;padding:18px 10px 20px}
.hero ha-icon{color:var(--primary-color,#79b8f3);--mdc-icon-size:26px;margin-bottom:3px}
.label{font-size:12px;line-height:1.4;color:var(--secondary-text-color,#999)}
.hero strong{font-size:clamp(28px,8vw,42px);line-height:1.3;font-weight:660;letter-spacing:-.03em;color:var(--primary-color,#79b8f3)}
.hero .unit{font-size:21px}
.metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-top:8px}
.tile{border:1px solid var(--divider-color,#454545);border-radius:12px;padding:12px;min-width:0;background:var(--secondary-background-color,transparent)}
.tile .label{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.tile ha-icon{--mdc-icon-size:17px}
.tile strong{display:block;font-size:clamp(16px,5vw,24px);letter-spacing:-.02em;overflow-wrap:anywhere;margin-top:5px;font-weight:650}
.solar{color:var(--warning-color,#e4ab35)} .positive{color:var(--success-color,#53a96a)} .negative{color:var(--error-color,#dc514c)}
.section{border-top:1px solid var(--divider-color,#454545);padding-top:16px;margin-top:18px}
.section-head{display:flex;justify-content:space-between;align-items:flex-start;gap:8px}
.status{font-size:12px;font-weight:600;text-align:right}
.daily{text-align:center;padding:18px 4px 10px}
.daily strong{display:block;font-size:clamp(25px,7vw,36px);font-weight:660;letter-spacing:-.03em;line-height:1.35;overflow-wrap:anywhere}
.quality{font-size:12px;line-height:1.45;color:var(--secondary-text-color);margin-top:5px}
.quality.warn{color:var(--warning-color,#edb738)}
.neutral{color:var(--warning-color,#edb738)}
.footer{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;border-top:1px solid var(--divider-color,#454545);margin-top:16px;padding-top:14px;font-size:13px;color:var(--secondary-text-color,#999)}
.footer strong{font-size:16px;white-space:nowrap;color:var(--primary-text-color)}
.footer strong.positive{color:var(--success-color,#53a96a)}
.footer strong.negative{color:var(--error-color,#dc514c)}
.footer strong.neutral{color:var(--warning-color,#edb738)}
.detail{margin-top:6px;font-size:11px;color:var(--secondary-text-color)}
@media(max-width:280px){ha-card{padding:12px}.metrics{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
`;

class BalanceNetoCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML = `<style>${styles}</style><ha-card>
      <div class="top"><ha-icon icon="mdi:lightning-bolt"></ha-icon><h2 id="title"></h2></div>
      <div id="prompt" class="quality" hidden></div>
      <div id="body">
        <div class="hero"><ha-icon icon="mdi:home-lightning-bolt"></ha-icon>
          <div class="label" id="houseLabel"></div><strong id="house"></strong><p class="label" id="instant"></p></div>
        <div class="metrics">
          <div class="tile"><div class="label"><ha-icon class="solar" icon="mdi:solar-power"></ha-icon><span id="solarLabel"></span></div><strong class="solar" id="solar"></strong></div>
          <div class="tile"><div class="label"><ha-icon icon="mdi:transmission-tower"></ha-icon><span id="gridLabel"></span></div><strong id="grid"></strong><div class="detail" id="direction"></div></div>
        </div>
        <div class="section">
          <div class="section-head"><h3 id="balanceLabel"></h3><span class="status" id="status"></span></div>
          <div class="daily"><strong id="balance"></strong><p class="quality" id="quality"></p></div>
          <div class="metrics">
            <div class="tile"><div class="label" id="importLabel"></div><strong class="negative" id="imported"></strong></div>
            <div class="tile"><div class="label" id="exportLabel"></div><strong class="positive" id="exported"></strong></div>
          </div>
          <div class="footer"><div><div id="lastLabel"></div><div class="detail" id="lastDetail"></div></div><strong id="last"></strong></div>
        </div>
      </div>
    </ha-card>`;
  }
  setConfig(config) { this._config = validConfig(config); this.render(); }
  set hass(hass) { this._hass = hass; this.render(); }
  static getConfigElement() { return document.createElement(EDITOR); }
  static getStubConfig(hass) {
    const entity = Object.values(hass?.states || {}).find(s=>s.attributes?.[KEY]==="quality")?.entity_id;
    return {entity:entity || ""};
  }
  getCardSize() { return 6; }
  node(id) { return this.shadowRoot.getElementById(id); }
  put(id,value) { this.node(id).textContent = value; }
  sign(id, value) {
    this.node(id).classList.toggle("positive",value > 0);
    this.node(id).classList.toggle("negative",value < 0);
  }
  render() {
    if (!this._config || !this._hass) return;
    const loc=language(this._hass), w=words[loc], cfg=this._config;
    const rows=collect(this._hass.states,cfg.entity);
    this.put("title",cfg.title || w.title);
    const exists=Object.keys(rows).length>0;
    this.node("prompt").hidden=exists; this.node("body").hidden=!exists;
    if (!exists) { this.put("prompt",w.configure); return; }
    for (const [id,label] of Object.entries({houseLabel:"house",instant:"instantaneous",solarLabel:"solar",gridLabel:"grid",
      balanceLabel:"balance",importLabel:"imported",exportLabel:"exported",lastLabel:"last"})) this.put(id,w[label]);
    const val=(key,unit)=>numberOf(rows[key],unit), f=(v,unit,precision=0,signed=false)=>v==null?empty:`${format(v,loc,precision,signed)} ${unit}`;
    const house=val("house_power","W"), solar=val("solar_power","W"), grid=val("grid_power","W");
    this.put("house",f(house,"W")); this.put("solar",f(solar,"W"));
    this.put("grid",f(grid==null?null:Math.abs(grid),"W")); this.sign("grid",grid==null?null:-grid);
    this.put("direction",grid==null?w.noSource:grid>0?w.importing:grid<0?w.exporting:w.balanced);
    const balance=val("daily_balance","kWh"), quality=rows.daily_quality?.state;
    this.put("balance",f(balance,"kWh",2,true));
    const status=balanceStatus(balance);
    const color=(id, st)=>{
      this.sign(id,st==="surplus"?1:st==="deficit"?-1:0);
      this.node(id).classList.toggle("neutral",st==="neutral");
    };
    color("balance",status);
    this.put("status",status==="missing"?"":w[status]); color("status",status);
    this.put("quality",!rows.daily_quality?w.update:w[quality==="complete"?"complete":quality==="partial"?"partial":"missing"]);
    this.node("quality").classList.toggle("warn",quality!=="complete");
    this.put("imported",f(val("daily_imported","kWh"),"kWh",2));
    this.put("exported",f(val("daily_exported","kWh"),"kWh",2));
    const last=val("yesterday_balance","kWh");
    this.put("last",f(last,"kWh",2,true)); color("last",balanceStatus(last));
    this.put("lastDetail",last==null?w.lastMissing:"");
  }
}

class BalanceNetoEditor extends HTMLElement {
  constructor() {
    super(); this.attachShadow({mode:"open"});
    this.shadowRoot.innerHTML=`<style>
      :host{display:block;color:var(--primary-text-color);font:inherit}
      label{display:block;margin:10px 0;font-size:13px;color:var(--secondary-text-color)}
      input,select{display:block;box-sizing:border-box;width:100%;padding:10px;border:1px solid var(--divider-color);border-radius:6px;background:var(--card-background-color);color:var(--primary-text-color);font:inherit;margin-top:5px}
    </style><label><span id="entityLabel"></span><select id="entity"></select></label>
    <label><span id="titleLabel"></span><input id="title" type="text"></label>`;
    this.shadowRoot.addEventListener("change",e=>this.change(e));
  }
  setConfig(config){this._config={...config};this.refresh();}
  set hass(hass){this._hass=hass;this.refresh();}
  refresh(){
    if(!this._hass||!this._config)return;
    const w=words[language(this._hass)],root=this.shadowRoot,cfg=this._config;
    for(const [id,key] of Object.entries({entityLabel:"anchor",titleLabel:"heading"}))root.getElementById(id).textContent=w[key];
    const select=root.getElementById("entity"), ids=Object.values(this._hass.states || {}).filter(s=>s.attributes?.[KEY]==="quality");
    const options=[["",w.options],...ids.map(s=>[s.entity_id,s.attributes.friendly_name||s.entity_id])];
    if(cfg.entity&&!options.some(o=>o[0]===cfg.entity))options.push([cfg.entity,cfg.entity]);
    const signature=JSON.stringify(options);
    if(signature!==this._signature){
      select.replaceChildren(...options.map(([v,label])=>{const o=document.createElement("option");o.value=v;o.textContent=label;return o;}));
      this._signature=signature;
    }
    select.value=cfg.entity||"";
    for(const [id,value] of Object.entries({title:cfg.title||""})){
      const field=root.getElementById(id);if(root.activeElement!==field)field.value=value;
    }
  }
  change(event){
    const target=event.target,id=target.id;
    if(!["entity","title"].includes(id))return;
    const cfg={...this._config,[id]:target.value};
    this._config=cfg;
    this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:cfg},bubbles:true,composed:true}));
  }
}
if(!customElements.get(EDITOR))customElements.define(EDITOR,BalanceNetoEditor);
if(!customElements.get(TAG))customElements.define(TAG,BalanceNetoCard);
if(typeof window!=="undefined"){
  window.customCards=window.customCards||[];
  if(!window.customCards.some(card=>card.type===TAG))window.customCards.push({type:TAG,name:"Balance Neto HA Mejorado",description:"Potencia instantánea y balance energético del día."});
}
