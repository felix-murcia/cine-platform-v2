"""DLNA/UPnP: descubrimiento por SSDP y control por SOAP (stdlib + requests)."""

import logging
import socket
import time
import xml.etree.ElementTree as ET
from textwrap import dedent
from urllib.parse import urlparse

import requests

from src.player.domain.exceptions import CastFailedError
from src.player.domain.ports.out.services.cast import IDlnaRenderer

logger = logging.getLogger(__name__)

_ssdp_addr = "239.255.255.250"
_ssdp_port = 1900
_ssdp_mx = 3
_ssdp_st = "urn:schemas-upnp-org:device:MediaRenderer:1"

_m_search = dedent(f"""\
    M-SEARCH * HTTP/1.1\r
    HOST: {_ssdp_addr}:{_ssdp_port}\r
    MAN: "ssdp:discover"\r
    MX: {_ssdp_mx}\r
    ST: {_ssdp_st}\r
    \r
""").encode()


def _ssdp_discover(timeout: int = 4) -> list[str]:
    locations: set = set()
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 4)
        sock.settimeout(timeout)
        sock.sendto(_m_search, (_ssdp_addr, _ssdp_port))

        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                data, _ = sock.recvfrom(4096)
                text = data.decode(errors="ignore")
                for line in text.splitlines():
                    if line.upper().startswith("LOCATION:"):
                        loc = line.split(":", 1)[1].strip()
                        locations.add(loc)
            except TimeoutError:
                break
    except Exception as e:  # pragma: no cover - red local
        logger.warning("[DLNA] SSDP error: %s", e, exc_info=True)
    finally:
        try:
            sock.close()
        except OSError as e:
            logger.debug("[DLNA] Error cerrando socket SSDP: %s", e)
    return list(locations)


def _fetch_device_info(location: str) -> dict | None:
    try:
        r = requests.get(location, timeout=3)
        if not r.ok:
            return None

        root = ET.fromstring(r.text)
        ns = {"u": "urn:schemas-upnp-org:device-1-0"}

        device = root.find(".//u:device", ns)
        if device is None:
            return None

        device_type = device.findtext("u:deviceType", default="", namespaces=ns) or ""
        if "MediaRenderer" not in device_type:
            return None

        friendly_name = (
            device.findtext("u:friendlyName", default="TV", namespaces=ns) or "TV"
        )

        av_control_url = None
        for svc in root.findall(".//u:service", ns):
            svc_type = svc.findtext("u:serviceType", default="", namespaces=ns) or ""
            if "AVTransport" in svc_type:
                control = svc.findtext("u:controlURL", default="", namespaces=ns) or ""
                parsed = urlparse(location)
                if control.startswith("/"):
                    av_control_url = f"{parsed.scheme}://{parsed.netloc}{control}"
                else:
                    base = location.rsplit("/", 1)[0]
                    av_control_url = f"{base}/{control}"
                break

        if not av_control_url:
            return None

        return {
            "name": friendly_name,
            "location": location,
            "av_control_url": av_control_url,
            "type": "dlna",
        }
    except Exception as e:  # pragma: no cover - red local
        logger.debug("[DLNA] Error leyendo %s: %s", location, e, exc_info=True)
        return None


def discover_renderers() -> list[dict]:
    locations = _ssdp_discover()
    devices = []
    for loc in locations:
        info = _fetch_device_info(loc)
        if info:
            devices.append(info)
    return devices


def _soap(action_ns: str, action: str, body_xml: str) -> str:
    return dedent(f"""\
        <?xml version="1.0" encoding="utf-8"?>
        <s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"
                    s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding:">
          <s:Body>
            <u:{action} xmlns:u="{action_ns}">
              {body_xml}
            </u:{action}>
          </s:Body>
        </s:Envelope>
    """)


_av_ns = "urn:schemas-upnp-org:service:AVTransport:1"


def _av_post(control_url: str, action: str, body: str) -> bool:
    soap_body = _soap(_av_ns, action, body)
    headers = {
        "Content-Type": 'text/xml; charset="utf-8"',
        "SOAPAction": f'"{_av_ns}#{action}"',
    }
    try:
        r = requests.post(
            control_url, data=soap_body.encode("utf-8"), headers=headers, timeout=5
        )
        return r.ok
    except Exception:  # pragma: no cover - red local
        logger.exception("[DLNA] %s error", action)
        return False


def _didl(title: str, uri: str, mime: str = "video/mp4") -> str:
    t = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    u = uri.replace("&", "&amp;")
    return (
        '&lt;DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"&gt;'
        '&lt;item id="1" parentID="0" restricted="1"&gt;'
        f"&lt;dc:title&gt;{t}&lt;/dc:title&gt;"
        "&lt;upnp:class&gt;object.item.videoItem&lt;/upnp:class&gt;"
        f'&lt;res protocolInfo="http-get:*:{mime}:*"&gt;{u}&lt;/res&gt;'
        "&lt;/item&gt;&lt;/DIDL-Lite&gt;"
    )


class DlnaRenderer(IDlnaRenderer):
    def play(self, control_url: str, stream_url: str, title: str) -> None:
        ext = stream_url.rsplit(".", 1)[-1].lower() if "." in stream_url else ""
        mime = "video/x-matroska" if ext == "mkv" else "video/mp4"
        set_body = (
            f"<InstanceID>0</InstanceID>"
            f"<CurrentURI>{stream_url.replace('&', '&amp;')}</CurrentURI>"
            f"<CurrentURIMetaData>{_didl(title, stream_url, mime)}"
            "</CurrentURIMetaData>"
        )
        if not _av_post(control_url, "SetAVTransportURI", set_body):
            raise CastFailedError("No se pudo establecer el URI en el dispositivo")
        if not _av_post(
            control_url, "Play", "<InstanceID>0</InstanceID><Speed>1</Speed>"
        ):
            raise CastFailedError("No se pudo iniciar la reproducción")

    def stop(self, control_url: str) -> None:
        if not _av_post(control_url, "Stop", "<InstanceID>0</InstanceID>"):
            raise CastFailedError("No se pudo detener la reproducción")
