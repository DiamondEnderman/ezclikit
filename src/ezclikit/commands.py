from typing import Any, Optional, overload, override

from pydantic import validate_call

from ._command_structures import _CommandRegistry, _ParsedCommand
from ._type_aliases import DefinedFunc
from .pydantic_defaults import PydanticDefaults


class Command(_ParsedCommand):
    """
    Base for creating custom command objects.

    This class is built for manual instantiation of command objects,
    tied to a callback that is already pre-defined

    '__init__' is wrapped in pydantic validation

    '__str__' is overriden to print the command formatted like so:
        "<command name> -> <command summary>
    """
    @validate_call(config=PydanticDefaults.STRICT)
    def __init__(
        self, 
        name: str, 
        summary: str, 
        callback: DefinedFunc, 
        documentation: Optional[str] = None, 
        case_sensitive_call: bool = True
    ) -> None:
        super().__init__(name, summary, callback, documentation, case_sensitive_call)

    @override
    def run(self, *args: Any, **kwargs: Any) -> Any:
        """
        Runs the function using any args and kwargs.

        This method can be overridden for custom wrapping implementation using 'super().run(*args, **kwargs)'
        """
        return super().run(*args, **kwargs)

class CommandRegistry(_CommandRegistry):
    """
    Registry of commands that can be merged into a cli engine.

    __init__ is wrapped in pydantic validation

    This registry can be treated as a list or dict for lookup purposes
    as '__getitem__', '__contains__', '__len__', and '__iter__', are overridden to allow for logic.

    '__str__' is overriden to print the entire command list formatted using the Command
    '__str__' override.
    """
    @overload
    def __init__(self) -> None: ...
    @overload
    def __init__(self, commands: None) -> None: ...
    @overload
    def __init__(self, commands: list[_ParsedCommand | DefinedFunc]) -> None: ...
    @validate_call(config=PydanticDefaults.STRICT)
    @override
    def __init__(self, commands: Optional[list[_ParsedCommand | DefinedFunc]] = None) -> None:
        match commands:
            case None:
                super().__init__(commands=commands)

            case list():
                super().__init__()
                self.merge(commands)

    @property
    @override
    def names(self) -> tuple[str, ...]:
        """
        Returns all of the command names in the registry.
        """
        return super().names

    @overload
    def merge(self, other: _CommandRegistry) -> None: ...
    @overload
    def merge(self, other: list[DefinedFunc | _ParsedCommand]) -> None: ...
    @validate_call(config=PydanticDefaults.STRICT)
    @override
    def merge(self, other: _CommandRegistry | list[DefinedFunc | _ParsedCommand]) -> None: 
        """
        Merges another CommandRegistry instance, or a list of CommandObjects/defined python functions 
        into the calling CommandRegistry instance.
        """
        super().merge(other)
