from typing import Optional, cast, override

from pydantic import validate_call

from ._engine import EngineCommands, _BaseCliEngine
from ._type_aliases import Decorator, DefinedFunc
from .commands import CommandRegistry
from .pydantic_defaults import PydanticDefaults


class CliEngine(_BaseCliEngine):
    """
    CLI engine with built-in help, tab autocomplete, and Pydantic type parsing.

    Notes:
        Parameters before `*` become positional args (optional if given a default),
        `*args` grabs extra positional tokens, and parameters after `*` become
        `--kebab-case` flags/options. 
        
        `**kwargs` is not supported.
        
        Built-in `help`, `exit`, and `quit` commands are added automatically.
    """
    @validate_call(config=PydanticDefaults.STRICT)
    @override
    def __init__(
        self, 
        package_name: str, 
        *, 
        help_line: Optional[str] = None, 
        commands: EngineCommands = None
    ) -> None:
        """
        Sets up the CLI engine and registers built-in commands.

        Notes:
            Passing an existing `CommandRegistry` modifies it directly by adding
            `help`, `exit`, and `quit`—don't share one registry across two engines.

        Args:
            package_name: Name shown in the startup banner.
            help_line: Custom hint shown under the banner (defaults to the standard help prompt).
            commands: Optional `CommandRegistry` or list of commands/functions to load on startup.

        Raises:
            ValidationError: If any init argument fails strict Pydantic type checks.
            DuplicateCommandError: If `commands` has duplicates or clashes with `help`, `exit`, or `quit`.
            TypeError: If `commands` is an unsupported type or contains an invalid item.
        """
        com_reg: CommandRegistry
        match commands:
            case CommandRegistry():
                com_reg = commands
            case list():
                com_reg = CommandRegistry(commands)
            case None:
                com_reg = CommandRegistry()
            case _:
                raise TypeError(f"Invalid commands type '{type(commands).__name__}': expected CommandRegistry, list, or None.")

        super().__init__(
            package_name=package_name,
            help_line=help_line,
            commands = com_reg,
        )

    @property
    def commands(self) -> CommandRegistry: 
        return cast(CommandRegistry, self._commands)

    @override
    def run(self) -> None:
        """
        Starts the CLI loop and keeps reading commands until exited.

        Notes:
            Prints non-`None` return values automatically and handles CLI syntax or
            argument validation errors without crashing. Any exceptions raised inside
            your own command logic will still propagate normally.
        """
        super().run()

    @override
    def command[F: DefinedFunc](
        self, 
        func: F,
        *,
        name: Optional[str] = None,
        summary: Optional[str] = None, 
        documentation: Optional[str] = None,
        case_sensitive_call: bool = True
    ) -> F:
        """
        Decorator that turns a Python function into a CLI command on this engine.

        Notes:
            - Command names are always normalized to lowercase kebab-case.
            - Functions starting with `_` or using `**kwargs` are rejected.
            - Put `*` before any parameter you want exposed as a `--flag` instead of a positional arg.

        Args:
            func: The Python function to register.
            name: Custom command name (overrides `func.__name__`).
            summary: Custom one-line summary for `help`.
            documentation: Custom full help text for `help <command>`.
            case_sensitive_call: If `True`, typing the command requires exact lowercase;
                if `False`, mixed-case like `HELP` works too.

        Returns:
            The original function, untouched.

        Raises:
            InternalCommandRegistryError: If `func.__name__` starts with `_`.
            DuplicateCommandError: If that command name is already registered.
            ValueError: If the name ends up empty after stripping separators.
            TypeError: If `func` uses `**kwargs`.
        """
        return super().command(
            func,
            name=name,
            summary=summary,
            documentation=documentation,
            case_sensitive_call=case_sensitive_call
        )



def command(
    engine: CliEngine,
    *,
    name: Optional[str] = None, 
    summary: Optional[str] = None,
    documentation: Optional[str] = None,
    case_sensitive_call: bool = True
) -> Decorator:
    """
    Decorator factory for registering a command onto a specific `CliEngine`.

    Handy when defining commands in other files or passing overrides like `name`
    or `case_sensitive_call` directly in `@` syntax.

    Args:
        engine: The `CliEngine` instance to register the command on.
        name: Custom command name (normalized to lowercase kebab-case).
        summary: Custom one-line summary for `help`.
        documentation: Custom full help text for `help <command>`.
        case_sensitive_call: Whether invocations must match exact lowercase (`True`)
            or allow any casing (`False`).

    Returns:
        A decorator that registers the function onto `engine` and returns it untouched.
    """
    def decorator[F: DefinedFunc](func: F) -> F:
        return engine.command(
            func,
            name=name,
            summary=summary,
            documentation=documentation,
            case_sensitive_call=case_sensitive_call
        )

    return decorator