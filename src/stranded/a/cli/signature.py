__all__ = ['T']

import dataclasses
import inspect
import typing

from . import annotation, arguments, parameter


_kinds_tuple: tuple[parameter.Kind, ...] = (
    'required_keyword',
    'optional_keyword',
    'required_positional',
    'optional_positional',
    'variadic_keyword',
    'variadic_positional',
)


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    parameter_ts_tuple: tuple[parameter.T, ...]
    return_annotation_t: annotation.T

    def __or__(self, t: T, /) -> T:
        parameter_t_by_name = {parameter_t.name: parameter_t for parameter_t in t.parameter_ts_tuple}
        for left_parameter_t in self.parameter_ts_tuple:
            right_parameter_t = parameter_t_by_name.get(left_parameter_t.name, left_parameter_t)
            assert left_parameter_t == right_parameter_t, (
                f'Cannot merge conflicting CLI signatures with {left_parameter_t=} and {right_parameter_t=}.'
            )
        variadic_kinds = {
            parameter_t.kind for parameter_t in t.parameter_ts_tuple if parameter_t.kind.startswith('variadic')
        }
        return T(
            parameter_ts_tuple=(
                *(
                    parameter_t for parameter_t in self.parameter_ts_tuple
                    if parameter_t.name not in parameter_t_by_name and parameter_t.kind not in variadic_kinds
                ),
                *t.parameter_ts_tuple,
            ),
            return_annotation_t=t.return_annotation_t,
        )

    @staticmethod
    def of_signature(signature: inspect.Signature, /) -> T:
        return T(
            parameter_ts_tuple=tuple(
                parameter.T.of_parameter(inspect_parameter) for inspect_parameter in signature.parameters.values()
            ),
            return_annotation_t=annotation.T.of_annotation(typing.cast(object, signature.return_annotation)),
        )

    def to_arguments_t(self, *argv: str) -> arguments.T:
        args = list(reversed(argv))

        keyword_parameter_t_by_name = {
            parameter_t.name: parameter_t for parameter_t in self.parameter_ts_tuple
            if parameter_t.kind in ('required_keyword', 'optional_keyword')
        }
        positional_parameter_ts = [
            parameter_t for kind in ('optional_positional', 'required_positional')
            for parameter_t in reversed(self.parameter_ts_tuple) if parameter_t.kind == kind
        ]
        variadic_keyword_parameter_t = next(
            (parameter_t for parameter_t in self.parameter_ts_tuple if parameter_t.kind == 'variadic_keyword'),
            None,
        )
        variadic_positional_parameter_t = next(
            (parameter_t for parameter_t in self.parameter_ts_tuple if parameter_t.kind == 'variadic_positional'),
            None,
        )

        keyword_value_by_name: dict[str, object] = {}
        positional_value_by_name: dict[str, object] = {}
        variadic_keyword_value_by_name: dict[str, object] = {}
        variadic_positional_values: list[object] = []

        while args:
            match args[-1].split('-'):
                case ('', '', name) if name in keyword_parameter_t_by_name:
                    args.pop()
                    keyword_value_by_name[name] = keyword_parameter_t_by_name.pop(name)(args.pop())
                case ('', '', name) if variadic_keyword_parameter_t is not None:
                    args.pop()
                    variadic_keyword_value_by_name[name] = variadic_keyword_parameter_t(args.pop())
                case ('', '', _) if variadic_positional_parameter_t is not None:
                    variadic_positional_values += [
                        variadic_positional_parameter_t(args.pop()),
                        variadic_positional_parameter_t(args.pop()),
                    ]

                case ('', name) if name in keyword_parameter_t_by_name and keyword_parameter_t_by_name[name].is_flag:
                    args.pop()
                    del keyword_parameter_t_by_name[name]
                    keyword_value_by_name[name] = True
                case ('', name) if variadic_keyword_parameter_t is not None and variadic_keyword_parameter_t.is_flag:
                    args.pop()
                    variadic_keyword_value_by_name[name] = True
                case ('', _) if variadic_positional_parameter_t is not None and variadic_positional_parameter_t.is_flag:
                    args.pop()
                    variadic_positional_values.append(True)

                case _:
                    break

        while args:
            arg = args.pop()
            if positional_parameter_ts:
                parameter_t = positional_parameter_ts.pop()
                positional_value_by_name[parameter_t.name] = parameter_t(arg)
            elif variadic_positional_parameter_t is not None:
                variadic_positional_values.append(variadic_positional_parameter_t(arg))
            else:
                raise RuntimeError(f'Could not parse {arg=}.')

        return arguments.T(
            keyword_value_by_name=frozendict(keyword_value_by_name),
            positional_value_by_name=frozendict(positional_value_by_name),
            variadic_keyword_value_by_name=frozendict(variadic_keyword_value_by_name),
            variadic_positional_values_tuple=tuple(variadic_positional_values),
        )

    def to_long_str(self) -> str:
        return '\n'.join((
            *(parameter_t.to_long_str() for parameter_t in self._to_sorted_parameter_ts_tuple()),
            self.return_annotation_t.to_return_str(),
        )).rstrip()

    def to_short_str(self) -> str:
        return ' '.join(parameter_t.to_short_str() for parameter_t in self._to_sorted_parameter_ts_tuple())

    def _to_sorted_parameter_ts_tuple(self) -> tuple[parameter.T, ...]:
        return tuple(
            parameter_t for kind in _kinds_tuple for parameter_t in self.parameter_ts_tuple if parameter_t.kind == kind
        )
