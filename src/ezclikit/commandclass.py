from argparse import ArgumentParser
from collections.abc import Iterator
from dataclasses import field
from inspect import cleandoc, signature
from typing import Any, Optional, Self, overload

from pydantic import validate_call
from pydantic.dataclasses import dataclass

from ._pydanticdefaults import PydanticDefaults
from ._typealiases import DefinedFunc


class InternalCommandRegistryError(Exception):
    def __init__(self, command_name: str) -> None:
        message: str = f"Attempted to register internal command -> '{command_name}'"
        super().__init__(message)

def _kebab_case(func_name: str) -> str:
    """
    Turns all function names into kebab case
    """
    #so what I am going to do here is a normalize, split, then reformat
    intermediate: str = func_name.replace("_", " ").replace("-", " ")
    token_list: list[str] = intermediate.split()
    if not token_list:
        raise ValueError("Command name cannot consist of only whitespace or separators('-','_').")
    formatted_name: str = "-".join(token_list)

    return formatted_name.lower()

def _get_func_data(func: DefinedFunc) -> dict:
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

def _get_func_args(func: DefinedFunc): ... #TODO

def _get_arg_parser(func: DefinedFunc) -> ArgumentParser: ... #TODO

@dataclass(config=PydanticDefaults.STRICT_FROZEN)
class Command:
    #TODO
    #I want to be able to have an argument for case sensitivity
    #so that users can allow stuff like "HELP", "Help", etc..
    """
        Creates a command object
    """
    name: str
    """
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
    #FIXME commands not created using decorators will not have pydantic validate_call on callback
    summary: str
    documentation: str
    callback: DefinedFunc #As of right now, only works with standard python functions

    argument_parser: ArgumentParser = field(default=ArgumentParser(), init=False) #FIXME, I need to finish out kwarg parsing

    @classmethod
    def from_callable(cls, func: DefinedFunc) -> Self: #TODO I will add overrides to name, summary, and documentation
        """
        Returns a Command instance, type validated by pydantic

        parses the function data and ties it to Command fields

        Coerces values into their respective data types if possible
        """
        validated_func: DefinedFunc = validate_call(config=PydanticDefaults.COERCE, validate_return=True)(func)
        return cls(**_get_func_data(func), callback = validated_func)

    def __post_init__(self) -> None:
        self._format_name()

    def run(self, *args: Any, **kwargs: Any) -> Any:
        return self.callback(*args, **kwargs)

    def print_documentation(self) -> None:
        print(self.documentation)

    def __str__(self) -> str:
        string_interpretation: str = f"{self.name} -> {self.summary}"
        return string_interpretation

    def _format_name(self) -> None:
        formatted_name: str = _kebab_case(func_name=self.name)
        object.__setattr__(self, "name", formatted_name)

    def _pack_arguments(self) -> None: ... #TODO

@dataclass(config=PydanticDefaults.STRICT)
class CommandList:
    """
    List of commands with a dictionary lookup map.

    The lookup map is structured with each entry using command names as keys,
    and the value being the command instance.

    __getitem__ is overloaded to work with both integer and key lookups.
    """
    commands: list[Command] = field(default_factory=list)
    _lookup_map: dict[str, Command] = field(default_factory=dict, init=False)

    class KeyTypeError(Exception):
        def __init__(self, key: Any) -> None:
            key_type: str = type(key).__name__
            message: str = f"Invalid key type: {key_type}. Expected int or str"
            super().__init__(message)

    class DuplicateCommandError(Exception):
        def __init__(self, command: Command) -> None:
            message: str = f"Duplicate command found -> {command.name}"
            super().__init__(message)

    def __post_init__(self) -> None:
        """
        Sets the lookup map on instantiation
        """
        self._update_lookup_map()

    def register(self, command: Command) -> None:
        """
        Registers a command within the commands field.

        This method should be used instead of calling CommandList.commands.append(),
        since it checks for duplicates and updates the lookup map

        Note:
            if duplicate entries are found, throws "DuplicateCommandError"
        """
        self._check_for_duplicate_registered(command)
        self.commands.append(command)
        self._update_lookup_map()

    def merge(self, other: Optional[CommandList]) -> None:
        """
        Merges another CommandList instance by registering it to the end of the current one
        """
        if other is None or not other.commands:
            return

        for command in other.commands:
            self._check_for_duplicate_registered(command)

        self.commands.extend(other.commands)

        self._update_lookup_map()

    def get_names(self) -> tuple[str, ...]:
        return tuple(self._lookup_map.keys())

    def get_summary_table(self) -> dict[str, str]:
        summaries: dict[str, str] = {}

        for command in self.commands:
            summaries[command.name] = command.summary

        return summaries

    @overload
    def __getitem__(self, key: int) -> Command: ...
    @overload
    def __getitem__(self, key: str) -> Command: ...
    def __getitem__(self, key: int | str) -> Command:
        match key:
            case str(): 
                if key not in self._lookup_map:
                    raise KeyError(f"Command, '{key}' not found.")
                return self._lookup_map[key]
            
            case bool(): 
                raise self.KeyTypeError(key)
            
            case int(): 
                return self.commands[key] 
            
            case _: 
                raise self.KeyTypeError(key)

    def __iter__(self) -> Iterator[Command]:
        return iter(self.commands)

    def __len__(self) -> int:
        return len(self.commands)

    def __str__(self) -> str:
        if not self.commands:
            return "Commands not registered."

        return "\n".join(str(object=command) for command in self.commands)

    def _get_lookup_map(self) -> dict[str, Command]:
        lookup_map: dict[str, Command] = {}

        for command in self.commands:
            if command.name in lookup_map:
                raise self.DuplicateCommandError(command)

            lookup_map[command.name] = command

        return lookup_map

    def _update_lookup_map(self) -> None:
        self._lookup_map = self._get_lookup_map()

    def _check_for_duplicate_registered(self, command: Command) -> None:
        if command.name in self._lookup_map:
            raise self.DuplicateCommandError(command)