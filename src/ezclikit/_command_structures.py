from argparse import SUPPRESS, ArgumentParser, BooleanOptionalAction, Namespace
from collections.abc import Callable, Iterator
from inspect import Parameter, cleandoc, signature
from types import MappingProxyType
from typing import Any, NoReturn, Optional, Self, overload, override

from pydantic import validate_call

from ._type_aliases import ArgTuple, DefinedFunc, KeywordArgs, PositionalArgs
from .pydantic_defaults import PydanticDefaults


class InternalCommandRegistryError(Exception):
    def __init__(self, command_name: str) -> None:
        message: str = f"Attempted to register internal command -> '{command_name}'"
        super().__init__(message)

def _kebab_case(func_name: str) -> str:
    """
    Turns all function names into kebab case

    Note:
        Will strip "_" and "-" from the beginning of function names.
        This is to align with CLI standards
    """ 
    intermediate: str = func_name.replace("_", " ").replace("-", " ")
    token_list: list[str] = intermediate.split()
    if not token_list:
        raise ValueError("Command name cannot consist of only whitespace or separators('-','_').")
    formatted_name: str = "-".join(token_list)

    return formatted_name.lower()

def _get_func_data(func: DefinedFunc) -> dict[str, str]:
    raw_doc: str = func.__doc__ or "No Documentation Given"

    name: str = func.__name__
    documentation: str = cleandoc(doc=raw_doc)
    summary: str = documentation.partition("\n")[0]

    if name.startswith("_"):
        raise InternalCommandRegistryError(command_name=name)

    data: dict[str, str] = {
        "name": name,
        "documentation": documentation,
        "summary": summary
    }

    return data

class _BaseCommandStructure:
    """
        Creates a base command object

        All command objects have their names formatted to kebab case

        Examples:
            "command 1" -> command-1
            func_name -> func-name

        This is to align with current CLI standards

        Notes:
            If strings with consecutive separators, (ie.. " ", "-", "_") are passed
            to the name field, they will be condensed down into one "-" separator

            Commands with names that start with "_" or "-" should be avoided
            as a leading "-" is generally an indicator for a flag
    """
    def __init__(
        self, 
        name: str, 
        summary: str, 
        callback: DefinedFunc, 
        documentation: Optional[str] = None,
    ) -> None:
        self._name: str = _kebab_case(func_name=name)
        self._summary: str = summary
        self._documentation: str | None = documentation
        self._callback: DefinedFunc = self._get_validated_callback(callback)

    @classmethod
    def from_callable(
        cls, 
        func: DefinedFunc,
        *,
        name: Optional[str] = None, 
        summary: Optional[str] = None,
        documentation: Optional[str] = None
    ) -> Self:
        """
        Returns a _BaseCommandStructure instance, type validated by pydantic
        parses the function data and ties it to _BaseCommandStructure fields

        Coerces values into their respective data types if possible
        """
        func_data: dict[str, str] = _get_func_data(func)
        cls_name: str = name or func_data["name"]
        cls_documentation: str = documentation or func_data["documentation"]
        cls_summary: str = summary or func_data["summary"]


        return cls(
            name = cls_name, 
            documentation = cls_documentation, 
            summary = cls_summary,
            callback = func
        )

    @property
    def name(self) -> str: return self._name
    @property
    def summary(self) -> str: return self._summary
    @property
    def documentation(self) -> str: return self._documentation or self._summary
    @property
    def callback(self) -> DefinedFunc: return self._callback

    def run(self, *args: Any, **kwargs: Any) -> Any:
        return self._callback(*args, **kwargs)

    def __str__(self) -> str:
        string_interpretation: str = f"{self.name} -> {self.summary}"
        return string_interpretation

    @staticmethod
    def _get_validated_callback(func: DefinedFunc) -> DefinedFunc:
        validated_callback: DefinedFunc = validate_call(config=PydanticDefaults.COERCE, validate_return=True)(func)
        return validated_callback

class CommandParseError(Exception): ...

class _CustomArgParser(ArgumentParser):
    @override
    def error(self, message: str) -> NoReturn:
        raise CommandParseError(message)

    @override
    def exit(self, status: int = 0, message: Optional[str] = None) -> NoReturn:
        if message:
            raise CommandParseError(message)
        raise CommandParseError(f"Status Code: {status}")

#TODO I will eventually add OOP building but for now this will definitely work with the normal
#decorator structure of the project
class _ParsedCommand(_BaseCommandStructure):
    """
    Structure for parsed commands.

    Inherits from _BaseCommandStructure.
    """
    def __init__(
        self, 
        name: str, 
        summary: str, 
        callback: DefinedFunc, 
        documentation: Optional[str] = None,
        case_sensitive_call: bool = True
    ) -> None:
        super().__init__(name, summary, callback, documentation)

        self._parameters: MappingProxyType[str, Parameter] = signature(self.callback, eval_str=True).parameters
        self._kw_params: list[str] = self._get_kw_params()

        self._parser: _CustomArgParser = _CustomArgParser(prog=self.name, add_help=False, exit_on_error=False)
        self._pack_arguments()

        self._case_sensitive_call: bool = case_sensitive_call

    @property
    def parser(self) -> _CustomArgParser: return self._parser

    @property
    def case_sensitive_call(self) -> bool: return self._case_sensitive_call

    @override
    @classmethod
    def from_callable(
        cls, 
        func: Callable[..., Any],
        *,
        name: str | None = None,
        summary: str | None = None,
        documentation: str | None = None,
        case_sensitive_call: bool = True
    ) -> Self:
        func_data: dict[str, str] = _get_func_data(func)
        cls_name: str = name or func_data["name"]
        cls_documentation: str = documentation or func_data["documentation"]
        cls_summary: str = summary or func_data["summary"]

        return cls(
            name = cls_name, 
            documentation = cls_documentation, 
            summary = cls_summary,
            callback = func,
            case_sensitive_call = case_sensitive_call
        )

    def run_with_cli(self, cli_arg_tokens: ArgTuple) -> Any:
        """
        Runs the underlying function with parsed CLI input tokens
        """
        pos_args, kw_args = self._split_arguments(cli_arg_tokens)

        return self.run(*pos_args, **kw_args)

    def _register_positional(self, param_name: str, param_obj: Parameter, metavar: str) -> None:
            if param_obj.default is not Parameter.empty:
                self._parser.add_argument(param_name, nargs="?", default=param_obj.default, metavar=metavar)
                return

            self._parser.add_argument(param_name, metavar=metavar)

    def _register_kwarg(self, param_obj: Parameter, metavar: str) -> None:
            flag_name: str = f"--{metavar}"
            if param_obj.annotation is bool:
                if param_obj.default is not Parameter.empty:
                    self._parser.add_argument(flag_name, action=BooleanOptionalAction, default=param_obj.default, metavar=metavar)
                    return
                self._parser.add_argument(flag_name, action=BooleanOptionalAction, default=SUPPRESS, required=True, metavar=metavar)
                return

            if param_obj.default is Parameter.empty:
                self._parser.add_argument(flag_name, required=True, metavar=metavar)
                return

            self._parser.add_argument(flag_name, default=param_obj.default, metavar=metavar)

    def _pack_arguments(self) -> None:
        for param_name, param_obj in self._parameters.items():
            metavar: str = param_name.replace('_', "-")
            match param_obj.kind:
                case Parameter.POSITIONAL_ONLY | Parameter.POSITIONAL_OR_KEYWORD:
                    self._register_positional(param_name, param_obj, metavar)

                case Parameter.VAR_POSITIONAL:
                    self._parser.add_argument(param_name, nargs="*", metavar=metavar)

                case Parameter.KEYWORD_ONLY:
                    self._register_kwarg(param_obj, metavar)

                case Parameter.VAR_KEYWORD:
                    raise TypeError("Cannot parse kwargs as arguments")

    def _get_kw_params(self) -> list[str]:
        kw_params: list[str] = []

        for param_name, param_obj in self._parameters.items():
            if param_obj.kind is Parameter.KEYWORD_ONLY:
                kw_params.append(param_name)

        return kw_params

    def _split_arguments(self, cli_arg_tokens: ArgTuple)  -> tuple[PositionalArgs, KeywordArgs]:
        parsed_namespace: Namespace = self.parser.parse_args(args=cli_arg_tokens)
        raw_values: dict[str, Any] = vars(parsed_namespace)

        pos_args: PositionalArgs = []
        kw_args: KeywordArgs = {}

        for arg_name, arg_value in raw_values.items():
            if self._parameters[arg_name].kind is Parameter.VAR_POSITIONAL:
                pos_args.extend(arg_value)
                continue

            if arg_name in self._kw_params:
                kw_args[arg_name] = arg_value
                continue

            pos_args.append(arg_value)

        return pos_args, kw_args

class _CommandRegistry:
    """
    List of commands with a dictionary lookup map.

    The lookup map is structured with each entry using command names as keys,
    and the value being the command instance.

    __getitem__ is overloaded to work with both integer and key lookups.
    """
    def __init__(self, commands: Optional[list[_ParsedCommand]] = None) -> None:
        #TODO
        #in the forward facing CommandList, this will need to be both overriden and overloaded to accept lists of normal functions
        self._commands: list[_ParsedCommand]

        if commands is None:
            self._commands = []
        else:
            self._commands = commands.copy()
        
        self._lookup_map: dict[str, _ParsedCommand] = self._get_lookup_map()
        self._names: tuple[str, ...] = self._get_names()

    @property
    def names(self) -> tuple[str, ...]:
        return self._names

    class KeyTypeError(Exception):
        def __init__(self, key: Any) -> None:
            key_type: str = type(key).__name__
            message: str = f"Invalid key type: {key_type}. Expected int or str"
            super().__init__(message)

    class DuplicateCommandError(Exception):
        def __init__(self, command: _ParsedCommand) -> None:
            message: str = f"Duplicate command found -> {command.name}"
            super().__init__(message)

    def register(self, command: _ParsedCommand) -> None:
        """
        Registers a command.

        if duplicate entries are found, throws "DuplicateCommandError"
        """
        self._check_for_duplicate_registered(command)
        self._commands.append(command)
        self._update()

    @overload
    def merge(self, other: _CommandRegistry) -> None: ...
    @overload
    def merge(self, other: list[DefinedFunc | _ParsedCommand]) -> None: ...
    def merge(self, other: _CommandRegistry | list[DefinedFunc | _ParsedCommand]) -> None: 
        match other:
            case _CommandRegistry():
                self._handle_merge(other)

            case list():
                self._handle_list_merge(other)

            case _:
                raise TypeError(f"Invalid argument type for merge: '{type(other).__name__}', expected 'list | _CommandRegistry'")

    @overload
    def __getitem__(self, key: int) -> _ParsedCommand: ...
    @overload
    def __getitem__(self, key: str) -> _ParsedCommand: ...
    def __getitem__(self, key: int | str) -> _ParsedCommand:
        match key:
            case str(): 
                lowered_key: str = key.lower()

                if lowered_key not in self._lookup_map:
                    raise KeyError(f"Command, '{key}' not found.")

                parsed_command: _ParsedCommand = self._lookup_map[lowered_key]
                if parsed_command.case_sensitive_call:
                    if key != parsed_command.name:
                        raise KeyError(f"Command '{key}' is case sensitive.")
                    return self._lookup_map[key]
                
                return self._lookup_map[lowered_key]

            case bool(): 
                raise self.KeyTypeError(key)
            
            case int(): 
                return self._commands[key] 
            
            case _: 
                raise self.KeyTypeError(key)

    @overload
    def __contains__(self, item: str) -> bool: ...
    @overload
    def __contains__(self, item: _BaseCommandStructure) -> bool: ...
    def __contains__(self, item: object) -> bool:
        match item:
            case str():
                return item in self._lookup_map

            case _BaseCommandStructure(): 
                return item.name in self._lookup_map

            case _:
                return False
            
    def __iter__(self) -> Iterator[_ParsedCommand]:
        return iter(self._commands)

    def __len__(self) -> int:
        return len(self._commands)

    def __str__(self) -> str:
        if not self._commands:
            return "Commands not registered."

        return "\n".join(str(object=command) for command in self._commands)

    def _get_lookup_map(self) -> dict[str, _ParsedCommand]: 
        lookup_map: dict[str, _ParsedCommand] = {}

        for command in self._commands:
            if command.name in lookup_map:
                raise self.DuplicateCommandError(command)

            lookup_map[command.name] = command

        return lookup_map

    def _update(self) -> None:
        self._lookup_map = self._get_lookup_map()
        self._names = self._get_names()

    def _get_names(self) -> tuple[str, ...]:
        return tuple(self._lookup_map.keys())

    def _check_for_duplicate_registered(self, command: _ParsedCommand) -> None:
        if command in self:
            raise self.DuplicateCommandError(command)

    def _handle_merge(self, other: _CommandRegistry | list[_ParsedCommand]) -> None:
        """
        Handles the merging for either a list of parsed commands or another _CommandRegistry insance
        """
        if not other:
            return

        for command in other:
            self._check_for_duplicate_registered(command)

        self._commands.extend(other)

    def _handle_list_merge(self, std_list: list[DefinedFunc | _ParsedCommand]) -> None:
        """
        Merges with standard lists
        """
        parsed_list: list[_ParsedCommand] = []

        for item in std_list:
            match item:
                case _ParsedCommand():
                    parsed_list.append(item)

                case Callable():
                    parsed_list.append(_ParsedCommand.from_callable(item))

                case _:
                    raise TypeError("All items attempting to be merged must be either callables or parsed commands")
                    #This is a stylistic choice, I could just have it do nothing since it does hurt
                    #But I think this will enforce better code from developers

        self._handle_merge(other=parsed_list)