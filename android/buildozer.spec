[app]

title = Gestor Móvil
package.name = com.gestor.eventos
package.domain = com.gestor

source.dir = .
source.include_ext = py,png,jpg,jpeg,gif,mp4,avi,mkv,webm,txt,json

# version = 0.1
numeric_version = 0.1

requirements = python3,kivy==2.3.1,sqlalchemy,platformdirs,ffpyplayer

orientation = all
fullscreen = 0

# Android API target (sube si Play Store lo exige)
android.api = 34
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a

android.permissions = INTERNET,\
    READ_EXTERNAL_STORAGE,\
    WRITE_EXTERNAL_STORAGE,\
    READ_MEDIA_IMAGES,\
    READ_MEDIA_VIDEO,\
    ACCESS_MEDIA_LOCATION

# Branch de python-for-android
p4a.branch = master

# Icono (opcional, descomenta y pon ruta a un png 512x512)
# icon.filename = %(source.dir)s/data/icon.png

[buildozer]
log_level = 2
warn_on_root = 1
