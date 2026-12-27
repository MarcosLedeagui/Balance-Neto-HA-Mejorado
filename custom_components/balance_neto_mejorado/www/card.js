/* Balance Neto HA Mejorado dashboard card. MIT. No external dependencies. */
const ENTRY = "balance_neto_mejorado_entry";
const KEY = "balance_neto_mejorado_key";
const TAG = "balance-neto-mejorado-card";
const EDITOR = "balance-neto-mejorado-editor";
const empty = "—";

const words = {
  es: { title: "Gestión energética", house: "Consumo total de la vivienda", instantaneous: "Potencia instantánea",
    solar: "Producción solar", grid: "Red eléctrica", importing: "Importación", exporting: "Vertido", balanced: "Sin intercambio",
    balance: "Balance neto del periodo", surplus: "Excedente", deficit: "Déficit", neutral: "Equilibrio",
    since: "Desde", remaining: "restantes", imported: "Importada este periodo", exported: "Exportada este periodo",
    budget: "Potencia media importable estimada", conditional: "Media teórica hasta el cierre · no es una consigna de carga",
    last: "Último balance cerrado", forecast: "Previsión al cierre", constant: "Si se mantiene la potencia de red actual",
    partial: "Periodo parcial: faltan lecturas o ha habido un reinicio de contador.", missing: "Sin lecturas válidas de energía.",
    complete: "Balance estimado a partir de contadores", configure: "Selecciona la entidad Calidad del balance de la integración.",
    anchor: "Entidad Calidad del balance", scale: "Escala máxima (kWh)", band: "Margen de equilibrio (kWh)", heading: "Título",
    noSource: "Sin sensor o lectura no disponible", incomplete: "Periodos incompletos omitidos", closing: "Cerrando periodo…",
    options: "Selecciona una entidad", lastMissing: "Sin resultado completo" },
  en: { title: "Energy management", house: "Total house consumption", instantaneous: "Instantaneous power",
    solar: "Solar production", grid: "Electric grid", importing: "Import", exporting: "Export", balanced: "No exchange",
    balance: "Period net balance", surplus: "Surplus", deficit: "Deficit", neutral: "Balanced",
    since: "Since", remaining: "remaining", imported: "Imported this period", exported: "Exported this period",
    budget: "Estimated average import budget", conditional: "Theoretical average until closing · not a load setpoint",
    last: "Last closed balance", forecast: "Closing forecast", constant: "If current grid power stays constant",
    partial: "Partial period: missing readings or counter reset.", missing: "No valid energy readings.",
    complete: "Estimated balance from counters", configure: "Select the integration's Balance quality entity.",
    anchor: "Balance quality entity", scale: "Maximum scale (kWh)", band: "Balance margin (kWh)", heading: "Title",
    noSource: "No sensor or reading unavailable", incomplete: "Skipped incomplete periods", closing: "Closing period…",
    options: "Select an entity", lastMissing: "No complete result" }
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
export function gaugeAngle(value, scale) {
  return value == null ? 0 : Math.max(-90, Math.min(90, value / scale * 90));
}
export function periodClock(start, end, now) {
  const a = Date.parse(start), b = Date.parse(end);
  if (!Number.isFinite(a) || !Number.isFinite(b) || b <= a) return null;
  const seconds = Math.max(0, Math.ceil((b - now) / 1000));
  return { seconds, progress: Math.max(0, Math.min(1, (now-a)/(b-a))) };
}
function format(value, locale, precision=0, signed=false) {
  if (value == null) return empty;
  return new Intl.NumberFormat(locale, {minimumFractionDigits:precision, maximumFractionDigits:precision,
    signDisplay:signed ? "exceptZero" : "auto"}).format(value);
}
function timeOf(value, locale, zone) {
  const t = Date.parse(value);
  if (!Number.isFinite(t)) return empty;
  try { return new Intl.DateTimeFormat(locale,{hour:"2-digit",minute:"2-digit",timeZone:zone}).format(t); }
  catch { return new Intl.DateTimeFormat(locale,{hour:"2-digit",minute:"2-digit"}).format(t); }
}
const validConfig = config => {
  const scale = Number(config.max_kwh ?? 4), band = Number(config.deadband_kwh ?? .2);
  if (!Number.isFinite(scale) || scale <= 0 || !Number.isFinite(band) || band < 0 || band >= scale) {
    throw new Error("max_kwh > 0 and 0 ≤ deadband_kwh < max_kwh");
  }
  return {...config, max_kwh:scale, deadband_kwh:band};
};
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
.gauge{width:min(100%,290px);aspect-ratio:2/1;position:relative;margin:20px auto 0;overflow:hidden}
.arc{position:absolute;inset:0 0 auto;aspect-ratio:1;border-radius:50%;background:conic-gradient(from -90deg,#dc514c 0deg var(--red-end),#edb738 var(--red-end) var(--amber-end),#51a86b var(--amber-end) 180deg,transparent 180deg);mask:radial-gradient(circle closest-side,transparent 0 75%,#000 76% 100%);-webkit-mask:radial-gradient(circle closest-side,transparent 0 75%,#000 76% 100%);}
.needle{position:absolute;width:0;height:100%;left:50%;top:0;transform-origin:50% 100%;transform:rotate(var(--angle));transition:transform .35s ease}
.needle:after{content:"";position:absolute;left:-5px;top:3%;width:10px;height:24%;background:var(--primary-text-color,#eee);border:1px solid var(--card-background-color,#202020);border-radius:5px 5px 8px 8px;clip-path:polygon(50% 0,100% 86%,80% 100%,20% 100%,0 86%)}
.gauge-center{position:absolute;inset:auto 0 2px;text-align:center}
.gauge-center strong{font-size:clamp(22px,6vw,32px);font-weight:650;letter-spacing:-.025em}
.extremes,.clock,.footer{display:flex;align-items:center;justify-content:space-between;gap:7px;font-size:12px;color:var(--secondary-text-color,#999)}
.extremes{width:min(100%,290px);margin:5px auto 16px}
.clock b{color:var(--primary-text-color);font-size:12px;text-align:center}
.track{height:6px;border-radius:10px;background:var(--divider-color,#444);margin-top:8px;overflow:hidden}
.bar{height:100%;width:0;background:var(--primary-color,#79b8f3);border-radius:inherit;transition:width .5s}
.wide{grid-column:1/-1} .quality{font-size:12px;line-height:1.45;color:var(--secondary-text-color);margin-top:10px}
.quality.warn{color:var(--warning-color,#edb738)}
.footer{border-top:1px solid var(--divider-color,#454545);margin-top:12px;padding-top:12px;align-items:flex-start}
.footer strong{font-size:15px;white-space:nowrap;color:var(--primary-text-color)}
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
          <div class="gauge" id="gauge"><div class="arc"></div><div class="needle" id="needle"></div>
            <div class="gauge-center"><strong id="balance"></strong><div class="label" id="since"></div></div></div>
          <div class="extremes"><span id="min"></span><span id="max"></span></div>
          <div class="clock"><span id="start"></span><b id="countdown"></b><span id="end"></span></div>
          <div class="track" role="progressbar" aria-valuemin="0" aria-valuemax="100" id="track"><div class="bar" id="bar"></div></div>
          <div class="quality" id="quality"></div>
          <div class="metrics">
            <div class="tile"><div class="label" id="importLabel"></div><strong class="negative" id="imported"></strong></div>
            <div class="tile"><div class="label" id="exportLabel"></div><strong class="positive" id="exported"></strong></div>
            <div class="tile wide"><div class="label" id="budgetLabel"></div><strong class="positive" id="budget"></strong><div class="detail" id="conditional"></div></div>
            <div class="tile wide"><div class="label" id="forecastLabel"></div><strong id="forecast"></strong><div class="detail" id="constant"></div></div>
          </div>
          <div class="footer"><div><div id="lastLabel"></div><div class="detail" id="lastTime"></div></div><strong id="last"></strong></div>
          <div class="detail" id="incomplete"></div>
        </div>
      </div>
    </ha-card>`;
  }
  setConfig(config) { this._config = validConfig(config); this.render(); }
  set hass(hass) { this._hass = hass; this.render(); }
  connectedCallback() {
    if (this._timer == null) this._timer = setInterval(()=>this.clock(),1000);
  }
  disconnectedCallback() { clearInterval(this._timer); this._timer = null; }
  static getConfigElement() { return document.createElement(EDITOR); }
  static getStubConfig(hass) {
    const entity = Object.values(hass?.states || {}).find(s=>s.attributes?.[KEY]==="quality")?.entity_id;
    return {entity:entity || "", max_kwh:4, deadband_kwh:.2};
  }
  getCardSize() { return 7; }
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
    this._data=rows;
    this.put("title",cfg.title || w.title);
    const exists=Object.keys(rows).length>0;
    this.node("prompt").hidden=exists; this.node("body").hidden=!exists;
    if (!exists) { this.put("prompt",w.configure); return; }
    for (const [id,label] of Object.entries({houseLabel:"house",instant:"instantaneous",solarLabel:"solar",gridLabel:"grid",
      balanceLabel:"balance",importLabel:"imported",exportLabel:"exported",budgetLabel:"budget",conditional:"conditional",
      lastLabel:"last",forecastLabel:"forecast",constant:"constant"})) this.put(id,w[label]);
    const val=(key,unit)=>numberOf(rows[key],unit), f=(v,unit,precision=0,signed=false)=>v==null?empty:`${format(v,loc,precision,signed)} ${unit}`;
    const house=val("house_power","W"), solar=val("solar_power","W"), grid=val("grid_power","W");
    this.put("house",f(house,"W")); this.put("solar",f(solar,"W"));
    this.put("grid",f(grid==null?null:Math.abs(grid),"W")); this.sign("grid",grid==null?null:-grid);
    this.put("direction",grid==null?w.noSource:grid>0?w.importing:grid<0?w.exporting:w.balanced);
    const balance=val("balance","kWh"), quality=rows.quality?.state;
    this.put("balance",f(balance,"kWh",2,true)); this.sign("balance",balance);
    const status=quality==="missing"||balance==null?"missing":balance>cfg.deadband_kwh?"surplus":balance< -cfg.deadband_kwh?"deficit":"neutral";
    this.put("status",w[status]); this.sign("status",status==="surplus"?1:status==="deficit"?-1:0);
    this.put("quality",w[quality==="complete"?"complete":quality==="partial"?"partial":"missing"]);
    this.node("quality").classList.toggle("warn",quality!=="complete");
    const gauge=this.node("gauge"), margin=90*cfg.deadband_kwh/cfg.max_kwh;
    gauge.style.setProperty("--red-end",`${90-margin}deg`); gauge.style.setProperty("--amber-end",`${90+margin}deg`);
    gauge.style.setProperty("--angle",`${gaugeAngle(balance,cfg.max_kwh)}deg`);
    this.node("needle").hidden=balance==null;
    this.put("min",f(-cfg.max_kwh,"kWh",1)); this.put("max",f(cfg.max_kwh,"kWh",1,true));
    this.put("imported",f(val("period_imported","kWh"),"kWh",2));
    this.put("exported",f(val("period_exported","kWh"),"kWh",2));
    this.put("budget",f(val("available_power","W"),"W"));
    const forecast=val("forecast","kWh");
    this.put("forecast",f(forecast,"kWh",2,true)); this.sign("forecast",forecast);
    const last=val("last_balance","kWh");
    this.put("last",f(last,"kWh",2,true)); this.sign("last",last);
    const zone=this._hass.config?.time_zone, closed=rows.last_closed_start?.state;
    this.put("lastTime",last==null?w.lastMissing:timeOf(closed,loc,zone));
    const skipped=numberOf(rows.incomplete_periods);
    this.put("incomplete",skipped==null?"":`${w.incomplete}: ${format(skipped,loc)}`);
    this.clock();
  }
  clock() {
    if (!this._data || !this._hass || !this._config) return;
    const loc=language(this._hass),w=words[loc],zone=this._hass.config?.time_zone;
    const a=this._data.period_start?.state,b=this._data.period_end?.state;
    this.put("start",timeOf(a,loc,zone)); this.put("end",timeOf(b,loc,zone));
    this.put("since",`${w.since} ${timeOf(a,loc,zone)}`);
    const clock=periodClock(a,b,Date.now());
    if (!clock) { this.put("countdown",empty); this.node("bar").style.width="0%"; return; }
    const m=Math.floor(clock.seconds/60),s=clock.seconds%60;
    this.put("countdown",clock.seconds===0?w.closing:`${m}:${String(s).padStart(2,"0")} ${w.remaining}`);
    const pct=Math.round(clock.progress*100);
    this.node("bar").style.width=`${pct}%`;this.node("track").setAttribute("aria-valuenow",pct);
    if (clock.seconds===0) {
      this.put("budget",empty); this.put("forecast",empty);
    }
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
    <label><span id="titleLabel"></span><input id="title" type="text"></label>
    <label><span id="scaleLabel"></span><input id="max_kwh" type="number" min=".01" step=".1"></label>
    <label><span id="bandLabel"></span><input id="deadband_kwh" type="number" min="0" step=".05"></label>`;
    this.shadowRoot.addEventListener("change",e=>this.change(e));
  }
  setConfig(config){this._config={...config};this.refresh();}
  set hass(hass){this._hass=hass;this.refresh();}
  refresh(){
    if(!this._hass||!this._config)return;
    const w=words[language(this._hass)],root=this.shadowRoot,cfg=this._config;
    for(const [id,key] of Object.entries({entityLabel:"anchor",titleLabel:"heading",scaleLabel:"scale",bandLabel:"band"}))root.getElementById(id).textContent=w[key];
    const select=root.getElementById("entity"), ids=Object.values(this._hass.states || {}).filter(s=>s.attributes?.[KEY]==="quality");
    const options=[["",w.options],...ids.map(s=>[s.entity_id,s.attributes.friendly_name||s.entity_id])];
    if(cfg.entity&&!options.some(o=>o[0]===cfg.entity))options.push([cfg.entity,cfg.entity]);
    const signature=JSON.stringify(options);
    if(signature!==this._signature){
      select.replaceChildren(...options.map(([v,label])=>{const o=document.createElement("option");o.value=v;o.textContent=label;return o;}));
      this._signature=signature;
    }
    select.value=cfg.entity||"";
    for(const [id,value] of Object.entries({title:cfg.title||"",max_kwh:cfg.max_kwh??4,deadband_kwh:cfg.deadband_kwh??.2})){
      const field=root.getElementById(id);if(root.activeElement!==field)field.value=value;
    }
  }
  change(event){
    const target=event.target,id=target.id;
    if(!["entity","title","max_kwh","deadband_kwh"].includes(id))return;
    target.setCustomValidity("");
    if(target.type==="number"&&(!target.value||!target.checkValidity()))return;
    const cfg={...this._config,[id]:target.type==="number"?Number(target.value):target.value};
    try{validConfig(cfg);target.setCustomValidity("");}catch(error){target.setCustomValidity(error.message);target.reportValidity();return;}
    this._config=cfg;
    this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:cfg},bubbles:true,composed:true}));
  }
}
if(!customElements.get(EDITOR))customElements.define(EDITOR,BalanceNetoEditor);
if(!customElements.get(TAG))customElements.define(TAG,BalanceNetoCard);
if(typeof window!=="undefined"){
  window.customCards=window.customCards||[];
  if(!window.customCards.some(card=>card.type===TAG))window.customCards.push({type:TAG,name:"Balance Neto HA Mejorado",description:"Potencia instantánea y balance energético del periodo."});
}
