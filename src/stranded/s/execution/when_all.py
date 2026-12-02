__all__ = ['T']

import dataclasses
import typing

from . import connector, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SWhenAllF[A]:
    sender_ts_tuple: tuple[sender.T[A], ...]

    def __call__(self) -> tuple[A, ...]:
        return tuple(connector.T.of_sender_t(sender_t)() for sender_t in self.sender_ts_tuple)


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
        return sender.T.of_f(_SWhenAllF(sender_ts_tuple=sender_ts_tuple))
