__all__ = ['T']

import asyncio
import dataclasses
import inspect
import typing

from .. import F


@typing.final
@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, slots=True)
class T[A]:
    fs_tuple: tuple[F[[], A], ...]

    async def __call__(self) -> tuple[A, ...]:
        try:
            async with asyncio.TaskGroup() as task_group:
                tasks = [task_group.create_task(f()) for f in self.fs_tuple]
        except ExceptionGroup as exception_group:
            raise exception_group.exceptions[0] from None
        return tuple(task.result() for task in tasks)
