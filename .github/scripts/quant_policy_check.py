#!/usr/bin/env python3
"""QuantCloud PaaS repository policy checks (ADR-023 license policy).

Checks:
  1. REPO_MANIFEST.json is valid JSON with the required keys.
  2. LICENSE and NOTICES.txt exist and are not empty.
  3. No compose file references a blocked image:
       minio/minio, grafana/grafana, hashicorp/vault, or redis with a tag >= 7.4.

Scope: the platform compose files (docker-compose*.yml / *.yaml at the repository
root) and the one-click service templates under templates/compose. Both are
blocking. Set QUANT_POLICY_TEMPLATES_WARN_ONLY=1 to report template violations as
warnings instead (root compose files always fail).

A redis tag without a minor version (for example "7", "7-alpine", "latest", or
no tag) can float to 7.4 or later, so it is reported as a warning.

Standard library only. Exit code 0 = pass, 1 = policy failure.
"""

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BLOCKED_REPOS = {"minio/minio", "grafana/grafana", "hashicorp/vault"}
MANIFEST_KEYS = {"name", "brand", "domain", "upstream", "upstream_license", "ports"}

IMAGE_LINE = re.compile(r"^\s*-?\s*image:\s*(?P<value>.+?)\s*$")
VAR_WITH_DEFAULT = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*:?-([^}]*)\}")
VAR_PLAIN = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*")
REDIS_VERSION = re.compile(r"^(\d+)(?:\.(\d+))?")

errors = []
warnings = []


def gh(kind, path, line, msg):
    loc = f"file={path},line={line}::" if path else "::"
    print(f"::{kind} {loc}{msg}")


def check_manifest():
    path = ROOT / "REPO_MANIFEST.json"
    if not path.is_file():
        errors.append((None, 0, "REPO_MANIFEST.json is missing"))
        return
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(("REPO_MANIFEST.json", exc.lineno, f"invalid JSON: {exc.msg}"))
        return
    missing = MANIFEST_KEYS - set(data)
    if missing:
        errors.append(("REPO_MANIFEST.json", 1, f"missing keys: {sorted(missing)}"))
    ports = data.get("ports", {})
    for key in ("web", "realtime"):
        if not isinstance(ports.get(key), int):
            errors.append(("REPO_MANIFEST.json", 1, f"ports.{key} must be an integer"))


def check_required_files():
    for name in ("LICENSE", "NOTICES.txt"):
        path = ROOT / name
        if not path.is_file() or path.stat().st_size == 0:
            errors.append((None, 0, f"{name} is missing or empty"))


def resolve_vars(value):
    value = VAR_WITH_DEFAULT.sub(lambda m: m.group(1), value)
    return VAR_PLAIN.sub("", value)


def split_image(ref):
    """Return (repository path without registry, tag or None)."""
    ref = ref.split("@", 1)[0]
    parts = ref.split("/")
    if len(parts) > 1 and ("." in parts[0] or ":" in parts[0] or parts[0] == "localhost"):
        parts = parts[1:]
    tag = None
    if ":" in parts[-1]:
        parts[-1], tag = parts[-1].split(":", 1)
    repo = "/".join(parts).lower()
    if repo.startswith("library/"):
        repo = repo[len("library/"):]
    return repo, (tag or None)


def check_image(rel, lineno, raw, sink_err, sink_warn):
    value = raw.split(" #", 1)[0].strip().strip("'\"")
    if not value:
        return
    repo, tag = split_image(resolve_vars(value))
    if repo in BLOCKED_REPOS:
        sink_err.append((rel, lineno, f"blocked image {repo} (ADR-023): {value}"))
        return
    if repo != "redis":
        return
    match = REDIS_VERSION.match(tag or "")
    if not match:
        sink_warn.append((rel, lineno, f"redis tag '{tag or 'latest'}' is floating and may resolve to >= 7.4: {value}"))
        return
    major, minor = int(match.group(1)), match.group(2)
    if major > 7 or (major == 7 and minor is not None and int(minor) >= 4):
        sink_err.append((rel, lineno, f"redis tag {tag} is >= 7.4 (ADR-023): {value}"))
    elif major == 7 and minor is None:
        sink_warn.append((rel, lineno, f"redis tag '{tag}' floats within 7.x and may resolve to >= 7.4: {value}"))


def scan(paths, sink_err, sink_warn):
    for path in sorted(paths):
        rel = path.relative_to(ROOT).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            match = IMAGE_LINE.match(line)
            if match:
                check_image(rel, lineno, match.group("value"), sink_err, sink_warn)


def main():
    check_manifest()
    check_required_files()

    root_compose = [p for p in ROOT.iterdir() if p.is_file() and re.match(r"^(docker-)?compose.*\.ya?ml$", p.name)]
    scan(root_compose, errors, warnings)

    template_dir = ROOT / "templates" / "compose"
    if template_dir.is_dir():
        strict = os.environ.get("QUANT_POLICY_TEMPLATES_WARN_ONLY") != "1"
        tmpl_err, tmpl_warn = [], []
        scan(list(template_dir.glob("*.yml")) + list(template_dir.glob("*.yaml")), tmpl_err, tmpl_warn)
        (errors if strict else warnings).extend(tmpl_err)
        warnings.extend(tmpl_warn)

    for path, line, msg in warnings:
        gh("warning", path, line, msg)
    for path, line, msg in errors:
        gh("error", path, line, msg)

    print(f"Scanned {len(root_compose)} root compose file(s); {len(errors)} error(s), {len(warnings)} warning(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
