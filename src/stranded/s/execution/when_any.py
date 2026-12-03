__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from . import connector, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SWhenAnyF[A]:
    sender_ts_tuple: tuple[sender.T[A], ...]

    def __call__(self) -> A:
        cancelled_error_list: list[concurrent.futures.CancelledError] = []
        for sender_t in self.sender_ts_tuple:
            try:
                return connector.T.of_sender_t(sender_t)()
            except concurrent.futures.CancelledError as cancelled_error:
                cancelled_error_list.append(cancelled_error)
        raise cancelled_error_list[0]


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
        return sender.T.of_f(_SWhenAnyF(sender_ts_tuple=(sender_t, *sender_ts_tuple)))
