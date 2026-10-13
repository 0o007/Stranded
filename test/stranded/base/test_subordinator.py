import dataclasses
import functools

import pytest

from stranded.base import decoratee


def add(x: int, *, y: int = 1) -> int:
    return x + y


def boom() -> None:
    raise ValueError('boom')


def test_creating_to_created_t_returns_created() -> None:
    assert isinstance(stranded.base.asyncio.subordinator.creating.T().to_created_t(), stranded.base.asyncio.subordinator.created.T)


def test_created_call_returns_caller_created_bound_to_decoratee() -> None:
    caller_created_t = stranded.base.asyncio.subordinator.creating.T().to_created_t()(add)

    assert isinstance(caller_created_t, stranded.base.caller.created.T)
    assert caller_created_t.decoratee_t is add


def test_caller_created_forwards_call_to_decoratee() -> None:
    assert stranded.base.asyncio.subordinator.creating.T().to_created_t()(add)(2, y=3) == 5


def test_caller_created_reraises_decoratee_exception() -> None:
    with pytest.raises(ValueError, match='boom'):
        stranded.base.asyncio.subordinator.creating.T().to_created_t()(boom)()


def test_pusher_created_binds_call_into_popper_created() -> None:
    pusher_created_t = stranded.base.caller.pusher.creating.T().to_created_t(decoratee_t=add)
    popper_created_t = pusher_created_t.to_popper_a_a_created_t(2, y=3)

    assert popper_created_t.decoratee_t is add
    assert popper_created_t.partial_t() == 5


def test_popper_created_returns_ret_unchanged() -> None:
    popper_created_t = stranded.base.caller.pusher.creating.T().to_created_t(decoratee_t=add).to_popper_a_a_created_t(2)

    assert popper_created_t(3) == 3


def test_popper_created_hands_bound_call_to_excepter_created() -> None:
    popper_created_t = stranded.base.caller.pusher.creating.T().to_created_t(decoratee_t=add).to_popper_a_a_created_t(2)
    excepter_created_t = popper_created_t.to_excepter_created_t()

    assert isinstance(excepter_created_t, stranded.base.caller.excepter.created.T)
    assert excepter_created_t.partial_t is popper_created_t.partial_t


def test_excepter_created_raises_exception() -> None:
    excepter_created_t = stranded.base.caller.excepter.creating.T(decoratee_t=boom).to_created_t(
        partial_t=functools.partial(boom),
    )
    exception_t = ValueError('boom')

    with pytest.raises(ValueError) as exc_info:
        excepter_created_t(exception_t)

    assert exc_info.value is exception_t


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RecordingPopperCreated[**Param, Ret](stranded.base.caller.popper.created.T[Param, Ret]):
    rets: list[object]

    def __call__(self, ret: Ret, /) -> Ret:
        self.rets.append(ret)
        return ret


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RecordingPopperCreating[**Param, Ret](stranded.base.caller.popper.creating.T[Param, Ret]):
    rets: list[object]

    def to_created_t(self, *, partial_t: functools.partial[Ret]) -> RecordingPopperCreated[Param, Ret]:
        return RecordingPopperCreated(
            decoratee_t=self.decoratee_t,
            excepter_creating_t=self.excepter_creating_t,
            partial_t=partial_t,
            rets=self.rets,
        )


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RetryingExcepterCreated[**Param, Ret](stranded.base.caller.excepter.created.T[Param, Ret]):
    def __call__(self, exception_t: Exception, /) -> Ret:
        return self.partial_t()


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RetryingExcepterCreating[**Param, Ret](stranded.base.caller.excepter.creating.T[Param, Ret]):
    def to_created_t(self, *, partial_t: functools.partial[Ret]) -> RetryingExcepterCreated[Param, Ret]:
        return RetryingExcepterCreated(decoratee_t=self.decoratee_t, partial_t=partial_t)


@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class RecordingPusherCreating(stranded.base.caller.pusher.creating.T):
    rets: list[object]

    def to_created_t[**Param, Ret](
        self,
        *,
        decoratee_t: decoratee.T[Param, Ret],
    ) -> stranded.base.caller.pusher.created.T[Param, Ret]:
        return stranded.base.caller.pusher.created.T(
            decoratee_t=decoratee_t,
            popper_creating_t=RecordingPopperCreating(
                decoratee_t=decoratee_t,
                excepter_creating_t=RetryingExcepterCreating(decoratee_t=decoratee_t),
                rets=self.rets,
            ),
        )


def recording_created_t(rets: list[object]) -> stranded.base.asyncio.subordinator.created.T:
    return stranded.base.asyncio.subordinator.creating.T(
        caller_creating_t=stranded.base.caller.creating.T(pusher_creating_t=RecordingPusherCreating(rets=rets)),
    ).to_created_t()


def test_overridden_popper_created_sees_ret() -> None:
    rets: list[object] = []

    assert recording_created_t(rets)(add)(2, y=3) == 5
    assert rets == [5]


def test_overridden_excepter_created_recovers_via_partial() -> None:
    rets: list[object] = []
    attempts: list[int] = []

    def flaky(x: int) -> int:
        attempts.append(x)
        if len(attempts) == 1:
            raise ValueError('flaky')
        return x

    assert recording_created_t(rets)(flaky)(7) == 7
    assert attempts == [7, 7]
    assert rets == []
