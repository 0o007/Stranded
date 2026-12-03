__all__ = ['T']

import asyncio
import collections
import dataclasses
import threading
import typing

from .. import F
from . import receiver, scheduler, sender


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AConnectorScheduled[A]:
    f: F[[], object]
    receiver_t: receiver.T[object, A]
    scheduler_t: scheduler.T


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AConnectorSteps[A]:
    f: F[[], object]
    receiver_t: receiver.T[object, A]

    def __await__(self) -> collections.abc.Generator[object, None, A | _AConnectorScheduled[A]]:
        f, receiver_t = self.f, self.receiver_t
        while True:
            try:
                a = yield from typing.cast(collections.abc.Generator[object, None, object], f().__await__())
            except asyncio.CancelledError as cancelled_error:
                if (f_receiver_t_scheduler_t_or_none_tuple := receiver_t.set_stopped(cancelled_error)) is None:
                    raise
            except Exception as exception:
                if (f_receiver_t_scheduler_t_or_none_tuple := receiver_t.set_error(exception)) is None:
                    raise
            else:
                if (f_receiver_t_scheduler_t_or_none_tuple := receiver_t.set_value(a)) is None:
                    return typing.cast(A, a)
            f, receiver_t, scheduler_t_or_none = f_receiver_t_scheduler_t_or_none_tuple
            if scheduler_t_or_none is not None:
                return _AConnectorScheduled(f=f, receiver_t=receiver_t, scheduler_t=scheduler_t_or_none)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AConnectorSegment:
    abstract_event_loop: asyncio.AbstractEventLoop
    task_or_none: asyncio.Task[None] | None


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AConnectorSegmentF[A]:
    a_connector_relay: _AConnectorRelay[A]
    a_connector_scheduled: _AConnectorScheduled[A]

    async def __call__(self) -> None:
        try:
            a_or_a_connector_scheduled = await _AConnectorSteps(
                f=self.a_connector_scheduled.f,
                receiver_t=self.a_connector_scheduled.receiver_t,
            )
            if isinstance(a_or_a_connector_scheduled, _AConnectorScheduled):
                self.a_connector_relay.schedule(a_or_a_connector_scheduled)
                return
        except BaseException as base_exception:
            self.a_connector_relay.set_exception(base_exception)
        else:
            self.a_connector_relay.set_result(a_or_a_connector_scheduled)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class _AConnectorRelay[A]:
    abstract_event_loop: asyncio.AbstractEventLoop
    future: asyncio.Future[A]
    event: asyncio.Event = dataclasses.field(default_factory=asyncio.Event)
    lock: threading.Lock = dataclasses.field(default_factory=threading.Lock)
    a_connector_segment_list: list[_AConnectorSegment] = dataclasses.field(default_factory=list)

    def _set_exception(self, base_exception: BaseException) -> None:
        self.future.set_exception(base_exception)
        self.event.set()

    def _set_result(self, a: A) -> None:
        self.future.set_result(a)
        self.event.set()

    def _start(self, a_connector_segment: _AConnectorSegment, a_connector_scheduled: _AConnectorScheduled[A]) -> None:
        task = asyncio.Task(
            _AConnectorSegmentF(a_connector_relay=self, a_connector_scheduled=a_connector_scheduled)(),
            loop=a_connector_segment.abstract_event_loop,
            eager_start=True,
        )
        with self.lock:
            if self.a_connector_segment_list[0] is a_connector_segment:
                self.a_connector_segment_list[0] = dataclasses.replace(a_connector_segment, task_or_none=task)

    def _stop(self, abstract_event_loop: asyncio.AbstractEventLoop) -> None:
        with self.lock:
            a_connector_segment = self.a_connector_segment_list[0]
        task_or_none = a_connector_segment.task_or_none
        if a_connector_segment.abstract_event_loop is abstract_event_loop and task_or_none is not None:
            task_or_none.cancel()
        else:
            a_connector_segment.abstract_event_loop.call_soon_threadsafe(
                self._stop,
                a_connector_segment.abstract_event_loop,
            )

    def schedule(self, a_connector_scheduled: _AConnectorScheduled[A], /) -> None:
        abstract_event_loop = a_connector_scheduled.scheduler_t.abstract_event_loop
        a_connector_segment = _AConnectorSegment(abstract_event_loop=abstract_event_loop, task_or_none=None)
        with self.lock:
            self.a_connector_segment_list[:] = [a_connector_segment]
            abstract_event_loop.call_soon_threadsafe(self._start, a_connector_segment, a_connector_scheduled)

    def set_exception(self, base_exception: BaseException, /) -> None:
        self.abstract_event_loop.call_soon_threadsafe(self._set_exception, base_exception)

    def set_result(self, a: A, /) -> None:
        self.abstract_event_loop.call_soon_threadsafe(self._set_result, a)

    def stop(self) -> None:
        with self.lock:
            abstract_event_loop = self.a_connector_segment_list[0].abstract_event_loop
        abstract_event_loop.call_soon_threadsafe(self._stop, abstract_event_loop)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T[A]:
    f: F[[], object]
    receiver_t: receiver.T[object, A]

    def __await__(self) -> collections.abc.Generator[object, None, A]:
        a_or_a_connector_scheduled = yield from _AConnectorSteps(f=self.f, receiver_t=self.receiver_t).__await__()
        if not isinstance(a_or_a_connector_scheduled, _AConnectorScheduled):
            return a_or_a_connector_scheduled
        abstract_event_loop = asyncio.get_running_loop()
        a_connector_relay = _AConnectorRelay(
            abstract_event_loop=abstract_event_loop,
            future=typing.cast(asyncio.Future[A], abstract_event_loop.create_future()),
        )
        a_connector_relay.schedule(a_or_a_connector_scheduled)
        while not a_connector_relay.future.done():
            try:
                yield from typing.cast(
                    collections.abc.Generator[object, None, object],
                    a_connector_relay.event.wait().__await__(),
                )
            except asyncio.CancelledError:
                a_connector_relay.stop()
        return a_connector_relay.future.result()

    @staticmethod
    def of_sender_t[A_](sender_t: sender.T[A_], /) -> T[A_]:
        return sender_t | receiver.T[A_, A_].of()
