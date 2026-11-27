"""Minimal, read-only client for Bluesky's public AppView API (stdlib only).

Used by live mode (``PolicyProposalLabeler.moderate_post(url)``). No login is
needed: ``public.api.bsky.app`` serves posts and profiles anonymously. Every
HTTP request is counted so ``stress_test.py`` can report network cost.

Endpoints used (see https://docs.bsky.app/docs/category/http-reference):
* ``com.atproto.identity.resolveHandle``  handle -> DID
* ``app.bsky.feed.getPosts``              post record + author summary
* ``app.bsky.actor.getProfile``           bio, verification, createdAt
* ``plc.directory/<did>/log/audit``       handle history (identity churn)
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple

from policy_proposal_labeler import PostRecord

PUBLIC_API = "https://public.api.bsky.app/xrpc/"
PLC_DIRECTORY = "https://plc.directory/"
USER_AGENT = "CS5342-Group5-ImpersonationLabeler/1.0 (read-only research)"

_POST_URL = re.compile(r"bsky\.app/profile/([^/]+)/post/([A-Za-z0-9]+)")
_PROFILE_URL = re.compile(r"bsky\.app/profile/([^/?#]+)/?$")
_AT_URI = re.compile(r"^at://([^/]+)/app\.bsky\.feed\.post/([A-Za-z0-9]+)$")


def parse_bluesky_url(url: str) -> Tuple[str, Optional[str]]:
    """Return ``(actor, rkey)``; ``rkey`` is ``None`` for profile URLs.

    >>> parse_bluesky_url("https://bsky.app/profile/wario64.bsky.social/post/3lbws5uxfwk2w")
    ('wario64.bsky.social', '3lbws5uxfwk2w')
    >>> parse_bluesky_url("https://bsky.app/profile/nytimes.com")
    ('nytimes.com', None)
    """
    url = (url or "").strip()
    for pattern in (_POST_URL, _AT_URI):
        match = pattern.search(url)
        if match:
            return match.group(1), match.group(2)
    match = _PROFILE_URL.search(url)
    if match:
        return match.group(1), None
    raise ValueError(f"Not a Bluesky post/profile URL: {url!r}")


class BlueskyPublicClient:
    """Tiny cached HTTP client. ``requests_made`` counts network round trips."""

    def __init__(self, timeout: float = 15.0, retries: int = 2, fetch_handle_history: bool = True):
        self.timeout = timeout
        self.retries = retries
        self.fetch_handle_history = fetch_handle_history
        self.requests_made = 0
        self.bytes_received = 0
        self._profile_cache: Dict[str, dict] = {}
        self._history_cache: Dict[str, List[str]] = {}

    # ------------------------------------------------------------ transport
    def _get_json(self, url: str) -> dict:
        last_error: Optional[Exception] = None
        for attempt in range(self.retries + 1):
            try:
                request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    body = response.read()
                self.requests_made += 1
                self.bytes_received += len(body)
                return json.loads(body)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(1.0 * (attempt + 1))
        raise RuntimeError(f"GET {url} failed: {last_error}")

    def _xrpc(self, method: str, **params) -> dict:
        query = urllib.parse.urlencode(params, doseq=True)
        return self._get_json(f"{PUBLIC_API}{method}?{query}")

    # ------------------------------------------------------------- queries
    def resolve_handle(self, handle: str) -> str:
        if handle.startswith("did:"):
            return handle
        return self._xrpc("com.atproto.identity.resolveHandle", handle=handle)["did"]

    def get_profile(self, actor: str) -> dict:
        if actor not in self._profile_cache:
            profile = self._xrpc("app.bsky.actor.getProfile", actor=actor)
            self._profile_cache[actor] = profile
            self._profile_cache[profile.get("did", actor)] = profile
        return self._profile_cache[actor]

    def get_post(self, did: str, rkey: str) -> dict:
        uri = f"at://{did}/app.bsky.feed.post/{rkey}"
        posts = self._xrpc("app.bsky.feed.getPosts", uris=uri).get("posts", [])
        if not posts:
            raise RuntimeError(f"Post not found (deleted or private?): {uri}")
        return posts[0]

    def get_handle_history(self, did: str) -> List[str]:
        """Previous handles from the PLC audit log (did:plc only)."""
        if not did.startswith("did:plc:") or not self.fetch_handle_history:
            return []
        if did not in self._history_cache:
            try:
                log = self._get_json(f"{PLC_DIRECTORY}{did}/log/audit")
            except RuntimeError:
                self._history_cache[did] = []
                return []
            handles: List[str] = []
            for entry in log:
                for aka in entry.get("operation", {}).get("alsoKnownAs", []) or []:
                    handle = aka.replace("at://", "")
                    if handle not in handles:
                        handles.append(handle)
            self._history_cache[did] = handles[:-1]  # last one is the current handle
        return self._history_cache[did]

    # ------------------------------------------------------------ assembly
    def fetch_post_record(self, url: str) -> PostRecord:
        """Turn a post (or profile) URL into a :class:`PostRecord`."""
        actor, rkey = parse_bluesky_url(url)
        profile = self.get_profile(actor)
        did = profile["did"]
        verification = (profile.get("verification") or {}).get("verifiedStatus", "none")
        record = PostRecord(
            author_handle=profile.get("handle", actor),
            author_did=did,
            author_display_name=profile.get("displayName", "") or "",
            author_bio=profile.get("description", "") or "",
            bsky_verified=verification,
            account_created_at=profile.get("createdAt", "") or "",
            handle_history=self.get_handle_history(did),
        )
        if rkey:
            post = self.get_post(did, rkey)
            record.post_uri = post.get("uri", "")
            record.post_text = (post.get("record") or {}).get("text", "")
            record.post_created_at = (post.get("record") or {}).get("createdAt", "")
        return record
