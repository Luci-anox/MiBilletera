import calendar
from datetime import date
import json

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from cuentas.models import Cuenta
from movimientos.models import Categoria, Movimiento
from .models import Meta, Recurrente


def _costo_mensual_equivalente(rec):
    if rec.frecuencia == "mensual":
        return rec.monto
    if rec.frecuencia == "anual":
        return round(rec.monto / 12)
    if rec.frecuencia == "semanal":
        return round(rec.monto * 52 / 12)
    return rec.monto * 2  # quincenal: 24 veces al año


def _leer_json(request):
    try:
        datos = json.loads(request.body)
        if not isinstance(datos, dict):
            raise ValueError
        return datos
    except (ValueError, TypeError):
        return None


def _serializar_planificado():
    hoy = timezone.localdate()
    fin_mes = date(hoy.year, hoy.month, calendar.monthrange(hoy.year, hoy.month)[1])
    recs_qs = (
        Recurrente.objects
        .select_related("cuenta", "categoria")
        .order_by("proximo_vencimiento", "nombre", "id")
    )
    recs = []
    pendientes = []
    suscripciones = []
    total_susc_mensual = 0
    for r in recs_qs:
        item = {
            "id": r.id,
            "nombre": r.nombre,
            "tipo": r.tipo,
            "monto": r.monto,
            "cuenta_id": r.cuenta_id,
            "cuenta": r.cuenta.nombre,
            "cuenta_archivada": r.cuenta.archivada,
            "categoria_id": r.categoria_id,
            "categoria": r.categoria.nombre,
            "categoria_archivada": r.categoria.archivada,
            "frecuencia": r.frecuencia,
            "proximo_vencimiento": r.proximo_vencimiento.isoformat(),
            "naturaleza": r.naturaleza,
            "es_suscripcion": r.es_suscripcion,
            "activo": r.activo,
            "atrasado": r.activo and r.proximo_vencimiento < hoy,
        }
        recs.append(item)
        if r.activo and r.proximo_vencimiento <= fin_mes:
            pendientes.append(item)
        if r.activo and r.es_suscripcion and r.tipo == "gasto":
            cm = _costo_mensual_equivalente(r)
            total_susc_mensual += cm
            suscripciones.append({
                "id": r.id,
                "nombre": r.nombre,
                "frecuencia": r.frecuencia,
                "monto": r.monto,
                "costo_mensual": cm,
                "costo_anual": cm * 12,
            })

    cuentas = list(Cuenta.objects.order_by("id").values("id", "nombre", "archivada"))
    cats = {
        t: list(Categoria.objects.filter(tipo=t).order_by("orden", "nombre").values("id", "nombre", "archivada"))
        for t in ("gasto", "ingreso")
    }
    return {
        "hoy": hoy.isoformat(),
        "fin_mes": fin_mes.isoformat(),
        "recurrentes": recs,
        "pendientes": pendientes,
        "suscripciones": suscripciones,
        "suscripciones_total_mensual": total_susc_mensual,
        "suscripciones_total_anual": total_susc_mensual * 12,
        "cuentas": cuentas,
        "categorias": cats,
    }


def _validar_campos_recurrente(rec, datos, es_nuevo):
    nombre = datos.get("nombre", "" if es_nuevo else rec.nombre)
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValidationError("Falta el nombre.")
    nombre = nombre.strip()
    if len(nombre) > 80:
        raise ValidationError("El nombre no puede superar los 80 caracteres.")

    tipo = datos.get("tipo", rec.tipo if not es_nuevo else "")
    if tipo not in ("ingreso", "gasto"):
        raise ValidationError("Tipo no válido.")

    monto = datos.get("monto")
    if type(monto) is not int or monto <= 0:
        raise ValidationError("El monto debe ser un entero mayor a 0.")

    frecuencia = datos.get("frecuencia", rec.frecuencia if not es_nuevo else "")
    if frecuencia not in ("semanal", "quincenal", "mensual", "anual"):
        raise ValidationError("Frecuencia no válida.")

    naturaleza = datos.get("naturaleza", rec.naturaleza if not es_nuevo else "fijo")
    if naturaleza not in ("fijo", "variable"):
        raise ValidationError("Naturaleza no válida.")

    prox = Recurrente._meta.get_field("proximo_vencimiento").to_python(datos.get("proximo_vencimiento"))
    if prox is None:
        raise ValidationError("Debes indicar la fecha del próximo vencimiento.")

    cuenta_id = datos.get("cuenta")
    if type(cuenta_id) is not int:
        raise ValidationError("Debes elegir una cuenta válida.")
    cuenta = Cuenta.objects.get(pk=cuenta_id)
    if cuenta.archivada and (es_nuevo or cuenta.pk != rec.cuenta_id):
        raise ValidationError("La cuenta debe estar activa.")

    cat_id = datos.get("categoria")
    if type(cat_id) is not int:
        raise ValidationError("Debes elegir una categoría válida.")
    cat = Categoria.objects.get(pk=cat_id)
    if cat.archivada and (es_nuevo or cat.pk != rec.categoria_id):
        raise ValidationError("La categoría debe estar activa.")
    if cat.tipo != tipo:
        raise ValidationError("La categoría no coincide con el tipo seleccionado.")

    es_suscripcion = bool(datos.get("es_suscripcion", False)) if tipo == "gasto" else False
    activo = bool(datos.get("activo", True))

    rec.nombre = nombre
    rec.tipo = tipo
    rec.monto = monto
    rec.cuenta = cuenta
    rec.categoria = cat
    rec.frecuencia = frecuencia
    if es_nuevo or prox != rec.proximo_vencimiento:
        rec.dia_base = prox.day
    rec.proximo_vencimiento = prox
    rec.naturaleza = naturaleza
    rec.es_suscripcion = es_suscripcion
    rec.activo = activo


@ensure_csrf_cookie
def planificado(request):
    datos = _serializar_planificado()
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "planificado.html", {"datos": datos})


@require_POST
def recurrente_crear(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        rec = Recurrente()
        _validar_campos_recurrente(rec, datos, es_nuevo=True)
        rec.full_clean()
        rec.save()
    except (Cuenta.DoesNotExist, Categoria.DoesNotExist):
        return JsonResponse({"error": "Cuenta o categoría no encontrada."}, status=400)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return JsonResponse(_serializar_planificado())


@require_POST
def recurrente_editar(request, pk):
    rec = get_object_or_404(Recurrente, pk=pk)
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        _validar_campos_recurrente(rec, datos, es_nuevo=False)
        rec.full_clean()
        rec.save()
    except (Cuenta.DoesNotExist, Categoria.DoesNotExist):
        return JsonResponse({"error": "Cuenta o categoría no encontrada."}, status=400)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return JsonResponse(_serializar_planificado())


@require_POST
def recurrente_toggle(request, pk):
    rec = get_object_or_404(Recurrente, pk=pk)
    rec.activo = not rec.activo
    rec.save(update_fields=["activo"])
    return JsonResponse(_serializar_planificado())


@require_POST
def recurrente_confirmar(request, pk):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        with transaction.atomic():
            rec = get_object_or_404(Recurrente.objects.select_related("cuenta", "categoria"), pk=pk)
            if not rec.activo:
                raise ValidationError("No se puede confirmar un recurrente inactivo.")
            if rec.cuenta.archivada:
                raise ValidationError("La cuenta del recurrente está archivada.")
            if rec.categoria.archivada:
                raise ValidationError("La categoría del recurrente está archivada.")
            monto = datos.get("monto")
            if type(monto) is not int or monto <= 0:
                raise ValidationError("El monto debe ser un entero mayor a 0.")
            fecha = Movimiento._meta.get_field("fecha").to_python(datos.get("fecha"))
            if fecha is None:
                raise ValidationError("La fecha es obligatoria.")
            nota = datos.get("nota", rec.nombre)
            if not isinstance(nota, str):
                raise ValidationError("La nota debe ser texto.")
            mov = Movimiento(
                fecha=fecha,
                monto=monto,
                tipo=rec.tipo,
                cuenta=rec.cuenta,
                categoria=rec.categoria,
                nota=nota.strip(),
                naturaleza=rec.naturaleza,
                recurrente=rec,
            )
            mov.full_clean()
            mov.save()
            rec.avanzar()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    resp = _serializar_planificado()
    resp["proximo_nuevo"] = rec.proximo_vencimiento.isoformat()
    resp["nombre"] = rec.nombre
    resp["monto_confirmado"] = monto
    resp["fecha_confirmada"] = fecha.isoformat()
    return JsonResponse(resp)


@require_POST
def recurrente_omitir(request, pk):
    with transaction.atomic():
        rec = get_object_or_404(Recurrente, pk=pk)
        rec.avanzar()
    resp = _serializar_planificado()
    resp["proximo_nuevo"] = rec.proximo_vencimiento.isoformat()
    resp["nombre"] = rec.nombre
    return JsonResponse(resp)


def _serializar_metas():
    metas_qs = Meta.objects.prefetch_related("aportes__cuenta", "aportes__cuenta_destino").all()
    lista = []
    for meta in metas_qs:
        aportes = []
        avance = 0
        for m in meta.aportes.filter(tipo="transferencia").order_by("-fecha", "-id"):
            dest_es_ahorro = bool(m.cuenta_destino_id and m.cuenta_destino.tipo == "ahorro")
            orig_es_ahorro = m.cuenta.tipo == "ahorro"
            if dest_es_ahorro and not orig_es_ahorro:
                delta = m.monto
            elif orig_es_ahorro and not dest_es_ahorro:
                delta = -m.monto
            else:
                delta = 0
            avance += delta
            aportes.append({
                "id": m.id,
                "fecha": m.fecha.isoformat(),
                "monto": delta,
                "cuenta": m.cuenta.nombre,
                "destino": m.cuenta_destino.nombre if m.cuenta_destino_id else "",
                "nota": m.nota,
            })
        pct = max(0, min(100, round(avance / meta.monto_objetivo * 100))) if meta.monto_objetivo else 0
        lista.append({
            "id": meta.id,
            "nombre": meta.nombre,
            "monto_objetivo": meta.monto_objetivo,
            "fecha_objetivo": meta.fecha_objetivo.isoformat() if meta.fecha_objetivo else "",
            "activa": meta.activa,
            "avance": avance,
            "porcentaje": pct,
            "aportes": aportes,
        })
    return {"metas": lista, "hoy": timezone.localdate().isoformat()}


def _validar_meta(meta, datos, es_nueva):
    nombre = datos.get("nombre", "" if es_nueva else meta.nombre)
    if not isinstance(nombre, str) or not nombre.strip():
        raise ValidationError("Falta el nombre de la meta.")
    nombre = nombre.strip()
    if len(nombre) > 80:
        raise ValidationError("El nombre no puede superar los 80 caracteres.")
    monto = datos.get("monto_objetivo")
    if type(monto) is not int or monto <= 0:
        raise ValidationError("El objetivo debe ser un entero mayor a 0.")
    fecha_raw = datos.get("fecha_objetivo")
    if fecha_raw in (None, ""):
        fecha_obj = None
    else:
        fecha_obj = Meta._meta.get_field("fecha_objetivo").to_python(fecha_raw)
        if fecha_obj is None:
            raise ValidationError("La fecha objetivo no es válida.")
    meta.nombre = nombre
    meta.monto_objetivo = monto
    meta.fecha_objetivo = fecha_obj
    if not es_nueva and "activa" in datos:
        meta.activa = bool(datos["activa"])


@ensure_csrf_cookie
def metas(request):
    datos = _serializar_metas()
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "metas.html", {"datos": datos})


@require_POST
def meta_crear(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        meta = Meta()
        _validar_meta(meta, datos, es_nueva=True)
        meta.full_clean()
        meta.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return JsonResponse(_serializar_metas())


@require_POST
def meta_editar(request, pk):
    meta = get_object_or_404(Meta, pk=pk)
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        _validar_meta(meta, datos, es_nueva=False)
        meta.full_clean()
        meta.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return JsonResponse(_serializar_metas())


@require_POST
def meta_toggle(request, pk):
    meta = get_object_or_404(Meta, pk=pk)
    meta.activa = not meta.activa
    meta.save(update_fields=["activa"])
    return JsonResponse(_serializar_metas())
