import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.db import connection
from django.test import TransactionTestCase

from cuentas.models import Cuenta
from movimientos.models import Categoria, Movimiento
from respaldos import servicio
from respaldos.models import Configuracion


def leer(base):
    with closing(sqlite3.connect(base)) as c:
        return [c.execute(f"SELECT * FROM {t} ORDER BY id").fetchall()
                for t in ("cuentas_cuenta", "movimientos_categoria", "movimientos_movimiento")]


class Caso6(TransactionTestCase):
    def test_crear_y_restaurar(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            # nunca usar la carpeta real de respaldos
            Configuracion.objects.create(pk=1, ruta_respaldos=str(tmp / "respaldos"))
            cuenta = Cuenta.objects.create(nombre="Débito", tipo="débito", saldo_inicial=1000)
            cat = Categoria.objects.create(nombre="Almuerzo", tipo="gasto", color="#000000")
            Movimiento.objects.create(fecha="2026-01-01", monto=300, tipo="gasto",
                                      cuenta=cuenta, categoria=cat)
            # la base de pruebas está en memoria: se vuelca a un archivo
            base = tmp / "db.sqlite3"
            connection.ensure_connection()
            with closing(sqlite3.connect(base)) as destino:
                connection.connection.backup(destino)
            antes = leer(base)

            falsa = SimpleNamespace(settings_dict={"NAME": base})
            with patch.object(servicio, "connection", falsa):
                respaldo = servicio.crear()

            with closing(sqlite3.connect(base)) as c, c:
                c.execute("DELETE FROM movimientos_movimiento")
            self.assertNotEqual(leer(base), antes)

            shutil.copy(respaldo, base)
            self.assertEqual(leer(base), antes)
