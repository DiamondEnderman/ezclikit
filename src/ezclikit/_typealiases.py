from collections.abc import Callable
from typing import Any, Protocol, TypeAlias, TypeVar

AnyFunc: TypeAlias = Callable[..., Any]

F = TypeVar("F", bound=AnyFunc)

class CommandDecorator(Protocol):
    def __call__(self, func: F) -> F: ...

TokensTuple: TypeAlias = tuple[str, ...]
ArgTuple: TypeAlias = TokensTuple