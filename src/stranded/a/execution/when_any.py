__all__ = ['T']

import asyncio
import dataclasses
import typing

from . import sender


@typing.final
class _AWhenAnyCompletedError(Exception):
    def __init__(self, a: object, exception_or_none: Exception | None, /) -> None:
        super().__init__(a, exception_or_none)
        self.a = a
        self.exception_or_none = exception_or_none


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AWhenAnySenderF:
    sender_t: sender.T[object]

    async def __call__(self) -> asyncio.CancelledError:
        try:
            a = await self.sender_t
        except asyncio.CancelledError as cancelled_error:
            if typing.cast(asyncio.Task[object], asyncio.current_task()).cancelling():
                raise
            return cancelled_error
        except Exception as exception:
            raise _AWhenAnyCompletedError(None, exception) from None
        raise _AWhenAnyCompletedError(a, None)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AWhenAnyF[A]:
    sender_ts_tuple: tuple[sender.T[A], ...]

    async def __call__(self) -> A:
        try:
            async with asyncio.TaskGroup() as task_group:
                tasks = [
                    task_group.create_task(_AWhenAnySenderF(sender_t=sender_t)()) for sender_t in self.sender_ts_tuple
                ]
        except ExceptionGroup as exception_group:
            a_when_any_completed_error = typing.cast(_AWhenAnyCompletedError, exception_group.exceptions[0])
            if a_when_any_completed_error.exception_or_none is not None:
                raise a_when_any_completed_error.exception_or_none from None
            return typing.cast(A, a_when_any_completed_error.a)
        raise tasks[0].result()


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    @typing.overload
    def __call__[A_](self, a_sender_t: sender.T[A_], /) -> sender.T[A_]: ...
    @typing.overload
    def __call__[A_, B_](self, a_sender_t: sender.T[A_], b_sender_t: sender.T[B_], /) -> sender.T[A_ | B_]: ...
    @typing.overload
    def __call__[A_, B_, C_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        /,
    ) -> sender.T[A_ | B_ | C_]: ...
    @typing.overload
    def __call__[A_, B_, C_, D_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        d_sender_t: sender.T[D_],
        /,
    ) -> sender.T[A_ | B_ | C_ | D_]: ...
    @typing.overload
    def __call__[A_, B_, C_, D_, E_](
        self,
        a_sender_t: sender.T[A_],
        b_sender_t: sender.T[B_],
        c_sender_t: sender.T[C_],
        d_sender_t: sender.T[D_],
        e_sender_t: sender.T[E_],
        /,
    ) -> sender.T[A_ | B_ | C_ | D_ | E_]: ...
    @typing.overload
    def __call__[A_](self, sender_t: sender.T[A_], /, *sender_ts_tuple: sender.T[A_]) -> sender.T[A_]: ...
    def __call__(self, sender_t: sender.T[object], /, *sender_ts_tuple: sender.T[object]) -> sender.T[object]:
        return sender.T.of_f(_AWhenAnyF(sender_ts_tuple=(sender_t, *sender_ts_tuple)))
