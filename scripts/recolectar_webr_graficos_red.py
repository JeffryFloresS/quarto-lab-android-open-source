#!/usr/bin/env python3
"""Segunda tanda de candidatos según recetas webR; opcionales no probados en APK."""
import recolectar_dependencias_webr as collect

collect.LIBS=[
 ("cairo","1.14.12","https://cairographics.org/releases/cairo-1.14.12.tar.xz","cairo-1.14.12","optional graphics"),
 ("pixman","0.38.4","https://cairographics.org/releases/pixman-0.38.4.tar.gz","pixman-0.38.4","optional graphics"),
 ("fontconfig","2.15.0","https://www.freedesktop.org/software/fontconfig/release/fontconfig-2.15.0.tar.xz","fontconfig-2.15.0","optional graphics"),
 ("glib","2.56.4","https://download.gnome.org/sources/glib/2.56/glib-2.56.4.tar.xz","glib-2.56.4","optional graphics"),
 ("pango","1.40.14","https://download.gnome.org/sources/pango/1.40/pango-1.40.14.tar.xz","pango-1.40.14","optional graphics"),
 ("curl","8.14.1","https://curl.se/download/curl-8.14.1.tar.gz","curl-8.14.1","optional network"),
 ("openssl","3.5.1","https://github.com/openssl/openssl/archive/refs/tags/openssl-3.5.1.tar.gz","openssl-openssl-3.5.1","optional network"),
 ("nghttp2","1.65.0","https://github.com/nghttp2/nghttp2/releases/download/v1.65.0/nghttp2-1.65.0.tar.gz","nghttp2-1.65.0","optional network")
]
if __name__=="__main__":
    collect.main()
