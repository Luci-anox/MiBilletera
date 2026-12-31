import calendar
from collections import defaultdict
from datetime import date, timedelta

from django.db.models import Case, F, IntegerField, Sum, When
from django.db.models.functions import ExtractDay, ExtractMonth
from django.utils import timezone

from cuentas.models import Cuenta
from movimientos.models import DiaSinGastos, Movimiento
from planificacion.models import Recurrente

MESES_ES = (
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def _deltas_por_cuenta(qs):
    """Suma con signo de los movimientos de qs agrupada por cuenta."""
    deltas = defaultdict(int)
    directos = (
        qs.values("cuenta_id")
        .annotate(
            s=Sum(
                Case(
                    When(tipo="ingreso", then=F("monto")),
                    When(tipo="gasto", then=-F("monto")),
                    When(tipo="transferencia", then=-F("monto")),
                    When(tipo="ajuste", resta=False, then=F("monto")),
                    When(tipo="ajuste", resta=True, then=-F("monto")),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )
    for fila in directos:
        deltas[fila["cuenta_id"]] += fila["s"] or 0

    entradas = (
        qs.filter(tipo="transferencia", cuenta_destino__isnull=False)
        .values("cuenta_destino_id")
        .annotate(s=Sum("monto"))
    )
    for fila in entradas:
        deltas[fila["cuenta_destino_id"]] += fila["s"] or 0

    return deltas


def _deltas_mensuales_por_cuenta(qs):
    """Suma con signo de los movimientos de qs agrupada por (cuenta_id, mes)."""
    deltas = defaultdict(lambda: defaultdict(int))
    directos = (
        qs.annotate(m=ExtractMonth("fecha"))
        .values("cuenta_id", "m")
        .annotate(
            s=Sum(
                Case(
                    When(tipo="ingreso", then=F("monto")),
                    When(tipo="gasto", then=-F("monto")),
                    When(tipo="transferencia", then=-F("monto")),
                    When(tipo="ajuste", resta=False, then=F("monto")),
                    When(tipo="ajuste", resta=True, then=-F("monto")),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )
    for fila in directos:
        deltas[fila["cuenta_id"]][fila["m"]] += fila["s"] or 0

    entradas = (
        qs.filter(tipo="transferencia", cuenta_destino__isnull=False)
        .annotate(m=ExtractMonth("fecha"))
        .values("cuenta_destino_id", "m")
        .annotate(s=Sum("monto"))
    )
    for fila in entradas:
        deltas[fila["cuenta_destino_id"]][fila["m"]] += fila["s"] or 0

    return deltas


def datos_inicio(anio, mes):
    hoy = timezone.localdate()
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, ultimo_dia)

    cuentas = list(Cuenta.objects.all().order_by("id"))
    deltas_actual = _deltas_por_cuenta(Movimiento.objects.all())
    disponible = 0
    total = 0
    for c in cuentas:
        saldo = c.saldo_inicial + deltas_actual[c.id]
        if c.es_disponible:
            disponible += saldo
        total += saldo

    movs_mes = Movimiento.objects.filter(fecha__range=(inicio, fin))
    totales = movs_mes.aggregate(
        ingresos=Sum(
            Case(When(tipo="ingreso", then=F("monto")), default=0, output_field=IntegerField())
        ),
        gastos=Sum(
            Case(When(tipo="gasto", then=F("monto")), default=0, output_field=IntegerField())
        ),
    )
    ingresos = totales["ingresos"] or 0
    gastos = totales["gastos"] or 0

    por_cat = list(
        movs_mes.filter(tipo="gasto")
        .values("categoria__nombre", "categoria__color")
        .annotate(total=Sum("monto"))
        .order_by("-total", "categoria__nombre")
    )
    categorias_gasto = [
        {
            "nombre": r["categoria__nombre"],
            "color": r["categoria__color"],
            "monto": r["total"],
        }
        for r in por_cat
    ]

    ultimos_qs = (
        movs_mes.select_related("cuenta", "cuenta_destino", "categoria")
        .order_by("-fecha", "-id")[:6]
    )
    ultimos = [
        {
            "fecha": m.fecha.isoformat(),
            "tipo": m.tipo,
            "monto": m.monto,
            "resta": m.resta,
            "categoria": m.categoria.nombre if m.categoria_id else "",
            "color": m.categoria.color if m.categoria_id else "",
            "cuenta": m.cuenta.nombre,
            "destino": m.cuenta_destino.nombre if m.cuenta_destino_id else "",
            "nota": m.nota,
        }
        for m in ultimos_qs
    ]

    es_mes_actual = (anio == hoy.year and mes == hoy.month)
    fin_mes_actual = date(hoy.year, hoy.month, calendar.monthrange(hoy.year, hoy.month)[1])
    prox_qs = (
        Recurrente.objects
        .filter(activo=True, proximo_vencimiento__lte=fin_mes_actual)
        .select_related("cuenta", "categoria")
        .order_by("proximo_vencimiento", "nombre", "id")
    )
    proximos_pagos = []
    pendientes_gasto_mes = 0
    for r in prox_qs:
        proximos_pagos.append({
            "id": r.id,
            "nombre": r.nombre,
            "tipo": r.tipo,
            "monto": r.monto,
            "cuenta": r.cuenta.nombre,
            "categoria": r.categoria.nombre,
            "proximo_vencimiento": r.proximo_vencimiento.isoformat(),
            "atrasado": r.proximo_vencimiento < hoy,
        })
        if es_mes_actual and r.tipo == "gasto":
            fecha_occ = r.proximo_vencimiento
            while fecha_occ <= fin_mes_actual:
                pendientes_gasto_mes += r.monto
                fecha_occ = r.calcular_siguiente_fecha(desde=fecha_occ)

    disponible_real = disponible - pendientes_gasto_mes
    if es_mes_actual:
        dias_restantes = ultimo_dia - hoy.day + 1
        libre_por_dia = max(0, disponible_real // dias_restantes)
        libre_alerta = disponible_real <= 0 or libre_por_dia <= 0
    else:
        dias_restantes = None
        libre_por_dia = None
        libre_alerta = False

    # N-03: días de los últimos 14 (hasta ayer) sin movimientos ni marca "sin gastos"
    desde_14 = hoy - timedelta(days=14)
    ayer = hoy - timedelta(days=1)
    con_mov = set(
        Movimiento.objects.filter(fecha__range=(desde_14, ayer)).values_list("fecha", flat=True)
    )
    con_marca = set(
        DiaSinGastos.objects.filter(fecha__range=(desde_14, ayer)).values_list("fecha", flat=True)
    )
    registrados = con_mov | con_marca
    dias_sin_registrar = [
        (hoy - timedelta(days=i)).isoformat()
        for i in range(1, 15)
        if (hoy - timedelta(days=i)) not in registrados
    ]

    mes_ant = f"{anio - 1}-12" if mes == 1 else f"{anio}-{mes - 1:02d}"
    mes_sig = f"{anio + 1}-01" if mes == 12 else f"{anio}-{mes + 1:02d}"

    return {
        "mes": f"{anio}-{mes:02d}",
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "mes_ant": mes_ant,
        "mes_sig": mes_sig,
        "hoy": hoy.isoformat(),
        "es_mes_actual": es_mes_actual,
        "disponible": disponible,
        "disponible_real": disponible_real,
        "pendientes_gasto_mes": pendientes_gasto_mes,
        "dias_restantes": dias_restantes,
        "libre_por_dia": libre_por_dia,
        "libre_alerta": libre_alerta,
        "total": total,
        "ingresos": ingresos,
        "gastos": gastos,
        "balance": ingresos - gastos,
        "categorias_gasto": categorias_gasto,
        "proximos_pagos": proximos_pagos,
        "dias_sin_registrar": dias_sin_registrar,
        "ultimos": ultimos,
    }


def datos_anual(anio):
    hoy = timezone.localdate()
    inicio_anio = date(anio, 1, 1)
    fin_anio = date(anio, 12, 31)

    ing_por_mes = {m: 0 for m in range(1, 13)}
    gas_por_mes = {m: 0 for m in range(1, 13)}
    resumen = (
        Movimiento.objects.filter(
            fecha__range=(inicio_anio, fin_anio),
            tipo__in=("ingreso", "gasto"),
        )
        .annotate(m=ExtractMonth("fecha"))
        .values("m", "tipo")
        .annotate(total=Sum("monto"))
    )
    for r in resumen:
        if r["tipo"] == "ingreso":
            ing_por_mes[r["m"]] = r["total"] or 0
        else:
            gas_por_mes[r["m"]] = r["total"] or 0

    meses = []
    acumulado = 0
    total_ingresos = 0
    total_gastos = 0
    meses_con_movs = 0

    for m in range(1, 13):
        ing = ing_por_mes[m]
        gas = gas_por_mes[m]
        bal = ing - gas
        acumulado += bal
        total_ingresos += ing
        total_gastos += gas
        if ing or gas:
            meses_con_movs += 1
        nota = f"(al {hoy.strftime('%d/%m')})" if (anio == hoy.year and m == hoy.month) else ""
        meses.append({
            "mes": m,
            "nombre": MESES_ES[m],
            "abrev": MESES_ES[m][:3],
            "nota": nota,
            "ingresos": ing,
            "gastos": gas,
            "balance": bal,
            "acumulado": acumulado,
        })

    total_balance = total_ingresos - total_gastos
    if meses_con_movs:
        prom_ingresos = round(total_ingresos / meses_con_movs)
        prom_gastos = round(total_gastos / meses_con_movs)
        prom_balance = round(total_balance / meses_con_movs)
    else:
        prom_ingresos = 0
        prom_gastos = 0
        prom_balance = 0

    # Evolución mensual del patrimonio (total y por cuenta)
    cuentas = list(Cuenta.objects.all().order_by("id"))
    deltas_previos = _deltas_por_cuenta(Movimiento.objects.filter(fecha__lt=inicio_anio))
    deltas_anio = _deltas_mensuales_por_cuenta(Movimiento.objects.filter(fecha__range=(inicio_anio, fin_anio)))

    acum_cuenta = {c.id: deltas_previos[c.id] for c in cuentas}
    series_cuenta = {c.id: [] for c in cuentas}
    serie_total = []

    for m in range(1, 13):
        if date(anio, m, 1) > hoy:
            for c in cuentas:
                series_cuenta[c.id].append(None)
            serie_total.append(None)
            continue
        fin_mes = date(anio, m, calendar.monthrange(anio, m)[1])
        total_mes = 0
        for c in cuentas:
            acum_cuenta[c.id] += deltas_anio[c.id][m]
            saldo_ini = c.saldo_inicial if c.fecha_saldo_inicial <= fin_mes else 0
            saldo_mes = saldo_ini + acum_cuenta[c.id]
            series_cuenta[c.id].append(saldo_mes)
            total_mes += saldo_mes
        serie_total.append(total_mes)

    mes_def_evo = hoy.month if anio == hoy.year else 1
    return {
        "anio": anio,
        "anio_ant": anio - 1,
        "anio_sig": anio + 1,
        "meses": meses,
        "meses_con_movs": meses_con_movs,
        "totales": {
            "ingresos": total_ingresos,
            "gastos": total_gastos,
            "balance": total_balance,
        },
        "promedio": {
            "ingresos": prom_ingresos,
            "gastos": prom_gastos,
            "balance": prom_balance,
        },
        "evolucion": {
            "labels": [MESES_ES[m][:3] for m in range(1, 13)],
            "total": serie_total,
            "cuentas": [
                {
                    "id": c.id,
                    "nombre": c.nombre + (" (archivada)" if c.archivada else ""),
                    "valores": series_cuenta[c.id],
                }
                for c in cuentas
            ],
        },
        "evolucion_diaria": datos_evolucion_diaria(anio, mes_def_evo),
    }


def _deltas_diarios_por_cuenta(qs):
    """Suma con signo de los movimientos de qs agrupada por (cuenta_id, dia)."""
    deltas = defaultdict(lambda: defaultdict(int))
    directos = (
        qs.annotate(d=ExtractDay("fecha"))
        .values("cuenta_id", "d")
        .annotate(
            s=Sum(
                Case(
                    When(tipo="ingreso", then=F("monto")),
                    When(tipo="gasto", then=-F("monto")),
                    When(tipo="transferencia", then=-F("monto")),
                    When(tipo="ajuste", resta=False, then=F("monto")),
                    When(tipo="ajuste", resta=True, then=-F("monto")),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )
    for fila in directos:
        deltas[fila["cuenta_id"]][fila["d"]] += fila["s"] or 0

    entradas = (
        qs.filter(tipo="transferencia", cuenta_destino__isnull=False)
        .annotate(d=ExtractDay("fecha"))
        .values("cuenta_destino_id", "d")
        .annotate(s=Sum("monto"))
    )
    for fila in entradas:
        deltas[fila["cuenta_destino_id"]][fila["d"]] += fila["s"] or 0

    return deltas


def datos_evolucion_diaria(anio, mes):
    """Evolución diaria del patrimonio total y por cuenta para un mes (F-21)."""
    hoy = timezone.localdate()
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, ultimo_dia)

    cuentas = list(Cuenta.objects.all().order_by("id"))
    deltas_previos = _deltas_por_cuenta(Movimiento.objects.filter(fecha__lt=inicio))
    deltas_mes = _deltas_diarios_por_cuenta(Movimiento.objects.filter(fecha__range=(inicio, fin)))

    acum_cuenta = {c.id: deltas_previos[c.id] for c in cuentas}
    series_cuenta = {c.id: [] for c in cuentas}
    serie_total = []

    for d in range(1, ultimo_dia + 1):
        dia_fecha = date(anio, mes, d)
        if dia_fecha > hoy:
            for c in cuentas:
                series_cuenta[c.id].append(None)
            serie_total.append(None)
            continue
        total_dia = 0
        for c in cuentas:
            acum_cuenta[c.id] += deltas_mes[c.id][d]
            saldo_ini = c.saldo_inicial if c.fecha_saldo_inicial <= dia_fecha else 0
            saldo_dia = saldo_ini + acum_cuenta[c.id]
            series_cuenta[c.id].append(saldo_dia)
            total_dia += saldo_dia
        serie_total.append(total_dia)

    return {
        "anio": anio,
        "mes": mes,
        "mes_iso": f"{anio}-{mes:02d}",
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "labels": [str(d) for d in range(1, ultimo_dia + 1)],
        "total": serie_total,
        "cuentas": [
            {
                "id": c.id,
                "nombre": c.nombre + (" (archivada)" if c.archivada else ""),
                "valores": series_cuenta[c.id],
            }
            for c in cuentas
        ],
    }


def datos_calendario(anio, mes):
    """Calendario mensual con totales por día y por semana Lun-Dom (F-16, F-18)."""
    hoy = timezone.localdate()
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, ultimo_dia)
    primer_dia_semana = inicio.weekday()  # 0=lunes .. 6=domingo

    qs = (
        Movimiento.objects
        .filter(fecha__range=(inicio, fin))
        .select_related("cuenta", "cuenta_destino", "categoria")
        .order_by("-fecha", "-id")
    )

    totales_dia = {}
    movimientos_dia = defaultdict(list)
    total_ingresos = 0
    total_gastos = 0

    for m in qs:
        dia_key = str(m.fecha.day)
        if m.tipo in ("ingreso", "gasto"):
            t = totales_dia.setdefault(dia_key, {"ingresos": 0, "gastos": 0})
            if m.tipo == "ingreso":
                t["ingresos"] += m.monto
                total_ingresos += m.monto
            else:
                t["gastos"] += m.monto
                total_gastos += m.monto
        movimientos_dia[dia_key].append({
            "id": m.id,
            "fecha": m.fecha.isoformat(),
            "tipo": m.tipo,
            "monto": m.monto,
            "resta": m.resta,
            "categoria": m.categoria.nombre if m.categoria_id else "",
            "color": m.categoria.color if m.categoria_id else "",
            "cuenta": m.cuenta.nombre,
            "destino": m.cuenta_destino.nombre if m.cuenta_destino_id else "",
            "nota": m.nota,
        })

    semanas = []
    celdas_totales = ((primer_dia_semana + ultimo_dia + 6) // 7) * 7
    sem_ing = 0
    sem_gas = 0
    sem_ini = None
    sem_fin = None
    for c in range(celdas_totales):
        d = c - primer_dia_semana + 1
        if 1 <= d <= ultimo_dia:
            if sem_ini is None:
                sem_ini = d
            sem_fin = d
            t = totales_dia.get(str(d))
            if t:
                sem_ing += t["ingresos"]
                sem_gas += t["gastos"]
        if c % 7 == 6:
            semanas.append({
                "inicio": sem_ini,
                "fin": sem_fin,
                "ingresos": sem_ing,
                "gastos": sem_gas,
            })
            sem_ing = 0
            sem_gas = 0
            sem_ini = None
            sem_fin = None

    dias_sin_gastos = [
        f.isoformat()
        for f in DiaSinGastos.objects.filter(fecha__range=(inicio, fin)).values_list("fecha", flat=True)
    ]

    mes_ant = f"{anio - 1}-12" if mes == 1 else f"{anio}-{mes - 1:02d}"
    mes_sig = f"{anio + 1}-01" if mes == 12 else f"{anio}-{mes + 1:02d}"

    return {
        "anio": anio,
        "mes": f"{anio}-{mes:02d}",
        "mes_num": mes,
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "mes_ant": mes_ant,
        "mes_sig": mes_sig,
        "hoy": hoy.isoformat(),
        "dias_mes": ultimo_dia,
        "primer_dia_semana": primer_dia_semana,
        "total_ingresos": total_ingresos,
        "total_gastos": total_gastos,
        "totales_dia": totales_dia,
        "movimientos_dia": dict(movimientos_dia),
        "dias_sin_gastos": dias_sin_gastos,
        "semanas": semanas,
    }


def _sumar_pendientes_mes(tipo, fin_mes_actual):
    """Suma todas las ocurrencias de Recurrente activos hasta fin_mes_actual."""
    total = 0
    recs = Recurrente.objects.filter(
        activo=True,
        tipo=tipo,
        proximo_vencimiento__lte=fin_mes_actual,
    )
    for r in recs:
        fecha_occ = r.proximo_vencimiento
        while fecha_occ <= fin_mes_actual:
            total += r.monto
            fecha_occ = r.calcular_siguiente_fecha(desde=fecha_occ)
    return total


def datos_reparto(anio, mes):
    """Regla 50/30/20 (F-14) y proyección de fin de mes (F-20)."""
    hoy = timezone.localdate()
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    inicio = date(anio, mes, 1)
    fin = date(anio, mes, ultimo_dia)

    movs_mes = Movimiento.objects.filter(fecha__range=(inicio, fin)).select_related(
        "categoria", "cuenta", "cuenta_destino"
    )
    ingresos = 0
    necesidades = 0
    gustos = 0
    ahorro_neto = 0
    gasto_variable_mes = 0

    for m in movs_mes:
        if m.tipo == "ingreso":
            ingresos += m.monto
        elif m.tipo == "gasto":
            if m.categoria_id and m.categoria.clasificacion == "necesidad":
                necesidades += m.monto
            elif m.categoria_id and m.categoria.clasificacion == "gusto":
                gustos += m.monto
            if m.naturaleza == "variable" and m.fecha <= hoy:
                gasto_variable_mes += m.monto
        elif m.tipo == "transferencia":
            dest_ah = bool(m.cuenta_destino_id and m.cuenta_destino.tipo == "ahorro")
            orig_ah = m.cuenta.tipo == "ahorro"
            if dest_ah and not orig_ah:
                ahorro_neto += m.monto
            elif orig_ah and not dest_ah:
                ahorro_neto -= m.monto

    def pct(valor):
        return round(valor / ingresos * 100) if ingresos else 0

    reparto = {
        "ingresos": ingresos,
        "necesidades": {"monto": necesidades, "pct": pct(necesidades), "ideal": 50},
        "gustos": {"monto": gustos, "pct": pct(gustos), "ideal": 30},
        "ahorro": {"monto": ahorro_neto, "pct": pct(ahorro_neto), "ideal": 20},
    }

    es_mes_actual = (anio == hoy.year and mes == hoy.month)
    proyeccion = None
    if es_mes_actual:
        cuentas = list(Cuenta.objects.all().order_by("id"))
        deltas_actual = _deltas_por_cuenta(Movimiento.objects.all())
        disponible = sum(
            c.saldo_inicial + deltas_actual[c.id]
            for c in cuentas
            if c.es_disponible
        )
        pendientes_ing = _sumar_pendientes_mes("ingreso", fin)
        pendientes_gas = _sumar_pendientes_mes("gasto", fin)
        dias_transcurridos = hoy.day
        dias_restantes = ultimo_dia - hoy.day + 1
        promedio_diario_var = gasto_variable_mes // dias_transcurridos
        gasto_var_proyectado = promedio_diario_var * dias_restantes
        saldo_proyectado = disponible + pendientes_ing - pendientes_gas - gasto_var_proyectado
        proyeccion = {
            "disponible": disponible,
            "pendientes_ingreso": pendientes_ing,
            "pendientes_gasto": pendientes_gas,
            "gasto_variable_mes": gasto_variable_mes,
            "dias_transcurridos": dias_transcurridos,
            "dias_restantes": dias_restantes,
            "promedio_diario_variable": promedio_diario_var,
            "gasto_variable_proyectado": gasto_var_proyectado,
            "saldo_proyectado": saldo_proyectado,
            "fin_mes": fin.isoformat(),
        }

    mes_ant = f"{anio - 1}-12" if mes == 1 else f"{anio}-{mes - 1:02d}"
    mes_sig = f"{anio + 1}-01" if mes == 12 else f"{anio}-{mes + 1:02d}"

    return {
        "mes": f"{anio}-{mes:02d}",
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "mes_ant": mes_ant,
        "mes_sig": mes_sig,
        "es_mes_actual": es_mes_actual,
        "reparto": reparto,
        "proyeccion": proyeccion,
    }
