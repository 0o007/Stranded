import asyncio
import gc
import weakref

import pytest

from stranded.a.decoration import throttle


@pytest.mark.asyncio
async def test_throttle_additive_increase_adds_1() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()
    n_running = 0

    @throttle.T()
    async def foo() -> None:
        nonlocal n_running
        n_running += 1
        await event.wait()
        n_running -= 1

    for i in range(1, 10):
        event.clear()
        async with asyncio.TaskGroup() as task_group:
            for _ in range(i + 1):
                task_group.create_task(foo())
            assert n_running == i
            event.set()


@pytest.mark.asyncio
async def test_max_running_caps_concurrency() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()
    n_running = 0

    @throttle.T(max_running=2)
    async def foo() -> None:
        nonlocal n_running
        n_running += 1
        await event.wait()
        n_running -= 1

    for _ in range(5):
        event.clear()
        async with asyncio.TaskGroup() as task_group:
            for _ in range(4):
                task_group.create_task(foo())
            assert n_running <= 2
            event.set()

    event.clear()
    async with asyncio.TaskGroup() as task_group:
        for _ in range(4):
            task_group.create_task(foo())
        assert n_running == 2
        event.set()


@pytest.mark.asyncio
async def test_exception_does_not_deadlock() -> None:
    call_count = 0

    class FooException(Exception): ...

    @throttle.T()
    async def foo() -> int:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise FooException()
        return call_count

    with pytest.raises(FooException):
        await foo()

    assert await asyncio.wait_for(foo(), timeout=1) == 2


@pytest.mark.asyncio
async def test_exceptions_shrink_cap() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()
    n_running = 0

    class FooException(Exception): ...

    @throttle.T()
    async def foo(fail: bool) -> None:
        nonlocal n_running
        n_running += 1
        await event.wait()
        n_running -= 1
        if fail:
            raise FooException()

    for i in range(1, 4):
        event.clear()
        async with asyncio.TaskGroup() as task_group:
            for _ in range(i + 1):
                task_group.create_task(foo(False))
            event.set()

    event.clear()
    tasks = [asyncio.get_event_loop().create_task(foo(True)) for _ in range(4)]
    assert n_running == 4
    event.set()
    await asyncio.gather(*tasks, return_exceptions=True)

    event.clear()
    async with asyncio.TaskGroup() as task_group:
        for _ in range(4):
            task_group.create_task(foo(False))
        assert n_running == 1
        event.set()


@pytest.mark.asyncio
async def test_max_waiting_rejects() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()

    @throttle.T(max_waiting=1)
    async def foo() -> None:
        await event.wait()

    running = asyncio.get_event_loop().create_task(foo())
    waiting = asyncio.get_event_loop().create_task(foo())
    with pytest.raises(throttle.AThrottleException):
        await foo()

    event.set()
    await asyncio.gather(running, waiting)


@pytest.mark.asyncio
async def test_cancelled_waiter_frees_its_place() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()

    @throttle.T(max_waiting=1)
    async def foo() -> None:
        await event.wait()

    running = asyncio.get_event_loop().create_task(foo())
    waiting = asyncio.get_event_loop().create_task(foo())
    waiting.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiting

    waiting = asyncio.get_event_loop().create_task(foo())
    event.set()
    await asyncio.wait_for(asyncio.gather(running, waiting), timeout=1)


@pytest.mark.asyncio
async def test_cancelled_runner_frees_its_place() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()

    @throttle.T()
    async def foo() -> None:
        await event.wait()

    running = asyncio.get_event_loop().create_task(foo())
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running

    event.set()
    await asyncio.wait_for(foo(), timeout=1)


@pytest.mark.asyncio
async def test_method_is_per_instance() -> None:
    asyncio.get_running_loop().set_task_factory(asyncio.eager_task_factory)
    event = asyncio.Event()
    n_running = 0

    class Foo:
        @throttle.T()
        async def foo(self) -> None:
            nonlocal n_running
            n_running += 1
            await event.wait()
            n_running -= 1

    tasks = [asyncio.get_event_loop().create_task(Foo().foo()) for _ in range(3)]
    assert n_running == 3
    event.set()
    await asyncio.gather(*tasks)


@pytest.mark.asyncio
async def test_method_does_not_keep_its_instance_alive() -> None:

    class Foo:
        @throttle.T()
        async def foo(self) -> None: ...

    foo = Foo()
    await foo.foo()
    foo_ref = weakref.ref(foo)

    del foo
    gc.collect()
    assert foo_ref() is None
