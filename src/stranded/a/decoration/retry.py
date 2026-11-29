__all__ = ['T']

import dataclasses
import sys
import typing

from .. import F
from . import subordinator


@typing.final
@dataclasses.dataclass(kw_only=True, slots=True)
class _ARetryExcepterCreated[**P, R]:
    n: int
    n_retried: int = 0

    async def __call__(self, *, base_exception: BaseException) -> bool:
        if not isinstance(base_exception, Exception) or self.n <= self.n_retried:
            return False
        self.n_retried += 1
        return True


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _ARetryReturnerCreated[**P, R]:
    async def __call__(self, *, r: R) -> None: ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ARetryWrapperCreated[**P, R]:
    n: int

    async def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_ARetryExcepterCreated[P, R], _ARetryReturnerCreated[P, R]]:
        return _ARetryExcepterCreated(n=self.n), _ARetryReturnerCreated()

    def __get__(self, instance: object, owner: type[object] | None = None) -> _ARetryWrapperCreated[..., R]:
        return self


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _ARetryWrapperCreating:
    n: int

    def to_created_t[**P, R](self, *, f: F[P, R]) -> _ARetryWrapperCreated[P, R]:
        return _ARetryWrapperCreated(n=self.n)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    n: int = sys.maxsize

    def __call__[**P, R](self, f: F[P, R], /) -> F[P, R]:
        return subordinator.creating.T(
            wrapper_creating_t=_ARetryWrapperCreating(n=self.n),
        ).to_created_t(
            f=f,
        )
