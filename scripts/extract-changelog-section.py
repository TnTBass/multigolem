#!/usr/bin/env python3
"""Extract a versioned CHANGELOG.md section for release publishing."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


DEFAULT_CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


def section_name_from_header(line: str) -> str | None:
    match = re.match(r"^##\s+(.+?)\s*$", line)
    if not match:
        return None

    name = match.group(1).strip()
    return re.split(r"\s+[—-]\s+", name, maxsplit=1)[0].strip()


def extract_section(changelog: Path, section: str) -> str:
    lines = changelog.read_text(encoding="utf-8").splitlines()
    in_section = False
    captured: list[str] = []

    for line in lines:
        header = section_name_from_header(line)
        if header is not None:
            if in_section:
                break
            if header == section:
                in_section = True
            continue

        if in_section:
            captured.append(line)

    while captured and not captured[0].strip():
        captured.pop(0)
    while captured and not captured[-1].strip():
        captured.pop()

    return "\n".join(captured)


def release_notes(changelog: Path, section: str, loader: str | None = None) -> str:
    public_notes = extract_section(changelog, section)
    if not public_notes.strip():
        raise ValueError(f"Could not find non-empty changelog section '{section}' in {changelog}.")

    if loader is None:
        return public_notes

    if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+\+mc[0-9]+(?:\.[0-9]+)*", section):
        override = changelog.parent / "changelogs" / section / f"{loader}.md"
        if override.exists() or override.is_symlink():
            notes = override.read_text(encoding="utf-8")
            if not notes.strip():
                raise ValueError(f"Loader notes override is empty: {override}.")
            return notes.strip()

    loader_name = {"fabric": "Fabric", "neoforge": "NeoForge"}[loader]
    # Tailor only the standard compatibility bullet; other release copy stays verbatim.
    return re.sub(
        r"(?m)^(- Updated compatibility to Minecraft [0-9]+(?:\.[0-9]+)* for )Fabric and NeoForge\.$",
        lambda match: f"{match.group(1)}{loader_name}.",
        public_notes,
    ).strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--changelog", type=Path, default=DEFAULT_CHANGELOG)
    parser.add_argument("--section", required=True)
    parser.add_argument("--loader", choices=("fabric", "neoforge"),
                        help="Use a loader override if present, or tailor the public compatibility notes.")
    args = parser.parse_args(argv)

    try:
        print(release_notes(args.changelog, args.section, args.loader))
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
