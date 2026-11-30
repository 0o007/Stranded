import typing


from stranded.s import cons, snoc, state


def test_empty_has_no_value() -> None:
    cons_t = cons.T[int, state.empty.T].of()
    assert cons_t.value_or_none is None
    assert cons_t.to_non_empty_or_none() is None
    assert list(cons_t) == []


def test_of_head_has_one_value() -> None:
    cons_t = cons.T.of_head(1)
    assert cons_t.head == 1
    assert cons_t.tail == cons.T[int, state.empty.T].of()
    assert list(cons_t) == [1]


def test_cons_adds_to_the_front() -> None:
    cons_t = 1 + (2 + cons.T.of_head(3))
    assert cons_t.head == 1
    assert list(cons_t) == [1, 2, 3]


def test_add_on_either_side_adds_to_the_front() -> None:
    cons_t = cons.T.of_head(2)
    assert list(1 + cons_t) == [1, 2]
    assert list(cons_t + 1) == [1, 2]


def test_iadd_adds_to_the_front_and_leaves_the_original() -> None:
    cons_t = cons.T.of_head(2)
    one_cons_t = cons_t
    one_cons_t += 1
    assert list(one_cons_t) == [1, 2]
    assert list(cons_t) == [2]


def test_reversed_walks_back_to_front() -> None:
    cons_t = 1 + (2 + cons.T.of_head(3))
    assert list(reversed(cons_t)) == [3, 2, 1]


def test_cons_shares_the_tail() -> None:
    cons_t = 1 + cons.T.of_head(2)
    zero_cons_t = 0 + cons_t
    ten_cons_t = 10 + cons_t
    assert zero_cons_t.tail is ten_cons_t.tail is cons_t
    assert list(cons_t) == [1, 2]


def test_to_non_empty_or_none_returns_the_same_list() -> None:
    cons_t = 1 + cons.T.of_head(2)
    non_empty_cons_t = cons_t.tail.to_non_empty_or_none()
    assert non_empty_cons_t is cons_t.tail
    assert non_empty_cons_t is not None
    assert non_empty_cons_t.head == 2
    assert non_empty_cons_t.tail.to_non_empty_or_none() is None


def test_equal_lists_are_equal_and_hash_equal() -> None:
    l_cons_t = 1 + cons.T.of_head(2)
    r_cons_t = 1 + cons.T.of_head(2)
    assert l_cons_t is not r_cons_t
    assert l_cons_t == r_cons_t
    assert hash(l_cons_t) == hash(r_cons_t)
    assert l_cons_t != 2 + cons.T.of_head(1)
    a_tuple: object = (1, 2)
    assert l_cons_t != a_tuple


def test_repr_round_trips() -> None:
    cons_t = 'a' + cons.T.of_head('b')
    assert repr(cons_t) == "T(value_or_none=('a', T(value_or_none=('b', T(value_or_none=None)))))"
    t_by_name: dict[str, object] = {'T': cons.T}
    assert typing.cast(object, eval(repr(cons_t), t_by_name)) == cons_t
    assert repr(cons.T[str, state.empty.T].of()) == 'T(value_or_none=None)'


def test_long_list_does_not_recurse() -> None:
    cons_t = cons.T.of_head(0)
    for i in range(1, 100_000):
        cons_t = i + cons_t
    assert sum(1 for _ in cons_t) == 100_000
    assert next(iter(cons_t)) == 99_999
    assert next(reversed(cons_t)) == 0


def test_to_snoc_t_keeps_the_order() -> None:
    cons_t = 1 + (2 + cons.T.of_head(3))
    snoc_t = cons_t.to_snoc_t()
    assert isinstance(snoc_t, snoc.T)
    assert snoc_t.last == 3
    assert list(snoc_t) == [1, 2, 3]
    assert snoc_t == snoc.T.of_last(1) + 2 + 3


def test_to_snoc_t_round_trips() -> None:
    cons_t = 1 + (2 + cons.T.of_head(3))
    assert cons_t.to_snoc_t().to_cons_t() == cons_t


def test_to_snoc_t_of_empty_is_empty() -> None:
    assert cons.T[int, state.empty.T].of().to_snoc_t() == snoc.T[int, state.empty.T].of()


def test_to_snoc_t_of_a_long_list_does_not_recurse() -> None:
    cons_t = cons.T.of_head(0)
    for i in range(1, 100_000):
        cons_t = i + cons_t
    snoc_t = cons_t.to_snoc_t()
    assert snoc_t.last == 0
    assert next(iter(snoc_t)) == 99_999
