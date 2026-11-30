__all__ = ['T']

import dataclasses
import inspect
import typing


@typing.final
@dataclasses.dataclass(frozen=True, kw_only=True, slots=True)
class T:
    keyword_value_by_name: frozendict[str, object]
    positional_value_by_name: frozendict[str, object]
    variadic_keyword_value_by_name: frozendict[str, object]
    variadic_positional_values_tuple: tuple[object, ...]

    def to_args_tuple_kwargs_tuple(
        self,
        signature: inspect.Signature,
        /,
    ) -> tuple[tuple[object, ...], dict[str, object]]:
        args: list[object] = []
        kwargs: dict[str, object] = {}
        is_positional_missing = False
        for name, parameter in signature.parameters.items():
            default = typing.cast(object, parameter.default)
            if name in self.keyword_value_by_name:
                kwargs[name] = self.keyword_value_by_name[name]
            elif parameter.kind is parameter.VAR_KEYWORD:
                kwargs.update(self.variadic_keyword_value_by_name)
            elif is_positional_missing:
                continue
            elif name in self.positional_value_by_name:
                args.append(self.positional_value_by_name[name])
            elif parameter.kind is parameter.VAR_POSITIONAL:
                args.extend(self.variadic_positional_values_tuple)
            elif parameter.kind is parameter.POSITIONAL_ONLY and default is not parameter.empty:
                args.append(default)
            elif parameter.kind is not parameter.KEYWORD_ONLY and default is parameter.empty:
                is_positional_missing = True
        return tuple(args), kwargs
