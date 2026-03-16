"""
ProviderFactory — self-registering Strategy Pattern for LLM providers.

Adding a new provider:
  1. Create providers/my_provider.py
  2. Decorate the class with @register("alias1", "alias2", ...)
  3. Done — zero changes needed here or in cli.py
"""

import importlib
from typing import Type, Dict

from codevigil.providers.base import BaseProvider

# alias → provider class
_REGISTRY: Dict[str, Type[BaseProvider]] = {}

# All provider modules to auto-import on first use.
# This is the ONLY place new provider modules are listed.
_PROVIDER_MODULES = [
    "codevigil.providers.google_provider",
    "codevigil.providers.openai_provider",
    "codevigil.providers.anthropic_provider",
    "codevigil.providers.huggingface_provider",
    "codevigil.providers.ollama_provider",
]

_providers_loaded = False


def _ensure_providers_loaded() -> None:
    """
    Lazily imports all provider modules so their @register decorators fire.
    Safe to call multiple times — imports happen only once.
    """
    global _providers_loaded
    if _providers_loaded:
        return
    for module_path in _PROVIDER_MODULES:
        importlib.import_module(module_path)
    _providers_loaded = True


def register(*aliases: str):
    """
    Class decorator that registers a provider under one or more CLI aliases.

    Usage:
        @register("google", "gemini", "gemini-pro")
        class GoogleProvider(BaseProvider):
            ...
    """
    def decorator(cls: Type[BaseProvider]) -> Type[BaseProvider]:
        for alias in aliases:
            _REGISTRY[alias.lower()] = cls
        return cls
    return decorator


class ProviderFactory:
    _instance = None
    _active_provider = None

    @classmethod
    def set_active(cls, provider_name: str):
        cls._active_provider = provider_name
        
    @classmethod
    def reload(cls):
        cls._instance = None

    @staticmethod
    def create(provider_name: str, **kwargs) -> BaseProvider:
        """
        Instantiate a provider by any of its registered aliases.

        Raises ValueError with a helpful message if the alias is unknown.
        """
        _ensure_providers_loaded()

        cls = _REGISTRY.get(provider_name.lower())
        if cls is None:
            available = sorted(_REGISTRY.keys())
            raise ValueError(
                f"Unknown provider '{provider_name}'.\n"
                f"Available aliases: {', '.join(available)}\n"
                f"Run `codevigil providers` for the full list with descriptions."
            )
        # Handle instance caching if used
        if ProviderFactory._instance is None or type(ProviderFactory._instance) is not cls or ProviderFactory._instance.model_name != provider_name:
            ProviderFactory._instance = cls(model_name=provider_name, **kwargs)
        return ProviderFactory._instance

    @staticmethod
    def list_providers() -> Dict[str, Type[BaseProvider]]:
        """
        Returns the registry after ensuring all providers are loaded.
        Useful for introspection (e.g. the `codevigil providers` CLI command).
        """
        _ensure_providers_loaded()
        return dict(_REGISTRY)