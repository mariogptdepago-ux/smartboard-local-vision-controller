# Generar ejecutable en Windows

Este proyecto puede convertirse en ejecutable local usando PyInstaller.

## Opción recomendada: carpeta portable

Ejecuta:

```bat
build_exe.bat
```

Al finalizar, abre:

```text
dist\SmartBoard\SmartBoard.exe
```

Esta opción crea una carpeta portable con el `.exe` y los recursos necesarios. Es la opción más robusta para aula porque conserva `config/settings.json` editable.

## Opción experimental: un solo archivo `.exe`

Ejecuta:

```bat
build_onefile_experimental.bat
```

Al finalizar, abre:

```text
dist\SmartBoard.exe
```

Esta opción puede tardar más en iniciar porque PyInstaller extrae recursos temporales al abrir el programa.

## Notas

- El ejecutable debe ejecutarse en el computador donde están conectados la cámara y el videobeam.
- Windows puede pedir permisos de cámara.
- Algunos antivirus pueden mostrar advertencias porque la aplicación controla el mouse con PyAutoGUI. Es normal en herramientas de automatización local.
- Para detener el control, usa `ESC`, el botón de emergencia del panel web o cierra la ventana.
