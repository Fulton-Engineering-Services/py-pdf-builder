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

"""Mermaid ``sequenceDiagram`` parser and matplotlib renderer."""

from __future__ import annotations

from .parsing import Participant, Step, parse_sequence
from .rendering import render_sequence_png

__all__ = [
    "Participant",
    "Step",
    "parse_sequence",
    "render_sequence_png",
]
