from typing import Final

from pydantic import ConfigDict


class PydanticDefaults:
    STRICT: Final = ConfigDict(strict=True, arbitrary_types_allowed=True)
    STRICT_FROZEN: Final = ConfigDict(strict=True, frozen=True, arbitrary_types_allowed=True)
    ARBITRARY: Final = ConfigDict(strict=False, arbitrary_types_allowed=True)