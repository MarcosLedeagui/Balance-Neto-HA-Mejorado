<div align="center">

# ⚡ Balance Neto HA Mejorado

**Tu intercambio energético con la red, de un vistazo.**

Integración personalizada para Home Assistant · Potencia instantánea · Balance diario · Sensores de 15/60 minutos

[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.8%2B-18BCF2?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/)
[![HACS](https://img.shields.io/badge/HACS-Repositorio%20personalizado-41BDF5)](https://www.hacs.dev/docs/faq/custom_repositories/)
[![Version](https://img.shields.io/badge/versi%C3%B3n-0.2.0--beta.2-orange)](CHANGELOG.md)
[![Tests](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/actions/workflows/tests.yml/badge.svg)](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

[Instalación](#instalación-rápida) · [Configuración de sensores](docs/installation.md#3-elegir-los-sensores) · [Solución de problemas](docs/troubleshooting.md) · [English](README.en.md)

</div>

> [!IMPORTANT]
> **Beta 0.2.0-beta.2.** Se recomienda probar en paralelo con la integración anterior. El balance es una estimación a partir de contadores físicos, no una medida de facturación ni una valoración económica. No acciona cargas ni modifica el panel de Energía.

## Así se ve

<div align="center">
<table>
<tr>
<th>☀️ Excedente solar</th>
<th>🌙 Consumo nocturno</th>
</tr>
<tr>
<td><img src="docs/screenshots/solar-surplus.png" alt="Tarjeta: vivienda 1350 W, solar 2100 W, vertido 750 W, balance diario positivo 3,20 kWh" width="370"></td>
<td><img src="docs/screenshots/night-import.png" alt="Tarjeta: vivienda 492 W, solar 0 W, importación 492 W, balance diario negativo 2,46 kWh" width="370"></td>
</tr>
</table>
</div>

*Capturas renderizadas con la tarjeta JavaScript del proyecto y datos ficticios. No proceden de una vivienda real.*

<details>
<summary>Más estados de la tarjeta · tema claro</summary>

<div align="center">
<table>
<tr><th>Primer día parcial</th><th>Sin lecturas válidas</th></tr>
<tr>
<td><img src="docs/screenshots/partial-day.png" alt="Día parcial con saldo de +0,28 kWh y balance de ayer no disponible" width="370"></td>
<td><img src="docs/screenshots/missing-data.png" alt="Tarjeta con guiones y aviso de lecturas no válidas" width="370"></td>
</tr>
</table>
</div>

</details>

Explora los cuatro escenarios en la [demo local](#demostración-local).

## Qué obtienes

- **Potencia en tiempo real (W):** consumo de vivienda, producción solar e importación o vertido a la red, según los sensores disponibles.
- **Balance energético de hoy (kWh):** diferencia entre la energía física exportada e importada desde la medianoche local; muestra si el saldo es positivo o negativo.
- **Balance de ayer:** únicamente cuando el motor pudo contabilizar una jornada completa válida.
- **24 sensores:** incluye los balances de 15/60 minutos, calidad de lectura y estimaciones de potencia para tus propias automatizaciones.
- **Compatibilidad:** configuración visual, español e inglés, temas de Home Assistant, persistencia de los cálculos y normalización de unidades.
- **Sin dependencias externas del frontend:** la tarjeta está incluida en la integración; no requiere card-mod ni una segunda descarga HACS.

## Instalación rápida

**Antes:** Home Assistant 2025.8 o posterior, dos contadores acumulativos de importación/exportación y una copia de seguridad. HACS es opcional; también hay instalación manual.

### 1. Instala la integración

En HACS, abre **⋮ → Repositorios personalizados**, introduce la URL y elige **Integración**.

```text
https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado
```

Descarga **Balance Neto HA Mejorado** y reinicia Home Assistant. Este repositorio usa el canal beta: activa la opción de versiones preliminares de la integración en HACS si no aparece la beta. Si HACS no ofrece una descarga, sigue la [alternativa manual](docs/installation.md#instalación-manual-sin-hacs).

### 2. Configura tus sensores

En **Configuración → Dispositivos y servicios → Añadir integración**, busca **Balance Neto HA Mejorado**. Selecciona los dos contadores de energía acumulada y, si dispones de ellos, los sensores de potencia.

| Mínimo necesario | Unidad admitida |
| --- | --- |
| Energía importada acumulada de la red | Wh, kWh, MWh |
| Energía exportada acumulada a la red | Wh, kWh, MWh |

Los sensores de potencia son **opcionales** (W, kW, MW). Si tu medidor usa valor negativo al importar, activa **Invertir signo de potencia de red**. Consulta la [guía con ejemplo sin batería](docs/installation.md#ejemplo-fotovoltaica-sin-batería) antes de activar el cálculo de consumo.

### 3. Registra la tarjeta

En **Configuración → Paneles de control → ⋮ → Recursos**, añade un recurso de tipo **Módulo JavaScript**:

```text
/balance_neto_mejorado/card.js?v=0.2.0-beta.2
```

Si no ves Recursos, comprueba el modo avanzado de tu perfil. Si ya existe el recurso de una versión anterior, **edítalo** en lugar de duplicarlo.

### 4. Añade la tarjeta al panel

Edita tu panel → Añadir tarjeta → pestaña **Por tarjeta** (no Por entidad) → **Balance Neto HA Mejorado**. Selecciona la entidad **Calidad del balance** de esta integración y guarda.

Si no aparece, usa el editor manual YAML y sustituye la entidad de ejemplo por el ID real de tu instalación:

```yaml
type: custom:balance-neto-mejorado-card
entity: sensor.balance_neto_mejorado_calidad_del_balance
```

> [!TIP]
> Una tarjeta «Mosaico» con estado «Actualizado» corresponde a la entidad de actualización de HACS, no al panel energético. [Si no aparece la tarjeta personalizada, sigue estas comprobaciones](docs/troubleshooting.md#no-aparece-la-tarjeta-o-aparece-un-mosaico-de-actualización).

### 5. Comprueba los resultados

- De noche y sin batería: producción solar 0 W y consumo aproximadamente igual a la importación.
- Con excedente: el indicador de red muestra **Vertido**.
- Tras instalar a mitad de la jornada: **Día parcial** es normal. El balance de ayer no estará disponible hasta cerrar una jornada completa válida.

No es necesario quitar el Balance Neto original. [Guía paso a paso, reconfiguración y actualización](docs/installation.md) · [Comprobaciones con los contadores](docs/validation.md#prueba-de-aceptación-en-una-vivienda).

## Entiende el saldo

| Resultado | Significado |
| --- | --- |
| 🟢 +3,20 kWh | Exportación del día mayor que importación |
| 🔴 −2,46 kWh | Importación del día mayor que exportación |
| 🟡 0,00 kWh | Equilibrio al nivel de precisión mostrado |
| — | Lectura no disponible o resultado completo aún inexistente |

`Balance diario = energía exportada hoy − energía importada hoy`

El valor diario **no es la suma de previsiones de los intervalos**: usa los contadores acumulativos originales. Los sensores de 15/60 minutos permanecen disponibles para estadísticas y automatizaciones. Son independientes del saldo diario que muestra la tarjeta.

> [!NOTE]
> Si instalas o actualizas después de medianoche sin datos previos, el subtotal es parcial; no se reconstruye el histórico desde Recorder. Consulta la [precisión y límites del cálculo](docs/measurement.md).

## Demostración local

Descarga el repositorio y ejecuta desde su raíz:

```bash
python -m http.server 8000 --bind 127.0.0.1
```

Abre [http://localhost:8000/docs/demo.html](http://localhost:8000/docs/demo.html). Selecciona escenario y tema. No necesita Home Assistant ni envía datos a servicios externos. La demo monta el mismo archivo `card.js` con estados ficticios y elementos visuales de prueba.

## Documentación

| Guía | Contenido |
| --- | --- |
| [Instalación y configuración](docs/installation.md) | HACS, instalación manual, sensores, tarjeta y actualización |
| [Solución de problemas](docs/troubleshooting.md) | Incidencias de instalación, signo, sensores duplicados, guiones y cambio de día |
| [Medición y límites](docs/measurement.md) | Balance diario, fronteras, huecos, precisión y estimaciones |
| [Arquitectura y entidades](docs/architecture.md) | Flujo de datos y catálogo técnico |
| [Validación y pruebas](docs/validation.md) | Pruebas automáticas y verificación con una vivienda |
| [Cambios de versión](CHANGELOG.md) | Evolución del proyecto |

## Colaborar

¿Has probado esta integración con tu inversor o medidor? Comparte resultados en [Issues](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/issues). Incluye versión de HA, versión de la integración, unidades, frecuencia de publicación y pasos para reproducir el problema. No publiques credenciales, IP privadas ni datos personales.

Si el proyecto te resulta útil, una ⭐ ayuda a que otros usuarios lo encuentren.

## Autoría y licencia

Desarrollado por [Marcos Ledeagui](https://github.com/MarcosLedeagui), basado en [ha-balance-neto](https://github.com/miguelangellv/ha-balance-neto), de **Miguel Ángel López Vicente** ([@miguelangellv](https://github.com/miguelangellv)). Se conserva el aviso MIT original en [LICENSE](LICENSE). La rama [upstream-reference](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/tree/upstream-reference) contiene una referencia del código fuente y documentación textual original del [commit 1ef260b](https://github.com/miguelangellv/ha-balance-neto/commit/1ef260be3888c3f5524378f7d940cd2051a0df4e).

Proyecto independiente de Home Assistant y HACS, no incluido actualmente en el catálogo oficial de HACS. Las tarifas, la migración de estadísticas de la integración original y el control automático de cargas quedan fuera de esta beta.
