# Arquitectura

```mermaid
flowchart TD
  A[Contadores y sensores de HA] --> B[BalanceCoordinator: eventos, reloj y adaptador HA]
  B --> M[measurements.py: unidades y potencia]
  B --> C[BalanceEngine: períodos de 15/60 min]
  B --> J[DailyEngine: día local]
  V[accounting.py: validación, interpolación y calidad] --> C
  V --> J
  C --> S[snapshot.py: valores de las 24 entidades]
  J --> S
  M --> S
  C <--> R[persistence.py: esquema y recuperación]
  J <--> R
  R <--> B
  S --> B
  B --> E[Entidades Home Assistant]
  E --> F[Modelo de presentación y tarjeta JavaScript]
  E --> G[Automatizaciones del usuario]
```

El código de referencia proviene de ha-balance-neto, bajo licencia MIT. El dominio propio y los motores independientes permiten validar avances sin reemplazar el original. La integración divide responsabilidades sin añadir dependencias de ejecución:

- **Contabilidad:** `engine.py` y `daily.py` mantienen reglas de cierre propias; `accounting.py` comparte únicamente validación de números, referencias de contadores, calidad e interpolación. No hay una clase base artificial para dos políticas distintas.
- **Medidas:** `measurements.py` centraliza unidades, convenio de signo, cálculo de consumo y previsión.
- **Publicación y persistencia:** `snapshot.py` prepara el resultado publicable y limita la precisión sin modificar los motores; `persistence.py` conserva el esquema de disco y decide qué datos son compatibles con la configuración.
- **Adaptador HA:** `coordinator.py` obtiene estados, ejecuta los motores, gestiona reloj/suscripciones y sincroniza mediante Store. El núcleo no importa Home Assistant. `config_flow.py` conserva las validaciones del configurador; `sensor.py` describe las entidades y sus identificadores.
- **Frontend:** `card.js` normaliza la unidad que entrega HA, construye un modelo de presentación puro y actualiza el DOM. El editor comparte la selección de entidades de calidad. Sigue siendo un único recurso, sin dependencias externas.

La separación se inspira en SOLID (responsabilidades, composición y dependencias dirigidas hacia funciones independientes), DRY y KISS. No se introduce una jerarquía, contenedor de inyección de dependencias ni una arquitectura de plugins sin necesidad.

Se conservan los 24 identificadores por entrada, los nombres de las claves, las unidades y el esquema de almacenamiento versión 1. Los registros válidos se recuperan sin migración; ante una referencia inválida, se descarta el subtotal incompatible en vez de presentar energía ficticia. Los totales históricos por periodo se conservan cuando son válidos. Las suscripciones y temporizadores se cancelan al descargar la entrada. La tarjeta depende únicamente de los estados que HA entrega al navegador.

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
