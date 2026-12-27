# Cambios

## 0.2.0-beta.1

- Tarjeta compacta con balance, importación y exportación del día actual, y balance del día anterior completo.
- Motor diario local independiente, persistente, con cambios de hora, días parciales y lecturas perdidas.
- Se mantienen los periodos de 15/60 minutos, la configuración, entidades y acumulados anteriores. Se añaden cinco entidades diarias.
- Actualizar el recurso JavaScript a `/balance_neto_mejorado/card.js?v=0.2.0-beta.1`; no es necesario recrear la tarjeta.

## 0.1.0-beta.1

- Motor de balance independiente por periodos de 15 y 60 minutos.
- Normalización de unidades, tratamiento de contadores reiniciados, periodos incompletos y persistencia.
- Configuración visual, 19 sensores, soporte español e inglés.
- Tarjeta con potencia de vivienda, producción y red, saldo, reloj, energía y estimaciones.
- Pruebas automatizadas y guía de validación.
- Dominio separado para probar al lado de la integración original.
