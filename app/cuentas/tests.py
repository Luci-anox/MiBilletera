import shutil
import sqlite3
import tempfile
from contextlib import closing
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from django.db import connection
from django.db.models import ProtectedError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from cuentas.models import Cuenta
from movimientos.models import Categoria, Movimiento
from respaldos import servicio
from respaldos.models import Configuracion


class Base(TestCase):
    def setUp(self):
        self.hoy = timezone.localdate()
        self.efectivo = self.cuenta("Efectivo", "efectivo", 20000, True)
        self.debito = self.cuenta("Débito", "débito", 150000, True)
        self.ahorro = self.cuenta("Ahorro", "ahorro", 80000, False)
        self.comida = Categoria.objects.create(nombre="Almuerzo", tipo="gasto", color="#000000")
        self.beca = Categoria.objects.create(nombre="Junaeb", tipo="ingreso", color="#000000")

    def cuenta(self, nombre, tipo, saldo, disponible):
        return Cuenta.objects.create(nombre=nombre, tipo=tipo, saldo_inicial=saldo,
                                     es_disponible=disponible)

    def post(self, url, datos):
        return self.client.post(url, datos, content_type="application/json")

    def estado(self):
        return self.client.get("/cuentas/").context["datos"]

    def mes(self, mes=None):
        mes = mes or self.hoy.strftime("%Y-%m")
        return self.client.get(f"/movimientos/?mes={mes}").context["datos"]

    def registrar(self, tipo="gasto", monto=1000, cuenta=None, categoria=None, fecha=None):
        cat = categoria or (self.comida if tipo == "gasto" else self.beca)
        return self.post("/registro/", {
            "fecha": (fecha or self.hoy).isoformat(),
            "lineas": [{"tipo": tipo, "monto": monto, "categoria": cat.pk,
                        "cuenta": (cuenta or self.debito).pk}]})

    def transferir(self, monto=10000, origen=None, destino=None):
        return self.post("/cuentas/transferir/", {
            "monto": monto, "fecha": self.hoy.isoformat(),
            "origen": (origen or self.debito).pk, "destino": (destino or self.ahorro).pk})

    def ajustar(self, saldo_real, cuenta=None):
        return self.post("/cuentas/ajustar/", {
            "cuenta": (cuenta or self.debito).pk, "saldo_real": saldo_real})


class Ejemplos(Base):
    def test_a_disponible_y_total(self):
        e = self.estado()
        self.assertEqual((e["disponible"], e["total"]), (170000, 250000))

    def test_b_transferencia(self):
        self.assertEqual(self.transferir().status_code, 200)
        e, m = self.estado(), self.mes()
        self.assertEqual((e["disponible"], e["total"]), (160000, 250000))
        self.assertEqual((m["total_ingresos"], m["total_gastos"]), (0, 0))

    def test_c_ajuste(self):
        self.assertEqual(self.ajustar(147500).status_code, 200)
        a = Movimiento.objects.get()
        self.assertEqual((a.tipo, a.monto, a.resta), ("ajuste", 2500, True))
        self.assertEqual(self.debito.saldo(), 147500)
        self.assertEqual(self.mes()["total_gastos"], 0)


class Reglas(Base):
    def test_rn01_saldo_calculado(self):
        self.registrar("ingreso", 5000)
        self.registrar("gasto", 2000)
        self.transferir(10000)
        self.ajustar(140000)
        self.assertEqual(self.debito.saldo(), 140000)
        self.assertEqual(self.ahorro.saldo(), 90000)
        Movimiento.objects.filter(tipo="gasto").delete()
        self.assertEqual(self.debito.saldo(), 142000)

    def test_rn02_ahorro_fuera_del_disponible(self):
        self.registrar("ingreso", 5000, cuenta=self.ahorro)
        e = self.estado()
        self.assertEqual((e["disponible"], e["total"]), (170000, 255000))

    def test_rn04_montos_enteros_positivos(self):
        for monto in (0, -1, 10.5, "100"):
            with self.subTest(monto=monto):
                self.assertEqual(self.registrar(monto=monto).status_code, 400)
                self.assertEqual(self.transferir(monto).status_code, 400)
        self.assertFalse(Movimiento.objects.exists())

    def test_rn05_mes_calendario(self):
        for fecha in ("2025-12-31", "2026-01-01", "2026-01-31", "2026-02-01"):
            Movimiento.objects.create(fecha=fecha, monto=1, tipo="gasto",
                                      cuenta=self.debito, categoria=self.comida)
        self.assertEqual(self.mes("2026-01")["total_gastos"], 2)

    def test_rn06_sin_fecha_futura(self):
        r = self.registrar(fecha=self.hoy + timedelta(days=1))
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Movimiento.objects.exists())

    def test_rn08_historial_no_se_borra(self):
        self.registrar()
        for obj in (self.comida, self.debito):
            with self.assertRaises(ProtectedError):
                obj.delete()

    def test_rn09_credito(self):
        base = {"nombre": "TC", "tipo": "crédito", "es_disponible": True}
        self.assertEqual(self.post("/cuentas/crear/", {**base, "saldo_inicial": 1}).status_code, 400)
        self.assertEqual(self.post("/cuentas/crear/", {**base, "saldo_inicial": 0}).status_code, 200)
        tc = Cuenta.objects.get(nombre="TC")
        self.assertFalse(tc.es_disponible)
        self.registrar(monto=3000, cuenta=tc)
        e = self.estado()
        self.assertEqual(tc.saldo(), -3000)
        self.assertEqual((e["disponible"], e["total"]), (170000, 247000))

    def test_rn10_saldo_inicial_no_es_ingreso(self):
        self.assertEqual(self.mes()["total_ingresos"], 0)

    def test_rn13_categoria_obligatoria_y_del_tipo(self):
        sin = {"fecha": self.hoy.isoformat(),
               "lineas": [{"tipo": "gasto", "monto": 1, "cuenta": self.debito.pk}]}
        self.assertEqual(self.post("/registro/", sin).status_code, 400)
        self.assertEqual(self.registrar("gasto", categoria=self.beca).status_code, 400)
        self.assertFalse(Movimiento.objects.exists())

    def test_rn15_origen_distinto_de_destino(self):
        self.assertEqual(self.transferir(destino=self.debito).status_code, 400)

    def test_rn15_sin_cuentas_archivadas(self):
        self.ahorro.archivada = True
        self.ahorro.save()
        self.assertEqual(self.transferir().status_code, 400)
        self.assertEqual(self.transferir(origen=self.ahorro, destino=self.debito).status_code, 400)
        self.assertFalse(Movimiento.objects.exists())


    def test_editar_transferencia_con_cuenta_archivada(self):
        self.transferir()
        mov = Movimiento.objects.get()
        for cuenta in (self.ahorro, self.debito):
            with self.subTest(archivada=cuenta.nombre):
                Cuenta.objects.update(archivada=False)
                Cuenta.objects.filter(pk=cuenta.pk).update(archivada=True)
                r = self.post(f"/movimientos/{mov.pk}/editar/", {
                    "fecha": self.hoy.isoformat(), "monto": 10000,
                    "cuenta": self.debito.pk, "nota": cuenta.nombre})
                self.assertEqual(r.status_code, 200)
                mov.refresh_from_db()
                self.assertEqual(mov.nota, cuenta.nombre)


class Casos(Base):
    def test_caso3_ingreso_y_ahorro(self):
        self.registrar("ingreso", 48000)
        total = self.estado()["total"]
        self.transferir(30000)
        e, m = self.estado(), self.mes()
        self.assertEqual(total, 298000)
        self.assertEqual(e["total"], total)
        self.assertEqual(e["disponible"], 188000)
        self.assertEqual((m["total_ingresos"], m["total_gastos"]), (48000, 0))

    def test_caso4_ajuste(self):
        self.registrar("ingreso", 5000)
        self.registrar("gasto", 2000)
        antes = self.mes()
        self.ajustar(160000)
        despues = self.mes()
        self.assertEqual(self.debito.saldo(), 160000)
        for k in ("total_ingresos", "total_gastos"):
            self.assertEqual(antes[k], despues[k])


class Caso6Respaldo(TransactionTestCase):
    """Usa solo una carpeta temporal: no toca la base ni los respaldos reales."""

    def test_crear_y_restaurar(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name) / "db.sqlite3"
        Configuracion.objects.create(pk=1, ruta_respaldos=str(Path(tmp.name) / "respaldos"))
        cuenta = Cuenta.objects.create(nombre="Débito", tipo="débito", saldo_inicial=1000)
        cat = Categoria.objects.create(nombre="Almuerzo", tipo="gasto", color="#000000")
        Movimiento.objects.create(fecha=timezone.localdate(), monto=300, tipo="gasto",
                                  cuenta=cuenta, categoria=cat)
        esperado = list(Movimiento.objects.values_list("id", "monto", "tipo"))

        # La base de pruebas vive en memoria: se vuelca a un archivo temporal
        connection.ensure_connection()
        with closing(sqlite3.connect(base)) as archivo:
            connection.connection.backup(archivo)
        with patch.dict(connection.settings_dict, {"NAME": str(base)}):
            respaldo = servicio.crear()

        with closing(sqlite3.connect(base)) as db, db:
            db.execute("DELETE FROM movimientos_movimiento")
        shutil.copy(respaldo, base)

        with closing(sqlite3.connect(base)) as db:
            filas = db.execute("SELECT id, monto, tipo FROM movimientos_movimiento").fetchall()
            saldo = db.execute("SELECT saldo_inicial FROM cuentas_cuenta").fetchone()[0]
        self.assertEqual(filas, esperado)
        self.assertEqual(saldo, 1000)


class EditarTransferencia(Base):
    def test_editar_con_cuenta_archivada(self):
        self.transferir()
        mov = Movimiento.objects.get()
        self.ahorro.archivada = True
        self.ahorro.save()
        r = self.post(f"/movimientos/{mov.pk}/editar/", {
            "fecha": mov.fecha.isoformat(), "monto": mov.monto,
            "cuenta": mov.cuenta_id, "nota": "corregida"})
        self.assertEqual(r.status_code, 200)
        mov.refresh_from_db()
        self.assertEqual(mov.nota, "corregida")
