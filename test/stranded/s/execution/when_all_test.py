import pytest

from stranded.s.execution import when_all


def one() -> int:
    return 1


def two() -> int:
    return 2


def fail() -> int:
    raise ValueError


def test_returns_each_value_in_order() -> None:
    assert when_all.T((one, two, one))() == (1, 2, 1)


def test_returns_an_empty_tuple_for_no_fs() -> None:
    assert when_all.T[int](())() == ()


def test_raises_the_first_exception_and_runs_no_later_f() -> None:
    called_list: list[int] = []

    def record() -> int:
        called_list.append(1)
        return 1

    with pytest.raises(ValueError):
        when_all.T((one, fail, record))()
    assert called_list == []
