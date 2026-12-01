[app]

title = La Espada del Crepusculo
package.name = espadacrepusculo
package.domain = org.jhoan
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3==3.11.6,hostpython3==3.11.6,pygame
icon.filename = %(source.dir)s/icon.png
orientation = landscape
fullscreen = 1

android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 0

