"""2026-11-27 官方变更的契约测试: 群消息撤回可按错误码区分.

官方 changelog 20261127 条目: 群消息撤回支持通过错误码区分「消息已被其他成员
撤回」与「已被本机器人撤回」, 此前两者都只会看到一个笼统的失败.

覆盖:
- 撤回相关错误码的取值与 ``__all__`` 收录;
- ``ALREADY_RECALLED`` 集合的语义(命中即消息已不在);
- ``err_code`` 经由 ``QQBotAPIError`` 传递后仍可区分两种撤回场景.
"""

import pytest

from qqbotsdk.errors import QQBotAPIError, codes


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("RECALL_PARAM_INVALID", 40061001),
        ("RECALL_MSG_ID_INVALID", 40061002),
        ("RECALL_NO_PERMISSION", 40062003),
        ("RECALL_TIME_LIMIT", 40064004),
        ("RECALL_BY_OTHER", 40064009),
        ("RECALL_BY_BOT", 40064010),
        ("RECALL_FAILED", 50065001),
        ("USER_OPENID_INVALID", 306009),
    ],
)
def test_recall_error_codes(name: str, value: int) -> None:
    assert getattr(codes, name) == value
    assert name in codes.__all__


def test_already_recalled_groups_both_new_codes() -> None:
    assert isinstance(codes.ALREADY_RECALLED, frozenset)
    assert {codes.RECALL_BY_OTHER, codes.RECALL_BY_BOT} == codes.ALREADY_RECALLED
    assert "ALREADY_RECALLED" in codes.__all__


def test_recall_codes_are_distinguishable() -> None:
    """两个新码必须不同, 否则 20261127 的「区分」能力就没了."""
    assert codes.RECALL_BY_OTHER != codes.RECALL_BY_BOT


@pytest.mark.parametrize("err_code", [codes.RECALL_BY_OTHER, codes.RECALL_BY_BOT])
def test_already_recalled_error_is_classifiable(err_code: int) -> None:
    exc = QQBotAPIError(400, err_code, "操作失败")
    assert exc.err_code in codes.ALREADY_RECALLED


@pytest.mark.parametrize(
    "err_code",
    [codes.RECALL_TIME_LIMIT, codes.RECALL_NO_PERMISSION, codes.RECALL_MSG_ID_INVALID],
)
def test_other_recall_errors_are_not_already_recalled(err_code: int) -> None:
    exc = QQBotAPIError(400, err_code, "撤回失败")
    assert exc.err_code not in codes.ALREADY_RECALLED
