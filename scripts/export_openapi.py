"""Exporta el esquema OpenAPI del backend a `openapi.json`.

El fichero se versiona para que el frontend pueda generar tipos sin
necesitar el backend levantado, y para que CI pueda detectar cuándo el
esquema cambia y los tipos quedan desactualizados.

Uso:

    .venv/bin/python scripts/export_openapi.py  # versiones fijadas
"""

import json
import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT = REPO_ROOT / "openapi.json"


def main() -> int:
    sys.path.insert(0, str(REPO_ROOT))

    from server import app  # import local: el path se ajusta arriba

    schema = app.openapi()
    serialized = json.dumps(schema, indent=2, ensure_ascii=False, sort_keys=True)
    OUTPUT.write_text(serialized + "\n", encoding="utf-8")
    print(f"OpenAPI exportado en {OUTPUT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
