import re
import sqlite3
import subprocess
from contextlib import closing
from datetime import date
from pathlib import Path

from django.db import connection
from django.utils import timezone

from .models import Configuracion, Respaldo

PATRON = re.compile(r"respaldo_(\d{4}-\d{2}-\d{2})(_\d{6})?\.sqlite3$")


def carpeta_por_defecto():
    try:
        docs = subprocess.run(["xdg-user-dir", "DOCUMENTS"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        docs = ""
    if not docs or Path(docs) == Path.home():
        docs = Path.home() / "Documentos"
    return Path(docs) / "GastosRespaldos"


def carpeta():
    conf, _ = Configuracion.objects.get_or_create(
        pk=1, defaults={"ruta_respaldos": str(carpeta_por_defecto())})
    return Path(conf.ruta_respaldos)


def fecha_de(archivo):
    return date.fromisoformat(PATRON.match(archivo.name)[1])


def listar():
    archivos = [p for p in carpeta().glob("respaldo_*.sqlite3") if PATRON.match(p.name)]
    return sorted(archivos, key=lambda p: p.name, reverse=True)


def hace_falta(dias=7):
    archivos = listar()
    return not archivos or (timezone.localdate() - fecha_de(archivos[0])).days > dias


def crear():
    directorio = carpeta()
    directorio.mkdir(parents=True, exist_ok=True)
    ahora = timezone.localtime()
    destino = directorio / f"respaldo_{ahora:%Y-%m-%d}.sqlite3"
    if destino.exists():
        destino = directorio / f"respaldo_{ahora:%Y-%m-%d_%H%M%S}.sqlite3"
    temporal = destino.with_suffix(".tmp")
    try:
        with closing(sqlite3.connect(connection.settings_dict["NAME"])) as origen, \
             closing(sqlite3.connect(temporal)) as copia:
            origen.backup(copia)
        temporal.replace(destino)
    finally:
        temporal.unlink(missing_ok=True)
    Respaldo.objects.create(archivo=str(destino))
    return destino