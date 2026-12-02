__all__ = ['T']

import dataclasses
import sys
import typing

from .. import F
from . import subordinator


@typing.final
@dataclasses.dataclass(kw_only=True, slots=True)
class _SRetryExcepterCreated[**P, R]:
    n: int
    n_retried: int = 0

    def __call__(self, *, base_exception: BaseException) -> bool:
        if not isinstance(base_exception, Exception) or self.n <= self.n_retried:
            return False
        self.n_retried += 1
        return True


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class _SRetryReturnerCreated[**P, R]:
    def __call__(self, *, r: R) -> None: ...


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SRetryWrapperCreated[**P, R]:
    n: int

    def __call__(
        self,
        *p_args: P.args,
        **p_kwargs: P.kwargs,
    ) -> tuple[_SRetryExcepterCreated[P, R], _SRetryReturnerCreated[P, R]]:
        return _SRetryExcepterCreated(n=self.n), _SRetryReturnerCreated()

    def __get__(self, instance: object, owner: type[object] | None = None) -> _SRetryWrapperCreated[P, R]:
        return self


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _SRetryWrapperCreating:
    n: int

    def to_created_t[**P_, R_](self, *, f: F[P_, R_]) -> _SRetryWrapperCreated[P_, R_]:
        return _SRetryWrapperCreated(n=self.n)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    n: int = sys.maxsize

    def __call__[**P_, R_](self, f: F[P_, R_], /) -> F[P_, R_]:
        return subordinator.creating.T(
            wrapper_creating_t=_SRetryWrapperCreating(n=self.n),
        ).to_created_t(
            f=f,
        )
