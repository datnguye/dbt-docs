"""Versioned deploy of the generated site.

Versioning is a plain directory layout that any static host (GitHub Pages, S3,
…) serves as-is — no external tooling:

    site/
      versions.json          # [{version, title, aliases}]
      <version>/index.html   # one generated site per version
      <alias>/  -> copy of the version a moving alias points at (e.g. latest)

``deploy`` generates into ``site/<version>/``, updates ``versions.json``, and
copies the build to each alias dir. ``--push`` (opt-in, outward-facing) does the same
inside a checkout of the ``gh-pages`` branch and pushes it, so already-published
versions stay and the local output dir isn't touched.
"""

import json
import re
from pathlib import Path
from shutil import copytree, rmtree

from dbdocs.core.config import DbDocsConfig
from dbdocs.core.exceptions import DeployError
from dbdocs.core.log import logger
from dbdocs.site.builder import ReportBuilder
from dbdocs.site.gh_pages import BRANCH, gh_pages_checkout

VERSIONS_FILE = "versions.json"

#: Allows only alphanumerics, dots, underscores, and hyphens — a safe single path segment.
_SAFE_SEGMENT = re.compile(r"^[A-Za-z0-9._-]+$")

#: The site root's own page: visitors land on the default alias.
_REDIRECT = '<!DOCTYPE html><meta http-equiv="refresh" content="0; url={alias}/">\n'


def _validate_segment(value: str, kind: str) -> None:
    """Raise :class:`DeployError` if *value* is not a safe single path segment."""
    if not isinstance(value, str) or not _SAFE_SEGMENT.match(value) or value in {".", ".."}:
        raise DeployError(
            f"Invalid {kind} {value!r}: must match ^[A-Za-z0-9._-]+$ and not be '.' or '..'."
        )


def _read_versions(output_root: Path) -> list:
    path = output_root / VERSIONS_FILE
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _upsert_version(versions: list, version: str, title: str, alias: "str | None") -> list:
    """Merge ``version`` into the list, moving ``alias`` to it and off others.

    A version deployed again keeps the aliases it had. A version's own name stops being
    an alias, so refreshing aliases never overwrites a version.
    """
    kept = next((v.get("aliases") or [] for v in versions if v.get("version") == version), [])
    versions = [v for v in versions if v.get("version") != version]
    names = {version, *(v.get("version") for v in versions)}
    if alias in names:
        raise DeployError(f"{alias!r} is already a version, so it can't be an alias.")
    for entry in versions:
        entry["aliases"] = [a for a in entry.get("aliases") or [] if a != alias and a not in names]
    aliases = [a for a in kept if a != alias and a not in names] + ([alias] if alias else [])
    versions.append({"version": version, "title": title, "aliases": aliases})
    versions.sort(key=lambda v: v["version"], reverse=True)
    return versions


def deploy(
    config: DbDocsConfig,
    version: str,
    alias: "str | None" = None,
    push: bool = False,
    title: "str | None" = None,
    builder: "ReportBuilder | None" = None,
) -> str:
    """Generate ``version`` into the output root and update the version index.

    With ``push`` the output root is the ``gh-pages`` branch instead of the local
    output dir. Returns where the version landed.

    ``builder`` renders the version; the CLI passes ``sources.factory.builder_for``'s
    pick so an opt-in artifact source applies, keeping ``site/`` free of ``sources/``.
    It defaults to a plain ``ReportBuilder``.
    """
    _validate_segment(version, "version")
    if alias is not None:
        _validate_segment(alias, "alias")
    builder = builder or ReportBuilder(config)
    title = title or version
    if push:
        with gh_pages_checkout(f"deploy docs version {version}") as root:
            _write_version(root, builder, version, title, alias, config.default_version)
        return f"{BRANCH}:{version}"
    root = Path(config.output_path)
    return str(_write_version(root, builder, version, title, alias, config.default_version))


def _write_version(
    output_root: Path,
    builder: ReportBuilder,
    version: str,
    title: str,
    alias: "str | None",
    default_version: str,
) -> Path:
    version_dir = output_root / version
    versions = _upsert_version(_read_versions(output_root), version, title, alias)
    aliases = next(v["aliases"] for v in versions if v["version"] == version)
    for name in aliases:
        _validate_segment(name, "alias")
    builder.generate(output_dir=str(version_dir), versioned=True)
    (output_root / VERSIONS_FILE).write_text(json.dumps(versions, indent=2), encoding="utf-8")

    for name in aliases:
        alias_dir = output_root / name
        if alias_dir.exists():
            rmtree(alias_dir)
        copytree(src=version_dir, dst=alias_dir)
        logger.info("Aliased %s → %s", name, version)
        root_index = output_root / "index.html"
        if name == default_version and not root_index.exists():
            root_index.write_text(_REDIRECT.format(alias=name), encoding="utf-8")

    logger.info("Deployed version %s into %s", version, version_dir)
    return version_dir


def delete(config: DbDocsConfig, version: str, push: bool = False) -> None:
    """Remove a deployed ``version`` — its dir, index entry and any aliases.

    Raises :class:`DeployError` if the version isn't deployed.
    """
    _validate_segment(version, "version")
    if push:
        with gh_pages_checkout(f"delete docs version {version}") as root:
            _remove_version(root, version)
    else:
        _remove_version(Path(config.output_path), version)


def _remove_version(output_root: Path, version: str) -> None:
    versions = _read_versions(output_root)
    entry = next((v for v in versions if v.get("version") == version), None)
    if entry is None:
        raise DeployError(f"Version {version!r} is not deployed.")

    version_dir = output_root / version
    if version_dir.exists():
        rmtree(version_dir)
    for alias in entry.get("aliases", []):
        _validate_segment(alias, "alias")
        alias_dir = output_root / alias
        if alias_dir.exists():
            rmtree(alias_dir)

    remaining = [v for v in versions if v.get("version") != version]
    (output_root / VERSIONS_FILE).write_text(json.dumps(remaining, indent=2), encoding="utf-8")

    logger.info("Deleted version %s", version)
