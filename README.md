# SmartBoard Local Vision Controller


## Cámara invertida horizontalmente por defecto

Esta versión viene configurada con `mirror_camera_preview: true` en `config/settings.json`.
Esto invierte horizontalmente la imagen de la cámara para que, al mover el apuntador o la mano hacia un lado, la vista de diagnóstico se mueva en la misma dirección visual y no cause confusión durante la calibración.

Después de activar o desactivar esta opción, es necesario recalibrar el tablero porque cambian las coordenadas de la imagen.

Aplicación local gratuita para controlar el mouse del PC usando una cámara que observa una superficie o tablero donde se proyecta la pantalla con un videobeam.

El sistema usa visión por computador para detectar el área proyectada, calibrar una homografía y seguir un marcador visual, preferiblemente un apuntador con LED. El control real del mouse se ejecuta localmente mediante PyAutoGUI.

## Características del MVP

- Captura de cámara con OpenCV.
- Calibración manual por cuatro puntos.
- Guardado de calibración en `config/settings.json`.
- Detección de marcador LED.
- Modo alternativo de marcador rojo o guante con tirilla roja.
- Transformación cámara → pantalla mediante homografía.
- Suavizado exponencial del cursor.
- Máquina de estados para evitar clics accidentales.
- Control local real del mouse con PyAutoGUI.
- Tecla de emergencia.
- Panel web local en `http://127.0.0.1:8000`.
- Sin APIs externas.
- Sin nube.
- Sin hosting.
- Sin servicios de pago.

## Requisitos

- Python 3.10 o superior.
- Webcam o cámara USB.
- Proyector/videobeam.
- Recomendado: apuntador con LED visible.
- Windows recomendado para el primer MVP, aunque el código puede adaptarse a Linux/macOS.

## Instalación

Desde la carpeta del proyecto:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

En Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecución

```bash
python main.py
```

Luego abre:

```text
http://127.0.0.1:8000
```

También se abrirá una ventana llamada `SmartBoard Diagnostics`.

## Uso básico

1. Ubica la cámara de forma fija, viendo toda el área proyectada.
2. Ejecuta `python main.py`.
3. Abre el panel web local.
4. Haz clic en **Calibrar tablero** o presiona `c` en la ventana OpenCV.
5. En la ventana OpenCV, marca las cuatro esquinas del área proyectada en este orden:
   1. superior izquierda;
   2. superior derecha;
   3. inferior derecha;
   4. inferior izquierda.
6. Apunta con el LED al tablero.
7. Ajusta los umbrales desde el panel web si es necesario.
8. Activa el mouse solo cuando la detección sea estable.

## Teclas rápidas

| Tecla | Acción |
|---|---|
| `c` | iniciar calibración |
| `r` | resetear calibración |
| `m` | activar/desactivar control del mouse |
| `ESC` | detener sistema |
| `q` | detener sistema |

## Seguridad

Por defecto, el control del mouse está desactivado:

```json
"enable_mouse_control": false
```

Debes activarlo explícitamente desde el panel web o con la tecla `m`.

El sistema no mueve el mouse si:

- no hay calibración;
- no hay marcador detectado;
- la confianza es menor al umbral configurado;
- la coordenada cae fuera del área permitida;
- el control del mouse está desactivado.

PyAutoGUI mantiene activo su mecanismo de failsafe. Si el mouse se lleva a una esquina de la pantalla, PyAutoGUI puede detener la automatización.

## Recomendaciones de hardware

Para mayor robustez:

- usa cámara 1080p;
- fija la cámara con trípode o soporte;
- evita mover cámara o videobeam después de calibrar;
- usa LED antes que guante rojo;
- evita exceso de reflejos en el tablero;
- reduce contenido muy brillante si interfiere con el LED.

## Configuración

El archivo principal de configuración está en:

```text
config/settings.json
```

Campos importantes:

```json
"camera_index": 0,
"screen_width": 1920,
"screen_height": 1080,
"marker_mode": "led",
"brightness_threshold": 230,
"click_brightness_threshold": 248,
"confidence_threshold": 0.75,
"smoothing_alpha": 0.35
```

Si la cámara no abre, prueba cambiar:

```json
"camera_index": 1
```

## Solución de problemas

### No abre la cámara

- Cierra Zoom, Teams, OBS u otra app que use la cámara.
- Cambia `camera_index` de `0` a `1` o `2`.
- Revisa permisos del sistema operativo.

### El LED no se detecta

- Baja `brightness_threshold` desde el panel web.
- Asegúrate de que el LED esté dentro del área calibrada.
- Reduce reflejos fuertes.
- Prueba con LED más brillante.

### El mouse se mueve con saltos

- Baja `smoothing_alpha`.
- Aumenta iluminación uniforme.
- Recalibra.
- Asegura la cámara para que no vibre.

### Hace clics accidentales

- Sube `click_brightness_threshold`.
- Aumenta `click_hold_frames`.
- Desactiva `enable_dwell_click`.
- Aumenta `click_cooldown_ms`.

## Roadmap sugerido

- Calibración automática con patrones de esquina.
- Soporte AprilTag/ArUco.
- Modo arrastrar y soltar.
- Empaquetado con PyInstaller.
- Perfil de configuración por aula.
- Mejor estimación de contacto físico usando doble cámara o sensor externo.

## Generar ejecutable en Windows

Para automatizar la instalación y crear un `.exe`, ejecuta:

```bat
build_exe.bat
```

El ejecutable quedará en:

```text
dist\SmartBoard\SmartBoard.exe
```

Esta es la opción recomendada porque crea una carpeta portable con el ejecutable y los recursos web/configuración necesarios.

También existe una opción experimental de un solo archivo:

```bat
build_onefile_experimental.bat
```

La versión de un solo archivo queda en:

```text
dist\SmartBoard.exe
```

Para uso en aula se recomienda la carpeta portable generada por `build_exe.bat`.
