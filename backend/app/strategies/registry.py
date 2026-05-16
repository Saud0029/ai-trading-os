from __future__ import annotations

from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from app.strategies.base import BaseStrategy

T = TypeVar("T")

_REGISTRY: dict[str, type[BaseStrategy]] = {}


def register(cls: type[T]) -> type[T]:
    """Class decorator — reads cls.NAME and adds to registry."""
    name = getattr(cls, "NAME", None)
    if not name:
        raise ValueError(f"{cls.__name__} must define a non-empty NAME class attribute")
    _REGISTRY[name] = cls  # type: ignore[assignment]
    return cls


def get(name: str) -> type[BaseStrategy]:
    if name not in _REGISTRY:
        raise KeyError(
            f"Strategy '{name}' not registered. Available: {list(_REGISTRY)}"
        )
    return _REGISTRY[name]


def list_all() -> list[str]:
    return sorted(_REGISTRY.keys())


def all_registered() -> dict[str, type[BaseStrategy]]:
    return dict(_REGISTRY)
