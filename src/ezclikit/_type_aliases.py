from collections.abc import Callable
from typing import Any, Protocol

type DefinedFunc = Callable[..., Any]
"""
Type alias for basic python callables using "def".

Otherwise known as functions. -.-
"""

class Decorator(Protocol):
    def __call__[F: DefinedFunc](self, func: F) -> F: ...

type TokensTuple = tuple[str, ...]
type ArgTuple = TokensTuple

type PositionalArgs = list[Any]
type KeywordArgs = dict[str, Any]

