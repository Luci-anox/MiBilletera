import json
import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Max
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from cuentas.models import Cuenta
from .models import Categoria, Movimiento

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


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
        except ValidationError as e:
            return JsonResponse({"error": " ".join(e.messages)}, status=400)
        except (KeyError, ValueError, TypeError, AttributeError, Cuenta.DoesNotExist, Categoria.DoesNotExist):
            return JsonResponse({"error": "Revisa los datos de las líneas."}, status=400)
        return JsonResponse({"guardados": len(lineas)})
    cats = {t: list(Categoria.objects.filter(tipo=t, archivada=False).values("id", "nombre"))
            for t in ("gasto", "ingreso")}
    return render(request, "registro.html", {
        "datos": {"cuentas": list(cuentas.values("id", "nombre")), "categorias": cats,
                  "hoy": timezone.localdate().isoformat()}})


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
    return render(request, "categorias.html", {"datos": {"categorias": _serializar_categorias()}})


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
