"""Scenario pack registry for Starfish by TAHRU."""

from dataclasses import dataclass, field
from typing import Callable, Optional


@dataclass(frozen=True)
class PackDefinition:
    """A scenario pack definition."""

    slug: str
    display_name: str
    description: str
    input_fields: tuple[str, ...]
    personas: tuple[str, ...]
    spread_actions: tuple[str, ...] = ()
    curve_unit: str = ""
    curve_label: str = ""
    primary_action: str = ""
    secondary_action: str = ""
    comment_action: str = "comment"
    hook_guidance: str = "this launch"
    changes_guidance: str = "positioning changes"
    killer_guidance: str = "the most damaging realistic comment"
    curve_resolver: Optional[Callable[[dict], Optional[tuple[str, str]]]] = field(
        default=None,
        compare=False,
        repr=False,
    )


PACKS: dict[str, PackDefinition] = {
    "github": PackDefinition(
        slug="github",
        display_name="GitHub",
        description="Predict spread of a repository or idea across developer communities.",
        input_fields=("repo_url", "readme", "idea"),
        personas=(
            "maintainers",
            "skeptics",
            "Hacker News commenters",
            "junior developers",
            "CTOs",
        ),
        spread_actions=("star the repo", "share it", "comment"),
        curve_unit="stars",
        curve_label="Stars",
        primary_action="star the repo",
        secondary_action="share it",
        comment_action="comment",
        hook_guidance="this repository or idea",
        changes_guidance="README/positioning changes",
        killer_guidance="the most damaging realistic developer comment",
    ),
}


def register_pack(pack: PackDefinition) -> PackDefinition:
    """Add or replace a scenario pack in the public registry."""
    PACKS[pack.slug] = pack
    return pack


def list_packs() -> list[PackDefinition]:
    """Return all pack definitions in registry order."""
    return list(PACKS.values())


def get_pack(slug: str) -> PackDefinition:
    """Return the pack definition for `slug`.

    Raises:
        ValueError: If `slug` is not a registered pack slug.
    """
    try:
        return PACKS[slug]
    except KeyError as exc:
        valid_slugs = ", ".join(PACKS)
        raise ValueError(
            f"Unknown pack slug '{slug}'. Valid slugs: {valid_slugs}"
        ) from exc


def resolve_curve_label(pack_or_slug, inputs: dict) -> tuple[str, str]:
    """Return ``(curve_unit, curve_label)`` for a pack and run inputs.

    Accepts either a pack slug or a ``PackDefinition``. If the pack includes a
    curve resolver, that resolver wins when it returns a non-None result.
    Otherwise, the pack's registry defaults are returned.
    """
    if isinstance(pack_or_slug, str):
        pack = get_pack(pack_or_slug)
    else:
        pack = pack_or_slug

    resolver = pack.curve_resolver
    if resolver is not None:
        resolved = resolver(inputs)
        if resolved is not None:
            return resolved

    return pack.curve_unit, pack.curve_label


def _load_private_packs() -> None:
    """Load closed packs from the private side if available.

    The private wall keeps closed pack definitions in ``starfish/closed_packs.py``.
    Public trees do not ship that module, so this import fails silently and the
    registry only exposes the open GitHub pack. In private builds,
    ``closed_packs.register_all()`` appends the remaining closed scenario packs.
    """
    try:
        from . import closed_packs

        closed_packs.register_all()
    except ImportError:
        pass


_load_private_packs()
