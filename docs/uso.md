# Uso operativo

## Inicio

```bash
python main.py
```

Abre el panel:

```text
http://127.0.0.1:8000
```

## Protocolo recomendado en clase

1. Encender videobeam.
2. Ubicar cámara fija.
3. Ejecutar aplicación.
4. Calibrar las cuatro esquinas.
5. Verificar que el LED se detecte estable.
6. Activar control del mouse.
7. Usar el apuntador.
8. Desactivar el mouse al terminar.

## Emergencia

Presiona `ESC` o `q` en la ventana OpenCV.

También puedes usar el botón **Emergencia / detener sistema** en el panel web.


## Nota sobre imagen espejo

La cámara viene invertida horizontalmente por defecto (`mirror_camera_preview: true`) para que el movimiento observado sea natural durante el uso. Si cambias este valor, recalibra el tablero.
