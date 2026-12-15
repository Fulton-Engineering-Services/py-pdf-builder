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

"""Parse Mermaid ``sequenceDiagram`` text into participants and steps."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# ─── Data shapes ─────────────────────────────────────────────────────────────


@dataclass
class Participant:
    """One ``participant`` / ``actor`` declaration."""

    pid: str
    label: str


@dataclass
class Step:
    """One step in the sequence (message, note, or block boundary).

    Fields are typed loosely (``Any``) so a single dataclass can carry the
    union of message/note/block payloads without a class hierarchy.
    """

    kind: str  # "msg" | "note" | "block_open" | "block_else" | "block_close"
    payload: dict[str, Any] = field(default_factory=dict)


# ─── Parser ──────────────────────────────────────────────────────────────────


def _strip_quotes(s: str) -> str:
    s = s.strip()
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        return s[1:-1]
    return s


def _clean_text(s: str) -> str:
    """Strip quotes, normalize <br/>, collapse whitespace."""
    s = _strip_quotes(s)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.IGNORECASE)
    s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


def parse_sequence(text: str) -> tuple[list[Participant], list[Step]]:
    """Parse a Mermaid ``sequenceDiagram`` block into participants + steps.

    Returns ``([], [])`` for empty/unparseable input — callers should
    treat that as a signal to fall back to a text box.
    """
    lines = [ln.strip() for ln in text.strip().split("\n")]
    lines = [ln for ln in lines if ln]

    parts: list[Participant] = []
    steps: list[Step] = []
    seen: dict[str, int] = {}

    def _ensure(pid: str) -> None:
        if pid not in seen:
            seen[pid] = len(parts)
            parts.append(Participant(pid=pid, label=pid))

    for line in lines:
        lo = line.lower()
        if lo.startswith("sequencediagram") or lo == "autonumber":
            continue

        # ``participant Foo as "Long Label"`` / ``actor Foo as "Long Label"``
        m = re.match(
            r'^(?:participant|actor)\s+(\w+)\s+as\s+"?([^"]+)"?\s*$',
            line,
            re.IGNORECASE,
        )
        if m:
            pid, label = m.group(1), _clean_text(m.group(2))
            if pid in seen:
                parts[seen[pid]].label = label
            else:
                seen[pid] = len(parts)
                parts.append(Participant(pid=pid, label=label))
            continue

        # ``participant Foo`` / ``actor Foo``
        m = re.match(r"^(?:participant|actor)\s+(\w+)\s*$", line, re.IGNORECASE)
        if m:
            _ensure(m.group(1))
            continue

        # Messages: arrow forms ``->>`` ``-->>`` ``->`` ``-x`` ``--x``
        m = re.match(r"^(\w+)\s*(-->>?|--[xX]|->>|->|-[xX])\s*(\w+)\s*:\s*(.+)$", line)
        if m:
            frm, arrow, to, msg = m.group(1), m.group(2), m.group(3), m.group(4)
            _ensure(frm)
            _ensure(to)
            steps.append(
                Step(
                    kind="msg",
                    payload={
                        "from": frm,
                        "to": to,
                        "text": _clean_text(msg),
                        "dashed": arrow.startswith("--"),
                        "is_cross": arrow.endswith("x") or arrow.endswith("X"),
                    },
                )
            )
            continue

        # Notes: ``note over Foo,Bar : text`` / ``note right of Foo : text``
        m = re.match(
            r"^note\s+(?:over|right of|left of)\s+([\w ,]+)\s*:\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if m:
            pids = [p for p in re.split(r"[\s,]+", m.group(1)) if p]
            for p in pids:
                _ensure(p)
            steps.append(
                Step(
                    kind="note",
                    payload={"pids": pids, "text": _clean_text(m.group(2))},
                )
            )
            continue

        # Block open: ``loop "label"`` / ``alt "..."`` / ``opt`` / ...
        m = re.match(
            r'^(loop|alt|opt|par|critical|break)\s*"?([^"]*)"?\s*$',
            line,
            re.IGNORECASE,
        )
        if m:
            steps.append(
                Step(
                    kind="block_open",
                    payload={
                        "block_kind": m.group(1).lower(),
                        "label": _clean_text(m.group(2)),
                    },
                )
            )
            continue

        # ``else "label"``
        m = re.match(r'^else\s*"?([^"]*)"?\s*$', line, re.IGNORECASE)
        if m:
            steps.append(
                Step(
                    kind="block_else",
                    payload={"label": _clean_text(m.group(1))},
                )
            )
            continue

        # ``end``
        if lo == "end":
            steps.append(Step(kind="block_close", payload={}))
            continue

        # ``activate`` / ``deactivate`` / ``rect`` / ``links`` — ignored

    return parts, steps
