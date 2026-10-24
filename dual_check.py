import asyncio
import contextlib
import dataclasses
import types
import typing


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class Both(contextlib.AbstractContextManager['Both'], contextlib.AbstractAsyncContextManager['Both']):
    name: str

    def __enter__(self) -> 'Both':
        print('  __enter__'); return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        print('  __exit__')

    async def __aenter__(self) -> 'Both':
        print('  __aenter__'); return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: types.TracebackType | None,
    ) -> None:
        print('  __aexit__')


b = Both(name='x')
print('sync:')
with b as v:
    typing.reveal_type(v)

async def main() -> None:
    print('async:')
    async with b as v:
        typing.reveal_type(v)

asyncio.run(main())
print('MRO:', [c.__name__ for c in Both.__mro__])
