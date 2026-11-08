"""Tests de cobertura para deps.py y admin.py (Adapters ≥ 80%)."""

from unittest.mock import Mock, patch
import pytest


# ----------------------------- deps.py -----------------------------


def test_get_uow_yield_rollback_commit():
    from adapters.incoming.api.v1.deps import get_uow

    mock_session = Mock()
    mock_uow = Mock()
    with patch(
        "adapters.incoming.api.v1.deps.new_session", return_value=mock_session
    ), patch(
        "adapters.incoming.api.v1.deps.SqlAlchemyUnitOfWork", return_value=mock_uow
    ):
        gen = get_uow()
        uow = next(gen)
        assert uow is mock_uow
        try:
            next(gen)
        except StopIteration:
            pass
        mock_uow.commit.assert_called_once()


def test_get_uow_rollback_on_exception():
    from adapters.incoming.api.v1.deps import get_uow

    mock_session = Mock()
    mock_uow = Mock()
    with patch(
        "adapters.incoming.api.v1.deps.new_session", return_value=mock_session
    ), patch(
        "adapters.incoming.api.v1.deps.SqlAlchemyUnitOfWork", return_value=mock_uow
    ):
        gen = get_uow()
        next(gen)
        try:
            gen.throw(ValueError("boom"))
        except ValueError:
            pass
        mock_uow.rollback.assert_called_once()


def test_get_session_yield_commit():
    from adapters.incoming.api.v1.deps import get_session

    mock_session = Mock()
    with patch(
        "adapters.incoming.api.v1.deps.new_session", return_value=mock_session
    ):
        gen = get_session()
        s = next(gen)
        assert s is mock_session
        try:
            next(gen)
        except StopIteration:
            pass
        mock_session.commit.assert_called_once()


def test_get_session_rollback_on_exception():
    from adapters.incoming.api.v1.deps import get_session

    mock_session = Mock()
    with patch(
        "adapters.incoming.api.v1.deps.new_session", return_value=mock_session
    ):
        gen = get_session()
        next(gen)
        try:
            gen.throw(ValueError("boom"))
        except ValueError:
            pass
        mock_session.rollback.assert_called_once()


# ----------------------------- admin.py -----------------------------


def test_admin_router_exists():
    from adapters.incoming.api.v1.admin import router
    assert router is not None
