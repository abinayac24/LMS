"""Dataset providers: where catalogue entries come from and what the platform can do with them.

The catalogue (``dataset_catalog``) never knows about a concrete source. Every entry names a
``provider``; the provider says which domains it serves and which capabilities it has. Adding a new
source (a coding-exercise library, an external platform such as Exercism, another educational
dataset format) means writing one class that satisfies :class:`DatasetProvider` and registering it;
Dataset Setup (selection, preview, per-institution state, history, retry, combined datasets) does
not change.

Capabilities (strings, so a provider can only claim what it implements):

* ``import``       the platform can create content for an institution from an entry of this provider;
* ``retry``        a failed import can be retried safely;
* ``version_copy`` a newer version can be imported as a separate copy (Option A updates).

What exists today:

* ``native_course`` (:data:`NATIVE`): LMS course packages from the platform dataset folder, imported
  through the existing validate -> import worker pipeline (``native_pipeline = True``).

Rules for new providers (kept honest on purpose): an entry is import-ready only when its provider is
registered, serves the entry's domain, declares ``import`` AND runs through a pipeline the Dataset
Setup service can drive. Today only the native pipeline is wired into the worker, so an entry of any
other provider is listed (with the reason) but never import-ready until that provider's executor is
added. No external provider is implemented here and nothing calls an external service.
"""

from collections.abc import Awaitable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from app.core.config import Settings

if (
    TYPE_CHECKING
):  # pragma: no cover - typing only; avoids a runtime import cycle with the catalogue
    from app.modules.lms.services.dataset_catalog import CatalogEntry

CAP_IMPORT = "import"
CAP_RETRY = "retry"
CAP_VERSION_COPY = "version_copy"
KNOWN_CAPABILITIES = frozenset({CAP_IMPORT, CAP_RETRY, CAP_VERSION_COPY})

NATIVE = "native_course"


class DatasetProvider(Protocol):
    """A source of catalogue entries (read-only; it never touches a tenant)."""

    name: str
    label: str
    domains: tuple[str, ...]
    capabilities: frozenset[str]
    #: True when imports run through the built-in validate -> import worker pipeline.
    native_pipeline: bool

    def list_entries(self, settings: Settings) -> Awaitable[list["CatalogEntry"]]:
        """Every entry this provider publishes (import-ready or not, with ``problems``)."""
        ...


@dataclass(frozen=True)
class ProviderInfo:
    name: str
    label: str
    domains: tuple[str, ...]
    capabilities: tuple[str, ...]


_REGISTRY: dict[str, DatasetProvider] = {}


def register(provider: DatasetProvider) -> None:
    """Register (or replace) a provider by name. Called once at import time by the provider's
    module."""
    unknown = set(provider.capabilities) - KNOWN_CAPABILITIES
    if unknown:
        raise ValueError(f"unknown provider capabilities: {sorted(unknown)}")
    _REGISTRY[provider.name] = provider


def get(name: str) -> DatasetProvider | None:
    return _REGISTRY.get(name)


def all_providers() -> list[DatasetProvider]:
    return [_REGISTRY[k] for k in sorted(_REGISTRY)]


def info(name: str) -> ProviderInfo | None:
    p = _REGISTRY.get(name)
    return ProviderInfo(p.name, p.label, p.domains, tuple(sorted(p.capabilities))) if p else None


def import_problem(name: str, domain: str) -> str | None:
    """Why entries of ``name`` in ``domain`` cannot be imported by the platform now (a stable
    catalogue problem code), or None when they can."""
    provider = _REGISTRY.get(name)
    if provider is None:
        return "PROVIDER_UNAVAILABLE"
    if domain not in provider.domains or CAP_IMPORT not in provider.capabilities:
        return "PROVIDER_IMPORT_UNSUPPORTED"
    if not provider.native_pipeline:
        return "PROVIDER_IMPORT_UNSUPPORTED"
    return None
