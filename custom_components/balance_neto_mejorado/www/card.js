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
const UNIT_FACTORS = {
  W: {W: 1, kW: 1000, MW: 1e6},
  kWh: {Wh: .001, kWh: 1, MWh: 1000},
};

export function numberOf(state, unit) {
  if (!state || typeof state.state !== "string" || !state.state.trim()) return null;
  const value = Number(state.state);
  if (!Number.isFinite(value) || typeof unit !== "string" || !Object.hasOwn(UNIT_FACTORS, unit)) return null;
  const factors = UNIT_FACTORS[unit];
  const sourceUnit = state.attributes?.unit_of_measurement;
  if (typeof sourceUnit !== "string" || !Object.hasOwn(factors, sourceUnit)) return null;
  const normalized = value * factors[sourceUnit];
  return Number.isFinite(normalized) ? normalized : null;
}

export function collect(states, anchor) {
  const entry = states?.[anchor]?.attributes?.[ENTRY];
  if (!entry) return {};
  return Object.fromEntries(
    Object.values(states)
      .filter(entity => entity?.attributes?.[ENTRY] === entry && entity.attributes[KEY])
      .map(entity => [entity.attributes[KEY], entity])
  );
}

function qualityAnchors(hass) {
  return Object.values(hass?.states || {}).filter(state => state?.attributes?.[KEY] === "quality");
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
function formatMeasurement(value, locale, unit, precision = 0, signed = false) {
  return value == null ? empty : `${format(value, locale, precision, signed)} ${unit}`;
}

const LABELS = {
  houseLabel: "house", instant: "instantaneous", solarLabel: "solar", gridLabel: "grid",
  balanceLabel: "balance", importLabel: "imported", exportLabel: "exported", lastLabel: "last",
};

/** Compute all display data without touching the DOM. */
export function buildCardViewModel(hass, config) {
  const locale = language(hass);
  const translations = words[locale];
  const rows = collect(hass.states, config.entity);
  const title = config.title || translations.title;
  if (!Object.keys(rows).length) {
    return {title, hasData: false, prompt: translations.configure};
  }

  const number = (key, unit) => numberOf(rows[key], unit);
  const measurement = (value, unit, precision = 0, signed = false) =>
    formatMeasurement(value, locale, unit, precision, signed);
  const house = number("house_power", "W");
  const solar = number("solar_power", "W");
  const grid = number("grid_power", "W");
  const balance = number("daily_balance", "kWh");
  const last = number("yesterday_balance", "kWh");
  const quality = rows.daily_quality?.state;
  const status = balanceStatus(balance);
  const labelValues = Object.fromEntries(
    Object.entries(LABELS).map(([id, label]) => [id, translations[label]])
  );

  return {
    title,
    hasData: true,
    values: {
      ...labelValues,
      house: measurement(house, "W"),
      solar: measurement(solar, "W"),
      grid: measurement(grid == null ? null : Math.abs(grid), "W"),
      direction: grid == null ? translations.noSource
        : grid > 0 ? translations.importing : grid < 0 ? translations.exporting : translations.balanced,
      balance: measurement(balance, "kWh", 2, true),
      status: status === "missing" ? "" : translations[status],
      quality: !rows.daily_quality ? translations.update
        : translations[quality === "complete" ? "complete" : quality === "partial" ? "partial" : "missing"],
      imported: measurement(number("daily_imported", "kWh"), "kWh", 2),
      exported: measurement(number("daily_exported", "kWh"), "kWh", 2),
      last: measurement(last, "kWh", 2, true),
      lastDetail: last == null ? translations.lastMissing : "",
    },
    colors: {
      grid: grid == null || grid === 0 ? "missing" : grid < 0 ? "surplus" : "deficit",
      balance: status,
      status,
      last: balanceStatus(last),
    },
    qualityWarning: quality !== "complete",
  };
}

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
  setConfig(config) {
    // Preserve legacy YAML keys without using them.
    this._config = {...config};
    this.render();
  }
  set hass(hass) { this._hass = hass; this.render(); }
  static getConfigElement() { return document.createElement(EDITOR); }
  static getStubConfig(hass) {
    const entity = qualityAnchors(hass)[0]?.entity_id;
    return {entity:entity || ""};
  }
  getCardSize() { return 6; }
  node(id) { return this.shadowRoot.getElementById(id); }
  put(id,value) { this.node(id).textContent = value; }
  setColor(id, status) {
    const classes = this.node(id).classList;
    classes.toggle("positive", status === "surplus");
    classes.toggle("negative", status === "deficit");
    classes.toggle("neutral", status === "neutral");
  }
  render() {
    if (!this._config || !this._hass) return;
    const model = buildCardViewModel(this._hass, this._config);
    this.put("title", model.title);
    this.node("prompt").hidden = model.hasData;
    this.node("body").hidden = !model.hasData;
    if (!model.hasData) {
      this.put("prompt", model.prompt);
      return;
    }
    for (const [id, value] of Object.entries(model.values)) this.put(id, value);
    for (const [id, status] of Object.entries(model.colors)) this.setColor(id, status);
    this.node("quality").classList.toggle("warn", model.qualityWarning);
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
  setConfig(config) { this._config = {...config}; this.refresh(); }
  set hass(hass) { this._hass = hass; this.refresh(); }

  refresh() {
    if (!this._hass || !this._config) return;
    const translations = words[language(this._hass)];
    const root = this.shadowRoot;
    const config = this._config;
    root.getElementById("entityLabel").textContent = translations.anchor;
    root.getElementById("titleLabel").textContent = translations.heading;

    const select = root.getElementById("entity");
    const options = [
      ["", translations.options],
      ...qualityAnchors(this._hass).map(state => [
        state.entity_id, state.attributes.friendly_name || state.entity_id,
      ]),
    ];
    // Keep an old or temporarily absent entity selectable.
    if (config.entity && !options.some(([value]) => value === config.entity)) {
      options.push([config.entity, config.entity]);
    }
    const signature = JSON.stringify(options);
    if (signature !== this._signature) {
      select.replaceChildren(...options.map(([value, label]) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = label;
        return option;
      }));
      this._signature = signature;
    }
    select.value = config.entity || "";
    const title = root.getElementById("title");
    if (root.activeElement !== title) title.value = config.title || "";
  }

  change(event) {
    const target = event.target;
    if (!["entity", "title"].includes(target.id)) return;
    const config = {...this._config, [target.id]: target.value};
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: {config}, bubbles: true, composed: true,
    }));
  }
}
if(!customElements.get(EDITOR))customElements.define(EDITOR,BalanceNetoEditor);
if(!customElements.get(TAG))customElements.define(TAG,BalanceNetoCard);
if(typeof window!=="undefined"){
  window.customCards=window.customCards||[];
  if(!window.customCards.some(card=>card.type===TAG))window.customCards.push({type:TAG,name:"Balance Neto HA Mejorado",description:"Potencia instantánea y balance energético del día."});
}
