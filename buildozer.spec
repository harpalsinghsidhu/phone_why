[app]
title = Phone Why
package.name = phonewhy
package.domain = org.example
source.dir = .
source.include_exts = py,png
version = 1.0
requirements = python3,kivy,pyjnius
orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/icon_bg.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #000000

android.permissions = PACKAGE_USAGE_STATS, QUERY_ALL_PACKAGES
android.api = 33
android.minapi = 22
android.ndk = 25b
p4a.branch = v2024.01.21
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 0
