import json

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from movimientos.models import Movimiento
from planificacion.models import Meta
from .models import Cuenta

TIPOS_VALIDOS = {"efectivo", "débito", "ahorro", "crédito"}
DISPONIBLE_DEFECTO = {"efectivo": True, "débito": True, "ahorro": False, "crédito": False}


def _leer_json(request):
    try:
        datos = json.loads(request.body)
        if not isinstance(datos, dict):
            raise ValueError
        return datos
    except (ValueError, TypeError):
        return None


def _parse_fecha(valor, defecto=None):
    if valor in (None, ""):
        if defecto is not None:
            return defecto
        raise ValidationError("La fecha es obligatoria.")
    campo = Movimiento._meta.get_field("fecha")
    fecha = campo.to_python(valor)
    if fecha is None:
        raise ValidationError("La fecha es obligatoria.")
    if fecha > timezone.localdate():
        raise ValidationError("La fecha no puede ser futura.")
    return fecha


def _validar_saldo_inicial(tipo, saldo):
    if type(saldo) is not int:
        raise ValidationError("El saldo inicial debe ser un número entero.")
    if tipo == "crédito" and saldo > 0:
        raise ValidationError("En cuentas de crédito el saldo inicial debe ser 0 o negativo (lo usado).")
    if tipo != "crédito" and saldo < 0:
        raise ValidationError("El saldo inicial no puede ser negativo.")
    return saldo


def _serializar_estado():
    cuentas_qs = Cuenta.objects.all().order_by("id")
    cuentas = []
    disponible = 0
    total = 0
    for c in cuentas_qs:
        s = c.saldo()
        if c.es_disponible:
            disponible += s
        total += s
        cuentas.append({
            "id": c.id,
            "nombre": c.nombre,
            "tipo": c.tipo,
            "saldo_inicial": c.saldo_inicial,
            "fecha_saldo_inicial": c.fecha_saldo_inicial.isoformat(),
            "es_disponible": c.es_disponible,
            "archivada": c.archivada,
            "saldo": s,
        })
    hist_qs = (Movimiento.objects
               .filter(tipo__in=("transferencia", "ajuste"))
               .select_related("cuenta", "cuenta_destino", "meta")
               .order_by("-fecha", "-id"))
    hist = [{
        "id": m.id,
        "fecha": m.fecha.isoformat(),
        "tipo": m.tipo,
        "monto": m.monto,
        "resta": m.resta,
        "cuenta": m.cuenta.nombre,
        "destino": m.cuenta_destino.nombre if m.cuenta_destino_id else "",
        "meta": m.meta.nombre if m.meta_id else "",
        "nota": m.nota,
    } for m in hist_qs]
    metas = list(Meta.objects.filter(activa=True).order_by("fecha_objetivo", "nombre").values("id", "nombre"))
    return {
        "cuentas": cuentas,
        "disponible": disponible,
        "total": total,
        "hist": hist,
        "metas": metas,
        "hoy": timezone.localdate().isoformat(),
    }


def _respuesta_ok():
    return JsonResponse(_serializar_estado())


@ensure_csrf_cookie
def cuentas(request):
    return render(request, "cuentas.html", {"datos": _serializar_estado()})


@require_POST
def crear(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        nombre = datos.get("nombre", "")
        if not isinstance(nombre, str):
            raise ValidationError("El nombre debe ser texto.")
        nombre = nombre.strip()
        if not nombre:
            raise ValidationError("Falta el nombre de la cuenta.")
        tipo = datos.get("tipo", "")
        if tipo not in TIPOS_VALIDOS:
            raise ValidationError("Tipo de cuenta no válido.")
        saldo_inicial = _validar_saldo_inicial(tipo, datos.get("saldo_inicial", 0))
        fecha_si = _parse_fecha(datos.get("fecha_saldo_inicial"), defecto=timezone.localdate())
        # RN-09: crédito nunca entra al disponible
        if tipo == "crédito":
            es_disponible = False
        else:
            raw_disp = datos.get("es_disponible")
            es_disponible = DISPONIBLE_DEFECTO[tipo] if raw_disp is None else bool(raw_disp)
        if Cuenta.objects.filter(nombre__iexact=nombre).exists():
            raise ValidationError("Ya existe una cuenta con ese nombre.")
        cuenta = Cuenta(
            nombre=nombre,
            tipo=tipo,
            saldo_inicial=saldo_inicial,
            fecha_saldo_inicial=fecha_si,
            es_disponible=es_disponible,
        )
        cuenta.full_clean()
        cuenta.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    except IntegrityError:
        return JsonResponse({"error": "Ya existe una cuenta con ese nombre."}, status=400)
    return _respuesta_ok()


@require_POST
def editar(request, pk):
    cuenta = get_object_or_404(Cuenta, pk=pk)
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        nombre = datos.get("nombre", cuenta.nombre)
        if not isinstance(nombre, str):
            raise ValidationError("El nombre debe ser texto.")
        nombre = nombre.strip()
        if not nombre:
            raise ValidationError("Falta el nombre de la cuenta.")
        if Cuenta.objects.filter(nombre__iexact=nombre).exclude(pk=cuenta.pk).exists():
            raise ValidationError("Ya existe otra cuenta con ese nombre.")
        saldo_inicial = _validar_saldo_inicial(cuenta.tipo, datos.get("saldo_inicial", cuenta.saldo_inicial))
        fecha_si = _parse_fecha(datos.get("fecha_saldo_inicial"), defecto=cuenta.fecha_saldo_inicial)
        es_disponible = False if cuenta.tipo == "crédito" else bool(datos.get("es_disponible", cuenta.es_disponible))
        cuenta.nombre = nombre
        cuenta.saldo_inicial = saldo_inicial
        cuenta.fecha_saldo_inicial = fecha_si
        cuenta.es_disponible = es_disponible
        cuenta.full_clean()
        cuenta.save()
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    except IntegrityError:
        return JsonResponse({"error": "Ya existe otra cuenta con ese nombre."}, status=400)
    return _respuesta_ok()


@require_POST
def archivar(request, pk):
    cuenta = get_object_or_404(Cuenta, pk=pk)
    cuenta.archivada = not cuenta.archivada
    cuenta.save(update_fields=["archivada"])
    return _respuesta_ok()


@require_POST
def transferir(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        monto = datos.get("monto")
        if type(monto) is not int or monto <= 0:
            raise ValidationError("El monto debe ser un entero mayor a 0.")
        fecha = _parse_fecha(datos.get("fecha"))
        nota = datos.get("nota", "")
        if not isinstance(nota, str):
            raise ValidationError("La nota debe ser texto.")
        origen_id = datos.get("origen")
        destino_id = datos.get("destino")
        if type(origen_id) is not int or type(destino_id) is not int:
            raise ValidationError("Debes elegir cuentas de origen y destino válidas.")
        meta_raw = datos.get("meta")
        meta = None
        with transaction.atomic():
            origen = Cuenta.objects.get(pk=origen_id, archivada=False)
            destino = Cuenta.objects.get(pk=destino_id, archivada=False)
            if meta_raw not in (None, ""):
                if type(meta_raw) is not int:
                    raise ValidationError("La meta no es válida.")
                meta = Meta.objects.filter(pk=meta_raw, activa=True).first()
                if meta is None:
                    raise ValidationError("La meta seleccionada no existe o está inactiva.")
                if (origen.tipo == "ahorro") == (destino.tipo == "ahorro"):
                    raise ValidationError("Para asociar una meta, solo una de las cuentas (origen o destino) debe ser de ahorro.")
            mov = Movimiento(
                fecha=fecha,
                monto=monto,
                tipo="transferencia",
                cuenta=origen,
                cuenta_destino=destino,
                categoria=None,
                meta=meta,
                nota=nota.strip(),
                naturaleza="variable",
                resta=False,
            )
            mov.full_clean()
            mov.save()
    except Cuenta.DoesNotExist:
        return JsonResponse({"error": "Origen y destino deben ser cuentas activas."}, status=400)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return _respuesta_ok()


@require_POST
def ajustar(request):
    datos = _leer_json(request)
    if datos is None:
        return JsonResponse({"error": "Datos no válidos."}, status=400)
    try:
        cuenta_id = datos.get("cuenta")
        if type(cuenta_id) is not int:
            raise ValidationError("Debes elegir una cuenta válida.")
        saldo_real = datos.get("saldo_real")
        if type(saldo_real) is not int:
            raise ValidationError("El saldo real debe ser un número entero.")
        fecha = _parse_fecha(datos.get("fecha"), defecto=timezone.localdate())
        nota = datos.get("nota", "Ajuste de saldo")
        if not isinstance(nota, str):
            raise ValidationError("La nota debe ser texto.")
        nota = nota.strip() or "Ajuste de saldo"
        with transaction.atomic():
            cuenta = Cuenta.objects.get(pk=cuenta_id, archivada=False)
            if cuenta.tipo != "crédito" and saldo_real < 0:
                raise ValidationError("El saldo real no puede ser negativo en esta cuenta.")
            diferencia = saldo_real - cuenta.saldo()
            if diferencia == 0:
                raise ValidationError("El saldo ya coincide; no se creó ningún ajuste.")
            mov = Movimiento(
                fecha=fecha,
                monto=abs(diferencia),
                tipo="ajuste",
                cuenta=cuenta,
                cuenta_destino=None,
                categoria=None,
                nota=nota,
                naturaleza="variable",
                resta=(diferencia < 0),
            )
            mov.full_clean()
            mov.save()
    except Cuenta.DoesNotExist:
        return JsonResponse({"error": "La cuenta debe estar activa."}, status=400)
    except ValidationError as e:
        return JsonResponse({"error": " ".join(e.messages)}, status=400)
    return _respuesta_ok()
