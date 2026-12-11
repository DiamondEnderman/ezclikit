import readline
import shlex
from argparse import ArgumentError
from typing import Any, Final, Optional

from pydantic import ValidationError
from pydantic_core import ErrorDetails

from ._command_structures import _CommandRegistry, _ParsedCommand
from ._type_aliases import (
    ArgTuple,
    Decorator,
    DefaultCommand,
    F,
    TokensTuple,
)

_DEFAULT_HELP_LINE: Final[str] = "Use 'help' for a list of available commands."
_SYNTAX_INTERRUPTED: Final = sentinel("_SYNTAX_INTERRUPTED")
_KEYBOARD_INTERRUPTED: Final = sentinel("_KEYBOARD_INTERRUPTED")

class CliEngine:
    def __init__(self, package_name: str, help_line: Optional[str] = None, commands: Optional[_CommandRegistry] = None) -> None:
        """Main CLI engine."""
        self.help_line: str = help_line or _DEFAULT_HELP_LINE
        self.commands: _CommandRegistry = commands or _CommandRegistry()

        self._package_name: str = package_name
        self._prompt: str = "> "
        self._is_running: bool = False

        self._pack_default_commands()

    def run(self) -> None:
        """Runs the engine loop."""
        self._initialize_run()
        self._main_loop()
        print("Exit called, closing program...")

    def command(
        self, 
        func: F,
        *,
        name: Optional[str] = None, 
        summary: Optional[str] = None,
        documentation: Optional[str] = None,
        case_sensitive_call: bool = True
    ) -> F:
        """
        Decorator for assigning python functions as commands.

        Note:
            Command name gets formatted to kebab case in the final Command object.
        """
        command_obj: _ParsedCommand = _ParsedCommand.from_callable(
            func=func,
            name=name,
            summary=summary,
            documentation=documentation,
            case_sensitive_call=case_sensitive_call
        )
        self.commands.register(command=command_obj)
        return func

    def exit(self) -> DefaultCommand:
        """Closes the program."""
        self._is_running = False

    def quit(self) -> DefaultCommand:
        """Closes the program."""
        self.exit()

    def help(self, command: Optional[str] = None) -> DefaultCommand:
        """
        Displays a list of commands. If a command name is given, displays documentation for the command.
        """
        if command is not None:
            if command not in self.commands.names:
                print("Command not found.")
                return

            print(self.commands[command].documentation)
            return

        print(self.commands)

    def _pack_default_commands(self) -> None:
        """
        This will be expanded as more commands get added.
        """
        self.command(func=self.help, case_sensitive_call=False)
        self.command(func=self.exit, case_sensitive_call=False)
        self.command(func=self.quit, case_sensitive_call=False)

    def _print_package_name(self) -> None:
        print(self._package_name)

    def _print_help_line(self) -> None:
        message: str = self.help_line
        print(message)

    def _completer(self, text: str, state: int) -> str | None:
        matches = [cmd.name for cmd in self.commands if cmd.name.startswith(text)]

        if state >= len(matches):
            return None

        return matches[state]

    def _initialize_run(self) -> None:
        self._is_running = True
        self._print_package_name()
        self._print_help_line()

        readline.parse_and_bind("tab: complete") # pyright: ignore[reportAttributeAccessIssue]
        readline.set_completer(self._completer) # pyright: ignore[reportAttributeAccessIssue]
        #These readline functions are evaluated at runtime

        #Don't ask me why, I didnt make pyreadline3.

    def _get_input(self) -> str | _KEYBOARD_INTERRUPTED:
        try:
            user_input: str = input(self._prompt)
        except (KeyboardInterrupt, EOFError):
            return _KEYBOARD_INTERRUPTED
        return user_input

    def _clean_input(self, raw_input: str) -> str:
        clean_input: str = raw_input.strip().removeprefix("/")
        return clean_input

    def _get_tokens(self, raw_input: str) -> TokensTuple | _SYNTAX_INTERRUPTED:
        clean_input: str = self._clean_input(raw_input)

        try:
            tokens: list[str] = shlex.split(s=clean_input, comments=False)
        except ValueError:
            print("Syntax error: unclosed quote.")
            return _SYNTAX_INTERRUPTED

        return tuple(tokens)

    def _get_trigger(self, tokens: TokensTuple) -> str:
        trigger: str = tokens[0]
        return trigger

    def _get_arguments(self, tokens: TokensTuple) -> ArgTuple:
        args: ArgTuple = tokens[1:]
        return args

    def _print_command_return(self, return_value: Any) -> None:
        if return_value is None:
            return
        print()
        print(return_value)
        print()

    def _dispatch_command(self, tokens: TokensTuple) -> None:
        trigger: str = self._get_trigger(tokens)
        args: ArgTuple = self._get_arguments(tokens)

        try:
            return_value: Any = self.commands[trigger].run_with_cli(cli_arg_tokens=args)
            self._print_command_return(return_value=return_value)
        except KeyError as err:
            print(err)

    @staticmethod
    def _handle_error(error: Exception, /) -> None:
        match error:
            #A lot of prints, just to make stuff look pretty
            case ArgumentError():
                message: str = error.message

            case ValidationError():
                errors: list[ErrorDetails] = error.errors(include_input=True)
                error_messages: list[str] = []

                for e in errors:
                    msg: str = f"Error on argument '{e['loc'][-1]}': {e['msg']}"
                    error_messages.append(msg)

                message: str = "\n".join(error_messages)

            case _:
                raise error

        print()
        print(message)
        print()
    
    def _main_loop(self) -> None:
        while self._is_running:
            raw_input: str | _KEYBOARD_INTERRUPTED = self._get_input()
            if raw_input is _KEYBOARD_INTERRUPTED:
                break

            tokens: TokensTuple | _SYNTAX_INTERRUPTED = self._get_tokens(raw_input)
            if tokens is _SYNTAX_INTERRUPTED or not tokens:
                continue

            try:
                self._dispatch_command(tokens)
            except (ArgumentError, ValidationError) as err:
                self._handle_error(err)

        self.exit()

def command(
    engine: CliEngine,
    *,
    name: Optional[str] = None, 
    summary: Optional[str] = None,
    documentation: Optional[str] = None,
    case_sensitive_call: bool = True
) -> Decorator:
    """
    Decorator for creating commands and assigning them to an engine instance.

    This is mainly for when conditional assignment of engines might be necessary.

    Note:
        Command name gets formatted to kebab case in the final Command object.
    """
    def decorator(func: F) -> F:
        return engine.command(
            func,
            name=name,
            summary=summary,
            documentation=documentation,
            case_sensitive_call=case_sensitive_call
        )

    return decorator