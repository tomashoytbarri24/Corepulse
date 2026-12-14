# Product Backlog de CorePulse · Cierre de la Fase 3

Actualización del Product Backlog de la Fase 2 (`FASE 2/Evidencias Proyecto/Evidencias de documentación/Product_Backlog.md`). Ahí están las 38 historias originales con sus criterios de aceptación; este documento registra solo los cambios de estado y las historias nuevas de la Fase 3. La planificación de cada sprint está en `Sprints.md`.

**Estados:** Terminado, En curso, En validación y Pendiente.

## Resumen

| Estado | Cierre Fase 2 | Cierre Fase 3 |
|---|---|---|
| Terminado | 32 | 39 |
| En curso | 2 | 0 |
| Pendiente | 4 | 4 |
| **Total** | **38** | **43** |

## Cambios de estado de historias de la Fase 2

| ID | Historia | Antes | Ahora | Evidencia |
|---|---|---|---|---|
| PB17 | Pruebas que verifican comportamiento y no textos de pantallas | En curso | Terminado | Sprint 11: 556 aprobadas, 0 fallidas y 2 omitidas de 558 (`Plan_de_Pruebas.md`, sección 11) |
| PB23 | Informe final, presentación y demo | En curso | Terminado | Informe 2.6, presentación de la Fase 2 y presentación final de la Fase 3 en el repositorio |
| PB19 | Probar CorePulse en al menos tres equipos distintos | Pendiente | Pendiente (avance parcial) | Probado en un escritorio con GPU NVIDIA y en un notebook con GPU integrada Intel (VM-08); falta un equipo con GPU AMD |
| PB12 | Datos de GPU AMD o Intel | Terminado | Terminado (ampliada) | Sprint 10: lectura de la GPU integrada con DXGI y PDH |
| PB27 | Exportar un informe PDF del equipo | Terminado | Terminado (ampliada) | Sprint 9: informes con diseño nuevo, SMART por disco y recomendaciones con tutorial |
| PB20 | Inicio de sesión y cifrado del token en Windows real | Pendiente | Pendiente | Sin cambios en la Fase 3 |
| PB37 | Instalador firmado digitalmente | Pendiente | Pendiente | Requiere un certificado de firma de código |
| PB38 | Prueba de velocidad por Wi-Fi tan precisa como por cable | Pendiente | Pendiente | Sin cambios en la Fase 3 |

## Historias nuevas de la Fase 3

| ID | Historia de usuario | Criterios de aceptación | Prioridad | Épica | Estado |
|---|---|---|---|---|---|
| PB39 | Como usuario, quiero un diagnóstico integral que revise todo mi equipo de una vez, para no tener que abrir cada módulo. | Progreso real por paso · conclusiones locales priorizadas · sugerencia de la IA solo cuando existe · fuentes al pie | Alta | E2 | Terminado (sprint 8) |
| PB40 | Como usuario de notebook, quiero ver el uso de mi gráfica integrada, para saber si es la que limita el rendimiento. | Uso y memoria de la integrada con su fuente · N/A si no se puede leer · sin abrir procesos de PowerShell | Alta | E1 | Terminado (sprint 10) |
| PB41 | Como jugador, quiero un historial por juego con mis partidas, para ver si mi equipo rinde mejor o peor con el tiempo. | Tarjeta por juego con portada · partidas, tiempo jugado y FPS medios · gráfico por partida con incidencias · informe PDF | Media | E4 | Terminado (sprints 9 y 12) |
| PB42 | Como usuario, quiero que CorePulse me avise cuando no hay Internet, para entender por qué no responden la IA o el Speedtest. | Aviso visible con botón Reintentar · las funciones locales siguen disponibles | Media | E5 | Terminado (sprint 10) |
| PB43 | Como usuario, quiero que todos los botones se vean y respondan igual, para usar la aplicación sin confundirme. | Una sola definición visual de botón · mismos estados en todos los módulos y temas | Baja | E8 | Terminado (sprint 12) |

## Épicas al cierre de la Fase 3

| Épica | Historias |
|---|---|
| E1. Monitoreo y telemetría | PB01, PB02, PB06, PB07, PB12, PB26, PB30, PB40 |
| E2. Salud y diagnóstico | PB05, PB16, PB25, PB27, PB39 |
| E3. Optimización y mantenimiento | PB03, PB04, PB11, PB28 |
| E4. Gaming y rendimiento | PB10, PB13, PB24, PB31, PB32, PB41 |
| E5. Red | PB15, PB29, PB34, PB38, PB42 |
| E6. Inteligencia artificial | PB09, PB33 |
| E7. Cuenta y sitio web | PB08, PB14, PB20 |
| E8. Calidad, distribución y documentación | PB17, PB18, PB19, PB21, PB22, PB23, PB35, PB36, PB37, PB43 |

## Pendientes para la continuidad del proyecto

| ID | Pendiente | Qué se necesita |
|---|---|---|
| PB19 | Tercer equipo de la matriz de compatibilidad | Un equipo con GPU AMD |
| PB20 | Inicio de sesión probado en Windows real | Flujo completo con reinicio de la aplicación |
| PB37 | Instalador firmado | Certificado de firma de código |
| PB38 | Speedtest por Wi-Fi validado | Pruebas con distintos adaptadores frente a Ethernet |
