import typing


from stranded.a import cons, snoc, state


def test_empty_has_no_value() -> None:
    snoc_t = snoc.T[int, state.empty.T].of()
    assert snoc_t._value_or_none is None
    assert snoc_t.to_non_empty_or_none() is None
    assert list(snoc_t) == []


def test_of_last_has_one_value() -> None:
    snoc_t = snoc.T.of_last(1)
    assert snoc_t.last == 1
    assert snoc_t.init == snoc.T[int, state.empty.T].of()
    assert list(snoc_t) == [1]


def test_snoc_adds_to_the_back() -> None:
    snoc_t = snoc.T.of_last(1) + 2 + 3
    assert snoc_t.last == 3
    assert list(snoc_t) == [1, 2, 3]


def test_add_on_either_side_adds_to_the_back() -> None:
    snoc_t = snoc.T.of_last(1)
    assert list(snoc_t + 2) == [1, 2]
    assert list(2 + snoc_t) == [1, 2]


def test_iadd_adds_to_the_back_and_leaves_the_original() -> None:
    snoc_t = snoc.T.of_last(1)
    two_snoc_t = snoc_t
    two_snoc_t += 2
    assert list(two_snoc_t) == [1, 2]
    assert list(snoc_t) == [1]


def test_reversed_walks_back_to_front() -> None:
    snoc_t = snoc.T.of_last(1) + 2 + 3
    assert list(reversed(snoc_t)) == [3, 2, 1]


def test_snoc_shares_the_init() -> None:
    snoc_t = snoc.T.of_last(1) + 2
    three_snoc_t = snoc_t + 3
    ten_snoc_t = snoc_t + 10
    assert three_snoc_t.init is ten_snoc_t.init is snoc_t
    assert list(snoc_t) == [1, 2]


def test_to_non_empty_or_none_returns_the_same_list() -> None:
    snoc_t = snoc.T.of_last(1) + 2
    non_empty_snoc_t = snoc_t.init.to_non_empty_or_none()
    assert non_empty_snoc_t is snoc_t.init
    assert non_empty_snoc_t is not None
    assert non_empty_snoc_t.last == 1
    assert non_empty_snoc_t.init.to_non_empty_or_none() is None


def test_equal_lists_are_equal_and_hash_equal() -> None:
    l_snoc_t = snoc.T.of_last(1) + 2
    r_snoc_t = snoc.T.of_last(1) + 2
    assert l_snoc_t is not r_snoc_t
    assert l_snoc_t == r_snoc_t
    assert hash(l_snoc_t) == hash(r_snoc_t)
    assert l_snoc_t != snoc.T.of_last(2) + 1
    a_tuple: object = (1, 2)
    assert l_snoc_t != a_tuple


def test_repr_round_trips() -> None:
    snoc_t = snoc.T.of_last('a') + 'b'
    assert repr(snoc_t) == "T(_value_or_none=(T(_value_or_none=(T(_value_or_none=None), 'a')), 'b'))"
    t_by_name: dict[str, object] = {'T': snoc.T}
    assert typing.cast(object, eval(repr(snoc_t), t_by_name)) == snoc_t
    assert repr(snoc.T[str, state.empty.T].of()) == 'T(_value_or_none=None)'


def test_long_list_does_not_recurse() -> None:
    snoc_t = snoc.T.of_last(0)
    for i in range(1, 100_000):
        snoc_t = snoc_t + i
    assert sum(1 for _ in snoc_t) == 100_000
    assert next(iter(snoc_t)) == 0
    assert next(reversed(snoc_t)) == 99_999


def test_to_cons_t_keeps_the_order() -> None:
    snoc_t = snoc.T.of_last(1) + 2 + 3
    cons_t = snoc_t.to_cons_t()
    assert isinstance(cons_t, cons.T)
    assert cons_t.head == 1
    assert list(cons_t) == [1, 2, 3]
    assert cons_t == 1 + (2 + cons.T.of_head(3))


def test_to_cons_t_round_trips() -> None:
    snoc_t = snoc.T.of_last(1) + 2 + 3
    assert snoc_t.to_cons_t().to_snoc_t() == snoc_t


def test_to_cons_t_of_empty_is_empty() -> None:
    assert snoc.T[int, state.empty.T].of().to_cons_t() == cons.T[int, state.empty.T].of()


def test_to_cons_t_of_a_long_list_does_not_recurse() -> None:
    snoc_t = snoc.T.of_last(0)
    for i in range(1, 100_000):
        snoc_t = snoc_t + i
    cons_t = snoc_t.to_cons_t()
    assert cons_t.head == 0
    assert next(reversed(cons_t)) == 99_999
