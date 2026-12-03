# Stranded

Composable decorators for caching, retrying, throttling and logging, a
command-line parser built from function signatures, and sender pipelines in the
style of C++26 `std::execution`. Everything comes in two packages with the same
layout: `stranded.a` for `async def` functions and `stranded.s` for plain ones.

Stranded is alpha software. The API changes between releases.

## Install

```bash
pip install stranded
```

Python 3.15 or newer is required. There are no runtime dependencies.

## Usage

Each public class is a frozen dataclass named `T`, so you import its module and
configure it with keyword arguments. Choose `stranded.a` or `stranded.s` by the
kind of function you are wrapping. Both packages have the same modules with the
same parameters, except where noted.

```python
import asyncio

from stranded.a.decoration import retry, throttle
from stranded.s.decoration.cache.memory import lru


@lru.T(size=128)
def fib(n: int) -> int:
    return n if n < 2 else fib(n - 1) + fib(n - 2)


@retry.T(n=3)
@throttle.T(max_running=4)
async def fetch(url: str) -> str:
    await asyncio.sleep(0)
    return url


print(fib(40))
print(asyncio.run(fetch('https://example.com')))
```

### decoration

- `cache.memory.lru.T(size=...)` memoizes by argument and shares one in-flight
  result between concurrent callers.
- `cache.disk.sqlite3.T(path=..., version=...)` memoizes to a SQLite database
  on disk, so results survive across processes. Changing `version` starts a
  fresh cache. Results are written with `repr` and read back with
  `ast.literal_eval` unless you pass `serialize` and `deserialize`.
- `funnel.T()` collapses concurrent calls with the same arguments into one
  call, without memoizing the result.
- `retry.T(n=...)` calls the function again when it raises an `Exception`, up
  to `n` times.
- `throttle.T(max_running=..., max_waiting=...)` bounds concurrency. The
  running cap grows by one while calls succeed and halves when a call raises. A
  call that would wait beyond `max_waiting` raises `AThrottleException`
  (`SThrottleException` in `stranded.s`).
- `log.T()` logs a function's call, return value and exceptions.

### log

`log.T` logs to a logger named after the function, `<module>.<qualname>`. It
chooses each record's level by calling a function: `call_level` with the call's
arguments, `return_level` with the return value, and `except_level` with the
exception. By default, calls log at `DEBUG`, returns at `INFO` (`WARNING` for
`None`), and exceptions at `ERROR` (`DEBUG` for a `BaseException` that is not
an `Exception`).

```python
import logging

from stranded.s.decoration import log

logging.basicConfig(level=logging.DEBUG)


@log.T(return_level=lambda r: 'WARNING' if r < 0 else 'INFO')
def add(a: int, b: int) -> int:
    return a + b


add(1, 2)
add(1, -2)
```

### Disk cache

```python
import pathlib
import tempfile

from stranded.s.decoration.cache.disk import sqlite3

with tempfile.TemporaryDirectory() as tmp:

    @sqlite3.T(path=pathlib.Path(tmp) / 'db')
    def expensive(key: str) -> str:
        print('computing', key)
        return key.upper()

    print(expensive('a'))
    print(expensive('a'))
```

### cli

`cli.parser.T` turns a function into a `cli.command.T`. Calling the command
with argv parses it against the function's signature and type hints, then calls
the function. Flags come before positionals. A boolean flag is spelled with one
dash and a valued flag with two. Commands compose with `|`, so flags shared
across subcommands can be written once. `to_long_str()` renders help from the
signature, `typing.Annotated` descriptions and the docstring. In `stranded.a`,
commands wrap `async def` functions and are awaited.

```python
from stranded.s import cli


@cli.parser.T()
def verbose_flag(*, verbose: bool = False) -> None:
    if verbose:
        print('verbose on')


@cli.parser.T()
def main(name: str, /, *, count: int = 1) -> None:
    for _ in range(count):
        print(f'hello, {name}')


(verbose_flag | main)('-verbose', '--count', '2', 'world')
```

`demo/cli.py` adds subcommands, help and a log-level flag. Run it with
`python -m demo -help`.

### execution

`execution` builds pipelines on the model of C++26 `std::execution` (P2300).
A sender does nothing until `connector.T.of_sender_t(sender_t)` connects it,
and the result is awaited in `stranded.a` or called in `stranded.s`. `just`
starts a pipeline, `then` adds a step, and `upon_error` and `upon_stopped`
recover from an exception or a cancellation. A handler's value continues the
pipeline, and the steps after it must accept the union of its type and the
value type before it. An `upon_stopped` handler takes the `CancelledError` and
runs while it is being handled, so a bare `raise` passes the stop on. As in C++, recovering doesn't withdraw a task's cancel
request.

```python
import asyncio

from stranded.a.execution import connector, just, then, upon_error


async def parse(s: str) -> int:
    return int(s)


async def recover(exception: Exception) -> int:
    return 0


async def main() -> None:
    for s in ('42', 'x'):
        sender_t = just.T()(s) | then.T()(parse) | upon_error.T()(recover)
        i = await connector.T.of_sender_t(sender_t)
        print(i)


asyncio.run(main())
```

`just_error.T()(exception)` and `just_stopped.T()()` start a pipeline with an
error or a stop. `let_value.T()(f)`, `let_error.T()(f)` and `let_stopped.T()(f)`
continue with the sender `f` returns. `upon_error.T()(f, a_type=ValueError)`
handles only that type of exception. `stopped_as_optional.T()()` turns a stop
into `None`, and `stopped_as_error.T()(exception)` turns it into an error.

`when_all.T()(sender_t, ...)` is a sender of a tuple with each sender's value,
in order. In `stranded.a` the senders run at the same time.
`when_any.T()(sender_t, ...)` is a sender of the value of the first sender to
end, and stops the others.

In `stranded.a`, a `scheduler.T(abstract_event_loop=...)` stands for an event
loop. `schedule.T()(scheduler_t)` starts a pipeline on that loop,
`starts_on.T()(scheduler_t, sender_t)` runs a whole sender on it, and
`sender_t | continues_on.T()(scheduler_t)` moves the rest of a pipeline to it.
A sender can be awaited directly: `await sender_t`.

`schedule_after.T()(scheduler_t, timedelta)` starts a pipeline on a loop after
a wait. `sender_t | timeout.T()(datetime.timedelta(seconds=1))` gives the
sender that long to end. After that its steps are stopped and it raises
`TimeoutError`.

`src/stranded/a/execution/DESIGN.md` describes how the pipeline maps onto
P2300 and where it differs.

## Development

```bash
pip install -e '.[test]'
pytest
```

`pytest` also runs mypy, in strict mode with no `Any` allowed, on every source
and test module.

## License

MIT. See `LICENSE`.
