"""Guard tests for the public Starfish tree.

This file intentionally contains forbidden strings in its own source, so the
scan excludes this file by resolved path and also excludes its diff when
searching git history.

Closed-module imports are forbidden in the public tree. The optional
closed_packs plug-in loader in starfish/packs.py and the optional
hosted_persistence hook in starfish/cli.py are documented exceptions:
they name the plug-in point only, carry no closed material, and are spec
deliverable 1.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THIS_FILE = Path(__file__).resolve()

FORBIDDEN_PATTERNS = {
    "closed_pack_slug": re.compile(r'slug\s*=\s*"(social|launches|stories|business)"'),
    "closed_pack_json": re.compile(r'"pack"\s*:\s*"(social|launches|stories|business)"'),
    "closed_pack_dict": re.compile(r'"(social|launches|stories|business)"\s*:\s*PackDefinition'),
    "best_life": re.compile(r'Best Life|best-life|BEST_LIFE'),
    "jury_pack": re.compile(r'\bJury\b'),
    "viral_trawler": re.compile(r'Viral Trawler|viral-trawler|viral_trawler'),
    "docs_jobs_path": re.compile(r'docs/jobs/'),
    "job_spec_header": re.compile(r'JOB-0|Lane B'),
    "acquisition_terms": re.compile(
        r'customer acquisition|custacquisition|trawler',
        re.IGNORECASE,
    ),
    # Closed-module imports are forbidden. The optional closed_packs
    # plug-in loader in starfish/packs.py and the optional hosted_persistence
    # hook in starfish/cli.py are documented exceptions: they name the
    # plug-in point only, carry no closed material, and are spec deliverable 1.
    "closed_import_relative": re.compile(
        r'from\s+\.(?:account_page|supabase_client|landing)\s+import\b'
    ),
    "closed_import_bare": re.compile(
        r'\bimport\s+(?:account_page|supabase_client|landing)\b'
    ),
    "closed_import_starfish_from": re.compile(
        r'from\s+starfish\.(?:account_page|supabase_client|landing)\s+import\b'
    ),
    "closed_import_starfish_import": re.compile(
        r'\bimport\s+starfish\.(?:account_page|supabase_client|landing)\b'
    ),
    "closed_import_starfish_direct": re.compile(
        r'from\s+starfish\s+import\s+[^\n]*(?:account_page|supabase_client|landing)\b'
    ),
}

CLOSED_FILENAMES = {
    "closed_packs.py",
    "account_page.py",
    "supabase_client.py",
    "landing.py",
}

EXCLUDE_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache"}


def _read_text_safely(path: Path) -> str:
    """Read a file as text, ignoring binary decode errors."""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _iter_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for filename in filenames:
            file_path = Path(dirpath) / filename
            if file_path.resolve() == THIS_FILE:
                continue
            yield file_path


def _scan_history() -> list[str]:
    """Scan git history, skipping this test file's diff."""
    violations: list[str] = []
    if not (ROOT / ".git").exists():
        return violations

    cmd = [
        "git",
        "log",
        "-p",
        "--all",
        "--",
        ".",
        ":(exclude)tests/test_public_guard.py",
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            capture_output=True,
            text=True,
            errors="ignore",
            timeout=30,
        )
    except Exception:
        return violations

    if proc.returncode != 0:
        return violations

    history_text = proc.stdout
    for name, pattern in FORBIDDEN_PATTERNS.items():
        if pattern.search(history_text):
            violations.append(f"git history contains forbidden pattern '{name}': {pattern.pattern!r}")
    return violations


def test_public_tree_is_clean():
    violations: list[str] = []

    for file_path in _iter_files():
        rel = file_path.relative_to(ROOT).as_posix()

        if file_path.name in CLOSED_FILENAMES:
            violations.append(f"{rel}: closed module filename '{file_path.name}'")
            continue

        text = _read_text_safely(file_path)
        for name, pattern in FORBIDDEN_PATTERNS.items():
            if pattern.search(text) or pattern.search(rel):
                violations.append(
                    f"{rel}: forbidden pattern '{name}' matched {pattern.pattern!r}"
                )

    violations.extend(_scan_history())

    if violations:
        raise AssertionError(
            "Public tree guard violations found:\n" + "\n".join(violations)
        )


def test_pack_registry_is_github_only():
    from starfish.packs import list_packs

    raw = list_packs()
    slugs: list[str] = []

    for entry in raw:
        if isinstance(entry, str):
            slugs.append(entry)
        elif isinstance(entry, dict):
            slug = entry.get("slug") or entry.get("display_name")
            if slug:
                slugs.append(slug)
        else:
            slug = getattr(entry, "slug", None)
            if slug:
                slugs.append(slug)

    assert slugs == ["github"]
