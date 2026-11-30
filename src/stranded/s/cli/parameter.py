__all__ = ['Kind', 'T']

import dataclasses
import inspect
import typing

from . import annotation, convert


type Kind = typing.Literal[
    'required_keyword',
    'optional_keyword',
    'required_positional',
    'optional_positional',
    'variadic_keyword',
    'variadic_positional',
]


def _to_kind(parameter: inspect.Parameter, /) -> Kind:
    is_required = typing.cast(object, parameter.default) is parameter.empty
    match parameter.kind:
        case parameter.POSITIONAL_ONLY:
            return 'required_positional' if is_required else 'optional_positional'
        case parameter.POSITIONAL_OR_KEYWORD:
            return 'required_positional' if is_required else 'optional_keyword'
        case parameter.KEYWORD_ONLY:
            return 'required_keyword' if is_required else 'optional_keyword'
        case parameter.VAR_KEYWORD:
            return 'variadic_keyword'
        case parameter.VAR_POSITIONAL:
            return 'variadic_positional'


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    annotation_t: annotation.T
    kind: Kind
    name: str
    default: object = None

    def __call__(self, arg: str, /) -> object:
        return convert.T(t=self.annotation_t.t)(arg)

    @property
    def is_flag(self) -> bool:
        return self.annotation_t.t is bool and (self.default is False or not self.kind.startswith('optional'))

    @staticmethod
    def of_parameter(parameter: inspect.Parameter, /) -> T:
        kind = _to_kind(parameter)
        return T(
            annotation_t=annotation.T.of_annotation(typing.cast(object, parameter.annotation)),
            kind=kind,
            name=parameter.name,
            default=typing.cast(object, parameter.default) if kind.startswith('optional') else None,
        )

    def to_long_str(self) -> str:
        return '\n'.join((
            f'    {self.to_short_str()}',
            f'        {self.annotation_t.to_type_str()}',
            *((f'        {self.annotation_t.comment}',) if self.annotation_t.comment else ()),
        ))

    def to_short_str(self) -> str:
        match self.kind:
            case 'required_keyword':
                return f'--{self.name} <{self.name}>'
            case 'optional_keyword':
                return f'[-{self.name}]' if self.is_flag else f'[--{self.name} <{self.name}({self.default})>]'
            case 'required_positional':
                return f'<{self.name}>'
            case 'optional_positional':
                return f'[<{self.name}({self.default})>]'
            case 'variadic_keyword':
                return f'[--{self.name} <{self.name}>]...'
            case 'variadic_positional':
                return f'[<{self.name}>]...'
