"""Turn a chosen set of catalogue keys into the plain datasets that must be processed.

Pure functions over catalogue entries (no database, no I/O), so every rule is unit-testable.

* A **plain** dataset is one importable package.
* A **combined** dataset (``kind == "combined"``) only *references* other catalogue datasets
  (``components``); it has no package of its own and no row of its own in the institution's state:
  selecting it means selecting its components. Because each component is an ordinary item
  (``UNIQUE (tenant, domain, dataset)``), a component shared by several combined datasets, or chosen
  on its own as well, is installed exactly once.
* ``dependencies`` (on plain or combined entries) are pulled in automatically, transitively, and
  listed before the datasets that need them.

The result keeps the reason each dataset is included (``via``) so the preview can show "selected",
"required by X" or "part of Y".
"""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover - typing only
    from app.modules.lms.services.dataset_catalog import CatalogEntry

COMBINED = "combined"


@dataclass(frozen=True)
class Selection:
    requested: tuple[str, ...]
    #: plain dataset keys to process, dependencies first, each exactly once
    order: tuple[str, ...]
    #: plain key -> why it is included: "selected" | "component:<combined key>" | "dependency:<key>"
    via: dict[str, tuple[str, ...]] = field(default_factory=dict)
    #: requested combined key -> its plain component keys (dependencies included), in order
    combined: dict[str, tuple[str, ...]] = field(default_factory=dict)
    #: requested keys that are not in the catalogue
    missing: tuple[str, ...] = ()
    #: requested/required keys that exist but cannot be imported -> problem codes
    unavailable: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.missing and not self.unavailable and bool(self.order)


def resolve_selection(entries: dict[str, "CatalogEntry"], keys: list[str]) -> Selection:
    requested = tuple(dict.fromkeys(keys))
    order: list[str] = []
    via: dict[str, list[str]] = {}
    combined: dict[str, tuple[str, ...]] = {}
    missing: list[str] = []
    unavailable: dict[str, tuple[str, ...]] = {}

    def include(key: str, reason: str, stack: tuple[str, ...]) -> list[str]:
        """Add ``key`` (a plain dataset) after its dependencies; returns the plain keys it brings."""
        entry = entries.get(key)
        if entry is None:
            if key not in missing:
                missing.append(key)
            return []
        if not entry.import_ready:
            unavailable.setdefault(key, entry.problems or ("NOT_IMPORT_READY",))
            return []
        if key in stack:  # a cycle is reported by the catalogue; never loop here
            return []
        brought: list[str] = []
        for dep in entry.dependencies:
            for k in expand(dep, f"dependency:{key}", (*stack, key)):
                if k not in brought:
                    brought.append(k)
        if key not in via:
            via[key] = []
            order.append(key)
        if reason not in via[key]:
            via[key].append(reason)
        if key not in brought:
            brought.append(key)
        return brought

    def expand(key: str, reason: str, stack: tuple[str, ...]) -> list[str]:
        entry = entries.get(key)
        if entry is not None and entry.kind == COMBINED and entry.import_ready:
            brought: list[str] = []
            for dep in entry.dependencies:
                for k in expand(dep, f"dependency:{key}", (*stack, key)):
                    if k not in brought:
                        brought.append(k)
            for comp in entry.components:
                for k in include(comp["key"], f"component:{key}", (*stack, key)):
                    if k not in brought:
                        brought.append(k)
            return brought
        return include(key, reason, stack)

    for key in requested:
        entry = entries.get(key)
        brought = expand(key, "selected", ())
        if entry is not None and entry.kind == COMBINED and entry.import_ready:
            combined[key] = tuple(brought)

    return Selection(
        requested=requested,
        order=tuple(order),
        via={k: tuple(v) for k, v in via.items()},
        combined=combined,
        missing=tuple(missing),
        unavailable=unavailable,
    )


def combined_status(component_states: list[str]) -> str:
    """Overall state of a combined dataset from its components' institution states
    (``not_imported | queued | processing | imported | failed``). Never ``imported`` unless EVERY
    component is imported; some-imported-some-not is ``partial``."""
    if not component_states:
        return "not_imported"
    s = set(component_states)
    if s == {"imported"}:
        return "imported"
    if "processing" in s:
        return "processing"
    if "queued" in s:
        return "queued"
    if s == {"not_imported"}:
        return "not_imported"
    if s == {"failed"}:
        return "failed"
    return "partial"  # imported and/or failed mixed with not-yet-started components
