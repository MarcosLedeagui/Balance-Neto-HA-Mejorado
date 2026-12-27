# Balance Neto HA mejorado

**Versión 0.1.0-beta.1 — en pruebas.** Integración personalizada para Home Assistant que calcula el saldo de energía intercambiada con la red por periodos de 60 o 15 minutos. Incluye una tarjeta de panel y potencia instantánea. No controla dispositivos ni modifica el panel de Energía por sí sola.

## Autoría y licencia

Basado en [ha-balance-neto](https://github.com/miguelangellv/ha-balance-neto), de **Miguel Ángel López Vicente** ([@miguelangellv](https://github.com/miguelangellv)). Se conserva el aviso MIT original en [LICENSE](LICENSE). La rama [upstream-reference](https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado/tree/upstream-reference) contiene una referencia del código fuente y documentación textual original del [commit 1ef260b](https://github.com/miguelangellv/ha-balance-neto/commit/1ef260be3888c3f5524378f7d940cd2051a0df4e).

## Qué muestra

- Consumo total instantáneo de la vivienda (W).
- Producción solar y potencia de intercambio con la red (W).
- Balance del periodo actual (kWh), energía importada y exportada, inicio, fin y cuenta atrás.
- Potencia media importable estimada, previsión al cierre y último balance completo.
- Acumulados netos de importación y exportación para estadísticas de Home Assistant, con indicador de periodos incompletos.

El balance positivo indica exportación neta y el negativo importación neta acumulada **desde el comienzo del periodo**, no desde medianoche ni durante los últimos 60 minutos.

### Vista de la tarjeta

![Tarjeta Balance Neto HA Mejorado con datos ficticios](docs/preview.png)

## Instalación beta

Requisito de versión declarado: Home Assistant 2025.8 o posterior. Pruebas de integración con Core 2025.8.3 y 2026.10.0. Valida en tu instalación antes de usarlo para decisiones de autoconsumo.

### HACS (repositorio personalizado)

1. Crea una copia de seguridad de Home Assistant.
2. En HACS, abre el menú de tres puntos, Repositorios personalizados.
3. Añade `https://github.com/MarcosLedeagui/Balance-Neto-HA-Mejorado` con categoría **Integración**.
4. Si HACS ofrece la descarga, instala **Balance Neto HA Mejorado**. Si no está disponible en HACS, utiliza el método manual.
5. Reinicia Home Assistant.
6. Abre Ajustes → Dispositivos y servicios → Añadir integración → Balance Neto HA Mejorado.

### Instalación manual (alternativa)

Descarga el repositorio en ZIP desde GitHub (Code → Download ZIP). Copia **solo** el directorio `custom_components/balance_neto_mejorado` completo dentro de `/config/custom_components/` de Home Assistant, incluido el subdirectorio `www`. Reinicia y añade la integración desde Ajustes.

La integración tiene un dominio propio, por lo que puede convivir con Balance Neto original. No copies archivos sobre el directorio `balance_neto` existente ni cambies todavía los sensores del panel de Energía. El histórico de la nueva integración comienza con sus propias entidades.

## Configuración de sensores

| Entrada | Unidades | Requisito |
|---|---|---|
| Contador acumulado importado | Wh, kWh, MWh | Obligatorio, creciente y distinto del exportado |
| Contador acumulado exportado | Wh, kWh, MWh | Obligatorio, creciente |
| Consumo directo de vivienda | W, kW, MW | Preferente; opcional |
| Producción fotovoltaica | W, kW, MW | Opcional |
| Potencia de red con signo | W, kW, MW | Opcional; positiva al importar (inversión configurable) |
| Potencia AC neta de inversor | W, kW, MW | Opcional; positiva al inyectar al bus AC |

Si no existe un sensor directo de consumo, se puede activar explícitamente el cálculo
`P_vivienda = P_inversor_AC_neta + P_red_firmada`. Solo úsalo si todos los intercambios están representados por esos dos sensores y la topología AC es compatible. Una batería AC independiente, otros inversores o un sensor de producción DC pueden invalidar la fórmula. El consumo directo tiene prioridad; si esa lectura falta, no se inventa el consumo.

La antigüedad máxima configurable (180 s inicialmente) limita el uso de lecturas obsoletas, utilizando el tiempo de publicación del estado en Home Assistant. Si el medidor solo publica cuando cambia, es posible que debas ajustar el límite según su frecuencia real; una lectura antigua no equivale a cero. La configuración se puede cambiar desde Reconfigurar en la integración.

## Tarjeta del dashboard

1. Activa modo avanzado en tu perfil si fuese necesario.
2. En Ajustes → Paneles de control → Recursos, añade este recurso de tipo **Módulo JavaScript**:
   `/balance_neto_mejorado/card.js?v=0.1.0-beta.1`
3. En tu dashboard, Añadir tarjeta → Balance Neto HA Mejorado. Selecciona la entidad **Calidad del balance** de la entrada correspondiente. La tarjeta encuentra las demás entidades por su identificador de integración.
4. También puedes usar YAML (cambia el identificador de ejemplo por el de tu instalación):

```yaml
type: custom:balance-neto-mejorado-card
entity: sensor.balance_neto_mejorado_calidad_del_balance
max_kwh: 4
deadband_kwh: 0.2
```

El editor permite cambiar entidad, título, escala y margen de equilibrio. La tarjeta usa los temas de Home Assistant, es adaptable y muestra guiones cuando no hay datos. Al actualizar, incrementa el parámetro de versión del recurso o recarga el navegador si ves una versión anterior.

Puedes ver una [demostración con datos ficticios](docs/demo.html) sirviendo la raíz del repositorio localmente con `python -m http.server 8000` y abriendo `http://localhost:8000/docs/demo.html`.

## Precisión y tratamiento de errores

- El reloj se alinea a los intervalos UTC de 60/15 minutos, que coinciden con las horas y cuartos de hora civiles en España incluso en los cambios de hora. En otras zonas con desplazamiento no múltiplo del periodo, comprueba los límites.
- Se procesan los estados al cambiar y se realiza una comprobación cada 10 segundos; se intenta cerrar en el límite correspondiente. Las lecturas de los contadores pueden estar retrasadas respecto al instante real. Cuando se cruza un límite con dos muestras próximas, se interpola linealmente. No es una medición de facturación y no reproduce necesariamente el contador de la distribuidora.
- Un periodo iniciado a mitad se marca parcial. Si falta un límite, un contador retrocede o se reinicia, el periodo incompleto no se añade a los acumulados netos; se contabiliza como incompleto. El último balance aparece como no disponible si no se pudo cerrar el periodo completo.
- Se conserva el estado en almacenamiento propio de HA al cierre, cada minuto y al descargar la integración. Si cambia un contador de entrada o la duración del periodo, se conserva lo ya acumulado y se inicia un periodo nuevo parcial. Los históricos anteriores no se recalculan.
- El presupuesto teórico de importación es `max(0, B_kWh) × 3.600.000 / segundos_restantes` W. No es la potencia total de la vivienda ni una consigna: depende del saldo, del tiempo y de futuros cambios de consumo y producción. No tiene en cuenta potencia contratada, límites de circuitos ni batería. La previsión usa una potencia de red constante; ambas estimaciones se desactivan en periodos parciales o sin lecturas.

Consulta [arquitectura y entidades](docs/architecture.md) y [pruebas y validación](docs/validation.md).

## Estado

Beta para instalación en paralelo. La migración de estadísticas de la integración original, las estimaciones económicas con tarifas, las automatizaciones que accionan cargas y la publicación como integración oficial no forman parte de esta beta. Antes de pasar a una versión estable, hay que contrastar cierres con mediciones reales y validar el panel en tu versión de Home Assistant.
