import shlex
from collections.abc import Callable, Iterator
from dataclasses import field
from enum import Enum, auto
from inspect import cleandoc
from typing import Any, Final, Optional, Self, TypeAlias, TypeVar, overload

from pydantic import ConfigDict
from pydantic.dataclasses import dataclass

F = TypeVar("F", bound=Callable[..., Any])

#TODO
#I need to add type coersion, and type validation, to the engine, but this works
#all done in a day

class Casing(Enum):
    KEBAB = auto()
    KEBAB_UPPER = auto()
    SNAKE = auto()
    SNAKE_UPPER = auto()
    PASCAL = auto()

class PydanticDefaults:
    STRICT: Final = ConfigDict(strict=True, arbitrary_types_allowed=True)
    STRICT_FROZEN: Final = ConfigDict(strict=True, frozen=True, arbitrary_types_allowed=True)

def _get_func_data(func: Callable) -> dict:
    raw_doc = func.__doc__ or "No Documentation Given"

    name = func.__name__
    documentation = cleandoc(raw_doc)
    summary = documentation.partition("\n")[0]

    data = {
        "name": name,
        "documentation": documentation,
        "summary": summary
    }

    return data

@dataclass(config=PydanticDefaults.STRICT_FROZEN)
class Command:
    name: str
    summary: str
    documentation: str
    callback: Callable[..., Any] #As of right now, only works with standard python functions

    @classmethod
    def from_callable(cls, func: Callable) -> Self: #TODO I will add overrides to name, summary, and documentation
        return cls(**_get_func_data(func), callback = func)

    def run(self, *args: Any) -> None:
        self.callback(*args)

    def print_documentation(self) -> None:
        print(self.documentation)

    def __str__(self) -> str:
        string_interpretation = f"{self.name} -> {self.summary}"
        return string_interpretation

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
        def __init__(self, key: Any):
            key_type = type(key).__name__
            message = f"Invalid key type: {key_type}. Expected int or str"
            super().__init__(message)

    class DuplicateCommandError(Exception):
        def __init__(self, command: Command):
            message = f"Duplicate command found -> {command.name}"
            super().__init__(message)

    def __post_init__(self) -> None:
        """
        Sets the lookup map on instantiation
        """
        self._lookup_map = self._get_lookup_map()

    def register(self, command: Command) -> object:
        """
        Registers a command within the commands field.

        This method should be used instead of calling CommandList.commands.append(),
        since it checks for duplicates and updates the lookup map

        Note:
            if duplicate entries are found, throws "DuplicateCommandError"
        """
        self._check_for_duplicate(command)
        self.commands.append(command)
        self._update_lookup_map()
        return self

    def merge(self, other: Optional["CommandList"]) -> Self:
        """
        Merges another CommandList instance by registering it to the end of the current one
        """
        if other is None or not other.commands:
            return self

        for command in other.commands:
            self._check_for_duplicate(command)
            self.commands.append(command)

        self._update_lookup_map()

        return self

    def get_names(self) -> tuple[str, ...]:
        return tuple(self._lookup_map.keys())

    def get_summary_table(self) -> dict[str, str]:
        summaries = {}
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

        return "\n".join(str(command) for command in self.commands)

    def _get_lookup_map(self) -> dict[str, Command]:
        lookup_map = {}
        for command in self.commands:
            lookup_map[command.name] = command
        return lookup_map

    def _update_lookup_map(self) -> None:
        self._lookup_map = self._get_lookup_map()

    def _check_for_duplicate(self, command: Command) -> None:
        if command.name in self._lookup_map:
            raise self.DuplicateCommandError(command)

_DEFAULT_HELP_LINE: Final[str] = "Use 'help' for a list of available commands."
_INTERRUPTED: Final = None

InputMap: TypeAlias = tuple[str, tuple[str, ...]]

class CliEngine:
    def __init__(self, package_name: str, help_line: Optional[str] = None, commands: Optional[CommandList] = None):
        """Main CLI engine"""
        self.help_line = help_line or _DEFAULT_HELP_LINE
        self.commands: CommandList = commands or CommandList()
        self._pack_default_commands()

        self._package_name: str = package_name
        self._prompt: str = "> "
        self._is_running: bool = False

    def run(self) -> None:
        """Runs the engine loop"""
        self._initialize_run()
        self._main_loop()
        print("Exit called, closing program...")

    def exit(self) -> None:
        """Closes the program."""
        self._is_running = False

    def quit(self) -> None:
        """Closes the program."""
        self.exit()

    def command(self, func: F) -> F:
        """
        Decorator for assigning python functions as commands
        """
        command_obj = Command.from_callable(func)
        self.commands.register(command_obj)
        return func

    def help(self, command: Optional[str] = None) -> None:
        """
        Displays a list of commands. If a command name is given, displays documentation for the command.
        """
        if command is not None:
            if command not in self.commands.get_names():
                print("Command not found.")
                return

            self.commands[command].print_documentation()
            return

        print(self.commands)

    def _pack_default_commands(self) -> None:
        """
        This will be expanded as more commands get added
        """
        self.command(self.help)
        self.command(self.exit)
        self.command(self.quit)

    def _print_package_name(self) -> None:
        print(self._package_name)

    def _print_help_line(self) -> None:
        message = "Use 'help' for a list of available commands."
        print(message)

    def _initialize_run(self) -> None:
        self._is_running = True
        self._print_package_name()
        self._print_help_line()

    def _get_input(self) -> str | None:
        try:
            user_input = input(self._prompt)
        except (KeyboardInterrupt, EOFError):
            return _INTERRUPTED
        return user_input

    def _clean_input(self, raw_input: str) -> str:
        clean_input = raw_input.strip().removeprefix("/")
        return clean_input

    def _get_tokens(self, raw_input: str) -> tuple[str] | bool:
        clean_input = self._clean_input(raw_input)

        try:
            tokens = shlex.split(clean_input, comments=False)
        except ValueError:
            print("Syntax error: unclosed quote.")
            return False

        return tuple(tokens)

    def _get_trigger(self, tokens: tuple[str, ...]) -> str:
        trigger = tokens[0]
        return trigger

    def _get_arguments(self, tokens: tuple[str, ...]) -> tuple[str, ...]:
        args = tokens[1:]
        return tuple(args)

    def _dispatch_command(self, tokens: tuple[str, ...]) -> None:
        trigger = self._get_trigger(tokens)
        if trigger not in self.commands.get_names():
            print("Command not found.")
            return

        args = self._get_arguments(tokens)

        self.commands[trigger].run(*args)
    
    def _main_loop(self) -> None:
        while self._is_running:
            raw_input = self._get_input()
            if raw_input is _INTERRUPTED:
                break

            tokens = self._get_tokens(raw_input)
            if not tokens:
                continue

            self._dispatch_command(tokens)

def command(engine: CliEngine):
    """
    Decorator for creating commands and assigning them to an engine instance

    This is mainly for when conditional assignment of engines might be necessary
    """
    return engine.command

if __name__ == "__main__":
    #This is an example for implementation
    test_engine = CliEngine(package_name="test")

    @command(test_engine)
    def add(a: str, b: str) -> None: #These are just strings for testing purposes rn
        """
        Adds two numbers together

        this part cannot be seen without using help <command>
        """
        answer = int(a) + int(b)
        print(answer)

    @test_engine.command
    def subtract(a: str, b: str) -> None:
        """
        Subtracts the second number from the first number

        this part cannot be seen without using help <command>
        """
        answer = int(a) - int(b)
        print(answer)

    test_engine.run()