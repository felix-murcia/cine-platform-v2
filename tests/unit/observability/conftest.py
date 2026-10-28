"""Configuracion de tests de observabilidad: asegura que 'src' y 'server' sean importables."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]  # .../cine-platform-v2
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
