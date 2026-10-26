__all__ = ['T']

import asyncio
import dataclasses
import inspect

from . import sender


@inspect.markcoroutinefunction
@dataclasses.dataclass(frozen=True, slots=True)
class T[A]:
    sender_created_ts_tuple: tuple[sender.created.T[A], ...]

    async def __call__(self) -> tuple[A, ...]:
        try:
            async with asyncio.TaskGroup() as task_group:
                tasks = [
                    task_group.create_task(sender_created_t())
                    for sender_created_t in self.sender_created_ts_tuple
                ]
        except ExceptionGroup as exception_group:
            raise exception_group.exceptions[0] from None
        return tuple(task.result() for task in tasks)
