# Arquitectura

```mermaid
flowchart TD
  A[Contadores de energía acumulada] --> B[Normalización a kWh y W]
  P[Sensores de potencia] --> B
  B --> C[BalanceEngine: periodos, incrementos, calidad]
  B --> J[DailyEngine: día local, calidad]
  J --> D
  C --> D[BalanceCoordinator: reloj, eventos, persistencia]
  D --> E[Entidades Home Assistant]
  E --> F[Tarjeta JavaScript]
  E --> G[Automatizaciones del usuario]
```

El código de referencia proviene de ha-balance-neto, bajo licencia MIT. El dominio propio y el motor independiente permiten validar avances sin reemplazar el original. `engine.py` no depende de Home Assistant y puede probarse por separado. El coordinador agrupa actualizaciones por entrada de configuración, normaliza valores y publica únicamente cambios del conjunto de datos redondeados. Cada entidad tiene identificador estable por entrada y clave, aunque se renombre en Home Assistant. Las suscripciones y temporizadores se cancelan al descargar la entrada. La tarjeta local no solicita datos externos, depende de los estados que HA entrega al navegador.

## Entidades disponibles

La tabla identifica las claves internas, no nombres de entidad fijos (HA genera los entity_id).

| Clave | Unidad | Descripción |
|---|---|---|
| daily_balance | kWh | Exportación física menos importación física del día |
| daily_imported | kWh | Importación física del día local |
| daily_exported | kWh | Exportación física del día local |
| yesterday_balance | kWh | Balance de la jornada local anterior si completa |
| daily_quality | enum | complete, partial, missing |
| balance | kWh | Exportación menos importación observada en el periodo |
| period_imported | kWh | Importación observada durante el periodo |
| period_exported | kWh | Exportación observada durante el periodo |
| net_imported | kWh | Suma de déficits de periodos completos; total_increasing |
| net_exported | kWh | Suma de excedentes de periodos completos; total_increasing |
| last_balance | kWh | Último periodo cerrado si completo |
| forecast | kWh | Previsión condicional al cierre |
| house_power | W | Potencia directa o derivada, si configurada |
| solar_power | W | Producción fotovoltaica directa, si configurada |
| grid_power | W | Importación positiva, exportación negativa |
| grid_import_power | W | Magnitud instantánea importada |
| grid_export_power | W | Magnitud instantánea exportada |
| available_power | W | Media de importación neta estimada hasta fin de periodo |
| period_start | timestamp | Inicio UTC |
| period_end | timestamp | Próximo límite UTC |
| last_closed_start | timestamp | Inicio del último periodo cerrado |
| remaining_minutes | min | Minutos restantes redondeados hacia arriba |
| quality | enum | complete, partial, missing |
| incomplete_periods | número | Periodos cerrados sin contabilidad completa |

`complete` significa contabilidad sin laguna detectada, usando observaciones e interpolación, no confirmación de precisión de facturación. `partial` significa que el saldo visible representa solo la parte observada; `missing` significa que los contadores no están disponibles o son antiguos. Un saldo de cero en un periodo parcial no demuestra que haya equilibrio real.

El motor diario usa límites en la zona horaria configurada y admite jornadas de 23/25 h. Las estadísticas y sensores por periodo son independientes y se conservan.

## Trabajo pendiente

- Ampliar la validación a periodos largos, distintos modelos de medidores/inversores, cadencias de publicación y topologías con batería. Ya existe una comprobación funcional inicial sin batería ([validación](validation.md#comprobaciones-de-la-instalación-inicial)).
- Verificar la compatibilidad de HACS y del frontend de HA en más versiones y navegadores. Las capturas renderizadas con datos ficticios no sustituyen esas pruebas.
- Definir migración explícita de entidades y estadísticas si el usuario decide sustituir su integración original.
- Tarifas, estimaciones económicas dependientes del contrato y estrategias de carga son mejoras posteriores. No se conectan cargas automáticamente.
