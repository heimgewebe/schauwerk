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

def test_reported_okja_edge_labels_do_not_overlap() -> None:
    raw = json.loads(FIXTURE.read_text(encoding="utf-8"))
    root = ET.fromstring(render_native_diagram(raw))
    ns = "{http://www.w3.org/2000/svg}"
    labels = {}
    for group in root.iter():
        if group.get("data-source-kind") == "edge":
            rect = group.find(ns + "rect")
            assert rect is not None
            labels[group.get("data-source-id")] = tuple(
                float(rect.attrib[k]) for k in ("x", "y", "width", "height")
            )
    assert len(labels) == len(raw["edges"])
    conflicts = []
    for index, (first, a) in enumerate(labels.items()):
        for second, b in list(labels.items())[index + 1:]:
            dx = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
            dy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            if dx > 2 and dy > 2:
                conflicts.append((first, second))
    assert not conflicts, conflicts
