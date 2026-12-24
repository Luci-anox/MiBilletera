from django.core.management.base import BaseCommand

from respaldos import servicio


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--auto", action="store_true")

    def handle(self, *args, **options):
        if options["auto"] and not servicio.hace_falta():
            self.stdout.write("Respaldo al día.")
            return
        self.stdout.write(f"Respaldo creado: {servicio.crear()}")