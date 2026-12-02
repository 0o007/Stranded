__all__ = ['T']

import dataclasses
import functools
import inspect
import typing

from .. import F
from . import signature


class _ACommandF(typing.Protocol):
    def __call__(self, *args: object, **kwargs: object) -> typing.Coroutine[object, typing.Never, object]: ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[R]:
    fs_tuple: tuple[_ACommandF, ...]

    async def __call__(self, *argv: str) -> R:
        arguments_t = self.to_signature_t().to_arguments_t(*argv)
        r: object = None
        for f in self.fs_tuple:
            args_tuple, kwargs = arguments_t.to_args_tuple_kwargs_tuple(inspect.signature(f, eval_str=True))
            r = await f(*args_tuple, **kwargs)
        return typing.cast(R, r)

    def __or__[R_](self, t: T[R_], /) -> T[R_]:
        return T(fs_tuple=(*self.fs_tuple, *t.fs_tuple))

    @staticmethod
    def of_f[**P_, R_](f: F[P_, R_], /) -> T[R_]:
        return T(fs_tuple=(typing.cast(_ACommandF, f),))

    def to_long_str(self) -> str:
        signature_t = self.to_signature_t()
        return '\n\n'.join((
            signature_t.to_short_str(),
            f'{typing.cast(object, inspect.unwrap(self.fs_tuple[-1])).__doc__}',
            signature_t.to_long_str(),
        ))

    def to_signature_t(self) -> signature.T:
        return functools.reduce(
            signature.T.__or__,
            (signature.T.of_signature(inspect.signature(f, eval_str=True)) for f in self.fs_tuple),
        )
