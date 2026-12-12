from typing import Any, Optional, overload, override

from pydantic import validate_call

from ._command_structures import _CommandRegistry, _ParsedCommand
from ._type_aliases import DefinedFunc
from .pydantic_defaults import PydanticDefaults


class Command(_ParsedCommand):
    """
    Command object created manually from an existing Python function.

    Notes:
        - Name is automatically formatted to lowercase kebab-case.
        - Printing or calling str() on this gives: "<name> -> <summary>".
    """
    @validate_call(config=PydanticDefaults.STRICT)
    @override
    def __init__(
        self, 
        name: str, 
        summary: str, 
        callback: DefinedFunc, 
        documentation: Optional[str] = None, 
        case_sensitive_call: bool = True
    ) -> None:
        """
        Sets up a new Command object with type-checked inputs.

        Args:
            name: The command trigger (gets converted to kebab-case).
            summary: Short one-liner shown in the main help list.
            callback: The Python function this command runs.
            documentation: Detailed help text shown when running 'help <name>'.
            case_sensitive_call: If True, calls must be exact lowercase. If False,
                mixed-case like 'HELP' works too.
        """
        super().__init__(name, summary, callback, documentation, case_sensitive_call)

    @override
    def run(self, *args: Any, **kwargs: Any) -> Any:
        """
        Runs the underlying function with any passed args and kwargs.

        Feel free to override this for custom wrapping, just remember to call
        'super().run(*args, **kwargs)' inside.
        """
        return super().run(*args, **kwargs)

class CommandRegistry(_CommandRegistry):
    """Collection of commands you can plug into a CliEngine.

    Notes:
        - Acts like a hybrid list/dict: supports len(), 'in' checks, iteration,
        and grabbing commands by index or name string.
        - Printing or calling str() on this prints the whole formatted command list.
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
        """
        Initializes the registry.

        Args:
            commands: Optional list of raw functions or Command objects to register upfront.
        """
        match commands:
            case None:
                super().__init__(commands=commands)

            case list():
                super().__init__()
                self.merge(commands)

    @property
    @override
    def names(self) -> tuple[str, ...]:
        """All registered command names as a tuple."""
        return super().names

    @overload
    def merge(self, other: _CommandRegistry) -> None: ...
    @overload
    def merge(self, other: list[DefinedFunc | _ParsedCommand]) -> None: ...
    @validate_call(config=PydanticDefaults.STRICT)
    @override
    def merge(self, other: _CommandRegistry | list[DefinedFunc | _ParsedCommand]) -> None: 
        """
        Merges another registry or a list of functions/commands into this one.

        Args:
            other: Another CommandRegistry, or a list of raw functions and Command objects.

        Raises:
            DuplicateCommandError: If any incoming command name clashes with one already here.
        """
        super().merge(other)
