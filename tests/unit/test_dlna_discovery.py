"""Descubrimiento DLNA por la multicast SSDP (A-23)."""

from unittest.mock import patch

from src.player.adapters.outgoing.cast import dlna


def test_descubrimiento_dlna_usa_la_multicast_ssdp():
    with patch.object(dlna.socket, "socket") as socket_factory:
        sock = socket_factory.return_value
        sock.recvfrom.side_effect = TimeoutError
        dlna._ssdp_discover(timeout=1)

    message, address = sock.sendto.call_args.args
    assert address == ("239.255.255.250", 1900)
    assert b"HOST: 239.255.255.250:1900" in message
