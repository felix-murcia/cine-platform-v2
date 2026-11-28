from unittest.mock import Mock
from uuid import uuid4

import pytest

from src.comments.application.use_cases.delete_comment import DeleteCommentUseCase
from src.comments.application.use_cases.update_comment import (
    UpdateCommentPayload,
    UpdateCommentUseCase,
)
from src.comments.domain.models import Comment, NotCommentAuthorError

AUTOR = uuid4()


def _actor(user_id, admin=False, roles=()):
    return Mock(id=user_id, roles=list(roles), is_admin=Mock(return_value=admin))


@pytest.mark.parametrize(
    "actor",
    [
        _actor(str(AUTOR)),
        _actor("x", admin=True),
        _actor("x", roles=["ROLE_ADMIN"]),
    ],
)
def test_autor_y_administradores_pueden_modificar(actor):
    assert Comment(user_id=AUTOR).can_be_modified_by(actor)


def test_un_tercero_no_actualiza_ni_borra():
    repo = Mock()
    repo.find_by_id.return_value = Comment(user_id=AUTOR)

    with pytest.raises(NotCommentAuthorError):
        UpdateCommentUseCase(repo).execute(
            "c", UpdateCommentPayload(comment_text="x"), _actor("otro")
        )
    with pytest.raises(NotCommentAuthorError):
        DeleteCommentUseCase(repo).execute("c", _actor("otro"))

    repo.update.assert_not_called()
    repo.delete.assert_not_called()
