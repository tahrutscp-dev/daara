# FILE 1: starfish/urls.py
"""
Path-prefix helpers for Starfish.

Everything Starfish lives under tahru.com/starfish hosted; STARFISH_ROOT_PATH=/starfish there, empty self-host.
"""

import os
from typing import Optional


def _get_env(env: Optional[dict] = None) -> dict:
    """Return the environment mapping to use (default os.environ)."""
    return os.environ if env is None else env


def root_path(env: Optional[dict] = None) -> str:
    """Return the normalized root path prefix.

    Reads STARFISH_ROOT_PATH from the environment mapping. Strips whitespace,
    ensures a leading '/', strips trailing '/'. Returns '' for empty or '/'.
    Rejects values containing '://' or '..' by returning ''.
    """
    mapping = _get_env(env)
    raw = mapping.get("STARFISH_ROOT_PATH", "")
    if raw is None:
        return ""
    raw = str(raw).strip()
    if not raw:
        return ""
    if "://" in raw or ".." in raw:
        return ""
    if not raw.startswith("/"):
        raw = "/" + raw
    raw = raw.rstrip("/")
    if raw == "" or raw == "/":
        return ""
    return raw


def _has_scheme(path: str) -> bool:
    """Return True if path looks like an external URL."""
    return (
        path.startswith("://")
        or "://" in path
        or path.startswith("//")
        or path.startswith("mailto:")
        or path.startswith("tel:")
        or path.startswith("#")
        or path.startswith("data:")
        or path.startswith("javascript:")
    )


def url(path: str, env: Optional[dict] = None) -> str:
    """Prefix an internal absolute path with the root path.

    If no prefix or path is external, return unchanged. If path already
    equals prefix or starts with prefix + '/', return unchanged.
    """
    if path is None:
        return path
    prefix = root_path(env)
    if not prefix:
        return path
    if _has_scheme(path):
        return path
    if path == prefix or path.startswith(prefix + "/"):
        return path
    if path.startswith("/"):
        return prefix + path
    # Relative path without leading '/'
    if prefix:
        return prefix + "/" + path
    return path


def cookie_path(env: Optional[dict] = None) -> str:
    """Return the cookie path: prefix + '/' or '/'."""
    prefix = root_path(env)
    if prefix:
        return prefix + "/"
    return "/"


def public_base_url(request_base: str = "", env: Optional[dict] = None) -> str:
    """Return the public base URL.

    STARFISH_PUBLIC_BASE_URL env if set (strip trailing '/'), else
    request_base stripped + root_path. If public base already ends
    with root_path, do not double it.
    """
    mapping = _get_env(env)
    public_base = mapping.get("STARFISH_PUBLIC_BASE_URL", "")
    prefix = root_path(env)

    if public_base is not None and str(public_base).strip():
        base = str(public_base).strip().rstrip("/")
        if prefix and base.endswith(prefix):
            return base
        if prefix:
            return base + prefix
        return base

    # No public base, use request_base + root_path
    base = (request_base or "").strip().rstrip("/")
    if base:
        if prefix and base.endswith(prefix):
            return base
        return base + prefix
    return prefix or ""


def public_url(
    path: str, request_base: str = "", env: Optional[dict] = None
) -> str:
    """Return public_base_url + path without prefix duplication.

    path may be '/reset-password'.
    """
    base = public_base_url(request_base, env)
    prefix = root_path(env)
    if prefix and path.startswith(prefix + "/"):
        path = path[len(prefix):]
    elif path == prefix:
        path = "/"
    return base + path


def prefix_html(html: str, env: Optional[dict] = None) -> str:
    """Rewrite internal root-absolute references to prefixed.

    Leaves external/protocol-relative/data:/mailto: URLs untouched.
    """
    if html is None:
        return html
    prefix = root_path(env)
    if not prefix:
        return html

    import re

    def rewrite_attr(match):
        attr = match.group(1)
        quote = match.group(2)  # may be empty string
        val = match.group(3)
        if not val.startswith("/") or _has_scheme(val):
            return match.group(0)
        if val == prefix or val.startswith(prefix + "/"):
            return match.group(0)
        return f'{attr}={quote}{prefix}{val}{quote}'

    # href, action, src, content attributes with double or single quotes
    attr_re = re.compile(
        r'(href|action|src|content)=("|\')(/[^"\']*?)\2',
        re.IGNORECASE,
    )
    html = attr_re.sub(rewrite_attr, html)

    def _prefixed(val):
        if val == prefix or val.startswith(prefix + "/") or _has_scheme(val):
            return val
        return prefix + val

    # fetch('/api/...', {...}) / fetch("/api/...")
    html = re.sub(
        r"(fetch\(\s*)([\"'])(/[^\"']*?)\2",
        lambda m: f"{m.group(1)}{m.group(2)}{_prefixed(m.group(3))}{m.group(2)}",
        html,
    )
    # fetch(`/api/...`) template literals (Job 039: latent gap —
    # zero occurrences today, covered before one ships)
    html = re.sub(
        r"(fetch\(\s*)(`)(/[^`]*?)`",
        lambda m: f"{m.group(1)}{m.group(2)}{_prefixed(m.group(3))}`",
        html,
    )
    # window.location.href = '/dashboard'
    html = re.sub(
        r"(window\.location\.href\s*=\s*)([\"'])(/[^\"']*?)\2",
        lambda m: f"{m.group(1)}{m.group(2)}{_prefixed(m.group(3))}{m.group(2)}",
        html,
    )
    # window.location.origin + "/runs/"
    html = re.sub(
        r"(window\.location\.origin\s*\+\s*)([\"'])(/[^\"']*?)\2",
        lambda m: f"{m.group(1)}{m.group(2)}{_prefixed(m.group(3))}{m.group(2)}",
        html,
    )
    # JS URL string literals: handleSubmit("/api/..."), ('/api/...' + id)
    html = re.sub(
        r"([(=,]\s*)([\"'])(/(?:api|runs)/[^\"']*?)\2",
        lambda m: f"{m.group(1)}{m.group(2)}{_prefixed(m.group(3))}{m.group(2)}",
        html,
    )
    return html
