import calendar
from collections import defaultdict
from datetime import date

from django.db.models import Case, F, IntegerField, Sum, When
from django.db.models.functions import ExtractMonth
from django.utils import timezone

from cuentas.models import Cuenta
from movimientos.models import Movimiento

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

    mes_ant = f"{anio - 1}-12" if mes == 1 else f"{anio}-{mes - 1:02d}"
    mes_sig = f"{anio + 1}-01" if mes == 12 else f"{anio}-{mes + 1:02d}"

    return {
        "mes": f"{anio}-{mes:02d}",
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "mes_ant": mes_ant,
        "mes_sig": mes_sig,
        "hoy": hoy.isoformat(),
        "disponible": disponible,
        "total": total,
        "ingresos": ingresos,
        "gastos": gastos,
        "balance": ingresos - gastos,
        "categorias_gasto": categorias_gasto,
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
    }
