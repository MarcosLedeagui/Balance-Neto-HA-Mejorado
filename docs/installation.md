# Instalación y configuración

[← Inicio](../README.md) · [Problemas frecuentes](troubleshooting.md) · [Validación](validation.md)

Esta guía corresponde a **0.2.0-beta.2**. Menús en español: según la traducción o versión, «Configuración» puede aparecer como «Ajustes» (Settings).

## 1. Preparación

- Home Assistant **2025.8 o posterior** (mínimo declarado en `hacs.json`). La beta se probó con Core 2025.8.3 y 2026.10.0; consulta [el alcance de las pruebas](validation.md).
- Identifica dos contadores acumulativos distintos: energía importada y energía exportada de la red (Wh, kWh o MWh).
- Si tienes paneles FV, identifica la potencia activa AC del inversor y del medidor. No hacen falta baterías.
- Haz una copia de seguridad. Conserva el Balance Neto original y el panel de Energía durante la validación. El dominio nuevo es `balance_neto_mejorado`, no `balance_neto`.

## 2. Instalar el componente

### Instalación mediante HACS

1. Abre HACS en la barra lateral. Menú de tres puntos → **Repositorios personalizados**.
2. Pega `https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado`.
3. Tipo/categoría: **Integración**. Pulsa Añadir.
4. Abre la ficha **Balance Neto HA Mejorado** y pulsa Descargar. Es una beta: activa las versiones preliminares para este repositorio en HACS si no aparece en la lista. Consulta [las entidades de interruptor de HACS](https://hacs.dev/docs/use/entities/switch/): en versiones actuales HACS ofrece un interruptor de pre-releases por repositorio (deshabilitado de forma predeterminada). Si no ofrece descarga, utiliza el ZIP manual. No es un repositorio de tipo «Panel de control».
5. Reinicia Home Assistant (Configuración → Sistema → Reiniciar, según versión).
6. Configuración → Dispositivos y servicios → Añadir integración. Busca **Balance Neto HA Mejorado** y abre el formulario.

Referencia: [repositorios personalizados de HACS](https://www.hacs.dev/docs/faq/custom_repositories/) y [configurar integraciones HACS](https://www.hacs.dev/docs/use/repositories/type/integration/).

### Instalación manual (sin HACS)

1. Descarga el código fuente ZIP de la [Release deseada](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/releases). Si no hay una release publicada, puedes usar Code → Download ZIP de la rama principal.
2. Descomprime y copia el directorio completo `custom_components/balance_neto_mejorado` dentro del directorio de configuración de HA (normalmente `/config/custom_components/`).
3. Verifica esta estructura (el subdirectorio `www` es imprescindible):

```text
/config/custom_components/balance_neto_mejorado/
├── __init__.py
├── manifest.json
├── config_flow.py
├── sensor.py
├── coordinator.py
├── const.py
├── daily.py
├── engine.py
├── strings.json
├── translations/
└── www/
    └── card.js
```

No copies todo el ZIP ni sustituyas `custom_components/balance_neto`. Reinicia HA y añade la integración por Dispositivos y servicios. No hace falta modificar `configuration.yaml`.

## 3. Elegir los sensores

El formulario utiliza entidades de tipo `sensor`. Comprueba **el dispositivo de procedencia, unidad, ID y comportamiento**, no solo el nombre visible.

| Campo del formulario | Qué seleccionar | Obligatorio |
| --- | --- | --- |
| Contador acumulado de importación | Energía que llega desde la red (Wh/kWh/MWh) | Sí |
| Contador acumulado de exportación | Energía que sale a la red (Wh/kWh/MWh) | Sí |
| Periodo (minutos) | 60 o 15, según uso de las entidades por intervalo | Sí |
| Antigüedad máxima de las lecturas | Por defecto 180 s; ajusta a la cadencia real (15–900 s) | Sí |
| Consumo directo de la vivienda | Potencia AC del conjunto de la casa (W/kW/MW), si existe | No |
| Producción fotovoltaica | Potencia de producción (W/kW/MW); preferible AC para una comparación directa | No |
| Potencia de red con signo | Potencia activa medida en el punto de conexión a la red | No |
| Potencia AC neta del inversor | Potencia activa AC neta del inversor, positiva al inyectar al bus AC | No |
| Invertir signo de potencia de red | Activar si la lectura original es negativa al importar | Según equipo |
| Calcular consumo con inversor AC y red | Solo si no existe consumo directo y la topología es compatible | Según equipo |

Los contadores de energía deben representar magnitudes acumulativas separadas (no potencia activa ni factor de potencia). No selecciones salidas del propio Balance Neto Mejorado como entradas. Si ya existe una entrada con los mismos contadores, reconfigúrala.

### Identificar entidades con nombres duplicados

En Configuración → Dispositivos y servicios → Dispositivos, abre el medidor y el inversor. En cada dispositivo, pulsa la entidad y consulta su ID, unidad y estado. Si aparecen dos entidades llamadas «Potencia activa», pueden corresponder a dispositivos distintos o entidades duplicadas.

Para agrupar las entidades de un dispositivo, abre **Herramientas para desarrolladores → Plantillas**. Cambia el ID ficticio por el de una entidad que pertenezca a ese dispositivo:

```jinja2
{% set dispositivo = device_id('sensor.medidor_ejemplo_potencia_activa') %}
{% if dispositivo %}
{% for entidad in device_entities(dispositivo) %}
{{ entidad }} | {{ states(entidad) }} | {{ state_attr(entidad, 'unit_of_measurement') }}
{% endfor %}
{% else %}
Dispositivo no encontrado
{% endif %}
```

La plantilla es solo de lectura. Úsala con el inversor y el medidor por separado. Un contador en kWh no sustituye un sensor instantáneo en W.

### Ejemplo: fotovoltaica sin batería

Un inversor y un medidor bidireccional, sin otros intercambios AC independientes. Estos nombres son ficticios y no tienes que crear sensores con esos IDs.

| Campo | Entidad de ejemplo |
| --- | --- |
| Importación acumulada | `sensor.medidor_ejemplo_energia_importada` |
| Exportación acumulada | `sensor.medidor_ejemplo_energia_exportada` |
| Producción fotovoltaica | `sensor.inversor_ejemplo_potencia_activa_ac` |
| Potencia AC neta del inversor | `sensor.inversor_ejemplo_potencia_activa_ac` |
| Potencia de red | `sensor.medidor_ejemplo_potencia_activa` |
| Consumo directo | Vacío si no existe |
| Calcular consumo con inversor AC y red | Activado, si la topología descrita se cumple |
| Invertir signo de potencia de red | Depende de la prueba siguiente |

La misma entidad AC del inversor puede usarse para producción solar y potencia AC neta en este caso sin batería, si realmente mide la generación AC. No uses «Potencia de entrada» DC para deducir el consumo AC.

#### Comprobar el signo

Con producción solar cero y consumo conocido, observa el sensor de red:

- Si muestra **+500 W** mientras importas, deja desactivada la inversión de signo.
- Si muestra **−500 W** mientras importas, activa la inversión de signo.

Después de normalizar, la integración emplea potencia de red positiva al importar y negativa al exportar. La tarjeta muestra la magnitud y el texto «Importación» o «Vertido».

Para instalaciones compatibles:

`P_vivienda = P_inversor_AC_neta + P_red_firmada`

| Escenario | Inversor AC | Red normalizada | Consumo esperado |
| --- | ---: | ---: | ---: |
| Día | 2100 W | −750 W | 1350 W |
| Noche | 0 W | +492 W | 492 W |

Si dispones de consumo directo fiable, selecciónalo y deja desactivada la derivación. Si una batería AC independiente, otros inversores o un sensor mal ubicado dejan intercambios sin medir, **no actives esa fórmula**. Usa un sensor directo o deja el consumo sin configurar. Nunca se presupone que una entrada ausente valga cero.

## 4. Registrar el recurso de la tarjeta

Una vez que la integración esté cargada:

**Configuración → Paneles de control → ⋮ → Recursos → Añadir recurso**.

| Campo | Valor |
| --- | --- |
| URL | `/balance_neto_mejorado/card.js?v=0.2.0-beta.2` |
| Tipo | Módulo JavaScript |

Si falta el menú, activa modo avanzado en tu perfil. Si tu instalación gestiona recursos con YAML, añade esta misma URL y tipo `module` a la lista vigente sin eliminar otros recursos. El propio componente sirve ese archivo; no hay que copiarlo a `/config/www` ni instalar card-mod. Referencia: [registro de recursos de HA](https://contributors.home-assistant.io/frontend/custom-ui/resources/).

## 5. Agregar la tarjeta al panel

1. Abre tu panel y entra en **Editar panel**.
2. Pulsa **Añadir tarjeta** y selecciona la pestaña **Por tarjeta** o **Explora todas las tarjetas**.
3. Busca **Balance Neto HA Mejorado**. No elijas «Mosaico» de la entidad de actualización.
4. En el editor de la tarjeta, elige la entidad **Calidad del balance** de la entrada de la integración. No elijas «Calidad del balance diario», un contador físico ni la entidad `update.*`.
5. Guarda. El título puede personalizarse; la tarjeta encuentra el resto de entidades por los atributos de la entrada.

Si usas la tarjeta manual, sustituye el ID ficticio por el real (puede variar según cómo HA haya nombrado tu dispositivo):

```yaml
type: custom:balance-neto-mejorado-card
entity: sensor.balance_neto_mejorado_calidad_del_balance
title: Gestión energética
```

## 6. Reconfigurar, actualizar o desinstalar

- Para completar sensores que falten o corregir signos, ve a **Configuración → Dispositivos y servicios → Balance Neto HA Mejorado → ⋮ → Reconfigurar**. No elimines una entrada solo para cambiar opciones.
- Al pasar desde una beta anterior, haz una copia de seguridad, actualiza por el método con que instalaste, reinicia y edita el recurso existente con `?v=0.2.0-beta.2`. No necesitas crear otra tarjeta o entrada. Las antiguas opciones YAML `max_kwh` y `deadband_kwh` se ignoran: el indicador de intervalo ya no está en la tarjeta.
- Los sensores de 15/60 minutos siguen disponibles. La integración conserva su estado con el mismo par de contadores; si cambias los contadores, se inicia una nueva jornada parcial. Consulta [medición y límites](measurement.md).
- Eliminar expresamente la entrada borra el estado persistido propio de esa entrada; no uses la desinstalación como primer diagnóstico. Haz copia antes de quitarla. Si decides desinstalar, retira primero las tarjetas que la referencien, elimina su recurso y después la entrada y el componente mediante el método de instalación.

## 7. Validación inicial

La primera jornada puede ser parcial; espera al siguiente cambio de día y una jornada válida completa antes de comprobar «Balance de ayer». No necesitas reiniciar a medianoche. En el [procedimiento de validación](validation.md#prueba-de-aceptación-en-una-vivienda) se explica cómo contrastar los resultados con contadores reales.

[← Inicio](../README.md) · [Solución de problemas →](troubleshooting.md)
