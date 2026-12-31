import calendar
from datetime import date
import json
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Max, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from cuentas.models import Cuenta
from .models import Categoria, DiaSinGastos, Etiqueta, Movimiento

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
MES_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
FECHA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MESES_ES = (
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def _resolver_etiquetas(raw):
    """Recibe lista de strings o string separado por comas; crea las nuevas al vuelo."""
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        partes = raw.split(",")
    elif isinstance(raw, list):
        partes = raw
    else:
        raise ValidationError("Las etiquetas no son válidas.")
    vistas = set()
    resultado = []
    for item in partes:
        if not isinstance(item, str):
            raise ValidationError("Cada etiqueta debe ser texto.")
        nombre = " ".join(item.strip().split())
        if not nombre:
            continue
        if len(nombre) > 40:
            raise ValidationError(f"La etiqueta «{nombre[:20]}…» supera los 40 caracteres.")
        clave = nombre.casefold()
        if clave in vistas:
            continue
        vistas.add(clave)
        etiqueta = Etiqueta.objects.filter(nombre__iexact=nombre).first()
        if etiqueta is None:
            etiqueta = Etiqueta.objects.create(nombre=nombre)
        resultado.append(etiqueta)
    return resultado


def _serializar_etiquetas():
    return list(Etiqueta.objects.order_by("archivada", "nombre").values("id", "nombre", "archivada"))


def _respuesta_etiquetas():
    return JsonResponse({"etiquetas": _serializar_etiquetas()})


@ensure_csrf_cookie
def registro(request):
    cuentas = Cuenta.objects.filter(archivada=False).order_by("id")
    if request.method == "POST":
        try:
            datos = json.loads(request.body)
            lineas = datos["lineas"]
            if not isinstance(lineas, list) or not lineas:
                raise ValidationError("No hay líneas para guardar.")
            with transaction.atomic():  # se guardan todas las líneas o ninguna
                for linea in lineas:
                    monto = linea["monto"]
                    if type(monto) is not int:
                        raise ValidationError("El monto debe ser un entero mayor a 0.")
                    nota = linea.get("nota", "")
                    if not isinstance(nota, str):
                        raise ValidationError("La nota debe ser texto.")
                    etiquetas = _resolver_etiquetas(linea.get("etiquetas", ""))
                    mov = Movimiento(
                        fecha=datos["fecha"], tipo=linea["tipo"], monto=monto,
                        cuenta=cuentas.get(pk=linea["cuenta"]),
                        categoria=Categoria.objects.get(pk=linea["categoria"], archivada=False),
                        nota=nota.strip(),
                        naturaleza="fijo" if linea.get("fijo") else "variable")
                    if mov.tipo not in ("ingreso", "gasto"):
                        raise ValidationError("Tipo no válido.")
                    mov.fecha = Movimiento._meta.get_field("fecha").to_python(mov.fecha)
                    if mov.fecha is None:
                        raise ValidationError("La fecha es obligatoria.")
                    mov.full_clean()
                    mov.save()
                    if etiquetas:
                        mov.etiquetas.set(etiquetas)
        except ValidationError as e:
            return JsonResponse({"error": " ".join(e.messages)}, status=400)
        except (KeyError, ValueError, TypeError, AttributeError, Cuenta.DoesNotExist, Categoria.DoesNotExist):
            return JsonResponse({"error": "Revisa los datos de las líneas."}, status=400)
        return JsonResponse({
            "guardados": len(lineas),
            "etiquetas": list(Etiqueta.objects.filter(archivada=False).order_by("nombre").values("id", "nombre")),
        })
    cats = {t: list(Categoria.objects.filter(tipo=t, archivada=False).values("id", "nombre"))
            for t in ("gasto", "ingreso")}
    etiquetas_activas = list(Etiqueta.objects.filter(archivada=False).order_by("nombre").values("id", "nombre"))
    return render(request, "registro.html", {
        "datos": {"cuentas": list(cuentas.values("id", "nombre")), "categorias": cats,
                  "etiquetas": etiquetas_activas, "hoy": timezone.localdate().isoformat()}})


def _leer_json(request):
    try:
        datos = json.loads(request.body)
        if not isinstance(datos, dict):
            raise ValueError
        return datos
    except (ValueError, TypeError):
        return None


def _serializar_categorias():
    qs = Categoria.objects.annotate(num_movs=Count("movimiento")).order_by("orden", "nombre")
    return [{
        "id": c.id,
        "nombre": c.nombre,
        "tipo": c.tipo,
        "color": c.color,
        "orden": c.orden,
        "clasificacion": c.clasificacion,
        "archivada": c.archivada,
        "tiene_movimientos": c.num_movs > 0,
    } for c in qs]


def _respuesta_categorias():
    return JsonResponse({"categorias": _serializar_categorias()})


def _validar_color(color):
    if not isinstance(color, str) or not HEX_COLOR_RE.match(color.strip()):
        raise ValidationError("El color debe estar en formato hexadecimal (#RRGGBB).")
    return color.strip().lower()


def _validar_clasificacion(tipo, clasificacion):
    if tipo == "ingreso":
        return ""
    if clasificacion not in ("necesidad", "gusto"):
        raise ValidationError("Clasificación 50/30/20 no válida.")
    return clasificacion


@ensure_csrf_cookie
def categorias(request):
    return render(request, "categorias.html", {
        "datos": {"categorias": _serializar_categorias(), "etiquetas": _serializar_etiquetas()}
    })


@require_POST
def etiqueta_crear(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        nombre = datos.get("nombre", "")
        if not isinstance(nombre, str):
            raise ValidationError("El nombre debe ser texto.")
        nombre = " ".join(nombre.strip().split())
        if not nombre:
            raise ValidationError("Falta el nombre de la etiqueta.")
        if len(nombre) > 40:
            raise ValidationError("El nombre de la etiqueta supera los 40 caracteres.")
        if Etiqueta.objects.filter(nombre__iexact=nombre).exists():
            raise ValidationError("Ya existe una etiqueta con ese nombre.")
        Etiqueta.objects.create(nombre=nombre)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    except IntegrityError:
        return JsonResponse({"error": "Ya existe una etiqueta con ese nombre."}, status=400)
    return _respuesta_etiquetas()


@require_POST
def etiqueta_archivar(request, pk):
    etiqueta = get_object_or_404(Etiqueta, pk=pk)
    etiqueta.archivada = not etiqueta.archivada
    etiqueta.save(update_fields=["archivada"])
    return _respuesta_etiquetas()


@require_POST
def categoria_crear(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        nombre = datos.get("nombre", "")
        if not isinstance(nombre, str):
            raise ValidationError("El nombre debe ser texto.")
        nombre = nombre.strip()
        if not nombre:
            raise ValidationError("Falta el nombre de la categoría.")
        tipo = datos.get("tipo", "")
        if tipo not in ("gasto", "ingreso"):
            raise ValidationError("Tipo de categoría no válido.")
        color = _validar_color(datos.get("color", "#16A36A"))
        clasificacion = _validar_clasificacion(tipo, datos.get("clasificacion", "necesidad"))
        if Categoria.objects.filter(nombre__iexact=nombre, tipo=tipo).exists():
            raise ValidationError("Ya existe una categoría con ese nombre y tipo.")
        max_orden = Categoria.objects.aggregate(m=Max("orden"))["m"]
        orden = 0 if max_orden is None else max_orden + 1
        cat = Categoria(nombre=nombre, tipo=tipo, color=color, orden=orden, clasificacion=clasificacion)
        cat.full_clean()
        cat.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    except IntegrityError:
        return JsonResponse({"error": "Ya existe una categoría con ese nombre y tipo."}, status=400)
    return _respuesta_categorias()


@require_POST
def categoria_editar(request, pk):
    cat = get_object_or_404(Categoria, pk=pk)
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        if "tipo" in datos and datos["tipo"] != cat.tipo:
            if cat.movimiento_set.exists():
                raise ValidationError("No se puede cambiar el tipo de una categoría con movimientos.")
            raise ValidationError("El tipo de una categoría no se puede cambiar.")
        nombre = datos.get("nombre", cat.nombre)
        if not isinstance(nombre, str):
            raise ValidationError("El nombre debe ser texto.")
        nombre = nombre.strip()
        if not nombre:
            raise ValidationError("Falta el nombre de la categoría.")
        if Categoria.objects.filter(nombre__iexact=nombre, tipo=cat.tipo).exclude(pk=cat.pk).exists():
            raise ValidationError("Ya existe otra categoría con ese nombre y tipo.")
        color = _validar_color(datos.get("color", cat.color))
        clasificacion = _validar_clasificacion(cat.tipo, datos.get("clasificacion", cat.clasificacion))
        cat.nombre = nombre
        cat.color = color
        cat.clasificacion = clasificacion
        cat.full_clean()
        cat.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    except IntegrityError:
        return JsonResponse({"error": "Ya existe otra categoría con ese nombre y tipo."}, status=400)
    return _respuesta_categorias()


@require_POST
def categoria_mover(request, pk):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    direccion = datos.get("direccion")
    if direccion not in ("arriba", "abajo"):
        return JsonResponse({"error": "Dirección no válida."}, status=400)
    with transaction.atomic():
        lista = list(Categoria.objects.order_by("orden", "nombre"))
        idx = next((i for i, c in enumerate(lista) if c.pk == pk), None)
        if idx is None:
            return JsonResponse({"error": "Categoría no encontrada."}, status=404)
        dest = idx - 1 if direccion == "arriba" else idx + 1
        if 0 <= dest < len(lista):
            lista[idx], lista[dest] = lista[dest], lista[idx]
        for i, c in enumerate(lista):
            if c.orden != i:
                c.orden = i
                c.save(update_fields=["orden"])
    return _respuesta_categorias()


@require_POST
def categoria_archivar(request, pk):
    cat = get_object_or_404(Categoria, pk=pk)
    cat.archivada = not cat.archivada
    cat.save(update_fields=["archivada"])
    return _respuesta_categorias()


def _parse_mes(valor):
    hoy = timezone.localdate()
    if isinstance(valor, str):
        m = MES_RE.match(valor.strip())
        if m:
            return int(m.group(1)), int(m.group(2))
    return hoy.year, hoy.month


def _parse_fecha(valor):
    if isinstance(valor, str) and FECHA_RE.match(valor.strip()):
        try:
            return date.fromisoformat(valor.strip())
        except ValueError:
            return None
    return None


def _parse_entero(valor):
    if valor is None or valor == "":
        return None
    if isinstance(valor, int) and not isinstance(valor, bool):
        return valor if valor >= 0 else None
    if isinstance(valor, str) and valor.strip().isdigit():
        return int(valor.strip())
    return None


def _leer_filtros(origen):
    """Normaliza filtros desde request.GET o un dict JSON."""
    obtener = origen.get
    hoy = timezone.localdate()
    tiene_rango = ("desde" in origen) or ("hasta" in origen)
    anio, mes = _parse_mes(obtener("mes"))
    ultimo_dia = calendar.monthrange(anio, mes)[1]
    if tiene_rango:
        desde_s = (obtener("desde") or "").strip() if isinstance(obtener("desde"), str) else ""
        hasta_s = (obtener("hasta") or "").strip() if isinstance(obtener("hasta"), str) else ""
        desde = _parse_fecha(desde_s) if desde_s else None
        hasta = _parse_fecha(hasta_s) if hasta_s else None
        if desde_s and desde is None:
            desde_s = ""
        if hasta_s and hasta is None:
            hasta_s = ""
    else:
        desde = date(anio, mes, 1)
        hasta = date(anio, mes, ultimo_dia)
        desde_s = desde.isoformat()
        hasta_s = hasta.isoformat()

    tipo = (obtener("tipo") or "").strip() if isinstance(obtener("tipo"), str) else ""
    if tipo not in ("ingreso", "gasto", "transferencia", "ajuste"):
        tipo = ""
    nat = (obtener("naturaleza") or "").strip() if isinstance(obtener("naturaleza"), str) else ""
    if nat not in ("fijo", "variable"):
        nat = ""
    cat_id = _parse_entero(obtener("categoria"))
    cta_id = _parse_entero(obtener("cuenta"))
    tag_id = _parse_entero(obtener("etiqueta"))
    monto_min = _parse_entero(obtener("min"))
    monto_max = _parse_entero(obtener("max"))
    q = (obtener("q") or "").strip() if isinstance(obtener("q"), str) else ""

    # Mes de referencia para los botones ◀ ▶
    if desde:
        ref_anio, ref_mes = desde.year, desde.month
    elif hasta:
        ref_anio, ref_mes = hasta.year, hasta.month
    elif "mes" in origen:
        ref_anio, ref_mes = anio, mes
    else:
        ref_anio, ref_mes = hoy.year, hoy.month

    return {
        "desde": desde_s,
        "hasta": hasta_s,
        "_desde": desde,
        "_hasta": hasta,
        "tipo": tipo,
        "categoria": str(cat_id) if cat_id else "",
        "cuenta": str(cta_id) if cta_id else "",
        "etiqueta": str(tag_id) if tag_id else "",
        "naturaleza": nat,
        "min": str(monto_min) if monto_min is not None else "",
        "max": str(monto_max) if monto_max is not None else "",
        "q": q,
        "_cat_id": cat_id,
        "_cta_id": cta_id,
        "_tag_id": tag_id,
        "_min": monto_min,
        "_max": monto_max,
        "_ref_anio": ref_anio,
        "_ref_mes": ref_mes,
    }


def _serializar_movimientos(origen):
    f = _leer_filtros(origen)
    qs = (
        Movimiento.objects
        .select_related("cuenta", "cuenta_destino", "categoria")
        .prefetch_related("etiquetas")
        .order_by("-fecha", "-id")
    )
    if f["_desde"]:
        qs = qs.filter(fecha__gte=f["_desde"])
    if f["_hasta"]:
        qs = qs.filter(fecha__lte=f["_hasta"])
    if f["tipo"]:
        qs = qs.filter(tipo=f["tipo"])
    if f["_cat_id"]:
        qs = qs.filter(categoria_id=f["_cat_id"])
    if f["_cta_id"]:
        qs = qs.filter(Q(cuenta_id=f["_cta_id"]) | Q(cuenta_destino_id=f["_cta_id"]))
    if f["_tag_id"]:
        qs = qs.filter(etiquetas__id=f["_tag_id"]).distinct()
    if f["naturaleza"]:
        qs = qs.filter(naturaleza=f["naturaleza"], tipo__in=("ingreso", "gasto"))
    if f["_min"] is not None:
        qs = qs.filter(monto__gte=f["_min"])
    if f["_max"] is not None:
        qs = qs.filter(monto__lte=f["_max"])
    if f["q"]:
        qs = qs.filter(nota__icontains=f["q"])

    lista = []
    total_ingresos = 0
    total_gastos = 0
    for m in qs:
        if m.tipo == "ingreso":
            total_ingresos += m.monto
        elif m.tipo == "gasto":
            total_gastos += m.monto
        tags = [{"id": t.id, "nombre": t.nombre, "archivada": t.archivada} for t in m.etiquetas.all()]
        lista.append({
            "id": m.id,
            "fecha": m.fecha.isoformat(),
            "tipo": m.tipo,
            "monto": m.monto,
            "resta": m.resta,
            "cuenta_id": m.cuenta_id,
            "cuenta": m.cuenta.nombre,
            "destino_id": m.cuenta_destino_id,
            "destino": m.cuenta_destino.nombre if m.cuenta_destino_id else "",
            "categoria_id": m.categoria_id,
            "categoria": m.categoria.nombre if m.categoria_id else "",
            "color": m.categoria.color if m.categoria_id else "",
            "nota": m.nota,
            "naturaleza": m.naturaleza,
            "etiquetas": tags,
        })

    cuentas = list(Cuenta.objects.order_by("id").values("id", "nombre", "archivada"))
    cats = {
        t: list(Categoria.objects.filter(tipo=t).order_by("orden", "nombre").values("id", "nombre", "archivada"))
        for t in ("gasto", "ingreso")
    }
    etiquetas = _serializar_etiquetas()
    anio, mes = f["_ref_anio"], f["_ref_mes"]
    mes_ant = f"{anio - 1}-12" if mes == 1 else f"{anio}-{mes - 1:02d}"
    mes_sig = f"{anio + 1}-01" if mes == 12 else f"{anio}-{mes + 1:02d}"
    hoy = timezone.localdate()
    mes_def_inicio = date(hoy.year, hoy.month, 1).isoformat()
    mes_def_fin = date(hoy.year, hoy.month, calendar.monthrange(hoy.year, hoy.month)[1]).isoformat()
    filtros_pub = {k: v for k, v in f.items() if not k.startswith("_")}
    return {
        "mes": f"{anio}-{mes:02d}",
        "mes_label": f"{MESES_ES[mes]} {anio}",
        "mes_ant": mes_ant,
        "mes_sig": mes_sig,
        "hoy": hoy.isoformat(),
        "mes_def_inicio": mes_def_inicio,
        "mes_def_fin": mes_def_fin,
        "filtros": filtros_pub,
        "movimientos": lista,
        "total_ingresos": total_ingresos,
        "total_gastos": total_gastos,
        "cuentas": cuentas,
        "categorias": cats,
        "etiquetas": etiquetas,
    }


def _serializar_mes(anio, mes):
    return _serializar_movimientos({"mes": f"{anio}-{mes:02d}"})


@ensure_csrf_cookie
def movimientos(request):
    datos = _serializar_movimientos(request.GET)
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "movimientos.html", {"datos": datos})


@require_POST
def movimiento_editar(request, pk):
    mov = get_object_or_404(Movimiento, pk=pk)
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        with transaction.atomic():
            fecha_raw = datos.get("fecha")
            fecha = Movimiento._meta.get_field("fecha").to_python(fecha_raw)
            if fecha is None:
                raise ValidationError("La fecha es obligatoria.")
            monto = datos.get("monto")
            if type(monto) is not int or monto <= 0:
                raise ValidationError("El monto debe ser un entero mayor a 0.")
            nota = datos.get("nota", "")
            if not isinstance(nota, str):
                raise ValidationError("La nota debe ser texto.")
            cuenta_id = datos.get("cuenta")
            if type(cuenta_id) is not int:
                raise ValidationError("Debes elegir una cuenta válida.")
            cuenta = Cuenta.objects.get(pk=cuenta_id)
            if cuenta.archivada and cuenta.pk != mov.cuenta_id:
                raise ValidationError("No puedes mover este registro a una cuenta archivada.")
            mov.fecha = fecha
            mov.monto = monto
            mov.cuenta = cuenta
            mov.nota = nota.strip()
            if mov.tipo == "transferencia" and "cuenta_destino" in datos:
                dest_id = datos.get("cuenta_destino")
                if type(dest_id) is not int:
                    raise ValidationError("Debes elegir una cuenta destino válida.")
                destino = Cuenta.objects.get(pk=dest_id)
                if destino.archivada and destino.pk != mov.cuenta_destino_id:
                    raise ValidationError("No puedes mover este registro a una cuenta archivada.")
                mov.cuenta_destino = destino
            if mov.tipo in ("ingreso", "gasto"):
                cat_id = datos.get("categoria")
                if type(cat_id) is not int:
                    raise ValidationError("La categoría es obligatoria.")
                cat = Categoria.objects.get(pk=cat_id)
                if cat.archivada and cat.pk != mov.categoria_id:
                    raise ValidationError("No puedes elegir una categoría archivada.")
                naturaleza = datos.get("naturaleza", mov.naturaleza)
                if naturaleza not in ("fijo", "variable"):
                    raise ValidationError("Naturaleza no válida.")
                mov.categoria = cat
                mov.naturaleza = naturaleza
            etiquetas = _resolver_etiquetas(datos["etiquetas"]) if "etiquetas" in datos else None
            mov.full_clean()
            mov.save()
            if etiquetas is not None:
                mov.etiquetas.set(etiquetas)
    except (Cuenta.DoesNotExist, Categoria.DoesNotExist):
        return JsonResponse({"error": "Cuenta o categoría no encontrada."}, status=400)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    filtros = datos.get("filtros")
    if isinstance(filtros, dict):
        return JsonResponse(_serializar_movimientos(filtros))
    anio, mes = _parse_mes(datos.get("mes") or mov.fecha.strftime("%Y-%m"))
    return JsonResponse(_serializar_mes(anio, mes))


@require_POST
def movimiento_borrar(request, pk):
    datos = _leer_json(request) or {}
    with transaction.atomic():
        mov = get_object_or_404(Movimiento, pk=pk)
        mes_defecto = mov.fecha.strftime("%Y-%m")
        mov.delete()
    filtros = datos.get("filtros")
    if isinstance(filtros, dict):
        return JsonResponse(_serializar_movimientos(filtros))
    anio, mes = _parse_mes(datos.get("mes") or mes_defecto)
    return JsonResponse(_serializar_mes(anio, mes))


@require_POST
def dia_sin_gastos(request):
    """N-02: marca una fecha como revisada sin gastos (no crea un movimiento)."""
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    fecha = _parse_fecha(datos.get("fecha"))
    if fecha is None:
        return JsonResponse({"error": "La fecha es obligatoria."}, status=400)
    if fecha > timezone.localdate():
        return JsonResponse({"error": "La fecha no puede ser futura."}, status=400)
    _, creado = DiaSinGastos.objects.get_or_create(fecha=fecha)
    return JsonResponse({"fecha": fecha.isoformat(), "creado": creado})
