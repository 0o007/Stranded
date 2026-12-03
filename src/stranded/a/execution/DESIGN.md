# Design: `stranded.a.execution`

We follow the model of C++26 `std::execution` (P2300), with the differences
below. `stranded.s.execution` has the same design for plain functions. See
[The sync package](#the-sync-package).

## Terminology

| Here | std::execution |
|---|---|
| `sender.T[A]` | sender |
| `coordinator.T[A, B]` | sender adaptor closure object |
| `receiver.T[A, B]` | receiver |
| `sender_t \| receiver_t` | `connect` |
| `connector.T[A]` | operation state |
| `await connector_t`, `await sender_t` | `start`, then wait for completion, as `sync_wait` does |
| `set_value`, `set_error`, `set_stopped` | the completion functions of the same names |
| `just.T()(a)` | `just(a)` |
| `just_error.T()(exception)`, `just_stopped.T()()` | `just_error(e)`, `just_stopped()` |
| `let_value.T()(f)`, `let_error.T()(f)`, `let_stopped.T()(f)` | `let_value(f)`, `let_error(f)`, `let_stopped(f)` |
| `when_all.T()(sender_t, ...)` | `when_all(sndrs...)` |
| `stopped_as_optional.T()()`, `stopped_as_error.T()(exception)` | `stopped_as_optional()`, `stopped_as_error(e)` |
| `when_any.T()(sender_t, ...)` | none; `when_any` in stdexec |
| `schedule_after.T()(scheduler_t, timedelta)` | none; `schedule_after` in libunifex and stdexec |
| `timeout.T()(timedelta)` | none; `stop_when`, or `when_any` with `schedule_after`, in those libraries |
| `scheduler.T` | scheduler |
| `schedule.T()(scheduler_t)` | `schedule(sch)` |
| `continues_on.T()(scheduler_t)` | `continues_on(sch)` |
| `starts_on.T()(scheduler_t, sender_t)` | `starts_on(sch, sndr)` |
| `then.T()(f)`, `upon_error.T()(f)`, `upon_stopped.T()(f)` | `then(f)`, `upon_error(f)`, `upon_stopped(f)` |

We keep P2300's names except for "coordinator", which replaces "sender adaptor
closure object".

Each module exports one name, `T`. A fooer does foo: a sender sends, a receiver
receives, a connector connects. A step comes in three kinds, one for each
completion channel:

- `valuer.T[A, B]` holds `f: F[[A], B]` and handles a value.
- `errorer.T[A, B]` holds `a_type: type[A]` and `f: F[[A], B]`, where `A` is an
  `Exception`, and handles an exception of that type.
- `stopper.T[A]` holds `f: F[[asyncio.CancelledError], A]` and handles a stop.
  Unlike P2300's `upon_stopped`, `f` takes the `CancelledError`. See
  [Stoppers](#stoppers).

A stepper, `stepper.T`, is any of the three.

## Senders

A sender, `sender.T[A]`, is a pipeline that will produce an `A`. Nothing runs
until it is connected and the connector is awaited.

- It holds its source, a nullary `F[[], object]`, and its steps in execution
  order in a `snoc.T`, a persistent list that grows at the back.
- `just.T()(a)` makes a sender whose source returns `a`. `sender.T.of_f(f)`
  makes one from any nullary `f`.
- `sender_t + stepper_t` returns a new sender with the step added at the end.
  It makes one new snoc link and shares the rest, so the original sender is
  unchanged.
- `sender_t | coordinator_t` adds the steps one at a time.

## Coordinators

A coordinator, `coordinator.T[A, B]`, is a run of steps with no source yet. It
takes an `A` and produces a `B`.

- `then.T()(f)`, `upon_error.T()(f)` and `upon_stopped.T()(f)` each make a
  coordinator of one step. `upon_error` makes an errorer for `Exception`.
- A valuer takes exactly one argument, the previous step's result, an errorer
  takes the exception it handles, and a stopper takes the `CancelledError`.
  This is what lets mypy check each join. Mypy can't infer a type variable
  written inside a ParamSpec in a self-type, so a coordinator generic over a
  ParamSpec couldn't type its `__ror__`.
- The steps are stored in execution order in a `snoc.T`.
  `coordinator | coordinator` appends the right operand's steps to the left
  operand's snoc. That costs the length of the right operand, so a chain
  `a | b | c`, which Python groups from the left, builds in linear time.
- As in P2300, there is no `coordinator | receiver`.

A handler's coordinator takes what the handler takes: `upon_error.T()(f)` makes
a `coordinator.T[Exception, B]` and `upon_stopped.T()(f)` makes a
`coordinator.T[asyncio.CancelledError, B]`. It recovers into a `B`, but it
can't fix the value type it lets through. In C++ every adaptor closure is a
template applied when it is piped, but a coordinator's types are fixed when it
is made, and a handler says nothing about the value type. So overloads on the
self-type treat a coordinator that takes exactly `Exception` or exactly
`CancelledError`, written `E` below, as a run of handlers, and make `|` generic
at each use:

- `sender.T[A] | coordinator.T[E, B]` is a `sender.T[A | B]`.
- `coordinator.T[A, C] | coordinator.T[E, B]` is a `coordinator.T[A, C | B]`.
  This is also the rule for two runs of handlers, of either kind, and the
  result keeps the left operand's `E`.
- `coordinator.T[E, B] | coordinator.T[B, C]` is a `coordinator.T[B, C]`. The
  coordinator must take exactly `B`, because `coordinator.T` is invariant in
  what it takes.

`coordinator.T.of_errorer_t` returns a `coordinator.T[Exception, B]` whatever
exception type the errorer handles.

So a `then` whose `f` takes an `Exception` or a `CancelledError` as its value
is typed as a run of handlers. Mypy also infers an inline `then.T()(f)` from
the type the overload expects, so after a step whose result `f` doesn't accept,
an `f` that takes `BaseException` matches the handler overload instead of being
rejected.

## Receivers

A receiver, `receiver.T[A, B]`, receives an `A` and completes with a `B`. It is
a linked list nested inside-out, in execution order. Each link holds, for each
channel, the next step on that channel and the receiver after that step.

- `receiver.T[A, A].of()` is the empty receiver. It holds no steps, so it
  completes with what it receives.
- `stepper_t + receiver_t` returns a new receiver with the step in front. It
  replaces only the slot for the step's own channel and keeps the other two. So
  each link already points past the steps of the other channels, and the
  original receiver is unchanged.
- `set_value(a)` returns the next valuer's `f`, with `a` bound, and the receiver
  after it. `set_error(exception)` walks to the first errorer whose `a_type`
  matches the exception. `set_stopped(cancelled_error)` returns the next
  stopper's `f`, wrapped to run while `cancelled_error` is being handled. Each
  returns `None` when its channel has no step left.
- A completion function never calls the next step. It returns it, and the
  connector runs it. See [Running in a loop](#running-in-a-loop-not-by-nesting).

## Connect

`sender_t | receiver_t` is `connect`, and `connector.T.of_sender_t(sender_t)`
connects to the empty receiver. Connect walks the sender's steps from last to
first and adds each to the front of the receiver, turning the outside-in sender
into an inside-out receiver chain. It returns a connector that holds the
sender's source and the chain.

## Connectors

A connector, `connector.T[A]`, is the operation state. Awaiting it runs the
pipeline in the awaiting task:

1. It awaits the current step, starting with the sender's source.
2. On a value, it calls `set_value`. On an `asyncio.CancelledError`, it calls
   `set_stopped`. On any other `Exception`, it calls `set_error`.
3. If that returns a step and a receiver, they become current and it goes back
   to 1. If it returns `None`, the await returns the value, or re-raises the
   exception or the `CancelledError`. If it also returns a scheduler, the rest
   runs on that scheduler's loop. See [Schedulers](#schedulers).

So an exception skips every step until the first matching errorer after it, and
a stop skips every step until the first stopper after it. A handler's result
continues on the value channel, and an exception or stop raised by a handler
goes to the handlers after it. A `BaseException` that is neither an `Exception`
nor a `CancelledError` propagates at once and reaches no step.

Cancelling the awaiting task raises `CancelledError` in the current step, so it
is a stop like any other.

A P2300 operation state can be started only once. Senders, coordinators,
receivers and connectors here are all immutable, so each can be reused.
Awaiting a connector again runs the pipeline again.

## Stoppers

With no stopper left, the connector re-raises the `CancelledError`. A stopper
is called with the `CancelledError`, inside an `except` block that is handling
it, so `sys.exception()` returns it and a bare `raise` re-raises the same
object, message included. A stopper either:

- re-raises, and the stop goes on to the next stopper or out of the await; or
- recovers by returning a value, as P2300's `upon_stopped` does. The value
  continues on the value channel, so a stopper that returns a `B` after steps
  that produce an `A` leaves the pipeline producing `A | B`, and the steps
  after it must take `A | B`.

Nothing calls `Task.uncancel()`. In P2300 a stop request belongs to the
`stop_source` of whoever made it, and `upon_stopped` turns the stopped
completion into a value without withdrawing the request. asyncio keeps the
request on the task, as its `cancelling()` count. So when a stopper recovers
from cancellation of the awaiting task, the count stays raised. A later
`TaskGroup` or `asyncio.timeout` in that task then acts as if the task were
still being cancelled.

## Other senders, `let_value` and `when_all`

`just_error.T()(exception)` and `just_stopped.T()()` are senders whose source
raises the exception or a new `CancelledError`. Each is a
`sender.T[typing.Never]`, so a handler piped after it gives a sender of the
handler's type alone.

`let_value.T()(f)` takes an `f` that returns a sender, and the pipeline goes on
with that sender's value. It is a valuer that awaits the sender `f` returns, so
that sender's steps run in a connector of their own, nested inside the valuer.
An error or a stop that leaves that sender, or `f` itself, reaches the steps
after `let_value`. Awaits nest only where senders do: one level for each
`let_value` inside the sender another `let_value` returned, and none for
`let_value`s in a row.

`let_error.T()(f)` and `let_stopped.T()(f)` do the same on the other two
channels. They are an errorer and a stopper, so they have the types of
`upon_error` and `upon_stopped`, and `let_stopped`'s `f` takes the
`CancelledError` and runs while it is being handled.

`upon_error.T()(f, a_type=ValueError)` handles only an exception of that type,
and `f` takes that type. Any other exception passes it and goes on to the next
errorer. Without `a_type` it handles every `Exception`. P2300 picks the handler
by overload on the error's type, and here the type is given.

`stopped_as_optional.T()()` and `stopped_as_error.T()(exception)` are stoppers.
The first returns `None` for a stop, so a `sender.T[A]` becomes a
`sender.T[A | None]`, where P2300 wraps the value in an `optional`. The second
raises the exception for a stop, while the `CancelledError` is being handled,
and leaves the sender's type alone.

`when_all.T()(sender_t, ...)` is a sender of a tuple with one value from each
sender, in order. Up to five senders keep a type each, as in
`sender.T[tuple[int, str]]`, and more than five must share one type and give a
`sender.T[tuple[A, ...]]`. Each sender runs in its own task, in a
`TaskGroup`. When one fails or stops, the others are cancelled, and once they
have finished `when_all` raises that exception or `CancelledError`. Cancelling
the awaiting task cancels every sender.

`when_any.T()(sender_t, ...)` is a sender of the value of the first sender to
end, and takes at least one. It is not in P2300 and follows stdexec's. Up to
five senders give a sender of the union of their types, and more than five must
share one type. Each sender runs in its own task. The first to end with a value
or an error cancels the others, and once they have finished `when_any` returns
that value or raises that exception. A sender that stops doesn't end it. If
every sender stops, it raises the first sender's `CancelledError`.

## Timeouts

`sender_t | timeout.T()(timedelta)` is a sender of the same type that gives
`sender_t` that long to end. P2300 has no such adaptor and no timed scheduler.

A timeout covers everything before it, so it can't be a step, which only sees
what comes after. `timeout.T()(timedelta)` is a `timeouter.T`, and piping a
sender to it makes a new sender whose source awaits the old one inside
`asyncio.timeout`. When the time runs out:

- The steps before the timeout are stopped, on whichever loop they are
  running, as they are when the awaiting task is cancelled.
- If the stop reaches the timeout, it becomes a `TimeoutError` on the error
  channel, for an errorer after it such as
  `upon_error.T()(f, a_type=TimeoutError)`.
- If a stopper before the timeout recovers, its value goes on and there is no
  `TimeoutError`.

Steps after the timeout are not timed. A `timeouter.T` is not a coordinator,
so it pipes onto a sender but doesn't join with coordinators.

`schedule_after.T()(scheduler_t, timedelta)` is `schedule` followed by a wait
of that long on the scheduler's loop. With `when_any` it times a sender out
the way those libraries do: race the sender against a `schedule_after` whose
next step raises.

## Schedulers

A `scheduler.T` holds an `abstract_event_loop` and stands for running on that
loop. It is also a fourth kind of step: `sender_t + scheduler_t` has the
sender's type, and every step after the scheduler runs on its loop.

`continues_on.T()(scheduler_t)` is the coordinator of that one step. A
coordinator that passes any type through can't be written as `T[A, A]`, because
nothing fixes `A` until it is piped. So it is a
`coordinator.T[scheduler.T, typing.Never]`, and `|` has overloads for that
type: piped to a sender or joined with another coordinator, it returns the
other operand's type.

`schedule.T()(scheduler_t)` is `schedule`. It is `just.T()(None) + scheduler_t`,
a `sender.T[None]` whose steps run on the scheduler's loop. P2300's `schedule`
sends no value, and here it sends `None`, so a `then` after it takes `None`.

`starts_on.T()(scheduler_t, sender_t)` is `starts_on`. It is `schedule`
followed by the sender's source, as a valuer that ignores the `None`, and then
the sender's steps. So the source and every step run on the scheduler's loop.

A step can't move the steps after it, because it never sees the receiver. So
the move is made by the receiver and the connector. `scheduler_t + receiver_t`
is a receiver that holds the scheduler and `receiver_t`, and every step added
before it keeps them for the channels it doesn't handle. When a completion
function finds no step left before the scheduler, it returns the scheduler too,
with a function that returns the value or raises the exception or the
`CancelledError` again, and `receiver_t`. So an error or a stop from before the
scheduler is handled by the errorers and stoppers after it, on its loop.

The connector runs the steps before the first scheduler in the awaiting task.
From then on the steps run in segments, one task for each stretch between
schedulers:

- A segment runs its steps on its loop. When a completion function returns a
  scheduler, the segment starts the next segment on that scheduler's loop and
  ends. Loops hand the steps to each other, and the awaiting loop takes no part.
- The last segment sets a future on the awaiting loop, and the awaiting task
  returns its value or raises its exception or `CancelledError`.
- A scheduler of the loop that is already running starts a segment too, so the
  steps after it go through the loop's queue, as P2300's `schedule` does.
- A segment's context variables are a copy of those of the segment before it.

Whatever the number of schedulers, there are two tasks: the awaiting one and
the current segment.

Cancelling the awaiting task cancels the current segment, wherever it is, and
the awaiting task goes on waiting. The `CancelledError` is raised in that
segment's current step, so it is a stop like any other: a stopper after it can
recover, and the await then returns the stopper's value. With no stopper the
await raises the `CancelledError` once the segment has ended. Each cancel stops
one step.

A scheduler whose loop is closed raises `RuntimeError` out of the await, past
every errorer.

## Running in a loop, not by nesting

In P2300 each receiver calls the next one's `set_value`, so calls nest one level
per step. In C++ the depth is fixed by the source code, and the calls usually
inline away. In Python there is no inlining, pipelines can be built at runtime
with any length, and nesting awaits would add about two frames per step. An
earlier design that nested raised `RecursionError` on a chain of 1000 steps.

So nothing here recurses. Connect walks the sender in a loop. A completion
function returns the next step instead of calling it, and the connector runs
the steps in a loop. `set_error` passes non-matching errorers in a loop. The
tests run 100,000-step senders and receivers.

## Types

Mypy checks every join where it is made: at `+` and `|`, and at connect, where
the sender's `A` and the receiver's `A` must match. A valuer can change the
type, so `sender.T[A] + valuer.T[A, B]` is a `sender.T[B]`. An errorer or a
stopper adds its type, as `upon_error` and `upon_stopped` do in P2300:
`sender.T[A] + errorer.T[E, B]` and `sender.T[A] + stopper.T[B]` are each a
`sender.T[A | B]`. On the receiver side, `stopper.T[B] + receiver.T[C, D]`
needs `B` to fit in `C`, and the same goes for an errorer, because both are
covariant in what they return. So the receiver after a handler must take the
union.

Inside senders, coordinators and receivers, steps are stored as `stepper.T`,
whose type parameters are erased to `object`, or to `Exception` for the type an
errorer handles. The casts that erase their types sit at
the joins. Python can't type a chain whose type changes at every link, so each
join is checked when it is made and the stored chain forgets the types.

`sender.T` and `cons.T` and `snoc.T` carry a `State` parameter,
`state.empty.T` or `state.non_empty.T`. The lists use it to allow `head`,
`tail`, `init` and `last` only on a non-empty list.

## The sync package

`stranded.s.execution` has the same modules and types for plain functions.

- A connector is called, `connector_t()`, instead of awaited. Its steps run in
  the calling thread.
- A stop is a `concurrent.futures.CancelledError`, such as the one raised by
  waiting on a cancelled future. That class is an `Exception`, but the
  connector routes it to `set_stopped` first, so no errorer catches a stop, even
  one for `CancelledError`. A stopper takes that error and runs while it is being
  handled, so a bare `raise` re-raises it. There is no cancel count.
- It has no `schedule`, `schedule_after`, `scheduler`, `continues_on`,
  `starts_on` or `timeout`, and a sender can't be called in place of its
  connector.
- `when_all` runs its senders one after another, and no later sender runs
  once one fails or stops.
- `when_any` runs its senders one after another until one ends with a value
  or an error.

## Rules

- Rely on mypy. Don't validate operand types at runtime. A `match` on type is
  used only to choose between operands that are both valid, as
  `receiver.T.__radd__` does to pick a step's channel.
- Dataclasses are `@typing.final`, frozen and slotted.

## Open

- **Other schedulers:** `scheduler.T` is an asyncio loop. A thread pool or
  another context would need it to become a protocol.
- **Loops that stop:** a scheduler whose loop is stopped but not closed, or
  stops before its segment ends, leaves the await waiting for good.
- **Steps that ignore a stop:** the awaiting task waits for the current segment
  after cancelling it, so a step on another loop that never ends keeps the
  awaiting task from ending.
- **Environment and stop tokens:** there is no receiver environment and no stop
  token. A stop is only a `CancelledError`.
- **Unused parts:** nothing reads a sender's `State` yet.
- **Inference at connect:** in a context that expects `object`, such as
  `print(await connector.T.of_sender_t(sender_t))`, mypy solves the sender's
  type from the context, and `sender.T` is invariant, so the call is rejected.
  The same happens to `sender_t | coordinator_t` written inline as an
  argument when the coordinator is a run of handlers whose type is a union
  that contains the sender's type. Assigning to a variable first works in both
  cases.
