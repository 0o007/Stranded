__all__ = ['T']

import concurrent.futures
import dataclasses
import typing

from .. import F


@typing.final
@dataclasses.dataclass(frozen=True, slots=True)
class T:
    thread_pool_executor: concurrent.futures.ThreadPoolExecutor

    def __call__[R](self, f: F[[], R], /) -> R:
        return self.thread_pool_executor.submit(f).result()
