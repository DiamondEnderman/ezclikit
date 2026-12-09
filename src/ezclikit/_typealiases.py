from collections.abc import Callable
from typing import Any, TypeVar

type DefinedFunc = Callable[..., Any]
"""
Type alias for basic python callables using "def".

Otherwise known as functions. -.-
"""

F = TypeVar("F", bound=DefinedFunc)

type TokensTuple = tuple[str, ...]
type ArgTuple = TokensTuple

type DefaultCommand = None
"""This doesnt return anything, this type hint just signals that it is a default command"""

type PositionalArgs = list[Any]
type KeywordArgs = dict[str, Any]