__all__ = ['AThrottleException', 'T']

import asyncio
import dataclasses
import sys
import typing
import weakref

from ...builtins import exception_
from .. import F
from . import subordinator


class AThrottleException(exception_.Exception): ...


@typing.final
@dataclasses.dataclass(kw_only=True, slots=True)
class _AThrottleState:
    cap_running: int = 1
    num_running: int = 0
    num_waiting: int = 0


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AThrottleExiter:
    condition: asyncio.Condition
    max_running: int
    state: _AThrottleState

    async def __call__(self, *, base_exception: BaseException | None) -> None:
        state = self.state
        async with self.condition:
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
class _AThrottleExcepterCreated[**P, R]:
    exiter: _AThrottleExiter

    async def __call__(self, *, base_exception: BaseException) -> bool:
        await self.exiter(base_exception=base_exception)
        return False


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _AThrottleReturnerCreated[**P, R]:
    exiter: _AThrottleExiter

    async def __call__(self, *, r: R) -> None:
        await self.exiter(base_exception=None)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AThrottleWrapperCreated[**P, R]:
    max_running: int
    max_waiting: int
    condition: asyncio.Condition = dataclasses.field(default_factory=asyncio.Condition)
    state: _AThrottleState = dataclasses.field(default_factory=_AThrottleState)
    wrapper_created_by_instance: weakref.WeakKeyDictionary[object, _AThrottleWrapperCreated[..., R]] = (
        dataclasses.field(default_factory=weakref.WeakKeyDictionary)
    )

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_AThrottleExcepterCreated[P, R], _AThrottleReturnerCreated[P, R]]:
        state = self.state
        async with self.condition:
            if state.num_waiting >= self.max_waiting:
                raise AThrottleException(f'Exceeded {self.max_waiting=}.')
            if 0 < state.num_waiting or state.cap_running <= state.num_running:
                state.num_waiting += 1
                try:
                    await self.condition.wait_for(lambda: state.num_running < state.cap_running)
                finally:
                    state.num_waiting -= 1
            state.num_running += 1
        exiter = _AThrottleExiter(condition=self.condition, max_running=self.max_running, state=state)
        return _AThrottleExcepterCreated(exiter), _AThrottleReturnerCreated(exiter)

    def __get__(self, instance: object, owner: type[object] | None = None) -> _AThrottleWrapperCreated[..., R]:
        if (wrapper_created := self.wrapper_created_by_instance.get(instance)) is None:
            wrapper_created = self.wrapper_created_by_instance.setdefault(
                instance, _AThrottleWrapperCreated(max_running=self.max_running, max_waiting=self.max_waiting),
            )
        return wrapper_created


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AThrottleWrapperCreating:
    max_running: int
    max_waiting: int

    def to_created_t[**P, R](self, *, f: F[P, R]) -> _AThrottleWrapperCreated[P, R]:
        return _AThrottleWrapperCreated(max_running=self.max_running, max_waiting=self.max_waiting)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    max_running: int = sys.maxsize
    max_waiting: int = sys.maxsize

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(
            wrapper_creating_t=_AThrottleWrapperCreating(max_running=self.max_running, max_waiting=self.max_waiting),
        ).to_created_t(f=f)
