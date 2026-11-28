"""Los identificadores de comments son UUID (hallazgo 23, opción A)."""

from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest

from src.comments.adapters.incoming.comments import create_comment
from src.comments.adapters.incoming.schemas import CommentCreate
from src.comments.adapters.persistence.comment_model import CommentModel
from src.comments.adapters.persistence.comment_repository import (
    _comment_model_to_domain,
)
from src.shared.exceptions import ValidationException


def test_el_repositorio_devuelve_uuid():
    ids = {k: str(uuid4()) for k in ("id", "user_id", "movie_id", "parent_comment_id")}

    comment = _comment_model_to_domain(CommentModel(**ids))

    assert {k: getattr(comment, k) for k in ids} == {
        k: UUID(v) for k, v in ids.items()
    }


@pytest.mark.parametrize("field", ["movie_id", "parent_comment_id"])
def test_rechaza_identificadores_que_no_son_uuid(field):
    data = {"movie_id": str(uuid4()), "comment_text": "texto", field: "x"}
    uow = MagicMock()
    uow.comments.save.side_effect = lambda comment: comment
    uow.comments.find_by_id.return_value = MagicMock(movie_id=data["movie_id"])
    user = MagicMock(id=uuid4(), username="u", avatar_url=None)

    with pytest.raises(ValidationException, match=field):
        create_comment(CommentCreate(**data), user, uow, None)

    uow.comments.save.assert_not_called()
