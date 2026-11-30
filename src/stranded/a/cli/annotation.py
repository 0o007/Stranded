__all__ = ['T']

import dataclasses
import enum
import typing


def _is_enum_type(t: object) -> typing.TypeIs[type[enum.Enum]]:
    return isinstance(t, typing.cast(type[object], enum.EnumType))


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    t: object
    comment: str = ''

    @staticmethod
    def of_annotation(annotation: object, /) -> T:
        if isinstance(annotation, typing.cast(type[object], typing.TypeAliasType)):
            return T.of_annotation(typing.cast(object, getattr(annotation, '__value__')))
        if typing.cast(object, typing.get_origin(annotation)) is not typing.Annotated:
            return T(t=annotation)
        t, *metadata = typing.cast(tuple[object, ...], typing.get_args(annotation))
        return T(t=T.of_annotation(t).t, comment=metadata[-1] if isinstance(metadata[-1], str) else '')

    def to_return_str(self) -> str:
        return '\n'.join((
            f'    return: {self.t}',
            *((f'        {self.comment}',) if self.comment else ()),
        ))

    def to_type_str(self) -> str:
        if typing.cast(object, typing.get_origin(self.t)) is typing.Literal:
            return f'literal: {{{', '.join(map(str, typing.cast(tuple[object, ...], typing.get_args(self.t))))}}}'
        if _is_enum_type(self.t):
            return f'enum: {{{', '.join(member.name for member in self.t)}}}'
        return f'type: {typing.cast(object, getattr(self.t, '__name__', self.t))}'
