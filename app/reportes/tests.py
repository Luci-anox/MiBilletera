from datetime import date
from unittest.mock import patch

from django.test import TestCase

from cuentas.models import Cuenta
from movimientos.models import Categoria, Movimiento


class ReportesBase(TestCase):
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
        self.transporte = Categoria.objects.create(nombre="Transporte", tipo="gasto", color="#4F83C5")
        self.beca = Categoria.objects.create(nombre="Junaeb", tipo="ingreso", color="#16A36A")

    def mov(self, fecha, tipo, monto, cuenta=None, destino=None, categoria=None, resta=False, nota=""):
        return Movimiento.objects.create(
            fecha=fecha, tipo=tipo, monto=monto,
            cuenta=cuenta or self.debito,
            cuenta_destino=destino,
            categoria=categoria,
            resta=resta,
            nota=nota,
        )

    def fetch(self, url):
        return self.client.get(url, HTTP_X_REQUESTED_WITH="fetch")


class InicioTests(ReportesBase):
    def test_rutas_inicio(self):
        r1 = self.client.get("/")
        r2 = self.client.get("/inicio/?mes=2026-01")
        r3 = self.fetch("/inicio/?mes=2026-01")
        self.assertEqual(r1.status_code, 200)
        self.assertTemplateUsed(r1, "inicio.html")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r3.status_code, 200)
        self.assertEqual(r3.json()["mes"], "2026-01")

    def test_saldos_y_exclusion_transferencias_ajustes(self):
        self.mov(date(2026, 3, 5), "ingreso", 50000, categoria=self.beca)
        self.mov(date(2026, 3, 6), "gasto", 12000, categoria=self.almuerzo)
        self.mov(date(2026, 3, 7), "transferencia", 30000, cuenta=self.debito, destino=self.ahorro)
        self.mov(date(2026, 3, 8), "ajuste", 2500, resta=True)
        self.mov(date(2026, 3, 9), "ajuste", 500, cuenta=self.efectivo, resta=False)
        # Otro mes no debe entrar a totales ni dona de marzo
        self.mov(date(2026, 2, 28), "gasto", 9999, categoria=self.transporte)

        d = self.fetch("/inicio/?mes=2026-03").json()
        # Disponible: efectivo (20000 + 500) + debito (150000 + 50000 - 12000 - 30000 - 2500 - 9999) = 166001
        # Ahorro: 80000 + 30000 = 110000
        # Total = 166001 + 110000 = 276001
        self.assertEqual(d["disponible"], 166001)
        self.assertEqual(d["total"], 276001)
        self.assertEqual((d["ingresos"], d["gastos"], d["balance"]), (50000, 12000, 38000))
        self.assertEqual(d["categorias_gasto"], [{"nombre": "Almuerzo", "color": "#D95D5D", "monto": 12000}])

    def test_dona_ordenada_y_ultimos_limite_6(self):
        self.mov(date(2026, 4, 1), "gasto", 2000, categoria=self.almuerzo)
        self.mov(date(2026, 4, 2), "gasto", 5000, categoria=self.transporte)
        self.mov(date(2026, 4, 3), "gasto", 4000, categoria=self.almuerzo)
        for dia in range(4, 9):
            self.mov(date(2026, 4, dia), "ingreso", 1000, categoria=self.beca, nota=f"d{dia}")

        d = self.fetch("/inicio/?mes=2026-04").json()
        self.assertEqual(
            [(c["nombre"], c["monto"]) for c in d["categorias_gasto"]],
            [("Almuerzo", 6000), ("Transporte", 5000)],
        )
        self.assertEqual(len(d["ultimos"]), 6)
        self.assertEqual(d["ultimos"][0]["fecha"], "2026-04-08")
        self.assertEqual(d["mes_ant"], "2026-03")
        self.assertEqual(d["mes_sig"], "2026-05")

    def test_cambio_de_anio_en_selector_mes(self):
        d_ene = self.fetch("/inicio/?mes=2026-01").json()
        d_dic = self.fetch("/inicio/?mes=2026-12").json()
        self.assertEqual(d_ene["mes_ant"], "2025-12")
        self.assertEqual(d_dic["mes_sig"], "2027-01")

    def test_credito_fuera_de_disponible(self):
        tc = Cuenta.objects.create(
            nombre="TC", tipo="crédito", saldo_inicial=-5000,
            fecha_saldo_inicial=date(2026, 1, 1), es_disponible=False,
        )
        self.mov(date(2026, 5, 1), "gasto", 3000, cuenta=tc, categoria=self.almuerzo)
        d = self.fetch("/inicio/?mes=2026-05").json()
        self.assertEqual(d["disponible"], 170000)
        self.assertEqual(d["total"], 242000)


class AnualTests(ReportesBase):
    def test_anio_vacio(self):
        r = self.client.get("/anual/?anio=2026")
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "anual.html")
        d = self.fetch("/anual/?anio=2026").json()
        self.assertEqual(len(d["meses"]), 12)
        self.assertEqual(d["totales"], {"ingresos": 0, "gastos": 0, "balance": 0})
        self.assertEqual(d["promedio"], {"ingresos": 0, "gastos": 0, "balance": 0})
        self.assertEqual(d["meses_con_movs"], 0)
        self.assertEqual(d["evolucion"]["total"], [250000] * 12)

    def test_tabla_acumulado_promedio_y_exclusiones(self):
        # Enero: +100000, -40000 => bal +60000, acum +60000
        self.mov(date(2026, 1, 5), "ingreso", 100000, categoria=self.beca)
        self.mov(date(2026, 1, 10), "gasto", 40000, categoria=self.almuerzo)
        self.mov(date(2026, 1, 12), "transferencia", 20000, cuenta=self.debito, destino=self.ahorro)
        self.mov(date(2026, 1, 15), "ajuste", 5000, resta=True)
        # Marzo: +0, -20000 => bal -20000, acum +40000
        self.mov(date(2026, 3, 2), "gasto", 20000, categoria=self.transporte)
        # Febrero y resto en 0

        d = self.fetch("/anual/?anio=2026").json()
        ene, feb, mar = d["meses"][0], d["meses"][1], d["meses"][2]
        self.assertEqual((ene["ingresos"], ene["gastos"], ene["balance"], ene["acumulado"]), (100000, 40000, 60000, 60000))
        self.assertEqual((feb["ingresos"], feb["gastos"], feb["balance"], feb["acumulado"]), (0, 0, 0, 60000))
        self.assertEqual((mar["ingresos"], mar["gastos"], mar["balance"], mar["acumulado"]), (0, 20000, -20000, 40000))
        self.assertEqual(d["meses"][11]["acumulado"], 40000)
        self.assertEqual(d["totales"], {"ingresos": 100000, "gastos": 60000, "balance": 40000})
        self.assertEqual(d["meses_con_movs"], 2)
        self.assertEqual(d["promedio"], {"ingresos": 50000, "gastos": 30000, "balance": 20000})

        por_cta = {c["nombre"]: c["valores"] for c in d["evolucion"]["cuentas"]}
        # Débito ene: 150000 + 100000 - 40000 - 20000 - 5000 = 185000; mar: 165000
        # Ahorro ene: 80000 + 20000 = 100000
        # Efectivo: 20000 siempre
        self.assertEqual(por_cta["Efectivo"][0], 20000)
        self.assertEqual(por_cta["Débito"][0], 185000)
        self.assertEqual(por_cta["Débito"][1], 185000)
        self.assertEqual(por_cta["Débito"][2], 165000)
        self.assertEqual(por_cta["Ahorro"][0], 100000)
        self.assertEqual(d["evolucion"]["total"][0], 305000)
        self.assertEqual(d["evolucion"]["total"][2], 285000)

    def test_evolucion_considera_movs_previos_y_fecha_saldo_inicial(self):
        self.mov(date(2025, 12, 20), "ingreso", 10000, cuenta=self.efectivo, categoria=self.beca)
        Cuenta.objects.create(
            nombre="Nueva", tipo="ahorro", saldo_inicial=50000,
            fecha_saldo_inicial=date(2026, 6, 1), es_disponible=False,
        )
        d = self.fetch("/anual/?anio=2026").json()
        por_cta = {c["nombre"]: c["valores"] for c in d["evolucion"]["cuentas"]}
        self.assertEqual(por_cta["Efectivo"][0], 30000)
        self.assertEqual(por_cta["Nueva"][4], 0)
        self.assertEqual(por_cta["Nueva"][5], 50000)
        self.assertEqual(d["evolucion"]["total"][4], 260000)
        self.assertEqual(d["evolucion"]["total"][5], 310000)

    def test_evolucion_meses_futuros_vacios(self):
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            self.mov(date(2027, 1, 5), "ingreso", 10000, cuenta=self.debito, categoria=self.beca)
            d = self.fetch("/anual/?anio=2027").json()
        self.assertEqual(d["evolucion"]["total"][0], 260000)
        self.assertEqual(d["evolucion"]["total"][1:], [None] * 11)
        for cta in d["evolucion"]["cuentas"]:
            self.assertIsNotNone(cta["valores"][0])
            self.assertEqual(cta["valores"][1:], [None] * 11)


class CalendarioYEvolucionDiariaTests(ReportesBase):
    def test_calendario_y_totales_semanales(self):
        # Enero 2027 empieza en viernes (weekday=4)
        self.mov(date(2027, 1, 1), "ingreso", 50000, categoria=self.beca)
        self.mov(date(2027, 1, 3), "gasto", 10000, categoria=self.almuerzo)
        # Transferencia y ajuste no deben entrar a totales diarios ni semanales
        self.mov(date(2027, 1, 4), "transferencia", 20000, cuenta=self.debito, destino=self.ahorro)
        self.mov(date(2027, 1, 4), "ajuste", 1500, resta=True)
        self.mov(date(2027, 1, 5), "gasto", 5000, categoria=self.transporte)

        r = self.client.get("/calendario/?mes=2027-01")
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, "calendario.html")

        d = self.fetch("/calendario/?mes=2027-01").json()
        self.assertEqual(d["primer_dia_semana"], 4)
        self.assertEqual(d["dias_mes"], 31)
        self.assertEqual((d["total_ingresos"], d["total_gastos"]), (50000, 15000))
        self.assertEqual(d["totales_dia"]["1"], {"ingresos": 50000, "gastos": 0})
        self.assertEqual(d["totales_dia"]["3"], {"ingresos": 0, "gastos": 10000})
        self.assertNotIn("4", d["totales_dia"])
        # En el detalle del día 4 sí aparecen transferencia y ajuste
        self.assertEqual(len(d["movimientos_dia"]["4"]), 2)
        # Semanas cortadas en los límites del mes
        self.assertEqual(d["semanas"][0], {"inicio": 1, "fin": 3, "ingresos": 50000, "gastos": 10000})
        self.assertEqual(d["semanas"][1], {"inicio": 4, "fin": 10, "ingresos": 0, "gastos": 5000})

    def test_evolucion_diaria_con_previos_y_futuros_vacios(self):
        self.mov(date(2026, 12, 31), "ingreso", 10000, cuenta=self.efectivo, categoria=self.beca)
        Cuenta.objects.create(
            nombre="Nueva", tipo="ahorro", saldo_inicial=40000,
            fecha_saldo_inicial=date(2027, 1, 3), es_disponible=False,
        )
        self.mov(date(2027, 1, 2), "gasto", 5000, cuenta=self.debito, categoria=self.almuerzo)
        self.mov(date(2027, 1, 3), "transferencia", 20000, cuenta=self.debito, destino=self.ahorro)
        self.mov(date(2027, 1, 4), "ajuste", 2500, cuenta=self.debito, resta=True)

        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 5)):
            d = self.fetch("/anual/evolucion-diaria/?mes=2027-01").json()

        self.assertEqual(len(d["labels"]), 31)
        # Día 1: 20k+10k + 150k + 80k = 260000
        self.assertEqual(d["total"][0], 260000)
        # Día 2: -5k gasto = 255000
        self.assertEqual(d["total"][1], 255000)
        # Día 3: +40k cuenta Nueva (transferencia no cambia total) = 295000
        self.assertEqual(d["total"][2], 295000)
        # Día 4: -2500 ajuste = 292500
        self.assertEqual(d["total"][3], 292500)
        # Día 5: sin cambios = 292500
        self.assertEqual(d["total"][4], 292500)
        # Días 6..31 futuros -> None
        self.assertEqual(d["total"][5:], [None] * 26)
        por_cta = {c["nombre"]: c["valores"] for c in d["cuentas"]}
        self.assertEqual(por_cta["Nueva"][1], 0)
        self.assertEqual(por_cta["Nueva"][2], 40000)
        self.assertEqual(por_cta["Ahorro"][2], 100000)

    def test_libre_por_dia_sin_descontar_recurrentes_y_proximos_pagos(self):
        from planificacion.models import Recurrente
        Recurrente.objects.create(
            nombre="Arriendo", tipo="gasto", monto=30000,
            cuenta=self.debito, categoria=self.almuerzo,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 20), activo=True,
        )
        # Hoy 15/01/2027 -> 17 días restantes. Disponible = 170000.
        # Pendientes = 30000, Disponible real = 140000, Libre por día = 140000 // 17 = 8235.
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            d = self.fetch("/inicio/?mes=2027-01").json()
            d_otro = self.fetch("/inicio/?mes=2027-02").json()
        self.assertTrue(d["es_mes_actual"])
        self.assertEqual(d["dias_restantes"], 17)
        self.assertEqual(d["pendientes_gasto_mes"], 30000)
        self.assertEqual(d["disponible_real"], 140000)
        self.assertEqual(d["libre_por_dia"], 8235)
        self.assertFalse(d["libre_alerta"])
        self.assertEqual(len(d["proximos_pagos"]), 1)
        self.assertEqual(d["proximos_pagos"][0]["nombre"], "Arriendo")
        # En otro mes no aplica R-10 ni F-12
        self.assertFalse(d_otro["es_mes_actual"])
        self.assertEqual(d_otro["pendientes_gasto_mes"], 0)
        self.assertEqual(d_otro["disponible_real"], 170000)
        self.assertIsNone(d_otro["libre_por_dia"])

    def test_r10_repeticiones_atrasados_y_solo_mes_actual(self):
        from planificacion.models import Recurrente
        # Semanal desde 2027-01-10 -> 10, 17, 24, 31 (4 * 5000 = 20000)
        Recurrente.objects.create(
            nombre="Almuerzo semanal", tipo="gasto", monto=5000,
            cuenta=self.debito, categoria=self.almuerzo,
            frecuencia="semanal", proximo_vencimiento=date(2027, 1, 10), activo=True,
        )
        # Quincenal (+15) desde 2027-01-01 -> 1, 16, 31 (3 * 10000 = 30000)
        Recurrente.objects.create(
            nombre="Pasajes quincenal", tipo="gasto", monto=10000,
            cuenta=self.debito, categoria=self.transporte,
            frecuencia="quincenal", proximo_vencimiento=date(2027, 1, 1), activo=True,
        )
        # Mensual atrasado desde 2026-12-20 -> dic 20 + ene 20 (2 * 15000 = 30000)
        Recurrente.objects.create(
            nombre="Internet", tipo="gasto", monto=15000,
            cuenta=self.debito, categoria=self.almuerzo,
            frecuencia="mensual", proximo_vencimiento=date(2026, 12, 20), activo=True,
        )
        # Ingreso recurrente e inactivo no deben descontarse
        Recurrente.objects.create(
            nombre="Beca", tipo="ingreso", monto=50000,
            cuenta=self.debito, categoria=self.beca,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 5), activo=True,
        )
        Recurrente.objects.create(
            nombre="Pausado", tipo="gasto", monto=99999,
            cuenta=self.debito, categoria=self.almuerzo,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 5), activo=False,
        )
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            d = self.fetch("/inicio/?mes=2027-01").json()
        # Total pendientes = 20000 + 30000 + 30000 = 80000; disponible_real = 170000 - 80000 = 90000
        self.assertEqual(d["pendientes_gasto_mes"], 80000)
        self.assertEqual(d["disponible_real"], 90000)
        self.assertEqual(d["libre_por_dia"], 90000 // 17)

    def test_libre_por_dia_alerta_en_cero(self):
        self.mov(date(2027, 1, 5), "gasto", 200000, cuenta=self.debito, categoria=self.almuerzo)
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            d = self.fetch("/inicio/?mes=2027-01").json()
        self.assertEqual(d["libre_por_dia"], 0)
        self.assertTrue(d["libre_alerta"])


class Bloque4ReportesTests(ReportesBase):
    def test_n03_dias_sin_registrar_y_calendario_sin_gastos(self):
        from movimientos.models import DiaSinGastos
        self.mov(date(2027, 1, 14), "gasto", 1000, categoria=self.almuerzo)
        DiaSinGastos.objects.create(fecha=date(2027, 1, 12))
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            d = self.fetch("/inicio/?mes=2027-01").json()
            cal = self.fetch("/calendario/?mes=2027-01").json()
        # 14 días (01-ene a 14-ene) menos 14-ene (mov) y 12-ene (sin gastos) => 12 días
        self.assertEqual(len(d["dias_sin_registrar"]), 12)
        self.assertNotIn("2027-01-15", d["dias_sin_registrar"])
        self.assertNotIn("2027-01-14", d["dias_sin_registrar"])
        self.assertNotIn("2027-01-12", d["dias_sin_registrar"])
        self.assertIn("2027-01-13", d["dias_sin_registrar"])
        self.assertEqual(cal["dias_sin_gastos"], ["2027-01-12"])

    def test_reparto_503020_y_sin_ingresos_f14(self):
        gusto = Categoria.objects.create(nombre="Salidas", tipo="gasto", color="#4F83C5", clasificacion="gusto")
        self.almuerzo.clasificacion = "necesidad"
        self.almuerzo.save()

        # Sin ingresos
        r_vacio = self.client.get("/reparto/?mes=2027-02")
        self.assertEqual(r_vacio.status_code, 200)
        self.assertTemplateUsed(r_vacio, "reparto.html")
        d0 = self.fetch("/reparto/?mes=2027-02").json()
        self.assertEqual(d0["reparto"]["ingresos"], 0)
        self.assertEqual(d0["reparto"]["necesidades"]["pct"], 0)

        # Con ingresos 100k: necesidad 50k (50%), gusto 30k (30%), ahorro neto 20k (30k - 10k = 20%)
        self.mov(date(2027, 1, 2), "ingreso", 100000, categoria=self.beca)
        self.mov(date(2027, 1, 3), "gasto", 50000, categoria=self.almuerzo)
        self.mov(date(2027, 1, 4), "gasto", 30000, categoria=gusto)
        self.mov(date(2027, 1, 5), "transferencia", 30000, cuenta=self.debito, destino=self.ahorro)
        self.mov(date(2027, 1, 6), "transferencia", 10000, cuenta=self.ahorro, destino=self.debito)

        d = self.fetch("/reparto/?mes=2027-01").json()
        rep = d["reparto"]
        self.assertEqual(rep["ingresos"], 100000)
        self.assertEqual((rep["necesidades"]["monto"], rep["necesidades"]["pct"]), (50000, 50))
        self.assertEqual((rep["gustos"]["monto"], rep["gustos"]["pct"]), (30000, 30))
        self.assertEqual((rep["ahorro"]["monto"], rep["ahorro"]["pct"]), (20000, 20))

    def test_proyeccion_fin_de_mes_f20(self):
        from planificacion.models import Recurrente
        # Hoy 15/01/2027 -> días transcurridos=15, días restantes=17.
        # Disponible inicial = 170000. Gasto variable 15000 -> disponible=155000, prom=1000/día.
        Movimiento.objects.create(
            fecha=date(2027, 1, 10), tipo="gasto", monto=15000,
            cuenta=self.debito, categoria=self.almuerzo, naturaleza="variable",
        )
        # Gasto fijo no entra al promedio variable
        Movimiento.objects.create(
            fecha=date(2027, 1, 5), tipo="gasto", monto=25000,
            cuenta=self.debito, categoria=self.almuerzo, naturaleza="fijo",
        )
        # Ahora disponible = 170000 - 15000 - 25000 = 130000
        Recurrente.objects.create(
            nombre="Beca pend", tipo="ingreso", monto=40000,
            cuenta=self.debito, categoria=self.beca,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 20), activo=True,
        )
        Recurrente.objects.create(
            nombre="Arriendo pend", tipo="gasto", monto=30000,
            cuenta=self.debito, categoria=self.almuerzo,
            frecuencia="mensual", proximo_vencimiento=date(2027, 1, 25), activo=True,
        )
        with patch("reportes.servicio.timezone.localdate", return_value=date(2027, 1, 15)):
            d = self.fetch("/reparto/?mes=2027-01").json()
        p = d["proyeccion"]
        self.assertEqual(p["disponible"], 130000)
        self.assertEqual(p["pendientes_ingreso"], 40000)
        self.assertEqual(p["pendientes_gasto"], 30000)
        self.assertEqual(p["promedio_diario_variable"], 1000)
        self.assertEqual(p["gasto_variable_proyectado"], 17000)
        # 130000 + 40000 - 30000 - 17000 = 123000
        self.assertEqual(p["saldo_proyectado"], 123000)

