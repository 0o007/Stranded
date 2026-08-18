from stranded.base import decorated, decorating


def test_call_on_sync_decoratee_returns_decorated() -> None:
    @decorating.T(state=None)
    def f() -> None: ...

    assert isinstance(f, decorated.T)
