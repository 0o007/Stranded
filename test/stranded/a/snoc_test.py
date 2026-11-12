from stranded.a import cons, snoc


def test_empty_is_falsy() -> None:
    assert not snoc.T[int]()
    assert list(snoc.T[int]()) == []


def test_snoc_adds_to_the_back() -> None:
    snoc_t = snoc.T[int]() + 1 + 2 + 3
    assert snoc_t
    assert list(snoc_t) == [1, 2, 3]


def test_reversed_walks_back_to_front() -> None:
    snoc_t = snoc.T[int]() + 1 + 2 + 3
    assert list(reversed(snoc_t)) == [3, 2, 1]


def test_snoc_shares_the_init() -> None:
    snoc_t = snoc.T[int]() + 1 + 2
    three_snoc_t = snoc_t + 3
    ten_snoc_t = snoc_t + 10
    assert three_snoc_t.value is not None and ten_snoc_t.value is not None
    assert three_snoc_t.value[0] is ten_snoc_t.value[0] is snoc_t
    assert list(snoc_t) == [1, 2]


def test_equal_lists_are_equal_and_hash_equal() -> None:
    l_snoc_t = snoc.T[int]() + 1 + 2
    r_snoc_t = snoc.T[int]() + 1 + 2
    assert l_snoc_t is not r_snoc_t
    assert l_snoc_t == r_snoc_t
    assert hash(l_snoc_t) == hash(r_snoc_t)
    assert l_snoc_t != snoc.T[int]() + 2 + 1
    assert l_snoc_t != (1, 2)


def test_repr_round_trips() -> None:
    snoc_t = snoc.T[str]() + 'a' + 'b'
    assert repr(snoc_t) == "T(value=(T(value=(T(), 'a')), 'b'))"
    assert eval(repr(snoc_t), {'T': snoc.T}) == snoc_t
    assert repr(snoc.T[str]()) == 'T()'


def test_long_list_does_not_recurse() -> None:
    l_snoc_t = snoc.T[int]()
    r_snoc_t = snoc.T[int]()
    for i in range(100_000):
        l_snoc_t = l_snoc_t + i
        r_snoc_t = r_snoc_t + i
    assert sum(1 for _ in l_snoc_t) == 100_000
    assert next(iter(l_snoc_t)) == 0
    assert next(reversed(l_snoc_t)) == 99_999
    assert l_snoc_t == r_snoc_t
    assert hash(l_snoc_t) == hash(r_snoc_t)
    assert repr(l_snoc_t).endswith(', 99999))')


def test_to_cons_t_keeps_the_order() -> None:
    snoc_t = snoc.T[int]() + 1 + 2 + 3
    cons_t = snoc_t.to_cons_t()
    assert isinstance(cons_t, cons.T)
    assert list(cons_t) == [1, 2, 3]
    assert cons_t == 1 + (2 + (3 + cons.T[int]()))


def test_to_cons_t_round_trips() -> None:
    snoc_t = snoc.T[int]() + 1 + 2 + 3
    assert snoc_t.to_cons_t().to_snoc_t() == snoc_t


def test_to_cons_t_of_empty_is_empty() -> None:
    assert snoc.T[int]().to_cons_t() == cons.T[int]()


def test_to_cons_t_of_a_long_list_does_not_recurse() -> None:
    snoc_t = snoc.T[int]()
    for i in range(100_000):
        snoc_t = snoc_t + i
    cons_t = snoc_t.to_cons_t()
    assert next(iter(cons_t)) == 0
    assert next(reversed(cons_t)) == 99_999
