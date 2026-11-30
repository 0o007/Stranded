__all__ = ['SThrottleException', 'T']

import dataclasses
import sys
import threading
import typing
import weakref

from ...builtins import exception_
from .. import F
from . import subordinator


class SThrottleException(exception_.Exception): ...


@typing.final
@dataclasses.dataclass(kw_only=True, slots=True)
class _SThrottleState:
    cap_running: int = 1
    num_running: int = 0
    num_waiting: int = 0


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SThrottleExiter:
    condition: threading.Condition
    max_running: int
    state: _SThrottleState

    def __call__(self, *, base_exception: BaseException | None) -> None:
        state = self.state
        with self.condition:
            match base_exception:
                case None if state.num_running == state.cap_running < self.max_running:
                    state.cap_running += 1
                case Exception() if state.num_running <= state.cap_running:
                    state.cap_running = max(1, state.cap_running // 2)
            state.num_running -= 1
            if 0 < (n := state.cap_running - state.num_running):
                self.condition.notify(n=n)


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _SThrottleExcepterCreated[**P, R]:
    exiter: _SThrottleExiter

    def __call__(self, *, base_exception: BaseException) -> bool:
        self.exiter(base_exception=base_exception)
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _SThrottleReturnerCreated[**P, R]:
    exiter: _SThrottleExiter

    def __call__(self, *, r: R) -> None:
        self.exiter(base_exception=None)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SThrottleWrapperCreated[**P, R]:
    max_running: int
    max_waiting: int
    condition: threading.Condition = dataclasses.field(default_factory=threading.Condition)
    state: _SThrottleState = dataclasses.field(default_factory=_SThrottleState)
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _SThrottleWrapperCreated[P, R]] = (
        dataclasses.field(default_factory=weakref.WeakKeyDictionary)
    )

    def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_SThrottleExcepterCreated[P, R], _SThrottleReturnerCreated[P, R]]:
        state = self.state
        with self.condition:
            if state.num_waiting >= self.max_waiting:
                raise SThrottleException(f'Exceeded {self.max_waiting=}.')
            if 0 < state.num_waiting or state.cap_running <= state.num_running:
                state.num_waiting += 1
                try:
                    self.condition.wait_for(lambda: state.num_running < state.cap_running)
                finally:
                    state.num_waiting -= 1
            state.num_running += 1
        exiter = _SThrottleExiter(condition=self.condition, max_running=self.max_running, state=state)
        return _SThrottleExcepterCreated(exiter), _SThrottleReturnerCreated(exiter)

    def __get__(self, instance: object, owner: type[object] | None = None) -> _SThrottleWrapperCreated[P, R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(
                instance, _SThrottleWrapperCreated(max_running=self.max_running, max_waiting=self.max_waiting),
            )
        return wrapper_created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SThrottleWrapperCreating:
    max_running: int
    max_waiting: int

    def to_created_t[**P, R](self, *, f: F[P, R]) -> _SThrottleWrapperCreated[P, R]:
        return _SThrottleWrapperCreated(max_running=self.max_running, max_waiting=self.max_waiting)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    max_running: int = sys.maxsize
    max_waiting: int = sys.maxsize

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(
            wrapper_creating_t=_SThrottleWrapperCreating(max_running=self.max_running, max_waiting=self.max_waiting),
        ).to_created_t(f=f)
