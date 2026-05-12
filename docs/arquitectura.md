# Arquitectura

El sistema se divide en cuatro capas:

```text
Cámara
  ↓
Visión por computador
  ↓
Mapeo geométrico + lógica de interacción
  ↓
Control local del mouse
```

## Módulos principales

```text
vision/camera.py
```

Abre la cámara, configura resolución y entrega frames.

```text
vision/calibration.py
```

Maneja calibración manual por cuatro puntos, validación geométrica y guardado en configuración.

```text
vision/homography.py
```

Calcula la homografía entre la imagen capturada por la cámara y la pantalla proyectada.

```text
vision/marker_detector.py
```

Detecta LED o marcador rojo usando OpenCV.

```text
vision/filters.py
```

Suaviza el movimiento del cursor.

```text
vision/state_machine.py
```

Reduce falsos positivos, evita clics accidentales y maneja estados de interacción.

```text
control/mouse_controller.py
```

Ejecuta movimiento y clic real del mouse con PyAutoGUI.

```text
server/local_server.py
```

Sirve el panel web local y expone endpoints de estado y configuración.

## Flujo de datos

```text
Frame de cámara
  ↓
Máscara del área calibrada
  ↓
Detección LED/rojo
  ↓
Centroide del marcador
  ↓
Homografía cámara → pantalla
  ↓
Suavizado
  ↓
Máquina de estados
  ↓
Movimiento/clic del mouse
```

## Decisiones de diseño

- La cámara y el mouse son controlados por Python, no por el navegador.
- El navegador es panel local, no motor principal.
- La calibración manual es prioritaria para el MVP porque es más predecible que una calibración automática basada en contenido proyectado variable.
- El mouse está desactivado por defecto.
