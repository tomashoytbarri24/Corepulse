# Sprints y Sprint Backlog de CorePulse · Fase 3

Continuación del registro de la Fase 2 (`FASE 2/Evidencias Proyecto/Evidencias de documentación/Sprints.md`, sprints 1 a 7). Cada sprint se identifica por el hito de desarrollo que lo cierra (fecha y versión). El detalle técnico de cada versión está en `versiones/HISTORIAL.md` de la aplicación.

## Cronología

| Sprint | Fecha del hito | Versión | Trabajo principal |
|---|---|---|---|
| 8 | 17/11/2026 | REBUILD 206 a 210 | Diagnóstico integral y CorePulse AI |
| 9 | 24 al 26/11/2026 | REBUILD 211 a 214 | Integración de ramas, informes PDF y Excel |
| 10 | 29/11 al 03/12/2026 | REBUILD 215 a 220 | GPU integrada, Tendencias y uso sin Internet |
| 11 | 08/12/2026 | REBUILD 220 | Suite de pruebas, instalador y presentación final |
| 12 | 10 al 12/12/2026 | REBUILD 223 a 237 | Sistema visual único y Sesiones de juego |

---

## Sprint 8 · Diagnóstico integral

**Fecha del hito:** 17/11/2026 · **Versiones:** REBUILD 206 a 210

**Objetivo del sprint:** que un solo análisis revise el equipo completo y entregue conclusiones claras.

**Sprint Backlog**

| Tarea | Estado |
|---|---|
| Diagnóstico integral orquestado con progreso real (REBUILD 206) | Terminado |
| Interfaz de CorePulse AI, tutoriales por categoría y lectura SMART (REBUILD 207) | Terminado |
| Interfaz sobria y prioridad a los módulos propios de CorePulse (REBUILD 208) | Terminado |
| Informe conciso: estado, hallazgo y qué hacer en un máximo de tres líneas (REBUILD 209) | Terminado |
| Resumen guiado con sesiones registradas y tutoriales recomendados (REBUILD 210) | Terminado |
| Validar el render en Windows con PySide6 | Pendiente |

**Resultado:** diagnóstico integral con conclusiones locales priorizadas y sugerencia de la IA cuando existe.

---

## Sprint 9 · Integración e informes

**Fecha del hito:** 24 al 26/11/2026 · **Versiones:** REBUILD 211 a 214

**Objetivo del sprint:** unir las dos líneas de desarrollo que partieron de la REBUILD 205 y renovar los informes.

**Sprint Backlog**

| Tarea | Estado |
|---|---|
| Reconstruir la REBUILD 211 desde la 210 verificable | Terminado |
| Análisis único con fuentes al pie (REBUILD 212) | Terminado |
| Fusionar la línea 210 (overlay, Speedtest, scroll) con la 212 en la REBUILD 213 | Terminado |
| Pruebas de integración, rendimiento y seguridad (REBUILD 213) | Terminado |
| Informes PDF con diseño nuevo y exportación del benchmark a Excel (REBUILD 214) | Terminado |
| Biblioteca «Tus juegos» y gráfico por partida en Sesiones de juego (REBUILD 214) | Terminado |
| Corregir las 78 pruebas desactualizadas de `test_rebuild.py` | Pendiente (pasa al sprint 11) |

**Resultado:** una sola línea de desarrollo, informes PDF y Excel nuevos y Sesiones de juego con historial por juego.

---

## Sprint 10 · GPU integrada y Tendencias

**Fecha del hito:** 29/11 al 03/12/2026 · **Versiones:** REBUILD 215 a 220

**Objetivo del sprint:** dar datos reales en notebooks con gráfica integrada y mejorar la lectura del historial.

**Sprint Backlog**

| Tarea | Estado |
|---|---|
| Renovación de Temas y ajustes de interfaz (REBUILD 215 y 216) | Terminado |
| Banners de los 100 juegos más jugados (REBUILD 217) | Terminado |
| Lectura de GPU integrada Intel y Radeon (REBUILD 218 y 219) | Terminado |
| Lectura directa con DXGI y PDH: de 0,7 s a unos 3 ms por consulta (REBUILD 220) | Terminado |
| Aviso animado sin conexión a Internet (REBUILD 220) | Terminado |
| Tendencias con líneas continuas que pasan por cada lectura real (REBUILD 220) | Terminado |
| Barra de desplazamiento en todas las páginas que desbordaban (REBUILD 220) | Terminado |
| Probar la gráfica integrada en un notebook real con la REBUILD 220 | Pendiente |

**Resultado:** la gráfica integrada del HP ProBook 440 G8, que antes aparecía como N/A, se lee directamente; Tendencias y scroll uniformes.

---

## Sprint 11 · Calidad y entrega

**Fecha del hito:** 08/12/2026 · **Versión:** REBUILD 220

**Objetivo del sprint:** dejar la suite de pruebas al día y preparar la entrega final.

**Sprint Backlog**

| Tarea | Estado |
|---|---|
| Revisar una por una las 83 pruebas que fallaban desde la Fase 2 | Terminado |
| Corregir los tres defectos de interfaz que encontraron las pruebas (Tweaks, Limpieza, buscador) | Terminado |
| Plan de pruebas de la Fase 3 | Terminado |
| Instalador de Windows con PyInstaller e Inno Setup | Terminado |
| Presentación final y video de la demostración | Terminado |
| Ejecutar las 2 pruebas de sensores en un equipo sin Smart App Control | Pendiente |

**Resultado:** 556 pruebas aprobadas, 0 fallidas y 2 omitidas de 558; instalador de la REBUILD 220.

---

## Sprint 12 · Sistema visual único

**Fecha del hito:** 10 al 12/12/2026 · **Versiones:** REBUILD 223 a 237

**Objetivo del sprint:** unificar el aspecto de la aplicación y pulir Sesiones de juego y el overlay.

**Sprint Backlog**

| Tarea | Estado |
|---|---|
| Retirar los bordes blancos de las portadas (REBUILD 223) | Terminado |
| Un único componente de botón para toda la aplicación, `CorePulseButton.qml` (REBUILD 224) | Terminado |
| Limpieza de sistema con botones e iconos consistentes (REBUILD 226 y 237) | Terminado |
| Overlay oculto al iniciar; aparece con el atajo o al reconocer un juego (REBUILD 229) | Terminado |
| Biblioteca de juegos compacta, sin estirar portadas (REBUILD 230 a 233) | Terminado |
| Verificar el render final en Windows con todos los temas | Pendiente |

**Resultado:** botones con una sola definición visual, overlay que no estorba al iniciar y biblioteca de juegos ordenada.
