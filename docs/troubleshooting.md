# Solución de problemas

[← Inicio](../README.md) · [Instalación](installation.md)

Recopilación de los síntomas observados durante la instalación inicial en una vivienda fotovoltaica sin batería y comprobaciones adicionales que ayudan a diagnosticar la beta. Los identificadores y valores de ejemplo son ficticios.

## No aparece la tarjeta o aparece un mosaico de actualización

**Observado:** al buscar «Balance Neto HA Mejorado» por entidad, Home Assistant ofrecía Mosaico/Mosaico con acciones de actualización. No eran la tarjeta energética.

**Solución:**

1. Confirma que la integración está añadida en Dispositivos y servicios y que tiene entidades.
2. Comprueba el recurso `/balance_neto_mejorado/card.js?v=0.2.0-beta.2`, tipo Módulo JavaScript. Debe haber un único recurso para esta tarjeta.
3. Abre la URL del recurso en el mismo servidor HA. Si devuelve 404, verifica montaje de archivos, carpeta `www/card.js`, integración cargada y reinicio. Si devuelve código JavaScript, el recurso está servido.
4. Recarga el navegador (Ctrl+F5 en Windows o una ventana privada para descartar caché). En el móvil, vuelve a cargar la vista.
5. Añadir tarjeta → **Por tarjeta** → busca Balance Neto HA Mejorado. Si no aparece, prueba YAML manual:

```yaml
type: custom:balance-neto-mejorado-card
entity: sensor.balance_neto_mejorado_calidad_del_balance
```

Cambia el ID por el real. El mensaje «Custom element doesn't exist» apunta a que el módulo no se cargó. «Selecciona la entidad Calidad del balance» indica que el tipo de tarjeta funciona, pero la entidad de referencia no corresponde a una entrada de la integración.

## Aparecen guiones en producción y consumo

**Observado:** la primera tarjeta mostraba la red correctamente, pero no producción solar ni consumo de vivienda.

Los campos de potencia son opcionales, así que los guiones no implican fallo del motor de energía. Abre Reconfigurar y selecciona:

- Producción fotovoltaica: potencia activa AC del inversor.
- Consumo: sensor directo de la vivienda, o derivación con red e inversor AC válida para tu topología.
- Red: potencia activa con signo del medidor.

Si ves cuatro opciones «Potencia activa», no elijas por la posición en la lista. Revisa qué dispositivo pertenece a cada entidad y sus IDs. El valor correcto de producción por la noche es 0 W si el inversor informa cero; un guion significa que no hay una lectura válida.

[Identificar sensores y ejemplo sin batería](installation.md#identificar-entidades-con-nombres-duplicados).

## La red indica vertido cuando estoy importando, o el consumo es incorrecto

Cada medidor puede usar su propio convenio de signo. Comprueba el valor original mientras la vivienda consume de la red y no hay producción. Si es negativo, activa «Invertir signo de potencia de red» desde Reconfigurar. Tras normalizar, +W significa importación y −W exportación; el indicador muestra la magnitud junto a la dirección.

Si la potencia activa AC del inversor es 0 W y se importan 500 W, el consumo debe ser aproximadamente 500 W en una instalación sin batería. Si no concuerda, revisa la topología, la selección de potencia AC/DC, la inversión y la antigüedad de cada lectura. No uses `abs()` para ocultar el signo ni fuerces a cero los valores desconocidos.

## El balance de hoy indica día parcial o el de ayer está vacío

**Observado:** tras actualizar de la vista de 15 minutos al balance diario, el subtotal marcaba «Día parcial» y el día anterior aparecía sin resultado completo.

Es normal si se comenzó después de las 00:00 o no hubo datos suficientes. La integración no reconstruye automáticamente el día anterior desde Recorder. Si se capturan muestras próximas al próximo cambio de día, el saldo de hoy empieza a acumular desde medianoche. El resultado de ayer solo estará disponible después de cerrar una jornada completa válida.

Consulta [cómo se calcula el balance](measurement.md) antes de atribuir el aviso a un error.

## El Balance Neto original y el mejorado muestran valores diferentes

**Observado:** al principio ambas tarjetas de 15 minutos mostraban el mismo saldo; al pasar a la vista diaria se compararon también los primeros minutos tras medianoche.

La nueva tarjeta resume el día local; el original puede mostrar únicamente el intervalo en curso. Aunque coincidan al inicio de una jornada, no son directamente comparables después de que termine el primer intervalo. Mantén el original si lo utilizas en automatizaciones y compara los nuevos sensores de periodo con el mismo intervalo, no el saldo diario.

Un valor bruto como `-0.01000000000002` en una plantilla normalmente es representación de coma flotante; la tarjeta redondea el saldo a dos decimales. No alteres el cálculo por esa diferencia de presentación.

## Cómo contrastar las lecturas en medianoche o durante un intervalo

En Herramientas para desarrolladores → Plantillas, sustituye los IDs del ejemplo por los tuyos. Captura dos lecturas (una al inicio y otra al final de la misma ventana temporal):

```jinja2
Hora: {{ now().strftime('%Y-%m-%d %H:%M:%S') }}
{% for entidad in [
  'sensor.medidor_ejemplo_potencia_activa',
  'sensor.medidor_ejemplo_energia_importada',
  'sensor.medidor_ejemplo_energia_exportada',
  'sensor.balance_neto'
] %}
{{ entidad }}: {{ states(entidad) }} {{ state_attr(entidad, 'unit_of_measurement') or '' }}
{% endfor %}
```

Con ambos contadores en kWh:

| Contador ficticio | Inicio | Fin | Diferencia |
| --- | ---: | ---: | ---: |
| Importación | 100,00 | 100,12 | 0,12 kWh |
| Exportación | 200,00 | 200,40 | 0,40 kWh |

Saldo: `0,40 − 0,12 = +0,28 kWh`. El valor esperado es un excedente neto. Para comparar, alinea el mismo intervalo y la misma unidad (convierte Wh o MWh antes de restar). Ten en cuenta resolución del medidor, demora de publicación e interpolación. No se afirma una exactitud de facturación.

## Otros síntomas y comprobaciones

| Síntoma | Qué revisar |
| --- | --- |
| No aparece en Añadir integración | Reinicio, versión mínima, directorio y `manifest.json`; actualiza la caché del navegador; revisa Registros de HA. |
| HACS no ofrece Descargar | Tipo Integración y URL del repositorio personalizado. Si no hay descarga, usa [ZIP manual](installation.md#instalación-manual-sin-hacs). |
| Unidad incompatible | Energía Wh/kWh/MWh; potencia W/kW/MW. No elijas voltios, amperios, factor de potencia o sensor propio de esta integración. |
| No permite calcular consumo | Deja vacío Consumo directo y elige Potencia de red y Potencia AC neta del inversor; solo activa si es compatible. |
| Ya existe una entrada | Reconfigura la existente, evita duplicar el mismo par de contadores. |
| Día parcial con cortes o reinicios del contador | La calidad indica información incompleta; no se usa como jornada completa. |
| Lectura desconocida o intermitente | Revisa disponibilidad del sensor, unidad y cadencia de publicación. El límite inicial es 180 s, no aumentarlo sin entender la causa. |
| Sigue apareciendo el indicador semicircular antiguo | Actualiza el componente, reinicia y cambia el parámetro `?v=` del recurso existente; recarga las vistas. |
| «Actualiza la integración a la versión que incorpora el balance diario» | La tarjeta 0.2 necesita los sensores diarios de la integración 0.2; actualiza en conjunto, no solo el JS. |

## Pedir ayuda

Si persiste el problema, abre un [issue](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/issues/new/choose) con:
- Versión HA, instalación HACS/manual, versión del componente y URL del recurso.
- Tipo de medidor/inversor, si existe batería, sensores utilizados, unidades y convenio de signo.
- Estados de origen y estados calculados, hora y calidad del balance; copia un fragmento relevante del registro.
- Pasos de reproducción y resultado esperado.

Usa ejemplos o datos anonimizados. No incluyas tokens, contraseñas, direcciones IP privadas ni información personal.

[← Inicio](../README.md)
