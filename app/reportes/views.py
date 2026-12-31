import re

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from movimientos.views import _parse_mes
from . import servicio

ANIO_RE = re.compile(r"^(\d{4})$")


def _parse_anio(valor):
    if isinstance(valor, str):
        m = ANIO_RE.match(valor.strip())
        if m:
            anio = int(m.group(1))
            if 1900 <= anio <= 9999:
                return anio
    return timezone.localdate().year


@ensure_csrf_cookie
def inicio(request):
    anio, mes = _parse_mes(request.GET.get("mes"))
    datos = servicio.datos_inicio(anio, mes)
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "inicio.html", {"datos": datos})


def anual(request):
    anio = _parse_anio(request.GET.get("anio"))
    datos = servicio.datos_anual(anio)
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "anual.html", {"datos": datos})


def evolucion_diaria(request):
    anio, mes = _parse_mes(request.GET.get("mes"))
    return JsonResponse(servicio.datos_evolucion_diaria(anio, mes))


def calendario(request):
    anio, mes = _parse_mes(request.GET.get("mes"))
    datos = servicio.datos_calendario(anio, mes)
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "calendario.html", {"datos": datos})


def reparto(request):
    anio, mes = _parse_mes(request.GET.get("mes"))
    datos = servicio.datos_reparto(anio, mes)
    if request.headers.get("X-Requested-With") == "fetch":
        return JsonResponse(datos)
    return render(request, "reparto.html", {"datos": datos})
