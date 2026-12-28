# ⚡ Balance Neto HA Mejorado

**Instant power, daily grid energy balance and 15/60-minute sensors for Home Assistant.**

[Español](README.md) · [Installation (Spanish)](docs/installation.md) · [Troubleshooting (Spanish)](docs/troubleshooting.md)

![Home Assistant 2025.8+](https://img.shields.io/badge/Home%20Assistant-2025.8%2B-18BCF2?logo=home-assistant&logoColor=white)
![Beta](https://img.shields.io/badge/version-0.2.0--beta.2-orange)
[![MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

<div align="center">
<img src="docs/screenshots/solar-surplus.png" alt="Solar surplus example with a positive daily balance" width="370">
<img src="docs/screenshots/night-import.png" alt="Night-time import example with a negative daily balance" width="370">
</div>

*Screenshots of the real project card using simulated sensor states (Spanish UI shown). The integration and card also support English.*

## Features

- Home consumption, solar production and signed grid power (when configured).
- Daily imported/exported energy and net balance since local midnight.
- Yesterday's balance only after a valid full day.
- 24 sensor entities, including separate 15/60-minute accounting and estimates.
- Local dashboard card, visual configuration, HA themes and persistent accounting.

**Beta:** validate with your own meters before relying on results. This is not a certified billing meter, financial savings calculator or load controller. It can coexist with the original integration under a separate domain.

## Quick start

1. Back up Home Assistant. Requires HA 2025.8 or later and two distinct cumulative grid energy counters (Wh, kWh or MWh).
2. In HACS → ⋮ → Custom repositories, add `https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado` as **Integration**. Enable pre-releases for this repository in HACS if the beta is not listed. Download and restart HA. If HACS does not offer a download, copy the complete `custom_components/balance_neto_mejorado` folder, including `www`, to your HA configuration directory's `custom_components` folder and restart.
3. Settings → Devices & services → Add integration → **Balance Neto HA Mejorado**. Select cumulative grid import and export counters. Power sensors (W, kW, MW) are optional. If your source grid power is negative when importing, enable grid sign inversion. Derive household consumption only when grid power and net AC inverter power cover all AC energy exchanges; otherwise use a direct consumption sensor.
4. Settings → Dashboards → ⋮ → Resources (enable Advanced mode in your profile if needed). Add **JavaScript module**:
   `/balance_neto_mejorado/card.js?v=0.2.0-beta.2`
5. Edit your dashboard → Add card → select **Balance Neto HA Mejorado** by card type, not the HACS update entity. Select the integration's **Balance quality** entity. Alternatively use manual YAML with your own actual entity ID:

```yaml
type: custom:balance-neto-mejorado-card
entity: sensor.balance_neto_mejorado_balance_quality
```

Entity IDs are examples, assigned by HA. Use Reconfigure on the existing integration entry to change sensors or sign. When updating from an earlier beta, update the integration, restart and edit the existing resource URL; do not recreate the entry or card.

## What the balance means

Daily balance = physical energy exported today − physical energy imported today. Positive means a net surplus; negative means a net deficit. A first partial day is expected after a mid-day install. No full previous-day balance appears until a complete valid day has ended. The integration does not backfill the day from Recorder. Interval sensors are independent from the daily card.

For the local demonstration, run `python -m http.server 8000 --bind 127.0.0.1` from the repository root and visit [localhost:8000/docs/demo.html](http://localhost:8000/docs/demo.html).

## Help and credit

[Open an issue](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/issues) with HA and integration versions, sensor units, reporting cadence and anonymized states. English reports are welcome.

Based on [ha-balance-neto](https://github.com/miguelangellv/ha-balance-neto) by **Miguel Ángel López Vicente**. The original MIT copyright notice is preserved in [LICENSE](LICENSE). See the [Spanish README](README.md#autoría-y-licencia) for full provenance. The project is independent of Home Assistant and HACS.
