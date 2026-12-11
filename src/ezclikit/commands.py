from dataclasses import Field as StandardField
from typing import NoReturn, Optional, override

from pydantic.dataclasses import dataclass

from ._command_structures import _CommandRegistry, _ParsedCommand
from ._type_aliases import DefinedFunc
from .pydantic_defaults import PydanticDefaults


def _no_callback() -> NoReturn:
    raise NotImplementedError("BaseCommand subclasses must implement the run() method")

@dataclass(config=PydanticDefaults.STRICT)
class BaseCommand(_ParsedCommand):
    """
    Base for creating custom command objects with an overriden
    run() method.
    """
    callback: DefinedFunc = _no_callback

    @override
    def run() -> NoReturn:
        _no_callback()

#TODO this needs to be finished
class Command(_ParsedCommand):
    """
    Base for creating custom command objects.


    """
    def __init__(
        self, 
        name: str, 
        summary: str, 
        callback: DefinedFunc, 
        documentation: Optional[str] = None,
        case_sensitive_call: bool = True
    ) -> None:
        super().__init__(
            name=name,
            summary=summary,
            callback=callback,
            documentation=documentation,
            case_sensitive_call=case_sensitive_call
        )

    