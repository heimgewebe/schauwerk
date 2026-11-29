from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from schauwerk.visual.native_diagram import render_native_diagram
from schauwerk.visual.representation import validate_representation_input

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "okja-knowledge-map-v1.json"


def test_reported_okja_preserves_all_semantic_elements() -> None:
    """User-reported 2026-11-29 case; never simplify input to hide layout defects."""
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    model = validate_representation_input(raw)
    assert model["intent"] == "knowledge_map"
    assert (len(model["groups"]), len(model["nodes"]), len(model["edges"])) == (5, 26, 45)
    assert {node["id"] for node in model["nodes"] if node["group"] is None} == {
        "okja", "junge_menschen"
    }

    svg = render_native_diagram(raw)
    root = ET.fromstring(svg)
    for kind in ("group", "node", "edge"):
        expected = {item["id"] for item in raw[kind + "s"]}
        rendered = [
            element.get("data-source-id")
            for element in root.iter()
            if element.get("data-source-kind") == kind
        ]
        assert set(rendered) == expected
        assert len(rendered) == len(expected)
