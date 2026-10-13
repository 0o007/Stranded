from stranded.base import asynchronous, decorated, decorating, synchronous


def test_call_on_sync_decoratee_returns_decorated() -> None:
    def f() -> None: ...

    assert isinstance(decorating.T()(f), decorated.T)


def test_call_on_sync_decoratee_returns_synchronous_synchrony() -> None:
    def f() -> None: ...

    assert isinstance(decorating.T()(f).synchrony_t, synchronous.T)


def test_call_on_async_decoratee_returns_asynchronous_synchrony() -> None:
    async def f() -> None: ...

    assert isinstance(decorating.T()(f).synchrony_t, asynchronous.T)
