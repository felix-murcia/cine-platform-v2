"""Test que la dependencia prometheus_client este disponible."""
def test_prometheus_client_importable():
    from prometheus_client import Counter, Histogram, Gauge, generate_latest
    assert Counter is not None
    assert Histogram is not None
    assert Gauge is not None
    assert generate_latest is not None
