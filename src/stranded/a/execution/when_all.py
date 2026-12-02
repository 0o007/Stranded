__all__ = ['T']

import asyncio
import dataclasses
import typing

from . import sender


@typing.final
class _AWhenAllStoppedError(Exception):
    def __init__(self, cancelled_error: asyncio.CancelledError, /) -> None:
        super().__init__(cancelled_error)
        self.cancelled_error = cancelled_error


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AWhenAllSenderF[A]:
    sender_t: sender.T[A]

    async def __call__(self) -> A:
        try:
            return await self.sender_t
        except asyncio.CancelledError as cancelled_error:
            if typing.cast(asyncio.Task[object], asyncio.current_task()).cancelling():
                raise
            raise _AWhenAllStoppedError(cancelled_error) from None


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AWhenAllF[A]:
    sender_ts_tuple: tuple[sender.T[A], ...]

    async def __call__(self) -> tuple[A, ...]:
        try:
            async with asyncio.TaskGroup() as task_group:
                tasks = [
                    task_group.create_task(_AWhenAllSenderF(sender_t=sender_t)()) for sender_t in self.sender_ts_tuple
                ]
        except ExceptionGroup as exception_group:
            exception = exception_group.exceptions[0]
            if isinstance(exception, _AWhenAllStoppedError):
                raise exception.cancelled_error from None
            raise exception from None
        return tuple(task.result() for task in tasks)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    @typing.overload
    def __call__(self, /) -> sender.T[tuple[()]]: ...
    @typing.overload
    def __call__[A_](self, a_sender_t: sender.T[A_], /) -> sender.T[tuple[A_]]: ...
    @typing.overload
    def __call__[A_, B_](self, a_sender_t: sender.T[A_], b_sender_t: sender.T[B_], /) -> sender.T[tuple[A_, B_]]: ...
    @typing.overload
    def __call__[A_, B_, C_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        /,
    ) -> sender.T[tuple[A_, B_, C_]]: ...
    @typing.overload
    def __call__[A_, B_, C_, D_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        d_sender_t: sender.T[D_],
        /,
    ) -> sender.T[tuple[A_, B_, C_, D_]]: ...
    @typing.overload
    def __call__[A_, B_, C_, D_, E_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        d_sender_t: sender.T[D_],
        e_sender_t: sender.T[E_],
        /,
    ) -> sender.T[tuple[A_, B_, C_, D_, E_]]: ...
    @typing.overload
    def __call__[A_](self, /, *sender_ts_tuple: sender.T[A_]) -> sender.T[tuple[A_, ...]]: ...
    def __call__(self, /, *sender_ts_tuple: sender.T[object]) -> sender.T[tuple[object, ...]]:
        return sender.T.of_f(_AWhenAllF(sender_ts_tuple=sender_ts_tuple))
