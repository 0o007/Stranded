import logging
import sys
import typing

from stranded.s import cli
from stranded.s.decoration import log

logger = logging.getLogger(__name__)
logger.addHandler(logging.StreamHandler(sys.stdout))
logger.setLevel('ERROR')


class HelpException(Exception): ...


@cli.parser.T()
def help_flag(*, help: typing.Annotated[bool, 'Print help and exit.'] = False) -> None:
    if help:
        raise HelpException


@cli.parser.T()
def log_level_flag(*, log_level: typing.Annotated[log.T.Level, 'Log level to set.'] = 'ERROR') -> None:
    logger.setLevel(log_level)


def run(cli_command_t: cli.command.T[object], *argv: str) -> object:
    try:
        return cli_command_t(*argv)
    except HelpException:
        print(cli_command_t.to_long_str())
        sys.exit(0)


@cli.parser.T()
@log.T()
def bar_subcommand(b: int) -> dict[str, int]: return locals()


@cli.parser.T()
@log.T()
def baz_subcommand(c: float) -> dict[str, float]: return locals()


@cli.parser.T()
@log.T()
def main(
    subcommand: typing.Annotated[typing.Literal['bar', 'baz'], 'Subcommand to run.'],
    /,
    *args: typing.Annotated[str, 'Subcommand args.'],
) -> object:
    """This is foo documentation."""
    match subcommand:
        case 'bar':
            return run(help_flag | bar_subcommand, *args)
        case 'baz':
            return run(help_flag | baz_subcommand, *args)


if __name__ == '__main__':
    print(run(help_flag | log_level_flag | main, *sys.argv[1:]))
