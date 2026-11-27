"""Emit labels to the Bluesky network through an Ozone labeler service.

Mirrors the ``label_post`` helper of the course starter code. The atproto
SDK is imported lazily, so the rest of the project (offline evaluation,
tests) runs with the Python standard library only.

Two emitters share one interface:

* :class:`DryRunEmitter` (default) appends each would-be label event to a
  JSONL file. Used by ``test_labeler.py`` and ``stress_test.py`` so a full
  run can "emit" hundreds of labels with zero side effects.
* :class:`OzoneEmitter` sends a real ``tools.ozone.moderation.emitEvent``
  (``ModEventLabel``) to your labeler. Requires ``pip install atproto
  python-dotenv`` and a ``.env`` with::

      USERNAME=<labeler account handle>
      PW=<app password>
      LABELER_DID=<did of the labeler service>   # optional: defaults to your own DID

Label values must first be declared in the labeler service record
(``app.bsky.labeler.service``) with ``npx @skyware/labeler label add`` or
Ozone's settings page; see docs/DEPLOYMENT.md.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import List, Optional


@dataclass
class LabelEvent:
    subject_uri: str
    subject_did: str
    labels: List[str]
    level: str          # "post" or "account"
    created_at: float


class DryRunEmitter:
    """Records label events to a JSONL file instead of sending them."""

    def __init__(self, path: Path | str = "results/emitted_labels_dryrun.jsonl"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
        self.events_emitted = 0

    def emit(self, subject_uri: str, subject_did: str, labels: List[str], level: str = "post") -> None:
        if not labels:
            return
        event = LabelEvent(subject_uri, subject_did, list(labels), level, time.time())
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(event)) + "\n")
        self.events_emitted += 1


class OzoneEmitter:
    """Sends real labels via the atproto SDK (``pip install atproto``)."""

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None,
                 labeler_did: Optional[str] = None):
        try:
            from atproto import Client  # noqa: WPS433 (lazy import on purpose)
            from dotenv import load_dotenv
        except ImportError as exc:  # pragma: no cover - depends on optional deps
            raise SystemExit("Emitting needs: pip install atproto python-dotenv") from exc
        load_dotenv()
        self.client = Client()
        self.client.login(username or os.environ["USERNAME"], password or os.environ["PW"])
        self.labeler_did = labeler_did or os.environ.get("LABELER_DID") or self.client.me.did
        self.labeler_client = self.client.with_proxy("atproto_labeler", self.labeler_did)
        self.events_emitted = 0

    def emit(self, subject_uri: str, subject_did: str, labels: List[str], level: str = "post") -> None:
        if not labels:
            return
        from atproto import models  # noqa: WPS433
        if level == "account":
            subject = models.ComAtprotoAdminDefs.RepoRef(did=subject_did)
        else:
            post = self.client.app.bsky.feed.get_posts({"uris": [subject_uri]}).posts[0]
            subject = models.ComAtprotoRepoStrongRef.Main(uri=post.uri, cid=post.cid)
        self.labeler_client.tools.ozone.moderation.emit_event({
            "event": models.ToolsOzoneModerationDefs.ModEventLabel(create_label_vals=labels, negate_label_vals=[]),
            "subject": subject,
            "created_by": self.client.me.did,
        })
        self.events_emitted += 1


def label_post(emitter, post_uri: str, author_did: str, labels: List[str], also_label_account: bool = False) -> None:
    """Starter-code style helper: emit ``labels`` on a post (and optionally
    on its author account, since our labels describe the account)."""
    emitter.emit(post_uri, author_did, labels, level="post")
    if also_label_account:
        emitter.emit(f"at://{author_did}", author_did, labels, level="account")
