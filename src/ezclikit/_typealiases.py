from collections.abc import Callable
from typing import Any, Protocol, TypeVar

type AnyFunc = Callable[..., Any]

F = TypeVar("F", bound=AnyFunc)

class Decorator(Protocol):
    def __call__(self, func: F) -> F: ...

type TokensTuple = tuple[str, ...]
type ArgTuple = TokensTuple

type DefaultCommand = None
"""This doesnt return anything, this type hint just signals that it is a default command"""