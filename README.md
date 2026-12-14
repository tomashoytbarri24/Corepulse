<!-- ===================== CABECERA ===================== -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:1f6feb,100:00d4ff&height=190&section=header&text=CorePulse&fontSize=70&fontColor=ffffff&animation=fadeIn&fontAlignY=38&desc=El%20pulso%20real%20de%20tu%20PC%20%F0%9F%92%93&descAlignY=60&descSize=20" alt="CorePulse">
</p>

<p align="center">
  <a href="#"><img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2800&pause=900&color=00D4FF&center=true&vCenter=true&width=620&lines=%F0%9F%A9%BA+Diagn%C3%B3stico+con+datos+reales;%F0%9F%94%84+Optimizaciones+que+se+pueden+deshacer;%F0%9F%A4%96+Una+IA+que+no+inventa+nada;%F0%9F%8E%AE+FPS+reales+o+N%2FA%2C+sin+trampa" alt="Typing SVG"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Qt-PySide6%20%2F%20QML-41CD52?style=for-the-badge&logo=qt&logoColor=white">
  <img src="https://img.shields.io/badge/Cloudflare-Workers-F38020?style=for-the-badge&logo=cloudflare&logoColor=white">
  <img src="https://img.shields.io/badge/versi%C3%B3n-REBUILD%20237-8A2BE2?style=for-the-badge">
</p>

<p align="center">
  <img src="docs/corepulse_temas.gif" width="820" alt="CorePulse cambiando de tema">
</p>

---

## 🤔 ¿Qué es CorePulse?

¿Alguna vez abriste **cinco programas distintos** solo para saber por qué tu PC anda lenta? 🐌
Uno para temperaturas, otro para el disco, otro para los FPS, otro para limpiar...

**CorePulse junta todo en una sola app** 🧩 y además te lo explica en español, sin humo:

> 💡 Si un sensor no existe en tu equipo, CorePulse te muestra **`N/A`**.
> Nunca vas a ver un número inventado. **Dato real o nada.**

---

## ✨ Lo que trae

| | Módulo | Qué hace |
|:-:|---|---|
| 📊 | **Resumen en vivo** | CPU, GPU (🟢 NVIDIA · 🔴 AMD · 🔵 Intel), RAM y almacenamiento en tiempo real, con el logo de cada fabricante |
| 🩺 | **Centro de Salud** | Revisa Windows, repara con **DISM/SFC**, lee **SMART/NVMe** y te dice cuánto se gastó tu disco |
| 🔍 | **Diagnóstico** | Un botón ❤️‍🔥 que late mientras analiza y termina en un **PDF** listo para compartir |
| 🤖 | **CorePulse AI** | Te explica el diagnóstico con **fuentes oficiales** (Microsoft, Intel, AMD, NVIDIA) y compara la salud de tu PC **entre arranques** |
| ⚙️ | **Tweaks de Windows 11** | 78 optimizaciones que guardan **cómo estaba todo antes**: un clic y vuelve atrás ↩️ |
| 🧹 | **Limpieza** | Temporales, caché, RAM, duplicados y Papelera, siempre con confirmación |
| 🎮 | **Gaming** | Overlay propio dibujado con Qt, con **FPS reales** medidos por eventos de Windows (ETW/PresentMon), Game Boost reversible y plan de energía automático por juego |
| 🏙️ | **Benchmark GPU** | Una ciudad de neón en **DirectX 11** que exprime tu tarjeta y guarda el historial para comparar |
| 📈 | **Tendencias** | Tu uso agrupado por **sesión de Windows**, para ver si el problema se repite |
| 🌐 | **Red avanzada** | Adaptadores, tráfico y Speedtest, con tu IP escondida detrás de un 👁️ |
| 🎨 | **Temas** | 15 paletas con estilo **Liquid Glass** 🫧 |

### 🆕 Novedades de la versión actual (REBUILD 237)

- **Botones unificados:** un solo componente (`CorePulseButton.qml`) define el aspecto de los botones de toda la app, con los mismos estados en cada módulo y tema.
- **Biblioteca de juegos:** tarjetas compactas en tres columnas, sin estirar portadas ni iconos.
- **Overlay automático:** al abrir CorePulse el overlay queda oculto; aparece con el atajo o cuando se reconoce un juego en primer plano.
- **Limpieza de sistema:** botones e iconos consistentes, con el icono al borde derecho de cada sección.

### Novedades de la REBUILD 220

- **Gráfica integrada:** CorePulse detecta la GPU integrada (Intel Iris Xe, UHD, Radeon Graphics) y muestra su uso, memoria compartida, temperatura, frecuencia y consumo, también en equipos que tienen una dedicada.
- **Lectura directa de la GPU:** DXGI y contadores de Windows (PDH) reemplazan a PowerShell; cada lectura baja de unos 0,7 s a unos 3 ms.
- **Avisos sin Internet:** CorePulse AI, el Speedtest y el menú de cuenta muestran un aviso animado con el color del tema y se bloquean; el resto de la app sigue funcionando.
- **Tendencias:** cada métrica es una línea continua y suave; los tramos sin lecturas se ven tenues y la métrica elegida se resalta.
- **Barras de desplazamiento** en todas las páginas, con el mismo estilo del Benchmark.
- **Banners** de los 100 juegos más jugados en las sesiones de juego.
- **Suite de pruebas al día:** 556 aprobadas, 0 fallidas y 2 omitidas de 558.

El detalle de cada versión está en [`versiones/HISTORIAL.md`](FASE%203/Evidencias%20Proyecto/Evidencias%20de%20sistema/Aplicaci%C3%B3n/CorePulse_REBUILD_237/versiones/HISTORIAL.md) 📜

---

## 🛡️ Las 3 reglas de oro

```text
1️⃣  Dato real o N/A          → nada se estima, nada se inventa
2️⃣  Todo se puede deshacer    → snapshot ➜ verificación ➜ restaurar
3️⃣  Nada sale sin permiso     → compartir hardware o historial viene APAGADO
```

<details>
<summary>🔐 <b>¿Qué datos salen de mi PC?</b> (clic para ver)</summary>

<br>

| Dato | ¿Sale del equipo? |
|---|---|
| Lecturas de sensores, historial, respaldos de tweaks | ❌ Nunca: quedan en `%LOCALAPPDATA%\CorePulse` |
| Preguntas que escribís a CorePulse AI | ✅ Solo las que vos enviás |
| Resumen de hardware para la IA | ⚪ Solo si activás ese permiso |
| Resumen de Tendencias para la IA | ⚪ Solo si activás ese otro permiso |
| IP, MAC, SSID, ubicación | ❌ Nunca |

</details>

---

## Innovación

**Qué problema resuelve.** Para saber por qué un PC con Windows anda lento o se calienta, un usuario normalmente combina cinco o más programas: uno para temperaturas, otro para el disco, otro para FPS, otro para limpiar y otro para ajustar Windows. Cada uno muestra los datos a su manera, algunos inventan valores cuando no tienen sensor y muchos cambian Windows sin forma de volver atrás.

**Qué lo hace diferente de otras soluciones:**

1. **Datos verificables (regla REAL_OR_NA).** Cada lectura indica su fuente. Si un dato no se puede obtener de una fuente válida, CorePulse muestra N/A en lugar de estimarlo. Herramientas como los optimizadores comerciales suelen mostrar valores aproximados sin decirlo.
2. **Optimizaciones 100 % reversibles.** Antes de cambiar Windows, CorePulse guarda el valor original, verifica que el cambio quedó aplicado y permite restaurarlo con un clic. Si no puede guardar el respaldo, no toca Windows.
3. **IA que no inventa.** CorePulse AI interpreta solo los datos que el usuario autoriza compartir, responde con fichas oficiales de Microsoft, Intel, AMD y NVIDIA, y las reglas propias deciden el diagnóstico; el modelo solo lo explica. Sin Internet, el diagnóstico local sigue funcionando.
4. **Todo en una sola aplicación.** Telemetría, salud del equipo, reparación de Windows, limpieza, red, benchmark, overlay de FPS para juegos, sesiones de juego, informe PDF e IA, con un mismo estilo y en español.
5. **Privacidad por defecto.** Los datos del equipo no salen de él, la IP y la red Wi-Fi se muestran ocultas, la contraseña nunca se guarda y el token de la cuenta queda cifrado por Windows.
6. **Medición de FPS sin herramientas externas.** El overlay se dibuja dentro de CorePulse y mide los FPS con eventos de Windows (ETW), sin depender de RTSS y sin inyectar código en el juego por defecto.

**Qué valor agrega a quienes lo usan:**

- **Usuarios de PC y notebooks:** entienden el estado de su equipo en un solo lugar y en lenguaje simple.
- **Jugadores:** miden FPS, temperaturas y rendimiento mientras juegan, y comparan sus partidas.
- **Técnicos de soporte:** obtienen un diagnóstico trazable y un informe PDF para respaldar su trabajo.
- **Todos:** pueden probar optimizaciones sin miedo a dañar Windows, porque cada cambio se puede deshacer.

---

## Tecnologías

Tecnologías usadas en el proyecto, con las versiones declaradas en `requirements.txt` y `package.json`:

| Capa | Tecnologías |
|---|---|
| Aplicación de escritorio | Python 3.12, PySide6 (Qt 6, versión 6.6 o superior) con interfaz QML, psutil 5.9 o superior |
| Sensores y telemetría | LibreHardwareMonitor mediante HardwareMonitor 1.2 y pythonnet 3.1, NVIDIA-SMI, PowerShell y CIM/WMI |
| Medición de FPS | Event Tracing for Windows (ETW) con PresentMon |
| Benchmark | DirectX 11 |
| Almacenamiento de datos local | SQLite, JSON y JSONL, y DPAPI de Windows para cifrar el token de la cuenta |
| Inteligencia artificial | Cloudflare Workers y el modelo GPT-OSS 120B a través de Groq |
| Sitio web | Next.js 16, React 19, TypeScript 5, Tailwind CSS 4, Motion 12 y Lenis 1.3 |
| Base de datos web e infraestructura | Supabase (PostgreSQL con seguridad por fila), OpenNext para Cloudflare 1.20 y Wrangler 4 |
| Instalador | PyInstaller e Inno Setup |
| Pruebas | pytest: unitarias, de integración, de rendimiento y de seguridad (aplicación); pruebas de Node.js (servidor de IA) |
| Herramientas de trabajo | Git, GitHub y Visual Studio Code |

## Integrantes y roles

Equipo 14, Capstone (PTY4614), Ingeniería en Informática, Duoc UC sede Valparaíso.

| Integrante | Usuario de GitHub | Rol en el proyecto | Áreas a cargo |
|---|---|---|---|
| Tomás Hoyt Barrientos | tomashoytbarri24 | Responsable de sistema, datos e integración de versiones | Arranque y permisos, telemetría y sensores, Tweaks de Windows, CorePulse AI, tendencias, integración de versiones e instalador |
| Agustín Valdés Maturana | agtttttttttttt | Responsable de juegos, interfaz y sitio web | Overlay y medición de FPS, sesiones de juego, Game Boost, benchmark, navegación, temas, cuenta de usuario y sitio web corepulse.cl |
| Maximiliano Carrasco Pizarro | maxicpa | Responsable de salud, mantenimiento y validación | Centro de Salud, batería y almacenamiento, reparación de Windows, limpieza, red, prueba de velocidad, informes PDF, validación funcional y documentación |

Las prioridades del producto se acuerdan entre los tres integrantes (dueño del producto compartido). Cada integrante corrige los errores de su área.

## Metodología de trabajo

**Metodología utilizada:** Scrum, adaptado a un equipo de tres integrantes y al calendario de la asignatura.

### Por qué se eligió Scrum

1. **Requisitos que cambian con el hardware.** CorePulse depende de lo que cada equipo Windows permite leer o modificar: sensores que no existen, GPU de distintos fabricantes, permisos de administrador y bloqueos de Windows. Muchas decisiones solo se pudieron tomar después de probar en equipos reales. Un plan cerrado en cascada habría obligado a rehacer etapas completas; con sprints cortos el equipo probó pronto y ajustó las prioridades sin perder el control.
2. **Entregas incrementales y reversibles.** Cada sprint termina en una versión que funciona y que se puede revertir. Eso calza con la forma en que se construye CorePulse: versiones numeradas (REBUILD) con historial y respaldo.
3. **Equipo pequeño con áreas definidas.** Con tres integrantes, Scrum permite que cada uno avance en su área (sistema, juegos e interfaz, salud y validación) y que el equipo integre y revise en conjunto al cierre de cada sprint.
4. **Mejora continua.** Las retrospectivas permitieron detectar problemas del proceso y corregirlos: por ejemplo, los conflictos de Git al integrar versiones llevaron a coordinar las ramas y a definir una versión de referencia.
5. **Por qué no otras metodologías.** Cascada no servía porque el alcance técnico no se podía fijar al inicio. Kanban se descartó porque la asignatura evalúa por fases con entregas fijas, y Scrum entrega ese ritmo con sprints, revisiones y artefactos que dejan evidencia del avance.

### Cómo se aplicó

| Práctica de Scrum | Cómo se aplicó en CorePulse | Evidencia |
|---|---|---|
| Roles | Tomás Hoyt (integración y arquitectura), Agustín Valdés (juegos, interfaz y web) y Maximiliano Carrasco (salud, mantenimiento y validación). Las prioridades del producto se acuerdan entre los tres. | Sección "Integrantes y roles" |
| Product Backlog | Elementos priorizados en alta, media o baja, con responsable y estado. | `Evidencias de documentación/Product_Backlog.md` |
| Sprints y Sprint Backlog | 7 sprints en la Fase 2 y 5 en la Fase 3; cada uno con objetivo, tareas, estado y un hito de desarrollo (una versión verificada). | `Evidencias de documentación/Sprints.md` |
| Revisión y retrospectiva | Reunión por Discord al cierre de cada sprint: qué salió bien, qué salió mal y acuerdos de mejora. | `Evidencias de documentación/Retrospectivas.md` |
| Definition of Done | Criterios para dar por terminado un elemento, una versión, un sprint y una entrega de fase. | `Evidencias de documentación/Definition_of_Done.md` |
| Incremento | Cada cambio se entrega como una versión numerada, completa y reversible, registrada con su base, cambios, validación y forma de reversión. | `versiones/HISTORIAL.md` |
| Control de versiones | El trabajo se publica en este repositorio, ordenado por fase y por tipo de evidencia. | Este repositorio |

**Fases del proyecto:**

1. Requerimientos y backlog inicial.
2. Arquitectura y modelo de datos.
3. Telemetría, persistencia y diagnóstico.
4. Interfaz, IA, informe PDF, gaming y optimizaciones.
5. Pruebas y validación en equipos reales.
6. Integración, instalador, sitio web y documentación.

**Documentación del proyecto en el repositorio:**

| Documento | Ubicación |
|---|---|
| Documento de inicio (problema, objetivos, stakeholders, alcance y restricciones) | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Documento_Inicio_Proyecto.md` |
| Product Vision | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Product_Vision.md` |
| Product Backlog | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Product_Backlog.md` |
| Sprint Backlog (7 sprints) | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Sprints.md` |
| Retrospectivas | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Retrospectivas.md` |
| Definition of Done | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Definition_of_Done.md` |
| Requisitos no funcionales | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Requisitos_No_Funcionales.md` |
| Diagramas UML | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Diagramas_UML.md` |
| Plan de pruebas Fase 2 (unitarias, integración, rendimiento y seguridad) | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Plan_de_Pruebas.md` |
| Manual técnico (instalación, configuración, compilación y despliegue) | `FASE 2/Evidencias Proyecto/Evidencias de documentación/Manual_Tecnico.md` |
| Modelo de datos y diagramas entidad-relación | `FASE 2/Evidencias Proyecto/Evidencias de sistema/Base de datos/modelo_datos.md` |
| Sprint Backlog Fase 3 (sprints 8 a 12) | `FASE 3/Evidencias Proyecto/Evidencias de documentación/Sprints.md` |
| Retrospectivas Fase 3 | `FASE 3/Evidencias Proyecto/Evidencias de documentación/Retrospectivas.md` |
| Product Backlog al cierre de la Fase 3 | `FASE 3/Evidencias Proyecto/Evidencias de documentación/Product_Backlog_Fase3.md` |
| Plan de pruebas Fase 3 (REBUILD 220, resultados finales) | [`FASE 3/Evidencias Proyecto/Evidencias de documentación/Plan_de_Pruebas.md`](FASE%203/Evidencias%20Proyecto/Evidencias%20de%20documentaci%C3%B3n/Plan_de_Pruebas.md) |
| Registro de versiones (incrementos) | `FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237/versiones/HISTORIAL.md` |
| Pruebas automatizadas | `FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237/tests/` |
| Planificación inicial (Fase 1) | `FASE 1/Evidencias Grupales/1.5_GuiaEstudiante_Fase1_CorePulse.docx` |

---

## Estructura del repositorio y ejecución local

| Carpeta | Contenido |
|---|---|
| `FASE 1/` | Evidencias de la Fase 1 (grupales e individuales) |
| `FASE 2/Evidencias Grupales/` | Informe de avance (2.4) e informe final (2.6) |
| `FASE 2/Evidencias Individuales/` | Diarios de reflexión y autoevaluaciones de cada integrante |
| `FASE 2/Evidencias Proyecto/Presentación Proyecto/` | Presentación del proyecto |
| `FASE 2/Evidencias Proyecto/Evidencias de documentación/` | Documento de inicio, Product Vision, división de áreas y retrospectivas |
| `FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/` | Código fuente de la Fase 2: aplicación de escritorio (`CorePulse_REBUILD_210`) y sitio web (`CorePulse-web`) |
| `FASE 2/Evidencias Proyecto/Evidencias de sistema/Base de datos/` | Scripts SQL, modelo de datos y diagramas entidad-relación |
| `FASE 3/Evidencias Individuales/` | Diarios de reflexión y autoevaluaciones de la Fase 3 |
| `FASE 3/Evidencias Proyecto/Evidencias de documentación/` | Plan de pruebas, sprints, retrospectivas y backlog de la Fase 3 |
| `FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/` | Versiones de la Fase 3 de la aplicación de escritorio; la actual es `CorePulse_REBUILD_237` |

**Cómo ejecutar el sistema en local:** las instrucciones completas están en [`FASE 2/Evidencias Proyecto/Evidencias de sistema/README.md`](FASE%202/Evidencias%20Proyecto/Evidencias%20de%20sistema/README.md).

- **Sitio web y base de datos:** con Docker, desde `FASE 2/Evidencias Proyecto/Evidencias de sistema`, ejecutar `docker compose up -d --build`. El sitio queda en http://localhost:3000 y la base de datos PostgreSQL en el puerto 5432, con las 13 tablas y sus datos iniciales.
- **Aplicación de escritorio:** en Windows, con `Iniciar_CorePulse.bat` (pasos abajo). No se ejecuta en Docker porque es una aplicación de Windows con interfaz gráfica que lee los sensores del equipo.

---

## 🚀 Probarlo en 2 pasos

```bash
# 1️⃣ Entrá a la carpeta de la versión actual
cd "FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237"

# 2️⃣ Doble clic o desde la terminal
Iniciar_CorePulse.bat
```

> ☕ La primera vez tarda un poco: prepara su propio entorno de Python e instala lo que necesita.
> Requisitos: **Windows 10/11 de 64 bits** y **Python 3.12+**.
> La versión instalada se ve en `core/runtime.py` (`VERSION = "237"`). Los informes se guardan en `%LOCALAPPDATA%\CorePulse\reportes`.

---

## 🛠️ Guía técnica

> 🧭 Para quien va a meter mano al código. Si solo querés usar la app, con lo de arriba alcanza.

<p>
  <img src="https://img.shields.io/badge/Python-~25.700_l%C3%ADneas-3776AB?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/QML-~11.100_l%C3%ADneas-41CD52?logo=qt&logoColor=white">
  <img src="https://img.shields.io/badge/pruebas_Python-558-brightgreen?logo=pytest&logoColor=white">
  <img src="https://img.shields.io/badge/pruebas_Worker-61-brightgreen?logo=nodedotjs&logoColor=white">
  <img src="https://img.shields.io/badge/historial-237_versiones_REBUILD-orange">
</p>

### 🗺️ El mapa del tesoro (arquitectura)

```mermaid
flowchart LR
    UI["🎨 ui/*.qml<br/>33 componentes"] --> C["🎛️ main.py<br/>controladores Qt"]
    C --> CORE["🧠 core/<br/>monitoring · health · maintenance<br/>tweaks · benchmark · ai · cuenta"]
    CORE --> WIN["🪟 Windows<br/>psutil · HardwareMonitor · PowerShell/CIM<br/>ETW/PresentMon · DirectX 11 · powercfg"]
    CORE --> DB[("💾 %LOCALAPPDATA%\\CorePulse<br/>SQLite · JSON/JSONL · DPAPI")]
    CORE -- "🔐 solo con permiso" --> AI["☁️ ai.corepulse.cl<br/>Cloudflare Worker"]
    AI --> KB["📚 knowledge.mjs<br/>RAG curado"]
    AI --> LLM["🤖 GPT-OSS 120B<br/>vía Groq"]
```

**Tres capas, una regla:** la interfaz nunca habla con Windows directo. Todo pasa por `core/`,
y lo pesado (WMI, sensores, NVIDIA-SMI) corre en hilos o procesos aparte para que la UI no se congele 🧊.

<details>
<summary>📂 <b>¿Qué hay en cada carpeta?</b> (dentro de <code>FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237/</code>)</summary>

<br>

| Carpeta | Contenido |
|---|---|
| `ui/` | Pantallas QML. `GlassPanel.qml` es el material Liquid Glass 🫧 que usan todas las tarjetas |
| `core/monitoring/` | Telemetría en vivo (CPU, GPU multivendedor, RAM, disco) |
| `core/health/` | Salud, diagnóstico, PDF, FPS, Game Boost, tendencias, almacenamiento |
| `core/maintenance/` | Limpieza, red, drivers, inicio de Windows, Speedtest, test de audio |
| `core/tweaks/` | Motor de tweaks reversibles 🔄 |
| `core/ai.py` | Cliente de CorePulse AI Cloud |
| `core/benchmark_gpu.py` | El benchmark DirectX 11 de la ciudad de neón 🏙️ |
| `cloud/corepulse-ai/` | El Worker de Cloudflare: API, RAG y control de cuotas |
| `tests/` | Suite pytest de la app y del cliente cloud |
| `versiones/HISTORIAL.md` | La bitácora de cada versión 📜 |

</details>

### 💾 Dónde guarda las cosas

Todo vive en `%LOCALAPPDATA%\CorePulse`:

| Archivo | Tipo | Para qué |
|---|---|---|
| `monitoring_history.sqlite3` → `samples` | 🗃️ SQLite | Muestras cada 30 s, retención de 90 días |
| `monitoring_history.sqlite3` → `windows_sessions` | 🗃️ SQLite | Un registro por arranque de Windows |
| `monitoring_history.sqlite3` → `alert_events` | 🗃️ SQLite | Historial de alertas con su fuente |
| `tweaks_originales.json` | 📄 JSON | Cómo estaba Windows antes de cada tweak ↩️ |
| `benchmark_historial.jsonl` | 📄 JSONL | Hasta 500 sesiones de benchmark |
| `cuenta.dat` | 🔒 DPAPI | Token de la cuenta, cifrado por Windows |
| `reportes\` | 📄 PDF | Informes de diagnóstico y de benchmark |

### 🏃 Ejecutar y probar

```bash
cd "FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237"

# ▶️ Arrancar (prepara el entorno aislado la primera vez)
Iniciar_CorePulse.bat

# 🧪 Correr las pruebas sin dejar __pycache__
python -B -m pytest -p no:cacheprovider -q tests
```

> 🧪 **Plan de pruebas Fase 3:** 558 pruebas en la REBUILD 220: 556 aprobadas, 0 fallidas y 2 omitidas (necesitan una biblioteca de sensores que Smart App Control bloquea en el equipo de prueba). En la Fase 2 eran 434 aprobadas de 517. Casos, criterios y análisis de los fallos en [`Plan_de_Pruebas.md`](FASE%203/Evidencias%20Proyecto/Evidencias%20de%20documentaci%C3%B3n/Plan_de_Pruebas.md).

**Dependencias** (se instalan solas): `PySide6` · `psutil` · `pythonnet` · `HardwareMonitor`

---

## ☁️ CorePulse AI Cloud

El servidor de la IA vive en `FASE 3/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse_REBUILD_237/cloud/corepulse-ai/`: un **Cloudflare Worker** (`corepulse-ai-cloud`) publicado en **`https://ai.corepulse.cl`**. La app lo usa por defecto: el usuario no configura URL ni claves.

| Pieza | Detalle |
|---|---|
| 🧠 Modelo | GPT-OSS 120B vía **Groq** (`openai/gpt-oss-120b`). La clave del proveedor vive **solo** en Cloudflare como secreto |
| 📚 Conocimiento | RAG léxico sobre fichas oficiales curadas (Microsoft, Intel, AMD, NVIDIA) en `src/knowledge.mjs`, versión `corepulse-kb-v3`. Sin búsqueda web ni índice vectorial |
| 🔌 Rutas | `GET /v1/health` (solo confirma que responde) · `GET /v1/status` · `POST /v1/chat` · `POST /v1/analyze` (reglas propias, no gasta Groq) |
| 🚦 Límites | 8 consultas por minuto por usuario · **20** consultas generativas diarias por cuenta · **250** diarias y **3000** mensuales en total (Durable Object SQLite `MODEL_BUDGET`, reinicio en UTC) |

**Cómo responde la IA, paso a paso:**
1. 🔑 Verifica tu cuenta CorePulse contra `corepulse.cl/api/app/yo` (no confía en el `userId` que manda el cliente).
2. 🚦 Aplica el límite de consultas y el presupuesto **antes** de llamar al modelo; si no hay cupo responde `429` sin contactar a Groq.
3. 📚 Busca hasta 3 fichas oficiales relacionadas con tu pregunta (RAG).
4. 📏 Si comparás sesiones, **las reglas propias deciden** si el problema se repite (por ejemplo, CPU ≥ 90 °C durante 3 min). El modelo solo lo explica, y la respuesta trae resumen (`answer`) y dictamen completo (`details`) en una sola llamada.
5. 🔗 Las fuentes salen del catálogo, nunca del modelo.

<details>
<summary>🔐 <b>Privacidad del servidor</b></summary>

<br>

- El Worker no guarda conversaciones, IP ni telemetría en bases de datos; los contadores usan claves hash.
- Hardware: sin permiso se envía `{}`. Con permiso, solo nombres acotados y uso de CPU/GPU/RAM/disco, sin identificadores, rutas ni números de serie.
- Tendencias: un **permiso aparte, apagado por defecto**. Solo viajan contadores, picos y rachas calculados en el equipo; nunca muestras crudas, fechas exactas, nombres ni IDs.
- Nunca se aceptan mensajes de tipo `system` desde el cliente.
- Los límites cuentan **consultas**, no dinero ni tokens: configurar también alertas de gasto en el proveedor.

</details>

### 🚀 Probar y publicar el Worker

Desde PowerShell, con Node.js 22+:

```powershell
cd "FASE 3\Evidencias Proyecto\Evidencias de sistema\Aplicación\CorePulse_REBUILD_237\cloud\corepulse-ai"
npm.cmd install          # 📦 dependencias (Wrangler 4.151.1 fijado)
npm.cmd run verify       # ✅ sintaxis + 61 pruebas (simuladas, no gastan tokens)
npm.cmd audit            # 🔍 revisar antes de publicar; nunca "npm audit fix --force" a ciegas
npx.cmd wrangler whoami  # 👤 si no hay sesión: npx.cmd wrangler login (lo hace el dueño de la cuenta)
npx.cmd wrangler deploy  # 🚀 publicar en ai.corepulse.cl
```

> ⚠️ **No** volver a ejecutar `wrangler secret put`, **no** crear otro Worker, dominio ni Durable Object, y **nunca** subir tokens, claves ni `.dev.vars`.
> El deploy está completo solo cuando muestra `Deployed` junto a `ai.corepulse.cl` y un `Current Version ID`. `/v1/health` no prueba el modelo: la validación real es una pregunta autenticada desde la app.

---

## 🧭 Cómo se trabaja en el proyecto

### 📜 Reglas para crear una versión nueva

```text
📖  Leer completos "Reglas para crear Versiones nuevas.txt" y versiones/HISTORIAL.md
✍️  Agregar la entrada ARRIBA del historial: base · cambios · validación · reversión
🧹  Quitar el código que quedó obsoleto; no llenar el proyecto de .py nuevos
🧪  Correr las pruebas: ninguna versión debería sumar fallos nuevos
📦  Guardar el ZIP de respaldo de la versión anterior (con el TXT de reglas adentro)
```

### 🌳 Trabajo con Git

| ✅ Sí | ❌ No |
|---|---|
| `git pull` antes de subir | `git push --force` sobre `main` 💥 |
| Una rama por integrante (`maxi/corepulse-dev`, ...) | Subir tokens, claves o `.env` |
| Mensajes de commit claros | Subir `__pycache__` o entornos virtuales |

---

## 👥 El equipo (resumen visual)

<table align="center">
  <tr>
    <td align="center" width="200">
      <a href="https://github.com/tomashoytbarri24"><img src="https://github.com/tomashoytbarri24.png" width="90" style="border-radius:50%"><br><b>Tomás Hoyt</b></a><br>
      🏗️ Sistema · 📡 Telemetría · 🤖 IA · 📦 Instalador
    </td>
    <td align="center" width="200">
      <a href="https://github.com/agtttttttttttt"><img src="https://github.com/agtttttttttttt.png" width="90" style="border-radius:50%"><br><b>Agustín Valdés</b></a><br>
      🎮 Juegos · 🎨 Interfaz · 🌐 Web
    </td>
    <td align="center" width="200">
      <a href="https://github.com/maxicpa"><img src="https://github.com/maxicpa.png" width="90" style="border-radius:50%"><br><b>Maximiliano Carrasco</b></a><br>
      🩺 Salud · 🧹 Mantenimiento · ✅ Validación
    </td>
  </tr>
</table>

<p align="center">
  🎓 Proyecto <b>Capstone (PTY4614)</b> · Ingeniería en Informática · <b>Duoc UC</b> Valparaíso · Equipo 14
</p>

<p align="center">🧡 Hecho con mucho café por el equipo 14 · Duoc UC</p>

<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:00d4ff,50:1f6feb,100:0f2027&height=110&section=footer" alt="">
</p>

<br>

<!-- ===================== README DE LA WEB ===================== -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=rect&color=0:38bdf8,100:3ecf8e&height=110&section=header&text=README%20de%20la%20web&fontSize=44&fontColor=0b1220&fontAlignY=55" alt="README de la web">
</p>

<div align="center">

<img src="FASE%202/Evidencias%20Proyecto/Evidencias%20de%20sistema/Aplicaci%C3%B3n/CorePulse-web/docs/intro.gif" alt="Un notebook en 3D: la cámara se acerca a la pantalla y entra en la web de CorePulse" width="720">

# 🌐 CorePulse Web

**La web de CorePulse: precios, descargas, novedades y cuentas de usuario.**

[corepulse.cl](https://corepulse.cl) · [Funciones](https://corepulse.cl/funciones) · [Precios](https://corepulse.cl/precios) · [Descargar](https://corepulse.cl/descargar)

![Next.js 16](https://img.shields.io/badge/Next.js-16-000?logo=nextdotjs)
![React 19](https://img.shields.io/badge/React-19-149eca?logo=react&logoColor=white)
![Tailwind 4](https://img.shields.io/badge/Tailwind-4-38bdf8?logo=tailwindcss&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-DB%20%C2%B7%20Auth%20%C2%B7%20Storage-3ecf8e?logo=supabase&logoColor=white)
![Cloudflare Workers](https://img.shields.io/badge/Cloudflare-Workers-f38020?logo=cloudflare&logoColor=white)

</div>

> 📁 El código de la web está en [`FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse-web/`](FASE%202/Evidencias%20Proyecto/Evidencias%20de%20sistema/Aplicaci%C3%B3n/CorePulse-web). Todas las rutas y comandos de esta parte son relativos a esa carpeta.

**Todo el contenido sale de Supabase**: textos, precios, planes, funciones, novedades, preguntas, legales e imágenes. En el código solo quedan etiquetas de interfaz (botones, menús). ¿Quieres cambiar un precio? Se edita una fila en Supabase y no hace falta tocar el código.

**Stack:** Next.js 16 (React 19) · Tailwind CSS 4 · Motion + Lenis (animaciones) · Supabase (base de datos, Auth y Storage) · Cloudflare Workers con OpenNext (hosting) en `https://corepulse.cl`.

### ⚡ CorePulse Web en 30 segundos

```mermaid
flowchart LR
    TU["🧑‍💻 Tú<br/>Table Editor"] -->|editas una fila| DB[("Supabase<br/>tablas + Storage")]
    DB -->|lectura| CF["☁️ Cloudflare Worker<br/>Next.js + OpenNext"]
    CF <-->|"caché 60 s<br/>respaldo 7 días"| CACHE[("Caché de<br/>Cloudflare")]
    CF -->|página| WEB["🌐 corepulse.cl"]
    APP["🖥️ App de escritorio"] -->|"/api/app/*"| CF
    CF -->|"cuentas y planes"| DB
```

Si Supabase se cae, la web sigue funcionando con la última copia guardada.

#### Así inicia sesión la app de escritorio (sin pedir la contraseña)

```mermaid
sequenceDiagram
    autonumber
    participant App as 🖥️ App
    participant Nav as 🌐 Navegador
    participant Web as ☁️ corepulse.cl
    App->>App: genera verificador secreto<br/>y escucha en 127.0.0.1
    App->>Nav: abre /app/conectar?reto=SHA-256(verificador)
    Nav->>Web: el usuario inicia sesión y pulsa «Autorizar este equipo»
    Web-->>App: redirige a 127.0.0.1/callback con un código (2 min)
    App->>Web: POST /api/app/token (código + verificador)
    Web-->>App: token de equipo 🎟️
    App->>Web: GET /api/app/yo
    Web-->>App: nombre, email y plan
```

### 🚀 Puesta en marcha

<details>
<summary><b>1. Supabase</b> · base de datos, cuentas e imágenes</summary>

1. **SQL Editor** → ejecuta en orden los archivos de `supabase/migrations/`:
   1. `…_contenido.sql`: tablas del contenido, seguridad (RLS) y bucket `capturas`.
   2. `…_datos_iniciales.sql`: el contenido actual de la web (se puede repetir sin duplicar).
   3. `…_cuentas.sql`: perfiles de usuario con su plan.
   4. `…_precios_clp_y_limite_free.sql`: precios en pesos chilenos y plan Free con 2 usos por función.
   5. `…_app_escritorio.sql`: inicio de sesión de la app de escritorio.
   6. `…_caducidad_tokens_app.sql`: los tokens de la app caducan (30 días sin uso o 180 días desde que se conectó el equipo).
   7. `…_administradores.sql`: cuentas admin que pueden cambiar los precios desde `/cuenta/admin`.
   8. `…_gestionar_admins.sql`: los admins dan o quitan admin a otras cuentas por email.
   9. `…_capturas_windows.sql`: usa las capturas sacadas en Windows (con todas las métricas visibles).
   10. `…_novedades_github.sql`: vacía Novedades y la prepara para recibir las versiones desde GitHub.
2. **Authentication → URL Configuration:**
   - *Site URL:* `https://corepulse.cl`.
   - *Redirect URLs:* añade `https://corepulse.cl/auth/callback` y `http://localhost:3000/auth/callback`.
3. **Authentication → Sign In / Providers → Email:** deja activado *Confirm email*.
4. Copia `.env.example` como `.env.local` y rellena las claves (**Project Settings → API Keys**).
5. Sube las imágenes al Storage:
   ```bash
   npm run subir-capturas
   ```

</details>

<details>
<summary><b>2. Cloudflare Workers</b> · hosting en corepulse.cl</summary>

1. **Workers & Pages → Create → Import a repository** → elige el repositorio (Workers Builds) e indica como *Root directory* la carpeta `FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse-web`. Usa la configuración por defecto: `npm run build` compila con OpenNext y `wrangler.jsonc` define el Worker y los dominios `corepulse.cl` y `www.corepulse.cl`.
2. Las variables públicas de compilación (`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_SITE_URL`) están en `.env.production`. Si prefieres definirlas en Cloudflare, ponlas en **Settings → Build → Variables** y en **Settings → Variables and Secrets**.
3. Cada `git push` a la rama configurada en Workers Builds vuelve a publicar. A mano: `npm run deploy`.

> [!WARNING]
> Las variables `NEXT_PUBLIC_*` se incrustan al compilar: si las cambias, lanza una nueva compilación.
> **Nunca** pongas `SUPABASE_SECRET_KEY` en Cloudflare: solo se usa en tu equipo para subir imágenes.

</details>

### ✏️ Editar el contenido

Todo se edita en **Supabase → Table Editor**. La web se actualiza sola en un máximo de **60 segundos**: las lecturas de Supabase se guardan un minuto en la caché de Cloudflare (`src/lib/supabase/cache.ts`). Si Supabase falla, la web sigue mostrando la última copia guardada (hasta 7 días). En local (`npm run dev`) no hay caché y los cambios se ven al instante.

<details>
<summary><b>¿Qué tabla cambia qué?</b></summary>

| Tabla | Qué controla |
|---|---|
| `ajustes` | Textos por página en JSON: `sitio` (nombre, versión, enlace de descarga, email de soporte), `inicio`, `funciones`, `precios`, `descargar`, `novedades` |
| `planes` | Planes Free/Pro: nombre, precios mensual y anual, botón. `moneda` con código ISO (`CLP`, `USD`…) usa el formato oficial (`$4.990`) |
| `plan_caracteristicas` | Filas de la comparativa (`true`, `false` o un texto como `"2 usos"`) |
| `preguntas` | Preguntas frecuentes (sección `precios`) |
| `funciones` | Módulos de la página Funciones; `en_portada` los muestra en la sección fija del inicio |
| `destacados` | Tarjetas del inicio (icono: `gamepad`, `thermo`, `wrench`, `bolt`, `lock`) |
| `cifras` | Contadores animados del inicio |
| `temas` | Galería horizontal de temas |
| `versiones` | Página Novedades. Se llena sola desde los Releases de GitHub (ver «Novedades desde GitHub» más abajo); también se pueden añadir filas a mano |
| `documentos_legales` | Términos, privacidad y reembolsos (crear una fila nueva publica `/legal/<slug>`) |
| `perfiles` | Usuarios registrados y su plan (`free`/`pro`) |

Las imágenes van en **Storage → capturas**; en las tablas se escribe solo el nombre del archivo (`summary.jpg`).

</details>

<details>
<summary><b>📸 Cambiar capturas</b></summary>

1. Saca las capturas nuevas de la app (mejor en Windows, con la ventana en proporción ~16:9.5, como 1800×1068) y ponlas en `contenido/capturas-nuevas/` con el nombre de la que reemplazan, en cualquier formato: `summary.png`, `health.png`, `tweaks.png`, `cleanup.png`, `themes.png`, `tema_aurora.png`, `tema_violet.png`, `tema_ember.png`, `tema_sakura.png`, `tema_cyber.png`. Puedes cambiar solo algunas.
2. `npm run actualizar-capturas -- --prueba` las deja preparadas en `contenido/capturas/` para revisarlas (1800×1068, WebP).
3. `npm run actualizar-capturas` las prepara, las sube a Supabase y cambia las tablas (`funciones`, `temas`, `ajustes`). Necesita `SUPABASE_SECRET_KEY` en `.env.local`.
4. Haz commit de `contenido/capturas/` para que el repositorio quede igual que la web.

Cada subida usa un nombre nuevo (`summary-20261015-1830.webp`): las imágenes llevan 7 días de caché y con el mismo nombre los navegadores seguirían mostrando la vieja. La captura usada como vista previa en redes (`ajustes.sitio.imagenSocial`) se genera además en JPEG de 1200×630.

</details>

### 📰 Novedades desde GitHub

Cuando publicas un **Release** en el repositorio del programa, una GitHub Action lo guarda en la tabla `versiones` y aparece en [`/novedades`](https://corepulse.cl/novedades) en menos de un minuto. Si editas o borras el Release, la web también se actualiza.

<details>
<summary><b>Conectarlo (una sola vez) y cómo escribir el Release</b></summary>

1. Ejecuta la migración `…_novedades_github.sql` en Supabase.
2. En Supabase, **Project Settings → API Keys → Secret keys → New secret key**, llámala `github-novedades`. Úsala solo para esto: si algún día se filtra, la borras sin afectar al resto.
3. En el repositorio **del programa**, **Settings → Secrets and variables → Actions → New repository secret**:
   - `SUPABASE_URL`: la URL del proyecto (`https://….supabase.co`).
   - `SUPABASE_NOVEDADES_KEY`: la clave del paso 2.
4. Copia [`docs/github/novedades-web.yml`](FASE%202/Evidencias%20Proyecto/Evidencias%20de%20sistema/Aplicaci%C3%B3n/CorePulse-web/docs/github/novedades-web.yml) a `.github/workflows/novedades-web.yml` del programa y haz commit.

| En GitHub | En la web |
|---|---|
| Etiqueta (tag), sin espacios, p. ej. `REBUILD-210` | La versión: los guiones se ven como espacios («REBUILD 210») |
| Nombre del Release | El título |
| Primer párrafo del texto | La explicación corta |
| Cada línea que empieza por `- ` | Un cambio de la lista |

```markdown
La limpieza de RAM ahora tarda la mitad y hay un tema nuevo.

- Limpieza de RAM en un clic desde la bandeja.
- Nuevo tema Ocean.
```

Los borradores y las *pre-release* no se publican. El enlace «Ver en GitHub» solo aparece si el repositorio del programa es público.

**Detalles técnicos:**
- Cada Release se guarda en la tabla `versiones` con su `github_id`. Al editar el Release se actualiza la misma fila (`on_conflict=github_id`) y al borrarlo se borra la fila.
- Columnas: `version` (tag, con `-` y `_` cambiados por espacios), `titulo` (nombre), `resumen` (texto que no es lista ni título, máx. 600 caracteres), `cambios` (líneas `- `, `* ` o `+ `), `enlace` (vacío si el repositorio es privado), `publicado` (fecha del Release), `origen = 'github'`.
- La web lee Supabase con la caché de 60 segundos, por eso tarda hasta un minuto en verse.
- La clave vive solo en los Secrets de GitHub, nunca en Cloudflare.

</details>

### 👤 Cuentas

- `/registro`, `/login`, `/recuperar`, `/cuenta`, `/cuenta/contrasena`, `/logout` (las mismas rutas que abre el menú de la app).
- Contraseña mínima de 8 caracteres y confirmación por email.
- El **plan** solo lo cambia el servidor o tú desde el panel: la seguridad de la base de datos impide que un usuario se lo cambie.
- **Admin:** en el SQL Editor, `update public.perfiles set es_admin = true where id = (select id from auth.users where email = 'tu@email.com');`. Hace falta solo para el primer admin: desde `/cuenta/admin` cualquier admin cambia los precios (solo los precios; el resto de la tabla `planes` se sigue editando en Supabase) y da o quita admin a otras cuentas por email. Nadie puede quitarse el admin a sí mismo.

<details>
<summary><b>🖥️ Inicio de sesión desde la app de escritorio, paso a paso</b></summary>

La app nunca pide la contraseña: abre `/app/conectar` en el navegador y la web la devuelve a la app.

1. La app genera un verificador secreto, abre `/app/conectar?puerto=…&estado=…&reto=…` (reto = SHA-256 del verificador) y escucha solo en `127.0.0.1`.
2. El usuario inicia sesión (si hace falta) y pulsa **Autorizar este equipo** → la web crea un código de un solo uso (2 min) y redirige a `http://127.0.0.1:<puerto>/callback`.
3. La app canjea código + verificador en `POST /api/app/token` y recibe un token de equipo.
4. Con ese token: `GET /api/app/yo` (nombre, email, plan) y `POST /api/app/salir` (cerrar sesión).
5. El token caduca tras **30 días sin usarse** o a los **180 días** de conectar el equipo. Entonces `GET /api/app/yo` responde `401` y la app debe volver al paso 1.
6. Límite por IP (Rate Limiting de Cloudflare, en `wrangler.jsonc`): 10 canjes por minuto en `/api/app/token` y 60 peticiones por minuto en `/api/app/yo` y `/api/app/salir`. Al pasarse, la API responde `429` con `Retry-After: 60`.

En la base solo hay huellas SHA-256 de códigos y tokens (tablas `codigos_app` y `sesiones_app`, migración `…_app_escritorio.sql`). Cada usuario ve y desconecta sus equipos en **Mi cuenta**.

</details>

### 🛠️ Comandos

<details>
<summary><b>Ver todos</b></summary>

```bash
cd "FASE 2/Evidencias Proyecto/Evidencias de sistema/Aplicación/CorePulse-web"
npm run dev             # desarrollo en http://localhost:3000 (necesita .env.local)
npm run build           # compilación de producción (OpenNext para Cloudflare)
npm run preview         # compila y prueba en local con el entorno de Workers
npm run deploy          # compila y publica en Cloudflare
npm run lint
npm run subir-capturas  # sube contenido/capturas a Supabase Storage
npm run actualizar-capturas  # cambia capturas: prepara, sube y actualiza las tablas (ver «Cambiar capturas»)
```

</details>
