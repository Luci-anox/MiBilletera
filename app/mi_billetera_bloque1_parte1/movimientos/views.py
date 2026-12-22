import json

from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from cuentas.models import Cuenta
from .models import Categoria, Movimiento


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
