# Plan de pruebas de CorePulse · Fase 3

Plan de pruebas de la aplicación de escritorio en su versión final (REBUILD 220). Actualiza el plan de la Fase 2 (REBUILD 210) con las funciones nuevas, los casos agregados y los resultados al cierre de la Fase 3.

## 1. Objetivo

Verificar que CorePulse entrega datos reales o N/A, que toda acción sobre Windows es reversible, que protege los datos del usuario, que funciona en distintos equipos Windows (incluidos notebooks con gráfica integrada) y que los módulos que necesitan Internet avisan y se bloquean sin afectar al resto de la aplicación.

## 2. Alcance

| Incluido | Fuera del alcance |
|---|---|
| Aplicación de escritorio: telemetría (CPU, GPU dedicada e integrada, RAM y almacenamiento), salud, diagnóstico, tweaks, limpieza, red, IA, informes, overlay, sesiones de juego, benchmark y tendencias | Pruebas de carga del sitio web en producción |
| Comportamiento sin conexión a Internet (con la conexión simulada como caída) | Consultas reales al modelo de IA (tienen costo) |
| Cliente de CorePulse AI y su servicio en la nube (con respuestas simuladas) | Compatibilidad con juegos que usan antitrampas |
| Base de datos local (SQLite) y exportación a Excel | Sistemas distintos de Windows 10/11 de 64 bits |
| Validación manual en equipos Windows reales | |

## 3. Cambios respecto del plan de la Fase 2

| Cambio | Motivo |
|---|---|
| Lectura de GPU con DXGI y contadores PDH en lugar de PowerShell | Cada consulta por PowerShell tardaba unos 0,7 s y usaba unos 100 MB cada 5 s; la lectura directa tarda unos 3 ms. Se agregan pruebas que verifican que ya no se usa PowerShell |
| Detección de la gráfica integrada | Requisito para notebooks: uso, memoria compartida, temperatura, frecuencia y consumo de la GPU integrada, sin mezclarla con la dedicada |
| Avisos «sin Internet» por módulo | CorePulse AI, el Speedtest y el menú de cuenta se bloquean o se ocultan sin conexión, y el resto sigue disponible |
| Tendencias con línea continua | Se reemplazaron los cortes y puntos sueltos por una curva continua; los tramos sin lecturas se marcan tenues en vez de unirse como si hubiera datos |
| Barras de desplazamiento en todas las páginas | Se recorrieron todas las páginas a 1100×640 y se agregó barra donde el contenido desbordaba |
| Nuevos archivos de prueba | Diagnóstico integral, panel rápido, exportación a Excel, interfaz de IA y análisis único (REBUILD 208 a 220) |

## 4. Tipos de prueba

| Tipo | Qué verifica | Herramienta | Dónde está |
|---|---|---|---|
| Unitarias | Cada módulo por separado | pytest | `test_cloud_ai.py`, `test_overlay_activation.py`, `test_sensor_startup.py`, `test_game_sessions.py`, `test_health_reports.py`, `test_runtime.py`, `test_speedtest_live.py`, `test_diagnostic_suite.py`, `test_panel_rapido.py`, `test_benchmark_excel.py` |
| Regresión por versión | Que cada versión nueva cumpla lo que prometió y no rompa lo anterior | pytest | `test_rebuild.py`, `test_rebuild_193_persistent_permissions.py`, `test_rebuild_208_ai_ui.py`, `test_rebuild_212_single_analysis.py`, `test_rebuild_218_igpu_tweaks_trends.py`, `test_rebuild_219_igpu_trends_scroll.py`, `test_rebuild_220_gpu_integrada.py`, `test_rebuild_220_sin_internet.py` |
| Integración | Varios módulos trabajando juntos con almacenamiento real | pytest | `test_integracion.py` |
| Rendimiento | Tiempos máximos en operaciones frecuentes | pytest con límites de tiempo | `test_rendimiento.py` |
| Seguridad | Cifrado del token, PKCE, redirecciones, enmascarado de datos de red y falla cerrada | pytest | `test_seguridad.py` |
| Interfaz sin ventana | Carga de las páginas QML, barras de desplazamiento y avisos sin conexión, con Qt en modo `offscreen` | pytest y scripts de captura | Sección 9 |
| Validación manual en hardware real | Funciones que dependen del equipo: sensores, GPU integrada, FPS en juegos, instalador | Equipos de los integrantes y de usuarios externos | Sección 10 |

Los casos de integración (CPI-01 a CPI-05), rendimiento (CPR-01 a CPR-06) y seguridad (CPS-01 a CPS-10) de la Fase 2 se mantienen sin cambios y se vuelven a ejecutar en la REBUILD 220.

## 5. Casos de prueba de GPU integrada

| ID | Caso | Resultado esperado |
|---|---|---|
| CPG-01 | Equipo con GPU dedicada e integrada | La dedicada sigue siendo la principal y la integrada se informa aparte, en su propia sección |
| CPG-02 | Notebook solo con GPU integrada | La integrada se muestra como GPU principal con uso y memoria compartida |
| CPG-03 | Contadores de dos adaptadores | El uso y la memoria se asignan por LUID a la GPU correcta y nunca se mezclan |
| CPG-04 | Primera lectura de los contadores PDH | Se marca como «preparando» y no se muestra un 0 % inventado |
| CPG-05 | Integrada sin sensor de temperatura propio | Se usa la temperatura del chip de la CPU y se indica que es compartida |
| CPG-06 | Integrada con sensor propio | Se prefiere su propio sensor |
| CPG-07 | Equipo sin gráfica integrada | No aparece la sección de integrada |
| CPG-08 | Uso de la integrada en 0 % | Es una medición válida, no un dato faltante |
| CPG-09 | Contadores ausentes o con valores fuera de rango | Se muestra N/A y se rechazan los valores inválidos |
| CPG-10 | Lectura de contadores de Windows | No se abre ningún proceso de PowerShell |

## 6. Casos de prueba sin conexión a Internet

| ID | Caso | Resultado esperado |
|---|---|---|
| CPO-01 | Detector de conexión | El aviso aparece solo después de dos comprobaciones HTTPS fallidas seguidas y bloquea clics y rueda del módulo |
| CPO-02 | CorePulse AI sin Internet | La página completa queda bloqueada con el aviso animado; las conversaciones y permisos se conservan |
| CPO-03 | Red avanzada sin Internet | Solo se bloquea la tarjeta del Speedtest; los datos de la red local siguen visibles |
| CPO-04 | Diagnóstico integral sin Internet | Se ocultan los tutoriales recomendados, la sugerencia breve de IA y el botón «Consultar CorePulse AI»; el resumen local sigue visible |
| CPO-05 | Menú de cuenta sin Internet | Muestra el aviso compacto y deshabilita Iniciar sesión, Registrarse y los enlaces a la web |
| CPO-06 | Vuelve la conexión | Los avisos desaparecen con un fundido y los módulos se habilitan |

## 7. Casos de prueba de Tendencias e interfaz

| ID | Caso | Resultado esperado |
|---|---|---|
| CPT-01 | Gráfico de una sesión con lecturas continuas | Cada métrica se dibuja como una sola línea suave que pasa por cada lectura real y no se sale de 0–100 % |
| CPT-02 | Sesión con pausas o lecturas faltantes | El tramo sin lecturas se dibuja tenue; no se unen datos como si se hubieran medido |
| CPT-03 | Selección de una métrica en la leyenda | Solo esa línea se resalta con relleno degradado |
| CPT-04 | Páginas largas en una ventana de 1100×640 | Todas tienen barra de desplazamiento y el contenido no queda tapado por ella |
| CPT-05 | Tweaks con listas largas | Una sola barra por lista y arrastre estable |
| CPT-06 | Exportación del historial de benchmark a Excel | Archivo válido con tres hojas, respetando el filtro elegido |

## 8. Criterios de aceptación de la suite

- Las pruebas de integración, rendimiento y seguridad deben aprobarse al 100 %.
- Las pruebas de cada versión nueva (REBUILD 218 a 220) deben aprobarse al 100 %.
- Ninguna versión nueva puede agregar fallos respecto de la versión anterior (Definition of Done).
- Toda la suite debe aprobarse al 100 %; solo se aceptan pruebas omitidas por un motivo del equipo, que la propia prueba informa.
- Si una versión cambia o retira una pantalla, actualiza en esa misma versión las pruebas que la verifican. No se arrastran fallos heredados.

## 9. Cómo ejecutar las pruebas

```bash
cd "FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_220"
python -B -m pytest -p no:cacheprovider -q tests
```

Para ejecutar solo un grupo de pruebas:

```bash
python -B -m pytest -p no:cacheprovider -q tests/test_integracion.py tests/test_rendimiento.py tests/test_seguridad.py
python -B -m pytest -p no:cacheprovider -q tests/test_rebuild_220_gpu_integrada.py tests/test_rebuild_220_sin_internet.py
```

Las pruebas de interfaz usan Qt sin ventana (`QT_QPA_PLATFORM=offscreen`). Las pruebas no modifican Windows: el Registro se simula, los archivos se crean en carpetas temporales y las sesiones de juego se guardan en una base temporal para no tocar los datos reales del usuario.

## 10. Validación manual en hardware real

| ID | Caso | Resultado |
|---|---|---|
| VM-01 | Medición de FPS por eventos de Windows en un juego real | 86,6 FPS medidos en World of Warcraft (Fase 2) |
| VM-02 | Overlay sobre un juego en sus tres modos | Correcto (Fase 2) |
| VM-03 | Instalador en equipos de usuarios externos | Instalado; se corrigieron cierres en Windows en español y una falla del benchmark en un notebook |
| VM-04 | Lectura de la consola en Windows en español (cp850) | Corregido y verificado con salidas reales |
| VM-05 | Notebook con gráfica integrada Intel Iris Xe (HP ProBook 440 G8) | La gráfica se identifica correctamente; con la REBUILD 219 mostraba el uso como N/A, lo que llevó a la lectura directa con DXGI y PDH de la REBUILD 220. Falta repetir la prueba con la 220 |
| VM-06 | Avisos sin Internet | Verificados con la conexión simulada como caída, en capturas de cada módulo; falta probar con una desconexión real |
| VM-07 | Barras de desplazamiento y Tendencias | Verificados con capturas de todas las páginas a 1100×640 |
| VM-08 | Matriz de compatibilidad en al menos tres equipos distintos | Parcial: escritorio con GPU NVIDIA y notebook con GPU integrada Intel |

## 11. Resultados al cierre de la Fase 3

Ejecución del 8 de diciembre de 2026 sobre REBUILD 220, después de poner al día la suite:

| Archivo | Tipo | Aprobadas | Omitidas | Fallidas | Total |
|---|---|---|---|---|---|
| test_integracion.py | Integración | 5 | 0 | 0 | 5 |
| test_rendimiento.py | Rendimiento | 5 | 0 | 0 | 5 |
| test_seguridad.py | Seguridad | 10 | 0 | 0 | 10 |
| test_rebuild_220_gpu_integrada.py | Regresión (GPU integrada) | 11 | 0 | 0 | 11 |
| test_rebuild_220_sin_internet.py | Regresión (sin Internet y Tendencias) | 5 | 0 | 0 | 5 |
| test_rebuild_219_igpu_trends_scroll.py | Regresión (REBUILD 219) | 6 | 0 | 0 | 6 |
| test_rebuild_218_igpu_tweaks_trends.py | Regresión (REBUILD 218) | 6 | 0 | 0 | 6 |
| test_rebuild_212_single_analysis.py | Regresión (análisis único) | 1 | 0 | 0 | 1 |
| test_rebuild_208_ai_ui.py | Regresión (interfaz de IA) | 7 | 0 | 0 | 7 |
| test_rebuild_193_persistent_permissions.py | Regresión (permisos) | 4 | 0 | 0 | 4 |
| test_rebuild.py | Regresión general | 354 | 0 | 0 | 354 |
| test_cloud_ai.py | Unitarias (CorePulse AI) | 36 | 0 | 0 | 36 |
| test_overlay_activation.py | Unitarias (overlay) | 37 | 0 | 0 | 37 |
| test_game_sessions.py | Unitarias (sesiones de juego y banners) | 15 | 0 | 0 | 15 |
| test_sensor_startup.py | Unitarias (sensores) | 9 | 1 | 0 | 10 |
| test_health_reports.py | Unitarias (informes) | 7 | 0 | 0 | 7 |
| test_panel_rapido.py | Unitarias (panel rápido) | 7 | 0 | 0 | 7 |
| test_diagnostic_suite.py | Unitarias (diagnóstico integral) | 6 | 0 | 0 | 6 |
| test_benchmark_excel.py | Unitarias (exportación a Excel) | 2 | 0 | 0 | 2 |
| test_runtime.py | Unitarias (arranque) | 13 | 1 | 0 | 14 |
| test_speedtest_live.py | Unitarias (prueba de velocidad) | 10 | 0 | 0 | 10 |
| **Total** | | **556** | **2** | **0** | **558** |

**Análisis:**

- Ninguna prueba falla. La suite pasó de 434 aprobadas de 517 en la Fase 2 (83,9 %) a 556 aprobadas de 558 en la Fase 3, sin fallidas.
- Las 2 omitidas necesitan leer los sensores de la CPU con `LibreHardwareMonitorLib.dll`. En el equipo de prueba, el Control inteligente de aplicaciones de Windows (Smart App Control) bloquea ese archivo, así que esas dos pruebas se omiten y muestran el motivo. En un equipo sin ese bloqueo se ejecutan normalmente.
- Los fallos de la Fase 2 venían de la regresión general (`test_rebuild.py`), escrita en las primeras versiones. Casi todos buscaban textos o estructuras de pantallas que el equipo rediseñó o retiró. Cada prueba se revisó con este criterio:
  - si la función sigue existiendo, ahora se verifica el código actual;
  - si la función se retiró, se verifica que ya no está y que su reemplazo existe;
  - se eliminó una sola prueba, la de los tonos WAV de audio, porque los reemplazó la prueba WASAPI y ese contrato ya lo cubre otra prueba.
- Al ponerlas al día aparecieron tres errores reales de la aplicación, que se corrigieron:
  - el registro de Tweaks y la vista previa de duplicados de Limpieza usaban la barra de desplazamiento nativa de Windows en lugar de la de CorePulse;
  - la búsqueda global (Ctrl+F) mostraba funciones retiradas en la REBUILD 214;
  - además, «Game Boost» llevaba a una página que ya no existe.

## 12. Pendientes

- Repetir en un notebook real con gráfica integrada la prueba de la REBUILD 220 (VM-05).
- Probar los avisos sin Internet con una desconexión real (VM-06).
- Completar la matriz de compatibilidad con un tercer equipo, idealmente con GPU AMD (VM-08).
- Ejecutar las 2 pruebas de sensores en un equipo sin el bloqueo de Smart App Control.
