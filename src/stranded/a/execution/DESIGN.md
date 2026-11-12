# Design: `stranded.a.execution`

We follow the model of C++26 `std::execution` (P2300), with the differences
below.

## Terminology

| Here | std::execution |
|---|---|
| `sender.created.T[A]` | sender |
| `coordinator.created.T[B, C]` | sender adaptor closure object |
| `receiver.created.T[A]` | receiver |
| `connector.creating.T().to_created_t(...)` | `connect` |
| `connector.created.T` | operation state |
| `connector.created.T.start()` | `start` |
| `env.created.T` | environment (`get_env`) |
| `await sender_created_t` | `co_await` on a sender, or `sync_wait` |

We keep P2300's names except for "coordinator", which replaces "sender adaptor
closure object".

Each package `fooer/` holds `fooer.creating.T`, which makes fooers, and
`fooer.created.T`, the fooer it makes. A fooer is a thing that does foo: a
sender sends, a receiver receives, a connector connects.

## Senders

A sender, `sender.created.T[A]`, is a pipeline that will produce an `A`. Nothing
runs until it is awaited or connected and started.

- It is a linked list built outside-in, as in P2300: the outermost link holds
  the last step, and the first step, `F[[], object]`, is at the innermost end.
  ```python
  f_or_t_f_tuple: F[[], A] | tuple[T[object], F[[object], A]]
  ```
- `just(a)` makes a one-step sender.
- `sender | coordinator` gives a sender with the coordinator's steps added at
  the end. Adding a step makes one new link and copies nothing.
- Awaiting a sender returns its final value. Await connects the sender to a
  receiver that completes an `asyncio.Future`, starts the operation state, and
  awaits the future. A step's exception is raised from the `await`, and a stop
  raises `CancelledError`.

## Coordinators

A coordinator, `coordinator.created.T[B, C]`, is a run of steps with no source
yet, such as `then(f)`. It takes a `B` and produces a `C`.

- Each step takes exactly one argument, the previous step's result. This is
  what lets mypy check each join. Mypy can't infer a type variable written
  inside a ParamSpec in a self-type, so a coordinator generic over a ParamSpec
  can't type its `__ror__`.
- `coordinator | coordinator` gives a coordinator, and `sender | coordinator`
  gives a sender. As in P2300, there is no `coordinator | receiver`.
- The steps are stored flat, in execution order, in `middle_fs`.

## Connect

`connector.creating.T().to_created_t(sender_created_t=..., receiver_created_t=...)`
is `connect`. As in P2300, it turns the outside-in sender into an inside-out
receiver chain: it walks the sender from its last step to its first and adds
each step to the front of the receiver. It returns the operation state, which
holds the first step and the receiver chain.

## Receivers

A receiver, `receiver.created.T[A]`, is what a sender completes into. It is a
linked list nested inside-out, in execution order: the outermost link holds the
first step, and the consumer's `asyncio.Future` is at the innermost end.

```python
future_or_f_t_tuple: asyncio.Future[A] | tuple[F[[A], object], T[object]]
```

- `set_value(a)` runs the steps, then sets the future's result.
- `set_error(exception)` sets the future's exception, and `set_stopped()`
  cancels it. If a step raises, `set_value` calls `set_error`, or
  `set_stopped` for `CancelledError`. Errors and stops reach the future
  unchanged, as P2300 adaptors forward them.
- `set_error` and `set_stopped` are plain methods, like P2300's completion
  functions. `set_value` is `async` because it awaits the steps.
- `get_env()` returns the receiver's environment. It is empty for now.
- Receivers are made by consumers, through `receiver.creating`, with only a
  future. Steps are added only by `connect`.

## Operation states

The operation state, `connector.created.T`, has `start()`. It awaits the first
step and completes the receiver with `set_value`, `set_error` or
`set_stopped`. `start()` never raises.

`start()` returns once the whole pipeline has run. A P2300 operation state can
be started only once. Ours can be started again.

## Running in a loop, not by nesting

In P2300 each receiver calls the next one's `set_value`, so calls nest one level
per step. In C++ the depth is fixed by the source code, and the calls usually
inline away. In Python there is no inlining, pipelines can be built at runtime
with any length, and nesting awaits added about two frames per step: a chain of
1000 steps raised `RecursionError`.

So nothing here recurses. `connect` walks the sender in a loop, and
`set_value` walks the receiver chain in a loop. The tests run 100,000-step
pipelines.

The rest of a receiver chain is still a value, so `continues_on` can hand it to
another event loop. See [Open](#open).

## Types

Mypy checks every join where it is made: at `|`, and at `connect`, where the
sender's and receiver's `A` must match. Inside senders, coordinators and
receivers, the steps between the ends are stored as `F[[object], object]`.
The casts that erase their types sit at those joins. Python can't type a chain
whose type changes at every link, so each join is checked when it is made and
the stored chain forgets the types.

## Rules

- Rely on mypy. Don't validate operand types at runtime. A `match` on type is
  used only to choose between operands that are both valid.
- Dataclasses are `@typing.final`.

## Open

- **`continues_on`:** hand the rest of the receiver chain to another event
  loop. The future then has to be completed through `call_soon_threadsafe`.
- **Adaptors that aren't one step:** `upon_error`, `when_all` and `schedule`
  don't map one value to the next, so they don't fit a sender made of single
  steps. They need sender links of other kinds, and each kind connects in its
  own way.
- **Environment:** `env.created.T` is empty. Stop tokens and schedulers would
  go here.
- **Coordinator joins:** `coordinator | coordinator` copies both step tuples,
  so building a coordinator one `|` at a time is quadratic. We intend to
  replace this with a structure that joins in constant time.
