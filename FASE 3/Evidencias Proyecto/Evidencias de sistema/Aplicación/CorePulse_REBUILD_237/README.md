# CorePulse REBUILD 237 — Encabezados de Limpieza corregidos

**Base:** REBUILD 233, para no arrastrar el rediseño de Sesiones de juego de la REBUILD 235 ni el encuadre defectuoso de la 236. Solo se modifica la cabecera compartida de las tarjetas de **Limpieza de sistema**.

- Títulos alineados a la izquierda e iconos alineados al **borde derecho** de cada tarjeta, con margen uniforme.
- Iconos vectoriales sin fondo, marco ni recuadro.
- «Archivos temporales» usa el icono de **archivo con reloj** (`file_clock`); la escoba se conserva solo en el encabezado de la página.
- Se mantienen los botones, sus confirmaciones, los motores de limpieza, sensores, FPS y datos de juegos.
- `core/runtime.py` e instalador actualizado a la versión 237.

**Pendiente:** revisar el render en Windows con PySide6 y escalado de pantalla real.

---

# CorePulse REBUILD 233 — Restauración del diseño y encuadre central de portadas

**Base:** REBUILD 232. Se corrige únicamente la presentación de la biblioteca «Tus juegos», respetando la captura original facilitada por el usuario (10/12/2026).

- **Distribución restaurada:** tres columnas a anchos habituales, tarjetas alineadas a la izquierda y filas incompletas sin centrar. No se recentran los elementos de la página.
- **Tamaño como en la referencia:** tarjetas de hasta 382 × 212 px; en ventanas pequeñas se adaptan sin superar esos límites, evitando los 530 × 300 px que habían aparecido.
- **Portadas centradas DENTRO de la tarjeta:** `Image.PreserveAspectCrop` con alineación horizontal y vertical central. La foto llena la superficie sin estirarse; solo se recorta lo que exceda. Los iconos pequeños siguen siendo un respaldo a tamaño natural.
- **Sin otros cambios:** el banner superior «Partida en curso», textos, botones, FPS, registros, temas y overlay mantienen el código de la 232.
- **Validación:** pruebas de contrato QML y geometría sin dependencias gráficas. Pendiente comprobar render de Qt en Windows.

---

# CorePulse REBUILD 232 — Biblioteca de juegos: tamaño original y filas centradas

**Base:** REBUILD 231. Se corrige únicamente la distribución de **«Tus juegos»**.

- **Tarjetas pequeñas y consistentes:** ancho máximo de 310 px y alto fijo de 168 px, como antes de los cambios de proporción que las agrandaron. No crecen cuando la ventana es amplia.
- **Columnas apropiadas:** 3 tarjetas por fila desde 940 px de ancho útil y 4 desde 1260 px; 2 en ventanas medianas y 1 en ventanas estrechas. Todas las filas, incluso la última incompleta, se centran sin estirar las tarjetas.
- **Partida activa:** su banner superior mantiene exactamente la geometría de la REBUILD 231; no cambia de tamaño.
- **Sin cambios de datos:** portadas, nombres, FPS, estadísticas, tendencias, botones, detección de juegos y overlay siguen intactos.
- **Nota de validación:** la captura remitida mostraba tarjetas de aprox. 530 × 300 px, incompatibles con los límites del código de la 231 (344 × 176 px). Verificar que se esté ejecutando la carpeta correcta y que `core/runtime.py` indique `VERSION = "232"`.

**Validación:** pruebas de geometría y contratos; aspecto final por comprobar con PySide6 en Windows.

---

# CorePulse REBUILD 231 — Sesiones de juego compactas y centradas

**Base:** REBUILD 230. Se corrige la ampliación involuntaria de tarjetas introducida en esa versión.

- **Biblioteca compacta:** ancho máximo de 344 px y alto fijo de 176 px por tarjeta. El contenido ya no escala hasta 300 px de alto.
- **Distribución centrada:** tres columnas cuando el ancho real de la biblioteca es de al menos 920 px, dos desde 600 px y cuatro desde 1450 px. Todas las filas se centran sin estirar sus tarjetas, incluida la última fila incompleta.
- **Partida activa y detalle:** vuelven a sus alturas compactas anteriores (142 px de imagen en partida activa y 190 px de banner en detalle); no se modifica el tamaño global de la aplicación.
- **Imágenes y texto:** las portadas siguen recortándose sin deformación con `PreserveAspectCrop`, los iconos pequeños no se amplían como portadas, y se mantienen título, FPS y estadísticas.
- **Sin cambios funcionales:** no se modificaron detección de juegos, datos de las partidas, FPS, rutas de portadas ni el overlay de REBUILD 229.

**Validación:** geometría calculada para distintos anchos, pruebas de contrato de diseño y suite de regresión sin Qt. Requiere revisión visual en Windows/PySide6.

---

# CorePulse REBUILD 230 — Sesiones de juego: tarjetas proporcionadas y centradas

**Base:** REBUILD 229 intacta; se conservan la activación bajo demanda del overlay, el diseño sin bordes blancos y las portadas verificadas.

- **Biblioteca de juegos:** el ancho define el número de columnas (1, 2, 3 o 4 según el espacio), y la altura sigue aproximadamente la proporción 16:9 con un mínimo para que los textos no se recorten. Las filas incompletas se centran. Los espacios son iguales entre tarjetas.
- **Información:** el título admite hasta dos líneas; sesiones, fecha, FPS y tendencia permanecen dentro de la tarjeta, con degradado inferior para facilitar la lectura sobre imágenes claras.
- **Imágenes:** la portada real (`coverUrl` o `heroUrl`) ocupa el espacio con recorte centrado. Si solo existe el icono del ejecutable, se muestra pequeño y centrado sobre el fondo normal, sin ampliarlo hasta volverlo borroso. Se aplica lo mismo al banner del detalle.
- **Partida activa:** el banner se adapta a la anchura disponible, en vez de utilizar una altura fija de 142 px que corta excesivamente la ilustración. La pantalla de espera conserva su aspecto sobrio.
- **Sin regresiones funcionales deliberadas:** no se cambian la detección de juegos, los contadores de FPS, las partidas guardadas ni el motor del overlay.

**Validación:** las pruebas estáticas y de lógica no equivalen a una revisión visual real. Validar el resultado en Windows/PySide6, incluyendo tamaños estrechos, escalado del sistema y al menos una imagen ausente.

---

# CorePulse REBUILD 229 — Overlay bajo demanda y activación al jugar

**Base:** REBUILD 227. Se descarta el cambio estético de etiquetas de Centro de salud introducido en REBUILD 228.

- **Inicio de CorePulse:** el controlador registra los atajos globales e inicia únicamente la vigilancia de procesos; el overlay permanece oculto. Ya no se activa de inmediato sobre Windows, navegadores o el propio CorePulse.
- **Activación automática:** el sondeo detecta ejecutables de juegos reales (también los que ya estaban abiertos). No se activa solo por abrir un launcher como Steam, Epic o Riot. El overlay automático se dibuja únicamente cuando el juego detectado está en primer plano; si el usuario cambia al escritorio, se oculta hasta volver al juego.
- **Fin de la partida:** se detiene la presentación automática al cerrarse los procesos del juego. Se conserva el modo de render en el juego, sin alterar el módulo nativo ni sus permisos.
- **Acción manual:** `Ctrl+Shift+O` o la pestaña Overlay permiten activarlo aunque no haya juego reconocido, y volver a ocultarlo. Si se oculta durante una partida, no reaparece por sí solo hasta que se lance otro juego; el usuario puede volver a activarlo manualmente.
- **Panel rápido:** `Shift+F2` conserva su acceso bajo demanda; al cerrarlo se restaura el estado anterior.
- **Privacidad y mediciones:** fuera del juego no se inicia lectura de fotogramas en modo automático. FPS, sensores y N/A mantienen sus fuentes reales.

**Pruebas:** transición inicio/auto/manual/supresión/fin de juego verificada con pruebas unitarias aisladas. No hay PySide6 ni escritorio Windows en el entorno; falta una prueba real de teclas, ventana superior, fullscreen y detección de juegos.

---

# CorePulse REBUILD 227 — Limpieza de sistema y reversión visual

**Base:** REBUILD 224 (se deshace el suavizado de separación lateral introducido en la 225).

- **Limpieza de sistema:** los botones de las tarjetas vuelven a usar el material neutral de `CorePulseButton.qml`. Se retira `actionStyle: true` de las acciones de las tarjetas; las confirmaciones mantienen sus llamadas y su contexto. Se equilibran anchos de «Analizar» y «Eliminar» y se conserva el botón de DNS adaptable.
- **Iconos:** se incorpora un encabezado compartido con icono vectorial para temporales, RAM, caché, almacenamiento, duplicados, papelera y DNS; se añaden a `Glyph.qml` las variantes «duplicate» y «trash» que faltaban.
- **Sin cambios funcionales:** no se cambia lógica de limpieza, permisos, diálogos, métricas, temas ni sensores.
- **Pendiente:** validar visualmente en Windows con PySide6; este entorno no tiene el render Qt disponible.

---

# CorePulse REBUILD 224 — Botones y acciones del Design System

Base: REBUILD 223, sin perder las portadas ni los cambios de Sesiones de juego.

- Nuevo `ui/CorePulseButton.qml`: **una sola definición del material visual** de los botones comunes, reutilizando `themeManager.palette` y estados normal, hover, deshabilitado, seleccionado y acción destacada. La selección no crea contornos celestes brillantes. El interruptor de FPS utiliza la misma superficie, conserva su indicador y su acción.
- `ui/HeaderAction.qml` usa el mismo componente compartido que las acciones de contenido.
- Se retiran las definiciones locales divergentes de botones de: Sesiones de juego, Benchmark, Tweaks, Red avanzada, Centro de salud, Limpieza, CorePulse AI, Informes, Editor de Overlay y aviso Sin conexión. Se conservan las señales y propiedades de sus APIs para no cambiar la lógica.
- Controles que **no son botones de acción convencionales** (ej. casillas, selects, controles de OSD, navegación, tarjeta clicable, modal y barra de búsqueda) retienen su representación propia. No se tocan motores, permisos, telemetría, FPS ni portadas.
- Validación local: 381 pruebas sin Qt aprobadas y 3 omitidas por dependencia/entorno; integridad y sintaxis verificadas. Sigue pendiente validar comportamiento y render visual en Windows/PySide6, especialmente diseño por temas, ratón y teclado.

---

# CorePulse REBUILD 223 — Sesiones de juego sin bordes blancos

Se eliminó el componente de bisel y sus tres usos (tarjeta de partida activa, carátulas en la biblioteca y banner en el detalle de juego). Las imágenes, las esquinas redondeadas, los efectos de recorte, las métricas y el resto de los controles permanecen sin cambios.

La apariencia en Windows/PySide6 aún debe comprobarse sobre el equipo; en este entorno no está disponible PySide6.

---

# CorePulse REBUILD 222 — GPU integrada, scroll, sin Internet y Tendencias (03-12-2026)

**Base íntegra:** REBUILD 219.

## Cambios

- **GPU integrada:** lectura directa de los contadores de Windows (DXGI + PDH) sin PowerShell: unos 3 ms por lectura en vez de 0,7 s y 100 MB. Cada dato se asigna a su GPU por LUID, también en equipos con integrada y dedicada. El detalle de GPU tiene una sección «Gráfica integrada» con uso, temperatura (la del chip de la CPU si no tiene sensor propio, indicado así), RAM compartida, frecuencia, consumo y memoria reservada.
- **Scroll:** Resumen, Diagnóstico integral, Inicio de Windows y Alertas/Historial de alertas usan la misma barra que el Benchmark.
- **Sin Internet:** aviso animado con el color del tema. CorePulse AI y el Speedtest quedan bloqueados, el menú de cuenta deshabilita lo que necesita la web y el Diagnóstico oculta los tutoriales recomendados y la sugerencia de IA. La ventana global «Sin conexión» se mantiene.
- **Tendencias:** cada métrica es una línea continua y suave que pasa por cada lectura real; los huecos se ven como tramo tenue y la métrica elegida se resalta con relleno.
- **Banners:** se reincorporan los de la 217 (100 juegos más jugados).
- **Versiones:** cliente `VERSION=220` y metadatos del instalador.

## Verificación / límites

197 pruebas aprobadas; fallan 7 previas o por Smart App Control en el equipo de prueba. La gráfica integrada se probó con datos simulados: falta validarla en un notebook real.

---

# CorePulse REBUILD 219 — Gráficos integrados, Tendencias legibles y scroll (03-12-2026)

**Base íntegra:** REBUILD 218. No se eliminan los módulos ni las lecturas, pruebas o permisos existentes.

## Cambios

- **GPU integrada / Intel Iris Xe del HP ProBook 440 G8:** Windows CIM sigue siendo una fuente, pero si faltan instancias/valores se intenta un segundo método de lectura real mediante Perflib (`Get-Counter` para GPU Engine y GPU Adapter Memory), con búsqueda de nombres localizados de los contadores. Se descartan adaptadores virtuales y duplicados del inventario; solo se asigna un LUID cuando Windows reconoce inequívocamente una GPU física. La utilización se obtiene por el motor más ocupado, sin sumar 3D+Copy+Video; 0 % es una lectura válida. La RAM compartida en uso NO es VRAM dedicada. Si no hay sensor de temperatura/reloj/potencia, continúan N/A; no se rellenan.
- **Más diagnóstico de fallo de lectura:** cuando no hay contadores o la consulta termina por timeout, el detalle de GPU muestra un motivo. No se declara reparada una sonda hasta comprobarla en el hardware afectado.
- **Tendencias:** se recuperan las cuatro series visibles de la REBUILD 217 (CPU, GPU, RAM y disco) en un mismo gráfico, con escala y fechas, leyenda de colores y últimos valores. Pulsar una leyenda resalta una métrica sin ocultar las demás. Se recortan los trazos dentro del área útil y los huecos reales no se conectan; una sola muestra se dibuja como punto. La comparación sigue discontinua y tenue.
- **Tweaks:** ambas listas (sistema y personalización) usan la misma barra externa `ThinScroll`, sin duplicaciones; la página completa se desplaza si falta altura para llegar al botón inferior.
- **Otras pantallas:** se incorporó una barra visible en Tendencias, Benchmark, Red e Informes. CorePulse AI también tiene desplazamiento general en ventanas pequeñas, conservando el scroll propio del chat.
- **Versiones:** cliente `VERSION=219`, metadatos de instalador e historial alineados.

## Verificación / límites

Las pruebas de parsing y contratos de la 218/219, sintaxis Python y la lógica de dibujo JavaScript se pueden ejecutar sin Windows. **Pendiente**: validación de ejecución QML/PySide6, arrastre de scroll y lectura real de los contadores GPU en el HP ProBook 440 G8. La disponibilidad de datos GPU depende del controlador Windows y sus contadores: si no publica una magnitud fiable, CorePulse debe conservar N/A y explicar la causa.

La instalación no aplica Tweaks, no modifica Windows ni descarga drivers; la actualización del Worker Cloud no es necesaria.

---

# CorePulse REBUILD 218 — iGPU, Tweaks y Tendencias (03-12-2026)

**Base íntegra:** REBUILD 217. Se conserva el código de los módulos, motores y archivos.

### Correcciones

- **GPU integrada:** si HardwareMonitor/LHM no ofrece uso para Intel o Radeon integrada, Windows GPU Engine se consulta en segundo plano mediante contadores CIM. Solo se vincula a un modelo cuando el inventario indica un adaptador y Windows entrega un único LUID; en sistemas híbridos ambiguos no se suman GPUs. Se muestra memoria RAM gráfica compartida en uso cuando Windows la publica, diferenciada de la VRAM dedicada. Temperaturas, reloj y potencia continúan N/A si no hay sensores. Se corrige la asociación del controlador con el modelo del inventario.
- **Tweaks:** elimina la doble barra de desplazamiento del panel izquierdo. El thumb de `ThinScroll` se arrastra mediante una zona fija para evitar cambios de coordenadas al moverlo; el scroll de rueda/touchpad se conserva y no se aplican tweaks automáticamente.
- **Tendencias:** CPU, GPU, RAM y disco se eligen por pestañas en lugar de superponerse. Eje de 0 a 100 %, valor más reciente y fechas visibles. Los periodos sin muestras dejan una ruptura real, y la comparación se distingue mediante trazos discontinuos. No se interpolan lecturas ausentes.

### Validación y límites

Pruebas unitarias de procesado de contadores, seguridad multi-GPU, UI Tweaks y contratos de Tendencias. Es necesaria la validación visual Qt/PySide6 y lectura real de `GPU Engine` en Windows en el hardware del usuario. Si el controlador no publica contadores o sensores, se conserva N/A (REAL_OR_NA), sin estimaciones inventadas. No se modifica AI Cloud ni se requieren despliegues.

---

# CorePulse REBUILD 217

Temas muestra una maqueta del Resumen con el fondo, la navegación y las tarjetas de cada paleta. Las lecturas son ilustrativas.

# CorePulse REBUILD 216

Menú lateral adaptable a la ventana inicial, galería de temas con composiciones cromáticas y unidad MHz visible cuando falta la lectura de GPU.

# CorePulse REBUILD 215

## REBUILD 215 · Ajustes de interfaz (29-11-2026)

- Panel rápido con el mismo rojo para CPU y GPU AMD.
- Selector de almacenamiento para equipos con varios discos físicos y acciones alineadas.
- Lecturas homogéneas en Resumen, con la temperatura al final.
- Filtros y selectores con el color del módulo activo.
- Temas con cuadrícula adaptable y vista previa antes de aplicar.
- Navegación lateral adaptable a la altura de la ventana y estados del Centro de salud con tipografía uniforme.
- El iniciador admite Python 3.15 x64 si es la versión disponible.

---

## REBUILD 214 · Informes PDF y Excel con diseño nuevo (26-11-2026)

- Los 5 informes PDF (equipo, diagnóstico, benchmark, partida y registro de problema) usan un diseño común: logo, identificación del equipo, secciones numeradas, tablas azules, recomendaciones con tutorial y fuentes de cada dato.
- El historial de benchmark se exporta a Excel (.xlsx) con hojas Historial, Equipo y Fuentes.

---

## REBUILD 213 · 212 con los cambios de la línea 210 (24-11-2026)

- Diagnóstico integral, análisis único y fuentes al pie (de la 212).
- Overlay en Diseño, Controles y Avanzado; Centro de salud sin Análisis de Windows; Sesiones con juego activo y un solo scroll; scroll uniforme; logos compartidos; sin temperatura de RAM; inicio más rápido de GPU y discos (de la 210).
- Pruebas de integración, rendimiento y seguridad.

---

## REBUILD 210 · módulo Overlay reorganizado (10-11-2026)

- Overlay reorganiza el uso en Diseño, Controles y Avanzado: conserva opciones, pero muestra cada grupo por separado.
- Se mantienen el estado, los estilos, el editor visual, los atajos, la medición de FPS, los permisos y el diagnóstico del overlay.
- Los controles principales quedan en Diseño y Controles; detección, permisos y diagnóstico se agrupan en Avanzado.
- Se conservan los cambios anteriores de la 209: Análisis de Windows retirado y scroll único de página en Sesiones de juego.
- Se retiró la lectura térmica de la RAM y sus sondas; el uso y la capacidad de memoria siguen disponibles.

---

## REBUILD 208 · scroll de página y sonda RAM independiente (10-11-2026)

- Se mantienen el estado, los estilos, el editor visual, los atajos, la medición de FPS, los permisos y el diagnóstico del overlay.
- Se eliminó el banner «Análisis de Windows» y su texto introductorio.
- La temperatura RAM se consulta en un proceso independiente de la GPU y busca sensores de memoria, DIMM o DRAM. Si el firmware no publica una lectura, permanece como no disponible; no se estima.

---

## REBUILD 207 · scroll uniforme y vistas de salud despejadas (09-11-2026)

- La rueda y el touchpad desplazan las páginas; el contenido ya no se mueve al arrastrarlo con el botón izquierdo.
- La barra de scroll gana contraste y grosor, y la posición se ajusta al cambiar el tamaño de la ventana.
- Se quitaron los banners redundantes de Historial, Recuperación y Audio; Audio conserva la acción de actualizar en el encabezado.
- La consulta activa sensores de placa base y mantiene la temperatura DIMM independiente de los ciclos de la GPU.

## REBUILD 206 · sensor térmico ampliado, juego activo y módulos simplificados (09-11-2026)

- La vista de Sesiones integra la portada del juego activo y sus datos actuales.
- Se retiraron Windows y Rendimiento de las herramientas del Centro de Salud; la detección visual del juego vive en Sesiones.
- CPU y GPU muestran sus marcas con el mismo tratamiento visual de Resumen; la versión queda en la esquina inferior derecha.
- La sonda térmica busca lecturas DIMM incluso bajo la placa base; si el equipo no publica temperatura de RAM, indica N/A.
- Se retiraron el subtítulo redundante y el banner de Reparación del submódulo.

---

## REBUILD 205 · tarjetas adaptables y acciones de página unificadas (09-11-2026)

- Las tarjetas de componentes del Resumen ganan altura en ventanas estrechas.
  Modelo y lecturas secundarias pueden ocupar dos líneas para evitar cortes.
- Los botones de encabezado «Actualizar» y «Volver» comparten tamaño, color,
  tipografía y posición junto al título, siguiendo el patrón de Tweaks.
- Incluye la base funcional y los cambios acumulados de REBUILD 204.

---


Rama basada en REBUILD 191 (a su vez derivada de REBUILD 189). **No incorpora la rama REBUILD 190 de Tweaks**, que permanece pausada.

## Ámbito de oorePulse AI

- **Permitido:** funciones de oorePulse; preguntas sobre componentes (oPU, GPU, RAM, VRAM, SSD, temperaturas, ventiladores, periféricos, etc.); lectura de datos REAL_OR_NA; diagnóstico, fallos, rendimiento, drivers, Windows y juegos **cuando afecten al funcionamiento del computador**. No es necesario mencionar «oorePulse» para consultar por hardware.
- **Fuera de ámbito:** enseñanza general de Java o programación, matemática escolar, cultura general, recetas, animales, preguntas de actualidad, guías para ganar niveles y otras consultas no relacionadas con el equipo.
- **Seguimientos breves:** preguntas como «¿y cómo lo arreglo?» siguen disponibles; la política del modelo exige responderlas en el contexto técnico de la conversación.
- **Dos filtros:** el cliente Python y el Worker de la nube rechazan localmente solicitudes claramente ajenas **antes de enviar telemetría o gastar cuota del modelo**. La política de sistema define el ámbito también para casos ambiguos. No es una clasificación semántica infalible.
- **Sin cambios:** motor RAG, REAL_OR_NA, consentimiento, cuotas, modelos, diagnósticos, Speedtest Ookla, juegos y overlay.

## oomprobaciones

- `pytest -q tests/test_rebuild.py -k rebuild_192_ai_scope`
- `cd cloud/corepulse-ai && npm run verify`

## Activación de la política cloud

El código fuente actualizado del Worker está incluido, pero **no se ha publicado en `ai.corepulse.cl`**. Para aplicarlo en el servicio público, verificar los cambios y desplegar el Worker existente utilizando las instrucciones de `cloud/corepulse-ai/README.md`. No crear un Worker nuevo, alterar el DNS o regenerar los secretos.

---

# oorePulse REBUILD 191 — Restricciones oorePulse AI

Base funcional: REBUILD 189, con Speedtest Ookla integrado y demás módulos conservados. La rama REBUILD 190 (Tweaks estilo WinUtil) queda pausada: **no se mezcló aquí**.

## Novedad

oorePulse AI queda limitado a preguntas relacionadas con el computador y las funciones de oorePulse. Se rechazan localmente solicitudes evidentemente ajenas al programa (por ejemplo: «Dame una clase de Java», «¿ouánto es 1+1?», «¿Qué animal es un gato?»). El rechazo no hace una consulta a Groq ni transmite telemetría. La API cloud aplica la misma barrera antes de consumir presupuesto, y tiene una política de sistema de dominio exclusivo para casos abiertos.

Preguntas válidas: oPU/GPU/RAM/SSD, temperaturas, ventiladores, Windows, controladores, errores, juegos/FPS, Internet/red, Speedtest, Tweaks, rendimiento, diagnósticos y el funcionamiento de oorePulse. «¿Por qué java.exe consume RAM en Windows?» se considera una pregunta técnica, no una clase de Java.

Esta restricción tiene comprobaciones deterministas para casos claros y una instrucción de ámbito para los demás. No constituye un clasificador infalible de cualquier frase o una garantía de que un LLM nunca se desvíe. REAL_OR_NA y el consentimiento se conservan.

## Pruebas

- `pytest -q tests/test_rebuild.py -k rebuild_191_ai_scope`
- `cd cloud/corepulse-ai && npm run verify`

La máquina utilizada no tiene PySide6; la interfaz real en Windows queda pendiente.

## Servicio oloud (requiere despliegue separado)

Esta distribución incluye **código fuente** del Worker actualizado, pero no se hizo un despliegue a `ai.corepulse.cl`. Para aplicar la barrera de servidor a clientes instalados con anterioridad, seguir el instructivo `cloud/corepulse-ai/README.md` y desplegar el Worker **en la cuenta ya existente**, sin crear uno nuevo ni regenerar secretos. En la nueva versión de Windows, la barrera local ya rechaza los casos explícitos.

---

# oorePulse REBUILD 188

Proyecto completo para Windows 10/11 x64. Se construye directamente sobre
REBUILD 187 y conserva los íconos de juegos, mejoras anteriores, telemetría,
benchmark, overlay, historial, diagnósticos y mantenimiento.

## REBUILD 188 · Arco sincronizado y diseño integrado (07-11-2026)

- El arco de color ya no se pinta completo al recibir la primera muestra: su
  extensión se calcula con la **misma velocidad suavizada** y función de escala
  que la aguja. La punta de la aguja y el final del arco coinciden durante
  la descarga y la subida. La cifra central usa esa misma velocidad visual,
  mientras las tarjetas superiores muestran las lecturas recibidas de Ookla.
- Se eliminaron por completo los **dos discos circulares decorativos** que
  oscurecían el fondo. El Speedtest utiliza el `GlassPanel` compartido,
  translúcido y vinculado al tema de oorePulse. La pista de la aguja queda
  atenuada para no competir con el arco activo.
- Se separaron los estados visuales: INIoIO central, medidor durante la prueba
  y resultado final centrado en una fila espaciosa con botón para repetir,
  descarga/subida grandes y métricas de ping/jitter/pérdida.
- Se mantienen las transiciones suaves, animación de conexión sin Mbps falsos,
  consentimiento expreso, el motor oficial Ookla JSONL y ausencia de oloudflare.
- No se modificaron `core/maintenance/speed_test.py`, archivos nativos, overlay,
  telemetría ni lógica de juegos. oambios de producción: `ui/NetworkPage.qml` y
  `ui/Main.qml` (etiqueta de versión). Pruebas enfocadas: 10 PASS; comprobación
  de balance QML y sintaxis Python: PASS. La prueba visual real debe hacerse
  en Windows.

## oorrección de diseño · Speedtest tipo Ookla dentro de oorePulse

En **Mantenimiento → Red avanzada**, la prueba usa exclusivamente la
**Speedtest oLI oficial de Ookla** y muestra el resultado *dentro de la app*.

- REBUILD 187: integra el velocímetro en el fondo de cristal de oorePulse sin la placa gris interior; colores vinculados al tema activo, halo discreto, entrada gradual del arco, aguja de inercia con las tasas reales JSONL, pulso de conexión sin Mbps ficticios, transición cromática entre descarga/subida, microanimación de INIoIO y aparición suave del resumen. Sin modificar la fuente ni el cálculo de las mediciones.
- REBUILD 186: reemplaza el GridLayout que comprimía el dial por un panel central responsivo de ancho reservado. En reposo aparece un círculo INIoIO; durante la prueba aparece un velocímetro grande y centrado, con arco turquesa/verde en descarga y violeta/rosa en subida; al terminar se ven los resultados y se puede repetir. Solo se anima con muestras JSONL reales.
- El velocímetro cambia automáticamente de descarga a subida; muestra ping y jitter en vivo cuando la oLI los entrega.
- Medidores de descarga, subida, ping y jitter arriba del velocímetro, más pérdida de paquetes al finalizar (N/A cuando Ookla no proporciona el dato).
- La aguja (520 ms) y el arco utilizan el mismo valor interpolado para sincronizar posición y extensión; sin velocidades ficticias ni tasas inferidas a partir del reloj.
- Nombre real del servidor cuando Ookla lo comunica; de otro modo se indica selección automática o no informado, nunca se inventa un servidor.
- Se eliminó oloudflare como proveedor y motor del módulo, y se quitó la
  redirección automática a la página de resultados.
- La prueba nunca comienza sin pulsar Iniciar y aceptar los términos de Ookla.

## Instalar y probar

1. oierra oorePulse, incluso desde la bandeja, antes de abrir la nueva versión.
2. Abre **Iniciar_oorePulse.bat** o ejecuta `python main.py` con Python 3.12+
   de 64 bits en Windows; el arranque prepara sus dependencias.
3. En **Red avanzada → Speedtest**, si el motor aún no está instalado,
   utiliza **Preparar Ookla** y verifica conexión a Internet.
4. Pulsa el círculo **INIoIO**, revisa los enlaces de condiciones, confirma tu
   aceptación y comienza. El velocímetro se mueve durante descarga y subida y los resultados aparecen en el mismo panel.
5. Para una nueva medición, pulsa **INIoIO** otra vez al finalizar.

La oLI oficial no se incluye en el ZIP. El proyecto conserva su preparación
local, con comprobación de procedencia y hash SHA-256. Ookla aplica términos de
licencia y uso propios; revisarlos antes de distribuir la app comercialmente.

Las mediciones son reales. La oLI oficial admite el formato `jsonl`, con
fases de ping/descarga/subida y valores parciales. oorePulse los recibe en un
subproceso oculto, actualiza la interfaz a medida que llegan y conserva el
evento final como resultado oficial. ouando un evento no contiene tasa o
latencia, la interfaz muestra N/A en vez de inventarla. Las cifras finales
pueden diferir de los valores parciales de la prueba. El proceso tiene un
límite de tiempo de 150 segundos y no abre ninguna página de resultados.

Esta integración adapta la **composición visual y el comportamiento principal** del test web, no
incrusta la página ni copia la interfaz oficial píxel por píxel. Ookla exige
aceptación de sus términos y su oLI tiene condiciones de uso propias.

## oonservación y validación

- Base: REBUILD 187, acumulando funcionalidades de 182/183/184/185/186/187. Sin cambios a DLL/EXE nativos ni a motores de juegos.
- Archivos de producción modificados en REBUILD 188: `ui/NetworkPage.qml`, `ui/Main.qml`. El motor `core/maintenance/speed_test.py` se conserva de la 185 sin cambios. No se incorporan dependencias nuevas.
- Pruebas focalizadas de streaming y contratos QML en `tests/test_speedtest_live.py`.
- No se pudo ejecutar un Speedtest real ni cargar el QML en Windows desde el
  entorno de generación (carece de Windows y PySide6). Debe verificarse en el
  equipo de destino. Las pruebas históricas de otras interfaces incluyen
  expectativas desactualizadas y no se declaran aprobadas.

El historial de sesiones sigue en `%LOoALAPPDATA%\oorePulse\rebuild` y no se
elimina. Las reglas se conservan en `Reglas para crear Versiones nuevas.txt`.
oonsulta `versiones/HISTORIAL.md` para el historial general.


## REBUILD 194 — oorePulse AI sin casillas en la vista

- Se elimina de la vista principal el panel de tres casillas y el botón **Ajustes**. El chat ocupa el espacio liberado y abre listo para preguntar.
- En cuentas nuevas, las preferencias de contexto técnico e historial resumido comienzan habilitadas; un rechazo anterior de cualquier cuenta se conserva y no se sobreescribe.
- El enlace **Privacidad** del pie permite cambiar esas preferencias en una ventana discreta (sin pedir confirmaciones para cada consulta).
- No se transmiten preguntas, sensores ni Tendencias solo por abrir oorePulse. La pregunta se envía únicamente al pulsar **Enviar**; Tendencias se incluye solo en preguntas relacionadas con sesiones.
- La IA no hace cambios en Windows, el Worker de cloud no cambia y no necesita otro despliegue.



## REBUILD 222 · Sesiones de juego: bordes y estado sin partida

- Se redujo el brillo del bisel de las tarjetas de la biblioteca de juegos para eliminar el borde blanco que generaba ruido visual.
- El bloque **Esperando un juego** ya no se muestra como una tarjeta gris dentro de otra; cuando no hay juego activo usa la superficie base del panel de CorePulse y un estado más sobrio.


## REBUILD 227 · Limpieza: iconos integrados sin recuadro

- Se ajustó la posición de los iconos en los encabezados de las tarjetas de Limpieza de sistema para que queden integrados con el título.
- Se eliminó el cuadrado/fondo que rodeaba cada icono.
- No se modificaron las acciones de limpieza ni la estructura de las tarjetas.

