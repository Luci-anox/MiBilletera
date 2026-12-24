#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

PYTHON="$DIR/../.venv/bin/python"
if [ ! -x "$PYTHON" ]; then
    echo "Error: no se encontró el entorno virtual en $PYTHON" >&2
    exit 1
fi

"$PYTHON" manage.py migrate
"$PYTHON" manage.py cargar_inicial
"$PYTHON" manage.py respaldar --auto || echo "Aviso: falló el respaldo automático" >&2

URL="http://127.0.0.1:8000/"
(
    for _ in $(seq 1 30); do
        if "$PYTHON" -c "import urllib.request; urllib.request.urlopen('$URL', timeout=1)" >/dev/null 2>&1; then
            if command -v xdg-open >/dev/null 2>&1; then
                xdg-open "$URL" >/dev/null 2>&1 &
            fi
            exit 0
        fi
        sleep 0.5
    done
) &
WAITER_PID=$!
trap 'kill "$WAITER_PID" 2>/dev/null || true' EXIT

"$PYTHON" manage.py runserver 127.0.0.1:8000
