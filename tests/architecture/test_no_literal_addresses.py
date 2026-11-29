"""ADR-032: ninguna IP ni dominio vive en el código; todo parte de .env*."""

import ipaddress
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

LOCAL = {"localhost", "127.0.0.1"}
# Constantes de protocolo: las fija el estándar (DLNA/SSDP, XML), no el entorno.
PROTOCOL = {"schemas.xmlsoap.org", "purl.org", "www.w3.org", "239.255.255.250"}

# Usuario de PostgreSQL dentro de una expresión de sed, no un host.
NOT_HOSTS = {"cine_prod"}

EXCLUDED = re.compile(
    r"^(docs?|tests|frontend/(e2e|docs))/"
    r"|(^|/)\.env"
    r"|\.test\.tsx?$|^frontend/src/tests/"
    r"|\.(md|lock|png|jpe?g|avif|webp|ico|sql|vtt|mp4|mkv)$"
    r"|(^|/)(package-lock\.json|openapi\.json|next-env\.d\.ts)$"
    r"|^frontend/src/types/api\.ts$"
)

URL = re.compile(r"(?:https?|wss?|redis|postgres(?:ql)?(?:\+\w+)?)://([^/\s\"'`<>)\\,|]+)")
IPV4 = re.compile(r"(?<![\w.])(?<!Chrome/)(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])")
BARE_DOMAIN = re.compile(r"""["']((?:[a-z0-9-]+\.)+(?:com|org|net|io|nl|tv|es))["']""")


def _host(authority: str) -> str:
    return authority.rsplit("@", 1)[-1].split(":", 1)[0]


def _is_ip(text: str) -> bool:
    try:
        ipaddress.ip_address(text)
    except ValueError:
        return False
    return True


def addresses_in(line: str) -> set[str]:
    hosts = {_host(a) for a in URL.findall(line) if not a.startswith(("$", "{"))}
    hosts |= {ip for ip in IPV4.findall(line) if _is_ip(ip)}
    hosts |= set(BARE_DOMAIN.findall(line))
    return {h for h in hosts - LOCAL - PROTOCOL - NOT_HOSTS if h.strip(".")}


def test_el_detector_reconoce_ips_y_dominios():
    assert addresses_in("url = 'http://10.0.0.7:80/x'") == {"10.0.0.7"}
    assert addresses_in("- REDIS_URL=redis://redis:6379/0") == {"redis"}
    assert addresses_in("domains: ['images.weserv.nl']") == {"images.weserv.nl"}
    assert addresses_in("--host 0.0.0.0") == {"0.0.0.0"}
    assert addresses_in("http://localhost:3003 y ${BACKEND_URL}") == set()
    assert addresses_in("http://${HOST}/x Chrome/122.0.0.0") == set()
    assert addresses_in("placeholder='https://...'") == set()


def test_no_hay_direcciones_literales_fuera_de_los_env():
    files = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    found = []
    for name in files:
        path = ROOT / name
        if EXCLUDED.search(name) or not path.is_file():
            continue
        text = path.read_text(errors="ignore")
        for number, line in enumerate(text.splitlines(), 1):
            if hosts := addresses_in(line):
                found.append(f"{name}:{number} {sorted(hosts)}")
    assert not found, "\n".join(found)
