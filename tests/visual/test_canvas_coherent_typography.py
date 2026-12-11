"""Real JSON Canvas typography regression: user-supplied Sinn.canvas."""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from schauwerk.visual.native_diagram import render_native_editing_document
from schauwerk.visual.native_document import (
    editing_document_to_json_canvas,
    json_canvas_to_editing_document,
)

SVG = "{http://www.w3.org/2000/svg}"
FIXTURE = Path(__file__).parents[1] / "fixtures" / "sinn.canvas"
DIGEST = "eebd923c1e4ba652be2d8cfa8b30e1f4d810304e14220f6d0bc78b8eb3055b22"


def _render(canvas):
    document = json_canvas_to_editing_document(canvas)
    root = ET.fromstring(render_native_editing_document(document))
    assert editing_document_to_json_canvas(document) == canvas
    return root


def _cards(root):
    return {
        item.get("data-source-id"): item
        for item in root.iter(SVG + "g")
        if item.get("data-canvas-type") == "text"
    }


def _box(item):
    rect = item.find(SVG + "rect")
    return tuple(int(rect.get(key)) for key in ("x", "y", "width", "height"))


def _overlap(a, b):
    x, y, w, h = a
    X, Y, W, H = b
    return x < X + W and X < x + w and y < Y + H and Y < y + h


def _sizes(cards):
    return {
        int(text.get("font-size"))
        for item in cards.values()
        for text in item.findall(SVG + "text")
        if text.text
    }


@pytest.mark.parametrize("size", ["auto", 16, 20, 24])
def test_original_sinn_canvas_has_coherent_typography_and_nonoverlapping_cards(size):
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST
    canvas = json.loads(raw)
    canvas["schauwerk"] = {"fontSize": size}
    root = _render(canvas)
    cards = _cards(root)
    assert len(cards) == 22
    leaves = {
        node["id"]: cards[node["id"]]
        for node in canvas["nodes"]
        if node["type"] == "text" and (node["width"], node["height"]) == (246, 106)
    }
    assert len(leaves) == 12
    sizes = _sizes(cards)
    assert len(sizes) == 1, sizes
    if isinstance(size, int):
        assert sizes == {size}
    assert all(item.get("data-text-truncated") is None for item in cards.values())
    boxes = [_box(item) for item in cards.values()]
    assert not any(_overlap(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
    for group in root.iter(SVG + "g"):
        if group.get("data-canvas-type") != "group":
            continue
        source = next(n for n in canvas["nodes"] if n["id"] == group.get("data-source-id"))
        x, y, w, h = _box(group)
        for node in canvas["nodes"]:
            if node["type"] != "text":
                continue
            if (source["x"] <= node["x"]
                and source["y"] <= node["y"]
                and node["x"] + node["width"] <= source["x"] + source["width"]
                and node["y"] + node["height"] <= source["y"] + source["height"]):
                nx, ny, nw, nh = _box(cards[node["id"]])
                assert x <= nx and y <= ny and nx + nw <= x + w and ny + nh <= y + h
    assert render_native_editing_document(json_canvas_to_editing_document(canvas)) == (
        render_native_editing_document(json_canvas_to_editing_document(canvas))
    )


def test_long_peer_expands_instead_of_shrinking_and_reroutes():
    canvas = {
        "nodes": [
            {"id": "a", "type": "text", "x": 0, "y": 0, "width": 150, "height": 45,
             "text": "Kurz"},
            {"id": "b", "type": "text", "x": 0, "y": 55, "width": 150, "height": 45,
             "text": "Ein ausführlicher Gedanke mit mehreren Wörtern und Zeilen."},
        ],
        "edges": [{"id": "e", "fromNode": "a", "fromSide": "bottom",
                   "toNode": "b", "toSide": "top"}],
        "schauwerk": {"fontSize": 20},
    }
    root = _render(canvas)
    cards = _cards(root)
    assert _sizes(cards) == {20}
    a, b = _box(cards["a"]), _box(cards["b"])
    assert a[3] == b[3] and b[3] > 45
    assert b[1] >= a[1] + a[3] + 10
    assert not any(item.get("data-text-truncated") for item in cards.values())
    path = root.find(f".//{SVG}g[@data-source-id='e']/{SVG}path")
    assert path is not None
    assert path.get("d").startswith(f"M {a[0] + a[2] / 2:.1f} {a[1] + a[3]:.1f}")


@pytest.mark.parametrize("size", ["auto", 20, 24])
def test_shared_typography_measures_more_than_64_lines(size):
    canvas = {
        "nodes": [
            {"id": "long", "type": "text", "x": 0, "y": 0, "width": 100,
             "height": 2000, "text": "\n".join(["Line"] * 100)},
            {"id": "peer", "type": "text", "x": 200, "y": 0, "width": 100,
             "height": 2000, "text": "peer"},
        ],
        "edges": [],
        "schauwerk": {"fontSize": size},
    }
    cards = _cards(_render(canvas))
    assert len(_sizes(cards)) == 1
    if isinstance(size, int):
        assert _sizes(cards) == {size}
    assert cards["long"].get("data-text-truncated") is None
    assert [t.text for t in cards["long"].findall(SVG + "text")] == ["Line"] * 100
    assert _box(cards["long"])[3] == _box(cards["peer"])[3]
