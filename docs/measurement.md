# Medición, precisión y límites

[← Inicio](../README.md) · [Arquitectura](architecture.md) · [Validación](validation.md)

## Balance diario

Se calcula a partir de las diferencias de los contadores físicos acumulativos de importación y exportación desde la medianoche local; no es el ahorro de la factura, el importe compensado por una comercializadora ni la suma de previsiones.

- Usa la zona horaria configurada en HA y contempla días de 23 o 25 horas por cambios de hora.
- Cuando cruza medianoche con muestras válidas próximas, interpola linealmente; es una estimación.
- Si no se conoce el punto de partida de medianoche (primera instalación a mitad del día, cambio del par de contadores, zona horaria o pérdida de frontera), el resultado de hoy se marca parcial.
- El balance de ayer solo se presenta cuando se pudo registrar la jornada anterior completa. Si falta una frontera o retrocede un contador, no se trata un saldo incompleto como resultado completo.
- No se recuperan retrospectivamente datos de Recorder. El histórico de la nueva integración comienza en sus propias entidades.

El color de la tarjeta se basa en el balance visible a dos decimales; el texto distingue un saldo de calidad parcial o ausente. Un saldo verde parcial no garantiza que toda la jornada haya terminado con excedente.

## Balance de 15/60 minutos

El balance por periodo sigue disponible a través de sus sensores aunque la tarjeta principal ya no lo muestre.

- El reloj se alinea a intervalos UTC de 60/15 minutos, que coinciden con horas y cuartos de hora civiles en España incluso en los cambios de hora. En otras zonas con desplazamientos no múltiplos del periodo, comprueba los límites.
- Se procesan los cambios de estado y se comprueba cada 10 segundos; se intenta cerrar en el límite correspondiente. Las lecturas de los contadores pueden estar retrasadas respecto al instante real. Cuando se cruza el límite con dos muestras próximas, se interpola linealmente.
- Un periodo iniciado a mitad se marca parcial. Si falta un límite, un contador retrocede o se reinicia, el periodo incompleto no se añade a los acumulados netos. Se contabiliza como incompleto. El último balance no estará disponible si no pudo cerrarse completamente.
- Se conserva el estado en almacenamiento propio de HA al cierre, cada minuto y al descargar la integración. Si cambia un contador de entrada o la duración del periodo, se conserva lo ya acumulado del motor por periodos y se inicia un periodo nuevo parcial. Los históricos anteriores no se recalculan.

## Lecturas antiguas y unidades

La antigüedad máxima configurable (180 s inicialmente; rango 15–900 s) limita el uso de lecturas obsoletas, utilizando el tiempo de publicación del estado en Home Assistant (`last_reported`, o `last_updated` como alternativa). Si el medidor solo publica cuando cambia, ajusta el límite según su frecuencia real. Una lectura antigua no equivale a cero. Las lecturas no numéricas o unidades incompatibles se descartan.

La energía se normaliza a kWh y la potencia a W; la tarjeta convierte las unidades publicadas por HA al presentar los datos. El redondeo de presentación y la resolución del sensor pueden producir pequeñas discrepancias.

## Estimaciones para automatizaciones

El presupuesto teórico de importación es:

`max(0, B_kWh) × 3.600.000 / segundos_restantes` W

No es la potencia total de la vivienda ni una consigna: depende del saldo, el tiempo y futuros cambios de consumo y producción. No tiene en cuenta potencia contratada, límites de circuitos ni batería. La previsión usa una potencia de red constante. Ambas estimaciones se desactivan en periodos parciales o sin lecturas.

Para automatizar consumos (por ejemplo, un termo eléctrico), evalúa los sensores de potencia y su disponibilidad, tus límites eléctricos y las condiciones del dispositivo. Esta integración no activa ni desactiva ningún equipo.

Antes de depender de los resultados, [valida los contadores y cierres con tu instalación](validation.md#prueba-de-aceptación-en-una-vivienda).
