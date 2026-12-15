# Copyright 2026 Fulton Engineering Services LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Fail when any Python source file exceeds the repository's line ceiling.

A module outgrowing its responsibilities is invisible to every other gate:
ruff lints it, mypy types it, pytest covers it, and none of them notices that
one module now holds four unrelated jobs. The ceiling is a *trigger*, not a
target: reaching it means "decompose this", and a file at 501 lines signals
arrived too late.

Run from the repository root, where hooks and CI both invoke it. Reads nothing
but the files themselves — no imports, no AST, no repository state.
"""

from __future__ import annotations

import sys
from pathlib import Path

#: Ceiling on any one Python file, in lines. Exceeding it means the file is
#: carrying more than one responsibility and owes a split.
MAX_LINES = 500

#: Source trees the ceiling applies to, root-relative. ``tools/`` is
#: deliberately absent: this script enforces itself, and a gate must not be
#: editable into passing by shortening itself.
SOURCE_ROOTS = ("src", "tests")


def python_files(root: Path) -> list[Path]:
    """Every ``.py`` file under ``root``, sorted so the report is stable."""
    return sorted(p for p in root.rglob("*.py") if p.is_file())


def line_count(path: Path) -> int:
    """Number of lines in ``path``."""
    return len(path.read_text(encoding="utf-8").splitlines())


def main(root: Path | None = None) -> int:
    """Report offenders; exit 1 when any file exceeds :data:`MAX_LINES`."""
    root = root if root is not None else Path.cwd()
    offenders: list[tuple[str, int]] = []
    for name in SOURCE_ROOTS:
        directory = root / name
        if not directory.is_dir():
            continue
        for path in python_files(directory):
            count = line_count(path)
            if count > MAX_LINES:
                offenders.append((str(path.relative_to(root)), count))

    if not offenders:
        return 0

    for relative, count in offenders:
        print(
            f"{relative}: {count} lines, over {MAX_LINES}-line ceiling; "
            "split into modules with one responsibility each",
            file=sys.stderr,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())