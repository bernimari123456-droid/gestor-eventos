# Gestor de Eventos y Personas

Aplicación de escritorio para Windows para gestionar un CRM personal: personas,
eventos, control de asistencia con check-in y exportación de informes a Excel.

## Características

- **Dashboard**: total de personas, próximos eventos y tasa media de asistencia.
- **Directorio de personas**: búsqueda instantánea, filtro por etiquetas, ficha de
  perfil con historial completo de eventos.
- **Eventos**: fechas, ubicación online/física, aforo máximo con barra de progreso,
  estados (Borrador, Publicado, En curso, Finalizado, Cancelado).
- **Asistencia**: relación muchos-a-muchos con rol (Asistente, Ponente,
  Organizador, Invitado VIP) y estado (Confirmado, Pendiente, Cancelado).
- **Modo Check-in**: marcado rápido de asistencia real el día del evento.
- **Exportación a Excel** (.xlsx) de asistentes por evento y del directorio completo.
- **Copia de seguridad** de la base de datos SQLite con un clic.
- **Modo oscuro / claro** con estilo Fluent Design.

## Stack

Python 3.12 · PySide6 (Qt6) · SQLAlchemy + SQLite · pandas + openpyxl ·
qtawesome · platformdirs · PyInstaller

## Ejecutar desde código fuente

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

La base de datos se crea automáticamente en `data/eventos.db` (en desarrollo) o en
`%APPDATA%\GestorEventos\eventos.db` (en el .exe). La primera vez que se abre, se
cargan 15 personas y 5 eventos de ejemplo.

### Cargar datos de ejemplo manualmente

```powershell
python -m database.seed
```

## Compilar el .exe localmente

```powershell
pip install pyinstaller
pyinstaller --noconfirm --clean GestorEventos.spec
# Resultado en: dist\GestorEventos.exe
```

## Compilación automática en GitHub Actions

El workflow `.github/workflows/build-windows.yml` compila el `.exe` en cada push
a `main`/`master`.

### Dónde descargar el .exe

1. Sube el proyecto a un repositorio de GitHub (botón **Add file → Upload files**
   o `git push`).
2. Ve a la pestaña **Actions** del repositorio.
3. Abre el workflow **Build Windows EXE** del commit más reciente.
4. Al terminar (✅ verde), baja al paso **Artifacts** y descarga
   **GestorEventos-windows**, que contiene `GestorEventos.exe`.

Alternativa con release: crea un **Release** (pestaña Releases → Draft a new
release) y adjunta el `.exe` automáticamente, o súbelo manualmente.

El `.exe` no necesita Python instalado. Los datos se guardan en
`%APPDATA%\GestorEventos\` para que no se pierdan al mover o reinstalar el programa.

## Estructura del proyecto

```
main.py                  Punto de entrada
requirements.txt         Dependencias
database/                Modelos SQLAlchemy, conexión SQLite y seed
controllers/             Lógica de negocio, check-in, Excel y backups
ui/                      Ventanas, páginas, diálogos, tema QSS
  pages/                 Dashboard, Personas, Eventos, Herramientas
  dialogs.py             Formularios y gestión de asistentes
tests/smoke_test.py      Prueba de humo (QT_QPA_PLATFORM=offscreen)
.github/workflows/       CI para generar el .exe en Windows
GestorEventos.spec       Configuración de PyInstaller
```
