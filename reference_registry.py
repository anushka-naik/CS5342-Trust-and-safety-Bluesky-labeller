"""Reference registry of protected identities.

The registry (``config/reference_identities.csv``) is the labeler's notion of
*who can be impersonated*. Each row is one person or organisation with:

* ``canonical_did``: the persistent DID of the authentic Bluesky account, if
  one exists. DIDs never change, so this is the strongest authenticity proof.
* ``canonical_handle`` / ``official_domains``: any account whose handle is one
  of the official domains (or a subdomain, e.g. ``legal.reuters.com``) is
  treated as authentic, because Bluesky verifies domain handles via DNS.
* ``display_name`` + ``aliases``: names a lookalike would copy.
* ``handle_tokens``: handle stems a lookalike would copy (``nytimes``,
  ``bbcnews``, ``blueskysupport``).
* ``canonical_bio``: the real bio, used to detect copied bios.

Entities may have *no* canonical account (e.g. Nintendo of America, MrBeast):
then every account presenting as them is, by construction, not authentic.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from identity_text import handle_is_under_domain, skeleton, skeleton_tokens


def _split(value: str) -> Tuple[str, ...]:
    return tuple(part.strip() for part in (value or "").split("|") if part.strip())


@dataclass(frozen=True)
class ReferenceIdentity:
    """One protected identity (a row of the registry CSV)."""

    entity_id: str
    display_name: str
    aliases: Tuple[str, ...]
    canonical_handle: str
    canonical_did: str
    official_domains: Tuple[str, ...]
    handle_tokens: Tuple[str, ...]
    category: str
    canonical_bio: str
    evidence: str
    # Pre-computed comparison keys (filled in __post_init__)
    name_skeletons: Tuple[str, ...] = field(default=(), compare=False)
    name_token_lists: Tuple[Tuple[str, ...], ...] = field(default=(), compare=False)
    handle_token_skeletons: Tuple[str, ...] = field(default=(), compare=False)

    def __post_init__(self) -> None:
        names = (self.display_name,) + self.aliases
        object.__setattr__(self, "name_skeletons", tuple(skeleton(n) for n in names if skeleton(n)))
        object.__setattr__(self, "name_token_lists", tuple(tuple(skeleton_tokens(n)) for n in names if skeleton(n)))
        object.__setattr__(self, "handle_token_skeletons", tuple(sorted({skeleton(t) for t in self.handle_tokens if t}, key=len, reverse=True)))

    @property
    def all_names(self) -> Tuple[str, ...]:
        return (self.display_name,) + self.aliases

    def is_authentic(self, did: str, handle: str) -> bool:
        """True if (did, handle) is this entity's real account or an official
        sub-account on one of its verified domains."""
        if self.canonical_did and did and did == self.canonical_did:
            return True
        handle = (handle or "").lower()
        if self.canonical_handle and handle == self.canonical_handle.lower() and not handle.endswith(".bsky.social"):
            return True
        return any(handle_is_under_domain(handle, domain) for domain in self.official_domains)


class ReferenceRegistry:
    """Collection of :class:`ReferenceIdentity` with lookup helpers."""

    def __init__(self, identities: List[ReferenceIdentity]):
        self._identities = list(identities)
        self._by_id: Dict[str, ReferenceIdentity] = {e.entity_id: e for e in self._identities}

    @classmethod
    def from_csv(cls, path: Path | str) -> "ReferenceRegistry":
        rows: List[ReferenceIdentity] = []
        with open(path, encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                rows.append(ReferenceIdentity(
                    entity_id=row["entity_id"].strip(),
                    display_name=row["display_name"].strip(),
                    aliases=_split(row.get("aliases", "")),
                    canonical_handle=row.get("canonical_handle", "").strip(),
                    canonical_did=row.get("canonical_did", "").strip(),
                    official_domains=_split(row.get("official_domains", "")),
                    handle_tokens=_split(row.get("handle_tokens", "")),
                    category=row.get("category", "").strip(),
                    canonical_bio=row.get("canonical_bio", "").strip(),
                    evidence=row.get("evidence", "").strip(),
                ))
        return cls(rows)

    def __iter__(self) -> Iterator[ReferenceIdentity]:
        return iter(self._identities)

    def __len__(self) -> int:
        return len(self._identities)

    def get(self, entity_id: str) -> Optional[ReferenceIdentity]:
        return self._by_id.get(entity_id)

    def authentic_entity(self, did: str, handle: str) -> Optional[ReferenceIdentity]:
        """Return the entity this account authentically belongs to, if any."""
        for entity in self._identities:
            if entity.is_authentic(did, handle):
                return entity
        return None
