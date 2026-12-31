<!-- =============================================================================
HYDRA-UMC-VISION-NODE - Integration parent of the Vision AI Node family
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-VISION-NODE banner" width="100%">
</p>

# 👁️ HYDRA-UMC-VISION-NODE

<p align="center"><a href="README.md">🇺🇸 English</a> | 🇪🇸 <b>Español</b> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 🧠 Nodo de IA de Borde para Percepción de Alta Velocidad (Hailo-8 + Raspberry Pi CM5)

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Hardware-CM5%20%2B%20Hailo--8-orange.svg" alt="Hardware">
  <img src="https://img.shields.io/badge/Performance-26%20TOPS-green.svg" alt="Performance">
  <img src="https://img.shields.io/badge/Stage-Functional%20v0-yellow.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Tests-727%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.2.7-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-functional-0F6CBD.svg" alt="Maturity">
</p>

---

> **Estado de seguridad física y de ciberseguridad:** este ecosistema no es un sistema de seguridad certificado. Todavía no existe una ruta de E-STOP por hardware, ni límites ni enclavamientos aplicados por el firmware; los comandos de movimiento solo han movido máquinas reales en una impresora 3D y en una máquina de pick and place (no en una CNC ni en un láser), y ninguna parada de aquí es una función de seguridad; las imágenes de firmware se comprueban con CRC-32 y una firma Ed25519, y una compilación de versión rechaza las claves de desarrollo publicadas (los cargadores de URTC detrás del relé ya no usan una clave compartida: la placa principal verifica un registro Ed25519 contra una tabla de claves públicas, y una placa de expansión instala una imagen solo cuando la placa principal le ha confirmado esa imagen exacta); TLS y TLS mutuo son opcionales y están desactivados por defecto; aún no se ha poblado ni probado ninguna placa propia. Lee la [línea base de seguridad](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) y el [modelo de amenazas](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de fiarte de cualquier afirmación de aquí para la seguridad de una persona.

---

## 📋 De un vistazo

| | |
|---|---|
| Versión | `0.2.7` |
| Madurez | Funcional |
| Tests | 727 (`python -m pytest -q tests`) |
| Tecnología | Python / CM5 / Hailo-8 |
| Destino | La Raspberry Pi CM5 de una celda HYDRA-UMC |
| En hardware real | Solo simulado: probado con emuladores, dobles de prueba o simuladores; no consta ninguna ejecución en hardware real para esta versión |

**Ir a:** [Resumen](#-resumen) · [Arquitectura](#-arquitectura) · [Inicio rápido](#-inicio-rápido) · [Pruebas](#-pruebas) · [Estructura del repositorio](#-estructura-del-repositorio) · [Proyectos relacionados](#-proyectos-relacionados)

## 🚦 Estado del proyecto

Cada línea es una parte de este repositorio y la luz dice hasta dónde llega hoy. Se escribe con lo que el repositorio puede demostrar (pruebas, compilaciones, ejecuciones), no con lo previsto.

🟢 Hecho y verificado · 🟡 Funciona, con límites conocidos · 🟠 Hecho a medias o sin verificar · 🔴 Sin hacer o sin funcionar

| Área | Estado | Qué significa aquí |
|---|---|---|
| Software | 🟡 | Funciona para su propósito principal; la comprobación de honestidad de este README lista lo que aún falta |
| Pruebas | 🟢 | 727 pruebas automáticas, ejecutadas en cada cambio |
| Hardware real | 🟠 | Solo simulado: probado con emuladores, dobles de prueba o simuladores; no consta ninguna ejecución en hardware real para esta versión |
| Interfaz y protocolos | 🟡 | Las rutas o los mensajes que ofrece están documentados y probados con un cliente; aún no los han usado todos los clientes |
| Integración | 🟠 | Sus mensajes y rutas se comprueban contra los contratos compartidos del SDK; no ha funcionado junto con el equipo real |
| Seguridad | 🟡 | El control de acceso, los límites de entrada o las firmas están implementados y probados en un ordenador; nadie ajeno al proyecto los ha revisado |
| Despliegue | 🟡 | Instalado como servicio en el banco de pruebas de la CM5 con su instalador y su unidad; se reinicia en cada actualización |
| Operación | 🟡 | Expone /metrics en el formato de texto de Prometheus con un resumen de salud; todavía no está conectado a un panel de supervisión |
| Actualizaciones | 🟡 | Se actualiza con HYDRA-UMC-UPDATER (trenes firmados, copias de seguridad y reversión probadas en un ordenador) |
| Documentación | 🟢 | README en ocho idiomas, comprobado contra el manifiesto en cada cambio |

## 🎯 Resumen

**HYDRA-UMC-VISION-NODE** es el motor de percepción dedicado del ecosistema HYDRA-UMC. Diseñado para ejecutarse en el Raspberry Pi Compute Module 5 junto con un acelerador de IA Hailo-8 M.2, su función prevista es gestionar flujos masivos de video de hasta 8 cámaras USB 3.0 simultáneamente.

Está pensado para actuar como los «reflejos» del sistema: seguimiento de objetos, inspección de defectos y supervisión de seguridad sin sobrecargar al orquestador central (previsto: nada de esto se ejecuta todavía en un Hailo-8 y no se afirma ninguna precisión).

Este proyecto es el **padre de integración** de la familia Vision AI Node: no hace todo ese trabajo él mismo, es el nodo en el que se conectan los 4 hijos especializados de abajo, cada uno con una responsabilidad única:

* 🔑 **Token Bearer opcional:** en loopback la API no necesita token; fuera de loopback se niega a arrancar sin uno (`--token-file` o `HYDRA_UMC_VISION_NODE_TOKEN`). Con un token configurado, toda petición debe enviar `Authorization: Bearer <token>` (comparación en tiempo constante); solo `GET /stats`, la ruta de salud del manifiesto, queda abierta. *(implementado)*
* **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — captura y pre-procesa los flujos de cámara que consume este nodo.
* **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — compila y versiona los modelos `.hef` que este nodo carga en su NPU Hailo-8.
* **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — pretende convertir la percepción de este nodo en detección de intrusión y solicitudes de E-STOP (solo lógica v0; ningún detector la alimenta todavía).
* **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — pretende convertir la percepción de este nodo en correcciones cinemáticas de pose (todavía sin estimación de pose por cámara).

### Puntos Clave

* 🧩 **Chequeo de Disponibilidad de Familia (v0):** el subcomando real `family-status` lee el propio `hydra-umc.project.json` de cada uno de los 4 hijos reales y reporta presencia/versión/madurez/rol - honesto para un padre de integración que todavía no ejecuta ningún runtime Hailo-8 ni pipeline de cámara por sí mismo. Ver "Comprobación de honestidad" abajo.
* 🩺 **Manifiesto de Pipeline, Validación de Frames y Modo Degradado (v0):** un manifiesto real e inspeccionable de la forma del pipeline de percepción de este nodo (qué etapas necesitan cámara, acelerador, o ninguno de los dos), validación real y estructural de corrupción de un buffer de frame crudo, y detección real de modo degradado que sondea honestamente hardware real de cámara/Hailo-8 y reporta exactamente qué etapas pueden correr ahora mismo - via los nuevos subcomandos `pipeline-status` y `validate-frame`.
* 🌐 **API JSON/HTTP (v0):** el subcomando real `serve` expone `family-status`/`pipeline-status`/`validate-frame` como una API HTTP (`GET /family-status`, `GET /pipeline-status`, `POST /validate-frame`, más `GET /stats`) - exactamente las mismas funciones que ejecutan los subcomandos CLI, sobre `http.server` sin dependencias extra. Ver "La API JSON/HTTP" más abajo y [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md).
* 🏷️ **Lectura del código de la placa:** `POST /read-code?width=W&height=H&channels=N` recibe un fotograma en bruto como cuerpo (la misma forma que `/validate-frame`) y devuelve los códigos DataMatrix que hay en él, para el bridge de pick-and-place que compara el código de una placa con la placa de su trabajo. El decodificador es `pylibdmtx`, una dependencia opcional que se importa al primer uso: sin ella la ruta responde `503` y dice qué instalar, y el resto de rutas no se ven afectadas. El texto de un código está acotado (ASCII imprimible, como mucho 256 caracteres, como mucho 16 códigos). Probado con un decodificador simulado; no probado con una etiqueta real. *(implementado)*
* 🚀 **Aceleración por Hardware (previsto):** el diseño apunta a ejecución nativa de modelos HEF en Hailo-8 (26 TOPS) - el toolchain que compila esos modelos es un proyecto aparte ([HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)), no algo que construya este nodo.
* 📷 **Procesamiento Multi-flujo (previsto):** análisis simultáneo de hasta 8 fuentes de cámara de alta resolución, capturadas aguas arriba por [HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER).
* 🎯 **Percepción de Precisión (previsto):** diseñado en torno a arquitecturas de la familia YOLO para detección de componentes industriales.
* 🛡️ **Seguridad Activa (previsto):** mapeo de ocupación en tiempo real que alimenta a [HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES) para detección de intrusiones humanas.
* 🧩 **Por qué existe:** sin un nodo dedicado, el trabajo de percepción sobrecargaría el núcleo de tiempo real STM32H757 dentro de [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC) (que no tiene ciclos libres para ello), o forzaría a enviar cada fotograma por cable a una GPU remota, añadiendo una latencia que el bucle de seguridad no puede permitirse. Ejecutarlo en CM5 + Hailo-8, físicamente junto al robot, mantiene el bucle detectar → corregir → (si hace falta) E-STOP local y rápido.
* 🖼️ **Formato de píxel y paso de fila en las especificaciones de fotograma:** una especificación puede nombrar un formato de píxel (`GRAY`, `RGB`, `BGR`, `RGBA`, `BGRA`, `YUYV`, `NV12`) y un paso de fila; el tamaño esperado los sigue y una combinación imposible se informa como `invalid_spec`. Un vigilante de fotograma congelado marca un sensor que devuelve byte a byte el mismo fotograma (`frozen_frame`).
* 🩺 **`family-status --live` (desactivado por defecto):** además de leer los manifiestos, pregunta una vez a cada hijo que declara un servicio, con un tiempo de espera corto y por loopback salvo que `--host` diga otra cosa, e imprime la latencia y la versión que informa cada uno; falla cuando alguno no responde.
* 🎞️ **`serve --vision-sim FICHERO` (desactivado por defecto, solo simulación):** fuentes de cuadros simuladas (un generador sintético determinista y una carpeta de cuadros raw o PGM/PPM), un registro de modelos con formato, tamaño de entrada, precisión y dispositivo (`cpu` o `hailo`) declarados, y una elección determinista del mejor modelo para los dispositivos que el anfitrión declara en el fichero (no se detecta nada), con la razón de la elección y de cada descarte, más un bucle con un modelo falso que alimenta los percentiles de latencia. Añade `GET /models`, `GET /sources`, `POST /models/select` y `POST /inference/simulate`; sin el interruptor responden 404. No hay inferencia real ni cámara real: una fuente de cámara o RTSP sigue necesitando hardware. Cada ejecución tiene un tiempo máximo real (`limits.maxRunSeconds` del fichero, 10 s por defecto; cero o negativo rechaza el fichero): al pasarse devuelve el resultado parcial marcado `truncated: true` con el motivo, y solo corre una simulación a la vez (`409` para una segunda) mientras las demás rutas siguen respondiendo. El reloj también se lee dentro de cada fotograma, entre trozos de `limits.chunkBytes` (256 KiB por defecto), así que una ejecución se pasa del límite como mucho en un trozo.
* 🧍 **Posiciones de personas para las zonas de seguridad (`loopback.cellPeople`, apagado por defecto, solo simulación):** `GET /cell-people` dice dónde están las personas que ve una cámara cenital, en metros en el sistema de las zonas (contrato `CellPositions`, siempre `"evidence": "simulator"`), o por qué no puede ver: sin imagen o con una vieja, sin calibración o caducada, una marca de referencia que no está donde debe (cámara tapada, a oscuras o movida), una detección que puede ser una persona, una persona cortada por el borde. `python tools/cell_people_sim.py check` prueba la cadena hasta HYDRA-UMC-SAFETY-ZONES. No se ha usado ninguna cámara ni detector de personas reales; no es una función de seguridad certificada y no sustituye a ninguna parada física.
* 🔁 **Cadena de referencia «loopback» (apagada por defecto, sin Hailo):** el bloque `loopback` del fichero de `--vision-sim` activa `POST /loopback/run`, que toma fotogramas de una fuente simulada o del flujo MJPEG de VISION-STREAMER, ejecuta un detector trivial en CPU (umbral de brillo, sin afirmar precisión) y responde por fotograma con un `FrameMeta` y un `DetectionFrame` del contrato de la cadena, este con la identidad del detector. Probado con un streamer y un decodificador falsos; sin cámara real.
* 🧭 **El modelo viene del registro (apagado por defecto):** el bloque `registry` del mismo fichero nombra el servicio DETECTION-HEF, el modelo y la arquitectura de destino (`HAILO8` y `hailo8` son el mismo chip). Al arrancar y con `POST /models/resolve` el nodo consulta `GET /registry/load` y `GET /pipeline-status` solo llega a `full` cuando el registro dice que el modelo está listo; un modelo ausente, una suma de comprobación errónea, otro chip o un registro que no responde lo dejan en `degraded_model_not_ready`.
* 🩺 **Un `GET /health` uniforme, cerrado por defecto:** `serve --health-open` (o `HYDRA_UMC_VISION_NODE_HEALTH_OPEN=1`) hace que el servicio responda a `GET /health` con `{"status": "ok", "service": ..., "version": ...}`, el mismo cuerpo en todos los servicios de la familia; sin el interruptor la ruta responde `404` como una ruta que no existe. Quien no esté en loopback debe presentar el token bearer del servicio, y el cuerpo no contiene rutas, configuración ni secretos.
* 🪪 **La identidad de HYDRA-UMC-SERVER, desactivada por defecto:** `serve --identity-key-file FICHERO` (o `HYDRA_UMC_VISION_NODE_IDENTITY_KEY_FILE=FICHERO`) hace que el servicio acepte el token firmado que el servidor emite al iniciar sesión, junto a su propio token: un visor puede leer pero no cambiar, y una petición sin credencial se rechaza incluso en loopback. Sin el interruptor no cambia nada.

**Comprobación de honestidad - qué funciona hoy de verdad:** la invocación sin argumentos sigue imprimiendo identidad/versión/rol, pero ahora existe un subcomando real `family-status [--workspace RUTA]`: lee los manifiestos reales propios de `HYDRA-UMC-VISION-STREAMER`/`HYDRA-UMC-DETECTION-HEF`/`HYDRA-UMC-SAFETY-ZONES`/`HYDRA-UMC-VISUAL-SERVOING-API` desde un checkout local y reporta con honestidad lo que encuentra. Nada del runtime Hailo-8, la API gRPC de control ni la supervisión real de hijos existe todavía - son la razón de ser de este proyecto, no algo que haga hoy. Ver [`CHANGELOG.md`](CHANGELOG.md) para lo que se ha entregado exactamente hasta ahora, y la sección "Estado Actual y Próximos Pasos" más abajo para lo que sigue abierto.

**Límites de la API:** `POST /validate-frame` rechaza fotogramas mayores de 8192x8192x4 o 64 MiB (y tamaños no positivos) antes de leer el cuerpo, y `?workspace=` solo puede apuntar dentro del workspace con el que se arrancó el servidor. En un contenedor el workspace sale de `HYDRA_UMC_WORKSPACE` (monta los repos hermanos en solo lectura en `/workspace`, como hace `docker-compose.yml`). La unidad systemd conserva el `/dev` real para que funcionen las sondas de cámara y acelerador, y limita los dispositivos con `DevicePolicy=closed` en lugar de `PrivateDevices`.

## 🧩 Papel en HYDRA-UMC

**HYDRA-UMC-VISION-NODE** es el padre de integración de la familia Vision AI Node. No ejecuta la cámara, el acelerador ni la detección: comprueba que sus cuatro hijos están presentes y listos, describe la cadena de percepción etapa por etapa, valida fotogramas en bruto de la cámara y lee códigos DataMatrix.

> **Plataforma:** donde este README dice CM5, se refiere al banco piloto que funciona hoy; la plataforma objetivo de HYDRA-UMC es una NVIDIA Jetson Orin NX de 16 GB, un diseño que no se ha construido ni probado.

## 🏛️ Arquitectura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-VISION-NODE architecture" width="100%">
</p>

<details>
<summary>Versión en texto del diagrama (Mermaid)</summary>

```mermaid
flowchart TB
    CAM["8x Cámaras USB 3.0"] --> STREAMER["HYDRA-VISION-STREAMER<br/>(Pipeline GStreamer)"]
    STREAMER --> NPU["NPU Hailo-8<br/>(Ejecución de Modelos HEF)"]
    NPU --> DETECT["Detección y Segmentación"]
    DETECT --> API["VISUAL-SERVOING-API"]
    API --> CORE["HYDRA-UMC Core (STM32H757)"]
    DETECT --> SAFETY["SAFETY-ZONES (E-STOP)"]
```

</details>

### FLUJO DE SISTEMA PREVISTO

El diagrama de abajo es el flujo de datos objetivo hacia el que se construye este esqueleto - documenta la decisión de arquitectura, no un pipeline que funcione hoy.

### INFORMACIÓN TÉCNICA AVANZADA

### Por qué este proyecto es el padre de integración (y qué significa en la práctica)

De los 5 proyectos de la familia Vision AI Node, este es el único que:

* Lleva una carpeta **`os/`** — la configuración de la imagen de sistema HydraOS compartida para el host CM5. Los 4 hijos corren como procesos/contenedores *sobre* esa única imagen de sistema compartida; no hay razón para que cada uno lleve su propia copia.
* Lleva una carpeta **`models/`** — los modelos `.hef` compilados realmente cargados en la NPU Hailo-8 en tiempo de ejecución. [HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF) es donde esos modelos se *compilan y versionan*; este nodo es donde vive la *copia servida en ejecución*, porque es el proceso dueño del handle del dispositivo Hailo-8.
* Lleva **`docker-compose.yml`** — ver abajo.

Ninguno de los 5 proyectos lleva carpeta `hardware/` ni `firmware/`: CM5 + Hailo-8 es hardware ya existente sin placa propia que diseñar, a diferencia (por ejemplo) de las placas STM32H757/STM32G474 a medida dentro de [HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC).

### `docker-compose.yml`: el mapa de integración, construido con los Dockerfile de los hijos (construido y arrancado en CI)

`docker-compose.yml` en la raíz del proyecto define el propio servicio de este nodo más los 4 hijos, conectados con los devices/volumes/ports que se espera que cada uno necesite (el nodo de dispositivo Hailo-8, los devices V4L2 por cámara, los puertos gRPC hacia el core HYDRA-UMC). Está muy comentado explicando *por qué* está cada pieza. Los 4 hijos tienen ya su propio `Dockerfile` y el stack se construye a partir de ellos, y un trabajo de CI clona los 4 hijos, construye las 5 imágenes y arranca el nodo, y luego sondea `/stats` (necesita `HYDRA_UMC_VISION_NODE_TOKEN` porque el nodo escucha en todas las direcciones dentro del contenedor). **Nunca se ha ejecutado en una CM5 con el Hailo-8 y las cámaras reales**: los mapeos de dispositivos se comprobaron a mano contra las unidades systemd reales de la CM5. Existe para que la forma de la integración quede decidida y documentada una sola vez en vez de improvisada por separado por cada hijo.

### Decisiones de diseño ya tomadas en este esqueleto

* **La versión se lee de los metadatos del paquete instalado, no está fija en el código.** `main.py` llama a `importlib.metadata.version("hydra-umc-vision-node")` en vez de mantener una segunda cadena `__version__` en algún lugar del paquete. Esto significa que `bump_version.py` solo tiene un lugar que editar (`pyproject.toml`), y la versión impresa nunca puede desincronizarse silenciosamente de ella.
* **El bump cuentakilómetros solo toca `PATCH`/`MINOR` automáticamente.** `bump_version.py` incrementa `PATCH` en cada bump, con acarreo a `MINOR` al pasar de 9, y de `MINOR` a `MAJOR` al pasar de 9 - pero nunca incrementa `MAJOR` por sí mismo. `MAJOR` es una decisión humana y semántica deliberada (un hito real de arquitectura), no algo que un script de build deba decidir solo. Es la misma convención ya usada en el resto del ecosistema (ver `HYDRA-UMC-EDITOR-URDF/bump_version.py` y `HYDRA-UMC-SUITE/bump_version.py`).
* **gRPC/Protobuf, no REST, para la API de control prevista** (ver badge arriba) - elegido porque el bucle percepción → corrección → firmware en el que vive este nodo es sensible a la latencia y habla con otros servicios Python/embebidos dentro de la misma LAN, donde el framing binario y el soporte de streaming de gRPC encajan mejor que JSON sobre HTTP. Todavía no implementado; documentado aquí para que la dirección quede clara antes de que llegue el código.
* **`family-status` lee el manifiesto propio de cada hijo en vez de una lista mantenida a mano.** `hydra-umc.project.json` ya es la única fuente de verdad en la que confían el dashboard/updater del ecosistema - una segunda lista aquí se desincronizaría en cuanto la madurez real de un hijo cambiara y nadie recordara actualizarla.
* **Un checkout hermano ausente es un "no encontrado" real y honesto, en vez de un crash.** Un padre de integración genuinamente no puede saber si un desarrollador tiene los 4 hijos clonados localmente - `manifest.py` devuelve `None` ante cualquier fallo real (repo ausente, fichero ausente, JSON malformado) para que `family-status` pueda reportarlo con claridad en vez de lanzar una excepción.
* **Por qué la detección de modo degradado se divide en un sondeo y una función de decisión pura.** `camera_available()`/`accelerator_available()` de `hardware.py` son las únicas partes que tocan hardware real (un device node de Linux); `determine_mode()`/`active_stages()` reciben booleanos planos y contienen la lógica de decisión real. Esa división es lo que permite probar cada combinación real de hardware (completo, sin cámara, sin acelerador, sin hardware) de forma directa y determinista, sin mockear un sistema de archivos ni necesitar hardware CM5+Hailo-8 real para probar que la lógica es correcta.
* **Por qué la validación de frames solo revisa estructura, no contenido de píxeles.** Detectar un buffer truncado/sobredimensionado o uno sospechosamente uniforme (un sensor congelado, una captura en blanco) es validación real, útil e independiente de hardware que no necesita ninguna imagen de referencia ni cámara para probarse con honestidad. Decidir si el CONTENIDO real de un frame se ve mal (desenfoque, exposición, una métrica real de calidad de visión) es un problema fundamentalmente distinto y mucho más difícil que necesitaría frames reales capturados para calibrarse - explícitamente fuera de alcance para esta v0.

## 🖼️ Capturas de pantalla

Capturadas en un banco de pruebas con datos de ejemplo inventados y sin ninguna instalación real detrás.

<p align="center">
  <img src="images/screenshots/family.png" alt="Estado de la familia" width="100%">
</p>

<p align="center"><em>`family-status` lee los cuatro servicios del nodo e informa de su versión y madurez.</em></p>

## 🚀 Inicio rápido

Requiere Python 3.10 o superior.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh family-status
./run.sh pipeline-status
./run.sh validate-frame frame.raw --width 640 --height 480
./run.sh serve --port 8105
```

## 🧪 Pruebas

727 pruebas automáticas se ejecutan con `python -m pytest -q tests`. No necesitan hardware ni nada fuera de esta máquina.

El CI ejecuta `HYDRA_UMC_CI=1 python tools/ci_validate.py`, que comprueba el manifiesto, los documentos, los ocho README y las imágenes.

## 🏗️ Compilación y publicación

### Requisitos previos

* **Python 3.10 o superior** en el `PATH` (se comprueba vía `python3`/`python` - los scripts prueban ambos).
* No hace falta ningún SDK de Hailo a nivel de sistema, GStreamer ni otra dependencia nativa todavía - **cero dependencias de terceros en tiempo de ejecución** (`dependencies = []` en `pyproject.toml`); `pytest` es un extra solo de desarrollo usado exclusivamente para la suite de tests real. Se irán añadiendo a medida que llegue la lógica real correspondiente.
* Espacio en disco suficiente para un entorno virtual local (creado en `.venv/`, unas pocas decenas de MB en esta etapa).

### Paso a paso - qué hace cada comando de verdad

```bash
# Linux / macOS
./build.sh
```

1. **Lectura de la versión** - lee e imprime la versión del proyecto; compilar nunca la cambia (solo `python tools/hydra_project_tool.py bump` la sube).
2. **Entorno virtual** — crea `.venv/` si no existe ya (seguro re-ejecutar; un `.venv/` existente se reutiliza, no se recrea).
3. **Instalación editable (con extras dev)** — `pip install -e ".[dev]"` instala este paquete en `.venv` en modo "editable", así que los cambios de código bajo `src/` tienen efecto inmediato sin reinstalar, instala `pytest`, y registra el entry point de consola `hydra-umc-vision-node` que usa `run.sh`.
4. **Compile-check** — `python -m compileall -q src` compila a bytecode cada archivo `.py` bajo `src/`, detectando errores de sintaxis en todo el paquete incluso en archivos que `main.py` nunca importa realmente.
5. **Suite de tests real** — `pytest tests/` ejecuta los 727 tests.

El script usa `set -euo pipefail` y se detiene en el primer paso que falle, imprimiendo `Build complete.` (`build.sh`) / `== Build OK ==` (`build.bat`) solo si todos los pasos tuvieron éxito.

```bash
./run.sh
```

Localiza el intérprete de Python dentro de `.venv` (soporta tanto el layout POSIX `.venv/bin/python` como el de Windows `.venv/Scripts/python.exe`, porque este repo se desarrolla multiplataforma) y ejecuta `python -m hydra_umc_vision_node.main`, reenviando cualquier argumento.

La invocación sin argumentos imprime nombre + versión + rol:

```text
HYDRA-UMC-VISION-NODE v0.2.7
High-speed perception edge AI node (Hailo-8 + CM5) - integration parent of Vision-Streamer, Detection-HEF, Safety-Zones and Visual-Servoing-API.
```

El subcomando real `family-status` comprueba el checkout local real:

```bash
./run.sh family-status
./run.sh family-status --workspace /ruta/a/otro/checkout

# Windows
run.bat family-status
```

Por defecto usa el propio directorio padre de este repositorio - la disposición real de checkout-hermano que ya usa este ecosistema. Sale con `1` si falta algún hijo real.

El subcomando real `pipeline-status` sondea hardware real y reporta el resultado real y honesto:

```bash
./run.sh pipeline-status
```
```json
{
  "manifest": { "version": "0.1.0", "stages": [ "..." ] },
  "cameraPresent": false,
  "acceleratorPresent": false,
  "mode": "degraded_no_hardware",
  "runnableStages": ["preprocess", "postprocess", "publish"],
  "skippedStages": ["capture", "inference"]
}
```

En esta máquina de desarrollo (sin CM5, sin Hailo-8, sin cámara) esa es la respuesta real y honesta - código de salida `1` (cualquier cosa distinta de modo `full`). El subcomando real `validate-frame` revisa un archivo de buffer de frame crudo en busca de corrupción estructural:

```bash
./run.sh validate-frame ruta/al/frame.raw --width 1920 --height 1080
# Frame OK: ruta/al/frame.raw matches 1920x1080x3 (6220800 bytes)

./run.sh validate-frame ruta/al/truncado.raw --width 1920 --height 1080
# Frame INVALID: ruta/al/truncado.raw
#   [size_mismatch] frame buffer is ... bytes, expected 6220800 bytes ... - likely truncated or corrupt
```

```bat
:: Windows - mismos pasos, sintaxis batch
build.bat
run.bat
```

### La API JSON/HTTP

El subcomando real `serve` ejecuta `family-status`/`pipeline-status`/`validate-frame` como una API JSON/HTTP en vez de una llamada CLI puntual - la misma convención que ya usan los demás `api.py` de esta familia, construida sobre `http.server` de la librería estándar (`ThreadingHTTPServer`), sin ninguna dependencia extra en tiempo de ejecución:

```bash
./run.sh serve --addr 127.0.0.1 --port 8094
```

| Ruta | Método | Notas |
|---|---|---|
| `/family-status` | `GET` | Igual que el subcomando `family-status`. El parámetro opcional `?workspace=RUTA` sobreescribe el workspace por defecto del servidor solo para esa petición. |
| `/pipeline-status` | `GET` | Igual que el subcomando `pipeline-status`. |
| `/read-code` | `POST` | Los códigos DataMatrix de un fotograma en bruto enviado como cuerpo, con `?width=W&height=H` y `channels` opcional (por defecto 3) como en `/validate-frame`; responde `{"codes": [...], "count": N}`, o `503` si `pylibdmtx` no está instalada. |
| `/validate-frame` | `POST` | Misma comprobación que el subcomando `validate-frame`, pero los bytes crudos del frame viajan en el cuerpo de la petición en vez de una ruta de archivo local - un cliente remoto no tiene ninguna ruta local en el sistema de archivos de este servidor que pueda pasarle. Requiere los parámetros `?width=W&height=H` (`channels` opcional, por defecto `3`). |
| `/stats` | `GET` | Reporta la ruta del workspace por defecto del servidor. |

Ejemplo de `/validate-frame`, usando el mismo fixture variado de 48 bytes que el recorrido de la CLI de arriba:

```bash
curl -X POST "http://127.0.0.1:8094/validate-frame?width=4&height=4&channels=3" --data-binary @vn_good_frame.raw
# {"valid": true, "expectedBytes": 48, "actualBytes": 48, "issues": []}
```

Cada ruta responde con un cuerpo de error honesto (`{"error": "..."}`) y el código HTTP correspondiente - `400` para parámetros de consulta erróneos o ausentes, `404` para una ruta desconocida - en vez de fallar en silencio. Referencia completa ruta por ruta: [`docs/CLI_REFERENCE.md`](docs/CLI_REFERENCE.md).

### Solución de problemas

* **No se encuentra `python`/`python3`** — instala Python 3.10+ y asegúrate de que está en el `PATH`; `build.sh` usa `python3` y `build.bat` usa `python`.
* **`compileall` falla** — significa que se introdujo un error de sintaxis real bajo `src/`; el script de build sale con código distinto de cero sin crear/actualizar la instalación, a propósito, para que nunca quede un paquete roto marcado como "build correcto".
* **`run.sh`/`run.bat` dice "No `.venv` found"** — hay que ejecutar `build.sh`/`build.bat` al menos una vez antes; `run.sh`/`run.bat` nunca crea el entorno por sí mismo, solo los builds lo hacen.
* **Instalación editable desactualizada tras hacer pull de cambios** — borra `.venv/` y vuelve a ejecutar `build.sh`/`build.bat`; rara vez hace falta, ya que `pip install -e .` normalmente recoge los cambios de código sin reinstalar.

## 📂 Estructura del repositorio

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-VISION-NODE" width="100%">
</p>

<details>
<summary>Versión en texto del árbol</summary>

```text
HYDRA-UMC-VISION-NODE/
├── src/hydra_umc_vision_node/   código fuente
│   ├── __init__.py              Descripción y versión del paquete
│   ├── manifest.py              Lector real y defensivo del manifiesto propio de un hermano
│   ├── family.py                Chequeo real de disponibilidad de familia sobre los 4 hijos reales
│   ├── live.py                  Salud en vivo de los hijos (--live)
│   ├── pipeline.py              Manifiesto real del pipeline de percepción (etapas + necesidades de hardware)
│   ├── pose.py                  Fuente de pose en simulación: una cámara estenopeica sobre una superficie plana da una PoseEstimate por detección
│   ├── frame.py                 Validación real de corrupción de frames, independiente de hardware
│   ├── hardware.py              Sondeos reales de cámara/acelerador + lógica de modo degradado
│   ├── api.py                   Superficie JSON/HTTP plana (http.server de stdlib) sobre los 3 subcomandos reales
│   ├── main.py                  Entry point + `family-status`/`pipeline-status`/`validate-frame`
│   ├── access.py                Token Bearer opcional para la API HTTP (no hace falta en loopback, obligatorio fuera de él)
│   ├── codes.py                 Lee los códigos DataMatrix de un fotograma en bruto (la identidad de una placa en una celda de pick-and-place)
│   └── compat_record.py         Con qué se produjo un conjunto de detecciones (modelo, versión, SHA-256, arquitectura) y si todavía encaja
├── tests/                       Tests reales: manifiesto, family status, pipeline, frame, hardware, api, CLI, pose
├── docs/                        Documentación y referencia de API
├── images/                      Banner y capturas del README
├── systemd/                     unidad de servicio
├── tools/                       herramientas del proyecto y comprobaciones del CI
├── .github/                     flujo de CI y plantillas de incidencias
├── pyproject.toml               Metadatos del paquete, dependencias, versión cuentakilómetros
├── bump_version.py              Incremento de versión tipo cuentakilómetros (solo lo ejecuta el comando `bump` explícito)
├── bump_manifest_version.py     Sincroniza la versión de hydra-umc.project.json con la nativa (--sync)
├── build.sh / build.bat         venv + instalación editable (extras dev) + compile-check + tests
├── run.sh / run.bat             Ejecuta el entry point desde el venv local (reenvía argumentos)
├── docker-compose.yml           Mapa de integración de los 4 hijos (construido en CI)
├── CHANGELOG.md                 Historial versión a versión (esquema cuentakilómetros, sin fechas)
├── Dockerfile                   imagen de contenedor
├── build-test.sh                comprobación de compilación sin cambios
├── hydra-umc.project.json       manifiesto: versión, madurez, familia
└── test.sh                      ejecuta las pruebas
```

</details>

## 🗺️ Hoja de ruta y límites conocidos

**Límites conocidos hoy**

**Qué funciona hoy:** un chequeo real de disponibilidad de familia (`manifest.py`/`family.py`) que lee el manifiesto propio de cada uno de los 4 hijos reales y reporta presencia/versión/madurez/rol, un manifiesto real de pipeline y detección real de modo degradado (`pipeline.py`/`hardware.py`) que sondea honestamente hardware real de cámara/Hailo-8 y reporta exactamente qué etapas del pipeline pueden correr, validación real de corrupción de frames independiente de hardware (`frame.py`), los subcomandos CLI `family-status`/`pipeline-status`/`validate-frame` más un subcomando `serve` que expone los tres como una API JSON/HTTP (`api.py`), 727 tests pasando, y un mapa de integración completamente documentado para los 4 hijos en `docker-compose.yml` (construido con los Dockerfile de los hijos, construido y arrancado en CI) - ver [`CHANGELOG.md`](CHANGELOG.md) para la salida completa real de build/run.

**Qué sigue abierto, sin orden particular y sin calendario comprometido:**

* La inicialización real del runtime Hailo-8 y el bucle de inferencia.
* La API gRPC de control hacia el core HYDRA-UMC.
* Supervisión real de los 4 servicios hijos (hoy `family-status` solo comprueba presencia/madurez, no salud en tiempo de ejecución; `docker-compose.yml` solo documenta la forma prevista).
* Sincronización del pipeline multi-cámara una vez que [HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER) tenga un pipeline de captura real con el que sincronizar.
* Ejecutar `docker-compose.yml` en una CM5 con el Hailo-8 y las cámaras reales (el CI ya construye las 5 imágenes y arranca el nodo, sin dispositivos).

## 🌍 Idiomas

Este README y los documentos del repositorio existen en ocho idiomas: inglés, español, alemán, francés, italiano, japonés, chino y portugués (Portugal). Se escriben a la vez y el CI comprueba que los ocho ficheros tengan las mismas secciones y los mismos enlaces. Este repositorio no tiene pantalla ni catálogo de mensajes propios, así que no hay cadenas de interfaz que traducir.

## 🔗 Proyectos relacionados

Este proyecto es parte del ecosistema de robótica HYDRA-UMC del mismo autor (JuanenRac / Electro Hobby 3D). Vale la pena conocerlo, ya que una petición podría en realidad ser sobre alguno de estos en vez de sobre este repositorio.

**Proyectos Hijos** — cada uno es una etapa específica o un consumidor del propio pipeline de percepción Hailo-8 de este nodo
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro real de modelos compilados con verificación de carga segura por arquitectura Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generador real de pipeline GStreamer + config MediaMTX, con una frontera de integración HailoRT real.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — lógica v0 de invasión de zona, vigencia de calibración y solicitud de E-STOP que toma las posiciones de los objetos de un fichero; ningún detector la alimenta y todavía no hay un E-STOP físico conectado.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — ley de corrección Position-Based Visual Servoing con autorización condicionada al estado de zona; todavía sin estimación de pose por cámara.

**Directamente Relacionados**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — el diseño de la placa madre del brazo robótico: host NVIDIA Jetson Orin NX + STM32H757 de doble núcleo (la CM5 queda como banco piloto), pensado para coordinar hasta 8 brazos herramienta por CAN-OTA/SPI-OTA (firmware en fase temprana; todavía no hay ninguna placa poblada); todavía no existe ningún bucle de percepción/E-STOP entre este nodo y ese firmware.
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — nodo de integración para el pipeline cognitivo Hailo-10 (orquestación de LLM/VLA/voz), construido como la capa semántica directamente sobre la propia salida de percepción de este nodo.

**También Forma Parte del Ecosistema**

*Hardware y Plataforma Base*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — capa de producto reproducible sobre Raspberry Pi OS para el CM5: agente de solo lectura, config/perfiles validados, aprovisionamiento WiFi de primer contacto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — el contrato JSON-Schema compartido y la barrera de software de puerta de trabajos contra la que cada bridge valida sus comandos (no es una función de seguridad certificada).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro declarativo y validador de manifiestos de adaptador para conectores de máquinas externas; extiende la propia idea de contrato del SDK a máquinas externas sin sustituir a los proyectos de pasarela industrial.

*Backend Central y Clientes*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — el backend headless real (REST/WebSocket) con el que habla de verdad cada cliente de control.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — panel de control web con visualización 3D multi-robot en tiempo real.
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro de mando de enjambre de escritorio (PySide6) para varios servidores a la vez, empaquetado como ejecutable independiente.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app nativa de control para Android con inicio de sesión biométrico y un compañero Wear OS emparejado.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app de control para iOS/iPadOS (SwiftUI) con sincronización en tiempo real por WebSocket.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaz táctil nativa para la pantalla táctil DSI de 7" a bordo, embebida en el propio CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creador/editor gráfico de URDF de escritorio que envía los modelos terminados al propio catálogo de STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor de escritorio de modelos STL, que transforma/reemplaza/quita/añade piezas reales en el mismo catálogo de modelos que también edita HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barrera de coordinación para flotas AGV/AMR mediante un publicador MQTT VDA 5050 (probado solo contra una flota emulada).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinador de alto nivel para celdas CNC con acceso a estado/bytes de control GRBL (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barrera de coordinación para droides con patas/humanoides, con un emisor de comandos para Boston Dynamics Spot (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinador de celdas láser que lee 3 señales GPIO de llave/carcasa/enclavamiento (probado solo contra un chip simulado; no puede armar ni disparar un láser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinador de alto nivel seguro para el flujo de placas de pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barrera de coordinación segura para impresoras 3D Moonraker/Klipper, con comandos de trabajo reales y controlados.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinador con un transporte ROS 2 rclpy importado de forma perezosa (todavía no ejecutado contra una instalación de ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barrera de coordinación para UAV equipados con cámara, con un emisor de comandos MAVLink (probado solo contra un emulador).

*Plataforma de Herramientas URTC*
- **[URTC](https://github.com/JuanenRac/URTC)** — firmware para la placa física del Universal Robot Tool Controller, más de 25 perfiles de herramienta por bus CAN.
- **[URTC-FLASHER](https://github.com/JuanenRac/URTC-FLASHER)** — herramienta de escritorio con GUI para flashear placas URTC, CAN-OTA más SWD/JTAG de chip completo.
- **[URTC-TESTER](https://github.com/JuanenRac/URTC-TESTER)** — herramienta de escritorio de diagnóstico CAN-bus en vivo para placas URTC, un panel por perfil de herramienta.
- **[URTC-WEB-STUDIO](https://github.com/JuanenRac/URTC-WEB-STUDIO)** — alternativa basada en navegador a URTC-TESTER mediante la Web Serial API, sin instalación local.
- **[URTC-GATEWAY](https://github.com/JuanenRac/URTC-GATEWAY)** — pasarela delante del bus CAN de URTC: lista de identificadores permitidos, límite de tasa y clave de sesión; software probado en ordenador, aún no en un bus real.

*Nodo IA Cognitivo (Hailo-10)*
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — codificación/decodificación real de tokens de acción y generación de trayectoria para un modelo Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — front-end de voz real (VAD + analizador de intención) con un relé a Watch acotado y con confirmación.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — descomposición real de tareas basada en reglas y recuperación semántica de errores sobre códigos de error del MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — búsqueda real de documentos TF-IDF (solo librería estándar) sobre los propios documentos Markdown de este ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — técnico de mantenimiento con IA local y con puertas de política para el propio ecosistema - observa, diagnostica y propone arreglos; los dos niveles de riesgo más altos están deliberadamente sin implementar todavía.

*Orquestación y Enjambre*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — nodo de integración con un contrato real de informe de salud gRPC/Protobuf y una máquina de estados de misión.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — cola de trabajos real basada en prioridad con deduplicación, sobre una API HTTP real.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — watchdog de salud de flota real basado en gRPC, con reintento/backoff y detección de discrepancia de identidad.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — planificador de rutas 3D real basado en RRT, con validación real de colisión de obstáculos/espacio de trabajo.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — sincronización de estado real mediante CRDT LWW-Element-Map, con pruebas de propiedades para convergencia multi-celda.

*Gemelo Digital y Simulación*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — nodo de integración para el motor de gemelo digital, con un contrato real de sincronización por compatibilidad de versión.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — enrutador hardware-in-the-loop con un enclavamiento de software por colisión entre simulación y hardware real (probado sin hardware real).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — cinemática directa real y validación de límites articulares sobre un subconjunto real de URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — generador real de escenas 2D procedurales con exportación de anotaciones YOLO/COCO.

*Datos y Analítica*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — almacén de series temporales real respaldado por sqlite3, con una API HTTP real de ingesta/consulta.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — detector de anomalías real basado en FFT + línea base estadística, con monitorización de deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — cálculo real de OEE/disponibilidad sobre el histórico de DATALAKE, con exportación CSV reproducible.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — pipeline real de ingesta CAN/WebSocket hacia DATALAKE, con deduplicación por secuencia.

*Pasarela Industrial*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — nodo de integración que retransmite a protocolos industriales, con una capa real de lista blanca de comandos/contrapresión.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — espacio de direcciones OPC-UA real, verificado con una sesión de cliente real del protocolo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — broker MQTT real con autenticación por cliente opcional y ACL de tópicos.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — endpoints XML reales `/probe` y `/current` de MTConnect, con salida en modo degradado.

*Herramientas Complementarias y Operaciones del Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — paneles de Resúmenes Inteligentes y Resaltado de Anomalías sobre DATALAKE/ANOMALY-DETECTOR, con un respaldo estadístico honesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI de flota con un contrato real y estable de códigos de salida, cliente real y en vivo de la propia API de HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app compañera de WearOS con patrones de alerta háptica y un relé de voz al teléfono emparejado (todavía no ejecutada en un reloj físico).
- **[URTC-SMART-RACK](https://github.com/JuanenRac/URTC-SMART-RACK)** — firmware para un rack de montaje de placas con decodificación real de ID de herramienta y lógica de precalentamiento Smart Idle.
- **[URTC-VISION-TOOL](https://github.com/JuanenRac/URTC-VISION-TOOL)** — firmware más un compañero de visión real en Python para un cabezal de inspección térmica/RGB.
- **[HYDRA-UMC-UPDATER](https://github.com/JuanenRac/HYDRA-UMC-UPDATER)** — herramienta administrativa de escritorio que descubre, clona y actualiza cada repositorio de este ecosistema.
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — herramienta de escritorio Windows/Linux que construye una imagen de la CM5 lista para grabar, precargada con las versiones más actuales del ecosistema, con configuración de primer arranque de Wi-Fi/usuario/SSH al estilo de Raspberry Pi Imager.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinador de incidencias de mantenimiento: un rol edge de bajo privilegio recopila un snapshot de inventario/salud saneado, un rol control-plane lo renderiza de solo lectura y pide a un proveedor de IA que sugiera un diagnóstico - nunca aplica un parche ni despliega nada.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host de desarrollo reproducible (Raspberry Pi 5 / CM5) que almacena el código del ecosistema y ejecuta tareas acotadas de compilación/pruebas bajo una cola duradera; un rol de desarrollo dedicado, explícitamente distinto de un CM5 operativo.

## 📚 Documentación

Dónde leer más:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — cada subcomando (`family-status`, `pipeline-status`, `validate-frame`, `serve`) y cada ruta de la API JSON/HTTP, con salida real capturada.
* [Base de seguridad del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modelo de amenazas del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Historial de cambios de este repositorio](CHANGELOG.md)
* [Licencia de este repositorio](LICENSE.md)

## 🤝 Contribuir y comunidad

* Antes de un pull request ejecuta `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (o `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): debe imprimir `CI_VALIDATION=PASS`. No ejecutes `build.sh` ni `build.bat` para esta comprobación; compilar no es comprobar.
* Los ocho README se escriben desde una sola fuente en HYDRA-UMC-DOCS; no los edites a mano. Cambia la fuente y vuelve a escribirlos con `tools/make_readmes.py`.
* No afirmes en un README lo que no se ha ejecutado: di «simulado» o «sin probar en hardware» cuando esa sea la verdad.
* Mira [CONTRIBUTING.md](CONTRIBUTING.md), el [código de conducta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) y [SUPPORT.md](SUPPORT.md).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCIA

GPL-3.0-or-later - [LICENSE](LICENSE).
