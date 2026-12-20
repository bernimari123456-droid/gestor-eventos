# App Android — Gestor (Agencia, Capacitación, Eventos)

Versión móvil de la app de escritorio, hecha con **Kivy** + **SQLite/SQLAlchemy**.
Solo incluye las secciones **Agencia**, **Capacitación** y **Eventos**.

## Compilar el APK

### Opción A — GitHub Actions (recomendada, no necesitas Linux)

Sube el proyecto a GitHub. El workflow `.github/workflows/build-android.yml`
compilará el APK en la nube en cada push y lo dejará como **artifact**
(`GestorEventos-android`). Descárgalo desde **Actions → Build Android APK → Artifacts**
y transfiérelo al móvil (USB, WhatsApp, Drive…).

### Opción B — Local con WSL (Windows)

```bash
# En WSL (Ubuntu) o Linux:
sudo apt update && sudo apt install -y git zip unzip openjdk-17-jdk python3-pip \
    python3-venv build-essential libncurses-dev libffi-dev zlib1g-dev \
    libssl-dev libltdl-dev autoconf automake libtool pkg-config
pip install buildozer cython
cd android
buildozer -v android debug
# APK en: bin/gestor-movil-0.1-debug.apk
```

Instálalo en el móvil activando "Instalar apps de orígenes desconocidos".

## Funcionalidades

- **Agencia / Capacitación**: rejilla de tarjetas con icono, imagen, vídeo
  (se reproduce dentro de la app), enlace externo, editar y eliminar.
- **Eventos**: lista con estado y aforo, crear/editar/borrar, ficha con
  descripción y asistentes.
- Elegir imágenes/vídeos del almacenamiento del móvil (pide permiso de
  almacenamiento la primera vez).
- Los datos se guardan en el almacenamiento privado de la app
  (`/data/data/com.gestor.eventos/files/`) — no se pierden al cerrar.

## Estructura

```
android/
  main.py               Interfaz Kivy (pantallas, tarjetas, diálogos)
  database/             Modelos SQLAlchemy y conexión SQLite (Android-aware)
  controllers.py        Lógica de negocio (entradas, eventos)
  buildozer.spec        Configuración de compilación APK
  requirements.txt      Dependencias Python
```
