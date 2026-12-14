# Retrospectivas de CorePulse · Fase 3

Continuación de `FASE 2/Evidencias Proyecto/Evidencias de documentación/Retrospectivas.md` (sprints 1 a 7). Para cada sprint de la Fase 3 se registra qué salió bien y qué mejorar, y al final se revisan los acuerdos de la Fase 2.

| Sprint | Fecha del hito | Versión | Tema |
|---|---|---|---|
| 8 | 17/11/2026 | REBUILD 206 a 210 | Diagnóstico integral |
| 9 | 24 al 26/11/2026 | REBUILD 211 a 214 | Integración e informes |
| 10 | 29/11 al 03/12/2026 | REBUILD 215 a 220 | GPU integrada y Tendencias |
| 11 | 08/12/2026 | REBUILD 220 | Calidad y entrega |
| 12 | 10 al 12/12/2026 | REBUILD 223 a 237 | Sistema visual único |

---

## Sprint 8 · Diagnóstico integral

**Qué salió bien**

- Un solo análisis reúne sensores, almacenamiento, Windows y sesiones, con progreso real.
- La IA se limitó a tres líneas (estado, hallazgo y qué hacer) y deriva primero a los módulos de CorePulse.

**Qué salió mal / mejorar**

- Varias versiones se hicieron el mismo día sin validar el render en Windows entre una y otra.
- Hubo dos líneas de desarrollo en paralelo desde la REBUILD 205, lo que obligó a fusionarlas después.

---

## Sprint 9 · Integración e informes

**Qué salió bien**

- La fusión de las dos líneas (REBUILD 213) conservó lo mejor de cada una y se registró en HISTORIAL qué venía de dónde, con un respaldo previo.
- Los informes PDF y Excel se generaron con datos reales del equipo y se revisaron página por página.

**Qué salió mal / mejorar**

- Una versión (211) se perdió y hubo que reconstruirla desde la 210.
- La suite arrastraba 78 fallos «heredados» que cada versión registraba sin corregir.

---

## Sprint 10 · GPU integrada y Tendencias

**Qué salió bien**

- La prueba en un notebook real (HP ProBook 440 G8) mostró que la gráfica integrada aparecía como N/A, y se corrigió con lectura directa mucho más liviana.
- La regla «dato real o N/A» se mantuvo también en Tendencias: la curva no inventa picos ni rellena pausas.

**Qué salió mal / mejorar**

- La corrección de la gráfica integrada no alcanzó a probarse de nuevo en el mismo notebook.
- La matriz de compatibilidad quedó en dos equipos de los tres planificados.

---

## Sprint 11 · Calidad y entrega

**Qué salió bien**

- Se revisaron las 83 pruebas que fallaban: la suite pasó de 434 de 517 aprobadas (83,9 %) a 556 de 558, sin fallos.
- Las pruebas encontraron tres defectos reales de interfaz, que se corrigieron en la misma versión.
- El instalador quedó funcionando en equipos de usuarios externos.

**Qué salió mal / mejorar**

- Dos pruebas de sensores no pueden ejecutarse en el equipo de prueba porque Smart App Control bloquea una biblioteca.
- La corrección de la suite debió hacerse antes: los fallos se acumulaban desde la REBUILD 087.

---

## Sprint 12 · Sistema visual único

**Qué salió bien**

- Un solo componente de botón reemplazó las definiciones repetidas en más de diez módulos.
- Cuando un cambio visual no convenció (REBUILD 225, 228, 235 y 236), se volvió a la versión anterior en lugar de seguir corrigiendo encima.

**Qué salió mal / mejorar**

- La biblioteca de juegos necesitó cuatro versiones seguidas para llegar al tamaño correcto: faltó acordar el diseño antes de programar.
- El render final con todos los temas sigue pendiente de verificación en Windows.

---

## Revisión de los acuerdos de la Fase 2

| Acuerdo | Cumplimiento en la Fase 3 |
|---|---|
| 1. Mantener una versión estable y verificada como referencia | Cumplido: cada versión parte de una base indicada en HISTORIAL y se revierte cuando un cambio falla |
| 2. Pruebas de regresión y en hardware real | Cumplido en parte: suite al día (556 de 558) y pruebas en dos equipos y en equipos de usuarios externos; falta el tercer equipo |
| 3. Evitar versiones completas y duplicadas | Cumplido: versiones livianas, sin carpetas de compilación dentro del proyecto |
| 4. Coordinar los cambios de Git antes de integrar | Cumplido: la fusión de la REBUILD 213 se documentó y se respaldó antes |
| 5. Registrar objetivo, tareas, resultados y retrospectiva por sprint | Cumplido con este documento y `Sprints.md` |
| 6. Completar las evidencias académicas y la documentación técnica | Cumplido: plan de pruebas, diarios, autoevaluaciones y presentación final en el repositorio |

## Acuerdos para la continuidad del proyecto

1. Acordar el diseño de una pantalla (boceto o captura) antes de programarla.
2. Verificar el render en Windows antes de cerrar cada versión que cambie la interfaz.
3. Completar la matriz de compatibilidad con un equipo con GPU AMD.
4. Mantener la suite al 100 %: una versión no se cierra con pruebas fallidas.
