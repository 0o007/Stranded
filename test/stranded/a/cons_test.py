from stranded.a import cons, snoc


def test_empty_is_falsy() -> None:
    assert not cons.T[int]()
    assert list(cons.T[int]()) == []


def test_cons_adds_to_the_front() -> None:
    cons_t = 1 + (2 + (3 + cons.T[int]()))
    assert cons_t
    assert list(cons_t) == [1, 2, 3]


def test_reversed_walks_back_to_front() -> None:
    cons_t = 1 + (2 + (3 + cons.T[int]()))
    assert list(reversed(cons_t)) == [3, 2, 1]


def test_cons_shares_the_tail() -> None:
    cons_t = 1 + (2 + cons.T[int]())
    zero_cons_t = 0 + cons_t
    ten_cons_t = 10 + cons_t
    assert zero_cons_t.value is not None and ten_cons_t.value is not None
    assert zero_cons_t.value[1] is ten_cons_t.value[1] is cons_t
    assert list(cons_t) == [1, 2]


def test_equal_lists_are_equal_and_hash_equal() -> None:
    l_cons_t = 1 + (2 + cons.T[int]())
    r_cons_t = 1 + (2 + cons.T[int]())
    assert l_cons_t is not r_cons_t
    assert l_cons_t == r_cons_t
    assert hash(l_cons_t) == hash(r_cons_t)
    assert l_cons_t != 2 + (1 + cons.T[int]())
    assert l_cons_t != (1, 2)


def test_repr_round_trips() -> None:
    cons_t = 'a' + ('b' + cons.T[str]())
    assert repr(cons_t) == "T(value=('a', T(value=('b', T()))))"
    assert eval(repr(cons_t), {'T': cons.T}) == cons_t
    assert repr(cons.T[str]()) == 'T()'


def test_long_list_does_not_recurse() -> None:
    l_cons_t = cons.T[int]()
    r_cons_t = cons.T[int]()
    for i in range(100_000):
        l_cons_t = i + l_cons_t
        r_cons_t = i + r_cons_t
    assert sum(1 for _ in l_cons_t) == 100_000
    assert next(reversed(l_cons_t)) == 0
    assert l_cons_t == r_cons_t
    assert hash(l_cons_t) == hash(r_cons_t)
    assert repr(l_cons_t).startswith('T(value=(99999, ')


def test_to_snoc_t_keeps_the_order() -> None:
    cons_t = 1 + (2 + (3 + cons.T[int]()))
    snoc_t = cons_t.to_snoc_t()
    assert isinstance(snoc_t, snoc.T)
    assert list(snoc_t) == [1, 2, 3]
    assert snoc_t == snoc.T[int]() + 1 + 2 + 3


def test_to_snoc_t_round_trips() -> None:
    cons_t = 1 + (2 + (3 + cons.T[int]()))
    assert cons_t.to_snoc_t().to_cons_t() == cons_t


def test_to_snoc_t_of_empty_is_empty() -> None:
    assert cons.T[int]().to_snoc_t() == snoc.T[int]()


def test_to_snoc_t_of_a_long_list_does_not_recurse() -> None:
    cons_t = cons.T[int]()
    for i in range(100_000):
        cons_t = i + cons_t
    snoc_t = cons_t.to_snoc_t()
    assert next(iter(snoc_t)) == 99_999
    assert next(reversed(snoc_t)) == 0
