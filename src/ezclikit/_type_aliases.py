from collections.abc import Callable
from typing import Any, Protocol, TypeVar

type DefinedFunc = Callable[..., Any]
"""
Type alias for basic python callables using "def".

Otherwise known as functions. -.-
"""

F = TypeVar("F", bound=DefinedFunc)

class Decorator(Protocol):
    def __call__(self, func: F) -> F: ...

type TokensTuple = tuple[str, ...]
type ArgTuple = TokensTuple

type DefaultCommand = None
"""This doesnt return anything, this type hint just signals that it is a default command"""

type PositionalArgs = list[Any]
type KeywordArgs = dict[str, Any]