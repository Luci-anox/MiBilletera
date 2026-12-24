import sqlite3

from django.conf import settings
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from . import servicio


def respaldos(request):
    archivos = [{"nombre": p.name, "fecha": servicio.fecha_de(p).strftime("%d/%m/%Y"),
                 "kb": p.stat().st_size // 1024} for p in servicio.listar()]
    return render(request, "respaldos.html", {
        "archivos": archivos, "carpeta": servicio.carpeta(),
        "base": settings.DATABASES["default"]["NAME"],
        "ok": request.GET.get("ok"), "error": request.GET.get("error")})


@require_POST
def crear(request):
    try:
        nombre = servicio.crear().name
    except (OSError, sqlite3.Error):
        return redirect("/respaldos/?error=1")
    return redirect(f"/respaldos/?ok={nombre}")