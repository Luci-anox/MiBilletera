from datetime import date
import json

from django.test import TestCase

from cuentas.models import Cuenta
from .models import Categoria, Etiqueta, Movimiento


class EtiquetasYFiltrosTests(TestCase):
    def setUp(self):
        self.efectivo = Cuenta.objects.create(
            nombre="Efectivo", tipo="efectivo", saldo_inicial=20000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=True,
        )
        self.debito = Cuenta.objects.create(
            nombre="Débito", tipo="débito", saldo_inicial=150000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=True,
        )
        self.ahorro = Cuenta.objects.create(
            nombre="Ahorro", tipo="ahorro", saldo_inicial=80000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=False,
        )
        self.almuerzo = Categoria.objects.create(nombre="Almuerzo", tipo="gasto", color="#D95D5D")
        self.salidas = Categoria.objects.create(nombre="Salidas", tipo="gasto", color="#4F83C5")
        self.beca = Categoria.objects.create(nombre="Junaeb", tipo="ingreso", color="#16A36A")

    def post_json(self, url, payload):
        return self.client.post(url, json.dumps(payload), content_type="application/json")

    def test_etiquetas_gestion_y_creacion_al_vuelo(self):
        r = self.post_json("/etiquetas/crear/", {"nombre": "Cumpleaños"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Etiqueta.objects.count(), 1)

        # Duplicado sin importar mayúsculas
        dup = self.post_json("/etiquetas/crear/", {"nombre": "cumpleaños"})
        self.assertEqual(dup.status_code, 400)

        # Crear movimiento desde /registro/ creando etiqueta nueva y reusando existente
        reg = self.post_json("/registro/", {
            "fecha": "2026-12-10",
            "lineas": [{
                "tipo": "gasto", "monto": 15000, "categoria": self.salidas.id,
                "cuenta": self.debito.id, "nota": "Cena",
                "etiquetas": "cumpleaños, amigos, Amigos", "fijo": False,
            }],
        })
        self.assertEqual(reg.status_code, 200)
        self.assertEqual(Etiqueta.objects.count(), 2)
        mov = Movimiento.objects.get()
        self.assertEqual(sorted(t.nombre for t in mov.etiquetas.all()), ["Cumpleaños", "amigos"])

        # Archivar y restaurar
        tag = Etiqueta.objects.get(nombre="amigos")
        ar = self.post_json(f"/etiquetas/{tag.id}/archivar/", {})
        self.assertEqual(ar.status_code, 200)
        tag.refresh_from_db()
        self.assertTrue(tag.archivada)

    def test_filtros_combinados_y_transferencias_por_destino(self):
        t_fiesta = Etiqueta.objects.create(nombre="fiesta")
        m1 = Movimiento.objects.create(
            fecha=date(2026, 12, 2), tipo="gasto", monto=12000,
            cuenta=self.debito, categoria=self.salidas,
            nota="Cumpleaños Ana", naturaleza="variable",
        )
        m1.etiquetas.add(t_fiesta)
        Movimiento.objects.create(
            fecha=date(2026, 12, 5), tipo="gasto", monto=4500,
            cuenta=self.efectivo, categoria=self.almuerzo,
            nota="Menú del día", naturaleza="fijo",
        )
        Movimiento.objects.create(
            fecha=date(2026, 12, 6), tipo="ingreso", monto=48000,
            cuenta=self.debito, categoria=self.beca,
            nota="Beca mensual", naturaleza="fijo",
        )
        Movimiento.objects.create(
            fecha=date(2026, 12, 7), tipo="transferencia", monto=25000,
            cuenta=self.debito, cuenta_destino=self.ahorro, nota="Ahorro dic",
        )
        # Otro mes
        Movimiento.objects.create(
            fecha=date(2026, 11, 20), tipo="gasto", monto=8000,
            cuenta=self.debito, categoria=self.salidas, nota="Cumpleaños previo",
        )

        # Filtro por etiqueta
        d_tag = self.client.get(
            f"/movimientos/?desde=2026-12-01&hasta=2026-12-31&etiqueta={t_fiesta.id}",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual(len(d_tag["movimientos"]), 1)
        self.assertEqual(d_tag["total_gastos"], 12000)

        # Filtro por cuenta destino en transferencias
        d_cta = self.client.get(
            f"/movimientos/?desde=2026-12-01&hasta=2026-12-31&cuenta={self.ahorro.id}",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual(len(d_cta["movimientos"]), 1)
        self.assertEqual(d_cta["movimientos"][0]["tipo"], "transferencia")

        # Filtro naturaleza fijo
        d_fijo = self.client.get(
            "/movimientos/?desde=2026-12-01&hasta=2026-12-31&naturaleza=fijo",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual(len(d_fijo["movimientos"]), 2)
        self.assertEqual((d_fijo["total_ingresos"], d_fijo["total_gastos"]), (48000, 4500))

        # Filtro texto en nota con rango abierto (todos los meses)
        d_q = self.client.get(
            "/movimientos/?desde=&hasta=&q=cumpleaños&min=9000&max=15000",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual(len(d_q["movimientos"]), 1)
        self.assertEqual(d_q["movimientos"][0]["id"], m1.id)

        # Editar preserva filtros y actualiza etiquetas
        ed = self.post_json(f"/movimientos/{m1.id}/editar/", {
            "fecha": "2026-12-02", "monto": 13000, "cuenta": self.debito.id,
            "categoria": self.salidas.id, "nota": "Cumpleaños Ana edit",
            "naturaleza": "variable", "etiquetas": "fiesta, regalo",
            "filtros": {"desde": "2026-12-01", "hasta": "2026-12-31", "etiqueta": str(t_fiesta.id)},
        })
        self.assertEqual(ed.status_code, 200)
        j = ed.json()
        self.assertEqual(len(j["movimientos"]), 1)
        self.assertEqual(j["movimientos"][0]["monto"], 13000)
        self.assertEqual(sorted(t["nombre"] for t in j["movimientos"][0]["etiquetas"]), ["fiesta", "regalo"])

    def test_filtro_naturaleza_solo_ingresos_y_gastos(self):
        Movimiento.objects.create(
            fecha=date(2026, 12, 2), tipo="gasto", monto=5000,
            cuenta=self.debito, categoria=self.almuerzo, naturaleza="variable",
        )
        Movimiento.objects.create(
            fecha=date(2026, 12, 3), tipo="ingreso", monto=30000,
            cuenta=self.debito, categoria=self.beca, naturaleza="fijo",
        )
        Movimiento.objects.create(
            fecha=date(2026, 12, 4), tipo="transferencia", monto=10000,
            cuenta=self.debito, cuenta_destino=self.ahorro, naturaleza="variable",
        )
        Movimiento.objects.create(
            fecha=date(2026, 12, 5), tipo="ajuste", monto=500,
            cuenta=self.debito, resta=True, naturaleza="variable",
        )
        d_var = self.client.get(
            "/movimientos/?desde=2026-12-01&hasta=2026-12-31&naturaleza=variable",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual([m["tipo"] for m in d_var["movimientos"]], ["gasto"])

        d_fijo = self.client.get(
            "/movimientos/?desde=2026-12-01&hasta=2026-12-31&naturaleza=fijo",
            HTTP_X_REQUESTED_WITH="fetch",
        ).json()
        self.assertEqual([m["tipo"] for m in d_fijo["movimientos"]], ["ingreso"])

    def test_editar_transferencia_cuenta_destino(self):
        archivada = Cuenta.objects.create(
            nombre="Archivada", tipo="ahorro", saldo_inicial=0,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=False, archivada=True,
        )
        mov = Movimiento.objects.create(
            fecha=date(2026, 12, 5), tipo="transferencia", monto=20000,
            cuenta=self.debito, cuenta_destino=self.ahorro, nota="t1",
        )
        # Origen y destino iguales debe fallar
        bad_same = self.post_json(f"/movimientos/{mov.id}/editar/", {
            "fecha": "2026-12-05", "monto": 20000,
            "cuenta": self.debito.id, "cuenta_destino": self.debito.id, "nota": "t1",
        })
        self.assertEqual(bad_same.status_code, 400)

        # Mover destino a otra cuenta archivada debe fallar
        bad_arch = self.post_json(f"/movimientos/{mov.id}/editar/", {
            "fecha": "2026-12-05", "monto": 20000,
            "cuenta": self.debito.id, "cuenta_destino": archivada.id, "nota": "t1",
        })
        self.assertEqual(bad_arch.status_code, 400)

        # Cambiar destino a otra cuenta activa funciona y actualiza saldos
        ok = self.post_json(f"/movimientos/{mov.id}/editar/", {
            "fecha": "2026-12-05", "monto": 20000,
            "cuenta": self.debito.id, "cuenta_destino": self.efectivo.id, "nota": "t2",
        })
        self.assertEqual(ok.status_code, 200)
        mov.refresh_from_db()
        self.assertEqual(mov.cuenta_destino_id, self.efectivo.id)
        self.assertEqual(self.efectivo.saldo(), 40000)
        self.assertEqual(self.ahorro.saldo(), 80000)

        # Si el destino actual se archiva después, se puede editar conservándolo
        self.efectivo.archivada = True
        self.efectivo.save()
        ok_keep = self.post_json(f"/movimientos/{mov.id}/editar/", {
            "fecha": "2026-12-05", "monto": 20000,
            "cuenta": self.debito.id, "cuenta_destino": self.efectivo.id, "nota": "t3",
        })
        self.assertEqual(ok_keep.status_code, 200)

    def test_bloqueo_fecha_anterior_saldo_inicial(self):
        nueva = Cuenta.objects.create(
            nombre="Nueva", tipo="ahorro", saldo_inicial=50000,
            fecha_saldo_inicial=date(2026, 12, 10), es_disponible=False,
        )
        # Gasto anterior a fecha_saldo_inicial de la cuenta
        r1 = self.post_json("/registro/", {
            "fecha": "2026-12-09",
            "lineas": [{"tipo": "gasto", "monto": 1000, "categoria": self.almuerzo.id, "cuenta": nueva.id}],
        })
        self.assertEqual(r1.status_code, 400)
        # Transferencia con destino cuya fecha_saldo_inicial es posterior a la fecha
        r2 = self.post_json("/cuentas/transferir/", {
            "fecha": "2026-12-09", "monto": 5000,
            "origen": self.debito.id, "destino": nueva.id,
        })
        self.assertEqual(r2.status_code, 400)
        # En la misma fecha del saldo inicial sí se permite
        r3 = self.post_json("/cuentas/transferir/", {
            "fecha": "2026-12-10", "monto": 5000,
            "origen": self.debito.id, "destino": nueva.id,
        })
        self.assertEqual(r3.status_code, 200)
        mov = Movimiento.objects.get()
        # Editar retrocediendo la fecha antes del saldo inicial del destino debe fallar
        r4 = self.post_json(f"/movimientos/{mov.id}/editar/", {
            "fecha": "2026-12-09", "monto": 5000,
            "cuenta": self.debito.id, "cuenta_destino": nueva.id, "nota": "",
        })
        self.assertEqual(r4.status_code, 400)

    def test_dia_sin_gastos_rn12(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import DiaSinGastos
        hoy = timezone.localdate()
        bad = self.post_json("/registro/sin-gastos/", {"fecha": (hoy + timedelta(days=1)).isoformat()})
        self.assertEqual(bad.status_code, 400)
        ok1 = self.post_json("/registro/sin-gastos/", {"fecha": hoy.isoformat()})
        self.assertEqual(ok1.status_code, 200)
        self.assertTrue(ok1.json()["creado"])
        ok2 = self.post_json("/registro/sin-gastos/", {"fecha": hoy.isoformat()})
        self.assertEqual(ok2.status_code, 200)
        self.assertFalse(ok2.json()["creado"])
        self.assertEqual(DiaSinGastos.objects.count(), 1)
        self.assertEqual(Movimiento.objects.count(), 0)
