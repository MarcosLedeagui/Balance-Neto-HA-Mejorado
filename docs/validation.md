# Verificación

## Pruebas locales y CI

Desde la raíz:

```sh
python -m unittest discover -s tests -v
npm test
python -m compileall -q custom_components
```

El motor cubre contadores que parten de cero, balances positivos y negativos, intervalos de 15/60 minutos, interpolación y conservación de energía, reinicio de contadores, pérdidas de comunicación, reinicios de HA, unidades, restauración corrupta y estimaciones.

La prueba de integración se ejecutó con Home Assistant Core 2025.8.3 (Python 3.13) y 2026.10.0 (Python 3.14), usando Core real (con el subsistema de red aislado y sin iniciar integraciones adicionales ajenas a esta prueba):

```sh
python3.13 -m venv .venv
. .venv/bin/activate
pip install 'homeassistant==2025.8.3' 'pycares<5'
python tests/ha_smoke.py
```

Para Core 2026.10.0 usa Python 3.14 e instala `homeassistant==2026.10.0` sin ese límite de pycares.

El límite de pycares es para evitar una incompatibilidad sobrevenida de dependencias de Core 2025.8.3. La prueba ampliada de la beta actual configura sensores ficticios, crea la integración mediante el config flow, comprueba las 24 entidades registradas, normalización, actualización, indisponibilidad, persistencia al recargar, reconfiguración y descarga. No conecta con ninguna instalación externa.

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

## Comprobaciones de la instalación inicial

En una instalación real con paneles FV, inversor y medidor bidireccional, sin batería:

- La potencia de red apareció primero mientras los sensores de consumo y solar no estaban asignados; se completaron mediante reconfiguración y verificación del dispositivo de cada «Potencia activa».
- Se comprobó el convenio de signo con importación nocturna y la coherencia de consumo con red cuando la generación era cero.
- Se contrastó el saldo por intervalos con la integración original y el comportamiento del nuevo saldo diario en los primeros minutos tras medianoche. Se observó el aviso de día parcial antes del cambio de jornada, y acumulación desde las 00:00 después.
- Esto es una comprobación funcional inicial, no una validación metrológica, ni una prueba de todos los modelos de medidores/inversores, ni una serie prolongada de cierres diarios completos.

Las incidencias y el procedimiento para repetir estas comprobaciones se recogen en [Solución de problemas](troubleshooting.md).

## Capturas de la documentación

La [demo local](demo.html) monta el `card.js` real con estados sintéticos y componentes visuales mínimos equivalentes (no carga el frontend completo de HA). Los escenarios incluyen excedente, importación nocturna, día parcial y ausencia de lecturas.

Para regenerar las cuatro capturas desde la raíz del repositorio:

```sh
python -m pip install playwright
python -m playwright install chromium
python docs/capture_demo.py
```

En Linux, si faltan dependencias del navegador, usa `python -m playwright install --with-deps chromium`. El script usa un servidor HTTP de loopback, espera el renderizado y verifica saldo, dirección, mensajes de calidad, ancho móvil e interacción del selector. No requiere una instancia de HA ni acceso a sensores reales.

El antiguo diseño de la beta 0.1 sigue archivado en [preview.png](preview.png).
