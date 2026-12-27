# Verificación

## Pruebas locales y CI

Desde la raíz:

```sh
python -m unittest discover -s tests -v
npm test
python -m compileall -q custom_components
```

El motor cubre contadores que parten de cero, balances positivos y negativos, intervalos de 15/60 minutos, interpolación y conservación de energía, reinicio de contadores, pérdidas de comunicación, reinicios de HA, unidades, restauración corrupta y estimaciones.

La prueba de integración de la beta anterior se ejecutó con Home Assistant Core 2025.8.3 (Python 3.13) y 2026.10.0 (Python 3.14), usando Core real (con el subsistema de red aislado y sin iniciar integraciones adicionales ajenas a esta prueba):

```sh
python3.13 -m venv .venv
. .venv/bin/activate
pip install 'homeassistant==2025.8.3' 'pycares<5'
python tests/ha_smoke.py
```

Para Core 2026.10.0 usa Python 3.14 e instala `homeassistant==2026.10.0` sin ese límite de pycares.

El límite de pycares es para evitar una incompatibilidad sobrevenida de dependencias de Core 2025.8.3. La prueba configura sensores ficticios, crea la integración mediante el config flow, comprueba las 24 entidades registradas, normalización, actualización, indisponibilidad, persistencia al recargar, reconfiguración y descarga. No conecta con ninguna instalación externa.

La demostración de la beta anterior también se comprobó en Chromium sin interfaz: renderizado de la tarjeta, ancho móvil de 320 px, pérdida del sensor de balance y selección de entidad en el editor. No sustituye una prueba del frontend real de HA.

El motor diario añade pruebas de cierre de medianoche, días de 23/25 h, persistencia, reinicio de contadores, lecturas perdidas, salto de días y recuperación de lecturas. El smoke test ampliado comprueba las cinco nuevas entidades.

## Prueba de aceptación en una vivienda

1. Mantener el panel e integración originales y hacer copia de seguridad.
2. Instalar la beta en paralelo. Anotar versión HA, tipos y unidades de contadores, periodicidad y signo de potencia de red.
3. Comprobar que producción, red y consumo concuerdan con los sensores de origen.
4. Esperar al siguiente periodo completo. Registrar los contadores acumulativos al inicio y fin; comparar la diferencia exportada menos importada con el último balance de ambos proyectos.
5. Revisar una hora con cambios de signo, una hora con excedente y otra con déficit. Tener en cuenta la frecuencia de actualización de los contadores y medir la discrepancia.
6. Verificar que la tarjeta responde a datos desconocidos y al cambio de día: saldo físico de ayer, reinicio de los acumulados de hoy y ausencia de saldo definitivo si la jornada fue parcial. Los sensores de periodo se comprueban por separado.
7. Si todo concuerda, decidir si se mantienen ambas integraciones o se prepara una migración de históricos. No cambiar el panel energético antes de esa decisión.

La primera versión no se certifica como contador de facturación ni garantiza coincidencia con la distribuidora.
