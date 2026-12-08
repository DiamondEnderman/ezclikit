from argparse import ArgumentParser, Namespace
from inspect import Parameter, signature
from types import MappingProxyType
from typing import Any

from ._typealiases import ArgTuple, KeywordArgs, PositionalArgs
from .commandstructures import CommandStructure

#I decided to pull functionality into this class from the original command class

#TODO I will eventually add OOP building but for now this will definitely work with the normal
#decorator structure of the project
class ParsedCommand:
    def __init__(self, command: CommandStructure) -> None:
        self.command: CommandStructure = command

        self._parameters: MappingProxyType[str, Parameter] = signature(self.command.callback).parameters
        self._kw_params: list[str] = self._get_kw_params()

        self.parser: ArgumentParser = self._get_parser()

    def run_with_cli(self, cli_arg_tokens: ArgTuple) -> Any:
        pos_args, kw_args = self._split_arguments(cli_arg_tokens)

        return self.command.run(*pos_args, **kw_args)

    def _get_parser(self) -> ArgumentParser:
        parser = ArgumentParser(add_help=False, exit_on_error=False)

        for param_name, param_obj in self._parameters.items():
            if param_obj.default is not Parameter.empty or param_obj.kind is Parameter.KEYWORD_ONLY:
                flag_name: str = f"--{param_name.replace('_', "-")}"
                if param_obj.default is Parameter.empty:
                    parser.add_argument(flag_name, required=True)
                    continue

                parser.add_argument(flag_name, default=param_obj.default)
                continue

            parser.add_argument(param_name)
        return parser

    def _get_kw_params(self) -> list[str]:
        kw_params: list[str] = []

        for param_name, param_obj in self._parameters.items():
            if param_obj.default is not Parameter.empty or param_obj.kind is Parameter.KEYWORD_ONLY:
                kw_params.append(param_name)

        return kw_params

    def _split_arguments(self, cli_arg_tokens: ArgTuple)  -> tuple[PositionalArgs, KeywordArgs]:
        parsed_namespace: Namespace = self.parser.parse_args(args=cli_arg_tokens)
        raw_values: dict[str, Any] = vars(parsed_namespace)

        pos_args: PositionalArgs = []
        kw_args: KeywordArgs = {}

        for arg_name, arg_value in raw_values.items():
            if arg_name in self._kw_params:
                kw_args[arg_name] = arg_value
                continue

            pos_args.append(arg_value)

        return pos_args, kw_args




