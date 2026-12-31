from datetime import date
import json
from unittest.mock import patch

from django.test import TestCase

from cuentas.models import Cuenta
from movimientos.models import Categoria, Movimiento
from .models import Recurrente


class PlanificacionTests(TestCase):
    def setUp(self):
        self.debito = Cuenta.objects.create(
            nombre="Débito", tipo="débito", saldo_inicial=150000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=True,
        )
        self.archivada = Cuenta.objects.create(
            nombre="Vieja", tipo="débito", saldo_inicial=0,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=False, archivada=True,
        )
        self.arriendo = Categoria.objects.create(nombre="Arriendo", tipo="gasto", color="#D95D5D")
        self.beca = Categoria.objects.create(nombre="Junaeb", tipo="ingreso", color="#16A36A")
        self.cat_arch = Categoria.objects.create(nombre="Vieja", tipo="gasto", color="#888888", archivada=True)

    def post_json(self, url, payload):
        return self.client.post(url, json.dumps(payload), content_type="application/json")

    def test_crear_editar_toggle_y_validaciones(self):
        r = self.client.get("/planificado/")
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "planificado.html")

        # Crear con cuenta archivada debe fallar
        bad = self.post_json("/planificado/crear/", {
            "nombre": "Malo", "tipo": "gasto", "monto": 10000,
            "cuenta": self.archivada.id, "categoria": self.arriendo.id,
            "frecuencia": "mensual", "proximo_vencimiento": "2027-01-05",
            "naturaleza": "fijo", "es_suscripcion": False, "activo": True,
        })
        self.assertEqual(bad.status_code, 400)

        # Crear con categoría de tipo distinto debe fallar
        bad2 = self.post_json("/planificado/crear/", {
            "nombre": "Malo 2", "tipo": "gasto", "monto": 10000,
            "cuenta": self.debito.id, "categoria": self.beca.id,
            "frecuencia": "mensual", "proximo_vencimiento": "2027-01-05",
            "naturaleza": "fijo", "es_suscripcion": False, "activo": True,
        })
        self.assertEqual(bad2.status_code, 400)

        # Crear válido
        ok = self.post_json("/planificado/crear/", {
            "nombre": "Arriendo pieza", "tipo": "gasto", "monto": 120000,
            "cuenta": self.debito.id, "categoria": self.arriendo.id,
            "frecuencia": "mensual", "proximo_vencimiento": "2027-01-31",
            "naturaleza": "fijo", "es_suscripcion": False, "activo": True,
        })
        self.assertEqual(ok.status_code, 200)
        rec = Recurrente.objects.get()
        self.assertEqual(rec.dia_base, 31)

        # Editar y cambiar fecha actualiza dia_base
        ed = self.post_json(f"/planificado/{rec.id}/editar/", {
            "nombre": "Arriendo nuevo", "tipo": "gasto", "monto": 130000,
            "cuenta": self.debito.id, "categoria": self.arriendo.id,
            "frecuencia": "mensual", "proximo_vencimiento": "2027-01-15",
            "naturaleza": "fijo", "es_suscripcion": True, "activo": True,
        })
        self.assertEqual(ed.status_code, 200)
        rec.refresh_from_db()
        self.assertEqual((rec.nombre, rec.monto, rec.dia_base, rec.es_suscripcion), ("Arriendo nuevo", 130000, 15, True))

        # Toggle activo
        tg = self.post_json(f"/planificado/{rec.id}/toggle/", {})
        self.assertEqual(tg.status_code, 200)
        rec.refresh_from_db()
        self.assertFalse(rec.activo)

    def test_rn07_no_afecta_saldo_y_caso5_confirmar_y_omitir(self):
        rec = Recurrente.objects.create(
            nombre="Arriendo", tipo="gasto", monto=50000,
            cuenta=self.debito, categoria=self.arriendo,
            frecuencia="mensual", proximo_vencimiento=date(2026, 12, 10),
            naturaleza="fijo", activo=True,
        )
        # RN-07: mientras no se confirme, no hay movimientos ni cambia el saldo
        self.assertEqual(Movimiento.objects.count(), 0)
        self.assertEqual(self.debito.saldo(), 150000)

        with patch("planificacion.views.timezone.localdate", return_value=date(2026, 12, 15)):
            # Confirmar con fecha futura debe fallar
            bad = self.post_json(f"/planificado/{rec.id}/confirmar/", {
                "monto": 52000, "fecha": "2026-12-20", "nota": "Arriendo dic",
            })
            self.assertEqual(bad.status_code, 400)
            self.assertEqual(Movimiento.objects.count(), 0)

            # Confirmar válido con monto editado
            ok = self.post_json(f"/planificado/{rec.id}/confirmar/", {
                "monto": 52000, "fecha": "2026-12-11", "nota": "Arriendo dic",
            })
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(Movimiento.objects.count(), 1)
            mov = Movimiento.objects.get()
            self.assertEqual((mov.monto, mov.fecha, mov.recurrente_id, mov.naturaleza), (52000, date(2026, 12, 11), rec.id, "fijo"))
            self.assertEqual(self.debito.saldo(), 98000)
            rec.refresh_from_db()
            self.assertEqual(rec.proximo_vencimiento, date(2027, 1, 10))

            # Omitir solo avanza el vencimiento, no crea movimiento
            om = self.post_json(f"/planificado/{rec.id}/omitir/", {})
            self.assertEqual(om.status_code, 200)
            self.assertEqual(Movimiento.objects.count(), 1)
            rec.refresh_from_db()
            self.assertEqual(rec.proximo_vencimiento, date(2027, 2, 10))

    def test_avance_frecuencias_y_dia_31(self):
        # Mensual desde día 31: ene 31 -> feb 28 -> mar 31
        r_m = Recurrente.objects.create(
            nombre="Mes 31", tipo="gasto", monto=1000,
            cuenta=self.debito, categoria=self.arriendo,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 31),
        )
        r_m.avanzar()
        self.assertEqual(r_m.proximo_vencimiento, date(2027, 2, 28))
        r_m.avanzar()
        self.assertEqual(r_m.proximo_vencimiento, date(2027, 3, 31))

        # Semanal: +7 días
        r_s = Recurrente.objects.create(
            nombre="Sem", tipo="gasto", monto=1000,
            cuenta=self.debito, categoria=self.arriendo,
            frecuencia="semanal", proximo_vencimiento=date(2027, 1, 10),
        )
        r_s.avanzar()
        self.assertEqual(r_s.proximo_vencimiento, date(2027, 1, 17))

        # Quincenal: +15 días (decisión del dueño)
        r_q = Recurrente.objects.create(
            nombre="Quin", tipo="ingreso", monto=20000,
            cuenta=self.debito, categoria=self.beca,
            frecuencia="quincenal", proximo_vencimiento=date(2027, 1, 1),
        )
        r_q.avanzar()
        self.assertEqual(r_q.proximo_vencimiento, date(2027, 1, 16))

        # Anual desde 29-feb bisiesto: 2024-02-29 -> 2025-02-28 -> 2026-02-28 -> 2027-02-28 -> 2028-02-29
        r_a = Recurrente.objects.create(
            nombre="Anual", tipo="gasto", monto=5000,
            cuenta=self.debito, categoria=self.arriendo,
            frecuencia="anual", proximo_vencimiento=date(2024, 2, 29),
        )
        for esperado in (date(2025, 2, 28), date(2026, 2, 28), date(2027, 2, 28), date(2028, 2, 29)):
            r_a.avanzar()
            self.assertEqual(r_a.proximo_vencimiento, esperado)

    def test_confirmar_rechaza_cuenta_o_categoria_archivada(self):
        rec_cta = Recurrente.objects.create(
            nombre="Cta arch", tipo="gasto", monto=10000,
            cuenta=self.debito, categoria=self.arriendo,
            frecuencia="mensual", proximo_vencimiento=date(2026, 12, 10), activo=True,
        )
        Cuenta.objects.filter(pk=self.debito.pk).update(archivada=True)
        with patch("planificacion.views.timezone.localdate", return_value=date(2026, 12, 15)):
            r1 = self.post_json(f"/planificado/{rec_cta.id}/confirmar/", {
                "monto": 10000, "fecha": "2026-12-10", "nota": "x",
            })
        self.assertEqual(r1.status_code, 400)
        self.assertEqual(Movimiento.objects.count(), 0)

        Cuenta.objects.filter(pk=self.debito.pk).update(archivada=False)
        Categoria.objects.filter(pk=self.arriendo.pk).update(archivada=True)
        with patch("planificacion.views.timezone.localdate", return_value=date(2026, 12, 15)):
            r2 = self.post_json(f"/planificado/{rec_cta.id}/confirmar/", {
                "monto": 10000, "fecha": "2026-12-10", "nota": "x",
            })
        self.assertEqual(r2.status_code, 400)
        self.assertEqual(Movimiento.objects.count(), 0)


class MetasYSuscripcionesTests(TestCase):
    def setUp(self):
        self.debito = Cuenta.objects.create(
            nombre="Débito", tipo="débito", saldo_inicial=200000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=True,
        )
        self.efectivo = Cuenta.objects.create(
            nombre="Efectivo", tipo="efectivo", saldo_inicial=50000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=True,
        )
        self.ahorro = Cuenta.objects.create(
            nombre="Ahorro", tipo="ahorro", saldo_inicial=100000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=False,
        )
        self.cat_g = Categoria.objects.create(nombre="Suscripciones", tipo="gasto", color="#D95D5D")

    def post_json(self, url, payload):
        return self.client.post(url, json.dumps(payload), content_type="application/json")

    def test_metas_aportes_y_retiros_rn14(self):
        from .models import Meta
        r = self.client.get("/metas/")
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "metas.html")

        ok = self.post_json("/metas/crear/", {
            "nombre": "Notebook", "monto_objetivo": 500000, "fecha_objetivo": "2027-06-30",
        })
        self.assertEqual(ok.status_code, 200)
        meta = Meta.objects.get()

        # Rechazar asociar meta entre dos cuentas que no son ahorro
        bad = self.post_json("/cuentas/transferir/", {
            "origen": self.debito.id, "destino": self.efectivo.id,
            "monto": 10000, "fecha": "2026-12-10", "meta": meta.id,
        })
        self.assertEqual(bad.status_code, 400)

        # Aporte hacia ahorro (+150000)
        a1 = self.post_json("/cuentas/transferir/", {
            "origen": self.debito.id, "destino": self.ahorro.id,
            "monto": 150000, "fecha": "2026-12-10", "meta": meta.id,
        })
        self.assertEqual(a1.status_code, 200)

        # Retiro desde ahorro (-50000)
        a2 = self.post_json("/cuentas/transferir/", {
            "origen": self.ahorro.id, "destino": self.debito.id,
            "monto": 50000, "fecha": "2026-12-12", "meta": meta.id,
        })
        self.assertEqual(a2.status_code, 200)

        d = self.client.get("/metas/", HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertEqual(d["metas"][0]["avance"], 100000)
        self.assertEqual(d["metas"][0]["porcentaje"], 20)
        self.assertEqual(len(d["metas"][0]["aportes"]), 2)

        # Editar y toggle
        ed = self.post_json(f"/metas/{meta.id}/editar/", {
            "nombre": "Laptop", "monto_objetivo": 400000, "fecha_objetivo": None,
        })
        self.assertEqual(ed.status_code, 200)
        self.assertEqual(ed.json()["metas"][0]["porcentaje"], 25)
        tg = self.post_json(f"/metas/{meta.id}/toggle/", {})
        self.assertEqual(tg.status_code, 200)
        self.assertFalse(tg.json()["metas"][0]["activa"])

    def test_suscripciones_r09(self):
        Recurrente.objects.create(
            nombre="Spotify", tipo="gasto", monto=5000, cuenta=self.debito,
            categoria=self.cat_g, frecuencia="mensual", proximo_vencimiento=date(2027, 1, 10),
            es_suscripcion=True, activo=True,
        )
        Recurrente.objects.create(
            nombre="Dominio", tipo="gasto", monto=12000, cuenta=self.debito,
            categoria=self.cat_g, frecuencia="anual", proximo_vencimiento=date(2027, 5, 1),
            es_suscripcion=True, activo=True,
        )
        Recurrente.objects.create(
            nombre="Pausada", tipo="gasto", monto=9999, cuenta=self.debito,
            categoria=self.cat_g, frecuencia="mensual", proximo_vencimiento=date(2027, 1, 1),
            es_suscripcion=True, activo=False,
        )
        Recurrente.objects.create(
            nombre="Arriendo", tipo="gasto", monto=100000, cuenta=self.debito,
            categoria=self.cat_g, frecuencia="mensual", proximo_vencimiento=date(2027, 1, 5),
            es_suscripcion=False, activo=True,
        )
        d = self.client.get("/planificado/", HTTP_X_REQUESTED_WITH="fetch").json()
        self.assertEqual(len(d["suscripciones"]), 2)
        self.assertEqual(d["suscripciones_total_mensual"], 6000)
        self.assertEqual(d["suscripciones_total_anual"], 72000)
