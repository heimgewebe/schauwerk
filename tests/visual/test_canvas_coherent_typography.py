"""Real JSON Canvas typography regression: user-supplied Sinn.canvas."""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from schauwerk.visual.native_diagram import (
    _canvas_balanced_wrap,
    _canvas_markdown_projection,
    render_native_editing_document,
)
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


@pytest.mark.parametrize("size", ["auto", 12, 14, 16, 18, 20, 24])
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
    captions = {g.get("data-source-id"): g for g in root.iter(SVG + "g")
                if g.get("data-canvas-type") == "group"}
    assert len(captions) == 5
    assert _sizes(captions) == sizes
    for group in captions.values():
        assert not group.get("data-text-truncated")
        x, y, w, h = _box(group)
        bottom = max(int(t.get("y")) for t in group.findall(SVG + "text"))
        assert bottom + (max(sizes) + 2) // 3 < min(
            Y for X, Y, W, H in map(_box, cards.values())
            if x <= X < x + w and y <= Y < y + h
        )
    if isinstance(size, int):
        assert sizes == {size}
    assert all(item.get("data-text-truncated") is None for item in cards.values())
    _assert_sinn_titles(cards)
    for item in cards.values():
        _, y, _, height = _box(item)
        lines = item.findall(SVG + "text")
        font = int(lines[0].get("font-size"))
        # Allow normal descent and four-pixel safety padding, not the height
        # of an unrelated taller peer or a whole unused line.
        bottom = height - (max(float(t.get("y")) for t in lines) - y)
        assert 0 < bottom <= max(5, (font + 2) // 3 + 2) + 4
    assert len(root.findall(f".//{SVG}g[@data-source-kind='edge']")) == 21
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
    assert a[3] < b[3] and b[3] > 45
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
    assert _box(cards["long"])[3] > _box(cards["peer"])[3]


# Acceptance oracle is deliberately independent of the inference algorithm.
# These are the intended titles in the unchanged, user-supplied regression.
SINN_TITLES = {
    "28e16ce0dd83bdc0": "SINN",
    "95febf5dad20d5f6": "VERSTEHEN",
    "83c5ba35b944b1ee": "Wahrnehmung",
    "1a3075761663413f": "Kohärenz",
    "9e23cb694d629985": "Deutung",
    "884cdeca09fa9405": "AUSRICHTUNG",
    "1de1777555a63e17": "Werte",
    "70b430339ffc7418": "Ziele",
    "18ced0ccaad1fb01": "Integrität",
    "124cb624b21695ed": "VERBUNDENHEIT",
    "d2995d4a89651325": "Zugehörigkeit",
    "5341e5a85a7b1a44": "Resonanz",
    "168dc4a17a3bfcde": "Beitrag",
    "b6158d90697d2210": "EXISTENZ",
    "f3dd7926ae4cee7d": "Vorgefunden",
    "727290d8b4952d70": "Entdeckt",
    "74c9f37c26cb5d5c": "Gestaltet",
    "4601b573d6b67ac9": "Endlichkeit",
    "3dca79a20ab3fb97": "BRUCH",
    "90cbca921020609e": "PRÜFUNG",
    "70b7e8045400f061": "NEUORIENTIERUNG",
}


def _assert_sinn_titles(cards):
    # Catch both sides of the regression, not merely the absence of false bold.
    assert set(cards) == set(SINN_TITLES) | {"db037f73b7296922"}
    for node_id, card in cards.items():
        lines = card.findall(SVG + "text")
        expected_title = SINN_TITLES.get(node_id)
        bold_lines = [
            "".join(t.itertext()) for t in lines if t.get("font-weight") == "700"
        ]
        assert bold_lines == ([expected_title] if expected_title else []), node_id
        assert all(
            t.get("font-weight") == "500"
            for t in lines
            if t.get("font-weight") != "700"
        ), node_id
        assert not any(
            t.get("font-weight") == "700" for t in card.iter(SVG + "tspan")
        ), node_id


def test_sinn_fixed_font_choices_improve_effective_a4_readability():
    """Nominally larger type must not become smaller when fitted on A4."""
    canvas = json.loads(FIXTURE.read_bytes())
    previous = 0.0
    for size in (12, 14, 16, 18, 20, 24):
        canvas["schauwerk"] = {"fontSize": size}
        root = _render(canvas)
        # No protruding routes in this fixture. Approximate the compact
        # download bounds (24 per side) instead of measuring the viewport.
        boxes = [_box(g) for g in root.iter(SVG + "g") if g.get("data-canvas-type")]
        width = max(x + w for x, y, w, h in boxes) - min(x for x, y, w, h in boxes) + 48
        height = max(y + h for x, y, w, h in boxes) - min(y for x, y, w, h in boxes) + 48
        assert width > height
        effective = size * min(287 / width, 200 / height) * 72 / 25.4
        assert effective > previous, (size, effective, previous)
        previous = effective


def test_sinn_auto_layout_is_compact_landscape():
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == DIGEST
    canvas = json.loads(raw)
    root = _render(canvas)
    cards = _cards(root)
    boxes = [_box(item) for item in cards.values()]
    groups = [n for n in canvas["nodes"] if n["type"] == "group"]
    all_boxes = [
        _box(item) for item in root.iter(SVG + "g")
        if item.get("data-canvas-type") in ("text", "group")
    ]
    width = max(x + w for x, y, w, h in all_boxes) - min(x for x, y, w, h in all_boxes)
    height = max(y + h for x, y, w, h in all_boxes) - min(y for x, y, w, h in all_boxes)
    assert width > height
    assert width * height < 1875 * 1888
    assert max(_box(cards[n["id"]])[3] for n in canvas["nodes"]
               if n["type"] == "text" and n["height"] == 144) < 200
    for group in root.iter(SVG + "g"):
        if group.get("data-canvas-type") == "group":
            assert all(t.get("font-weight") == "700" for t in group.findall(SVG + "text"))
    assert not any(_overlap(a, b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
    assert len(groups) == 5


@pytest.mark.parametrize("size", ["auto", 12, 14, 16, 18, 20, 24])
def test_manual_mode_preserves_source_geometry_even_when_font_cannot_fit(size):
    canvas = json.loads(FIXTURE.read_bytes())
    canvas["schauwerk"] = {"fontSize": size, "layoutMode": "manual"}
    root = _render(canvas)
    cards = _cards(root)
    assert root.get("data-canvas-geometry") is None
    for node in canvas["nodes"]:
        if node["type"] == "text":
            assert _box(cards[node["id"]]) == tuple(
                node[key] for key in ("x", "y", "width", "height")
            )


def test_explicit_semantics_survive_wrapping_and_inline_emphasis():
    source = {
        "nodes": [{
            "id": "text", "type": "text", "x": 0, "y": 0,
            "width": 200, "height": 450,
            "text": "Unmarkierter Text ist keine Überschrift.\n"
                    "# Eine ausdrücklich ausgezeichnete lange Überschrift\n"
                    "Normal **stark** normal\n"
                    "\x60**code**\x60",
        }],
        "edges": [], "schauwerk": {"fontSize": 16, "layoutMode": "manual"},
    }
    texts = _cards(_render(source))["text"].findall(SVG + "text")
    assert texts[0].get("font-weight") == "500"
    heading = " ".join("".join(t.itertext()) for t in texts if t.get("font-weight") == "700")
    assert heading == "Eine ausdrücklich ausgezeichnete lange Überschrift"
    strong = [span.text.strip() for t in texts for span in t.findall(SVG + "tspan")
              if span.get("font-weight") == "700"]
    assert strong == ["stark"]
    assert any("**code**" in "".join(t.itertext()) for t in texts)


@pytest.mark.parametrize(("source", "expected_strong"), [
    ("Wahrnehmung\nWas ist bedeutsam?", ["Wahrnehmung"]),
    ("SINN\n\nWas ist bedeutsam?", ["SINN"]),
    ("Endlichkeit\r\nBegrenzte Zeit, Verlust und Zufall.", ["Endlichkeit"]),
    ("\n\n  \nVerstehen\nWas ist bedeutsam?", ["Verstehen"]),
    ("Zentrale Begriffe\n\nEine eigenständige Erläuterung folgt.", ["Zentrale Begriffe"]),
    ("Dimensionen des Verstehens\n- Wahrnehmung\n- Deutung", ["Dimensionen des Verstehens"]),
    ("Dimensionen des Verstehens\n1. Wahrnehmung\n2. Deutung", ["Dimensionen des Verstehens"]),
    ("Dimensionen des Verstehens\n• Wahrnehmung\n• Deutung", ["Dimensionen des Verstehens"]),
    ("Wahrnehmung\n- Kohärenz\n- Deutung", ["Wahrnehmung"]),
    ("Wahrnehmung\nEin **wichtiges** Beispiel.", ["Wahrnehmung", "wichtiges"]),
    ("Wahrnehmung\nWas ist **bedeutsam?**", ["Wahrnehmung", "bedeutsam?"]),
    ("Wahrnehmung\n**Was** ist bedeutsam?", ["Wahrnehmung", "Was"]),
    ("Wahrnehmung\nWas ist\n**bedeutsam?**", ["Wahrnehmung", "bedeutsam?"]),
    ("Wahrnehmung\nWas ist [bedeutsam?](https://example.test)", ["Wahrnehmung"]),
    ("Wahrnehmung\n# Ein neuer Absatz?", ["Ein neuer Absatz?"]),
    ("Wahrnehmung\nWas ist\n# bedeutsam?", ["bedeutsam?"]),
    ("# Eine ausdrücklich markierte Überschrift\nText.",
     ["Eine ausdrücklich markierte Überschrift"]),
    ("**Titel**\nEin Text.", ["Titel"]),
    ("Nur **dieser Teil**\nEin Text.", ["dieser Teil"]),
    ("Sinn ist nicht bloß Nutzen, Erfolg oder Glück.", []),
    ("Sinn ist nicht bloß\nNutzen, Erfolg oder Glück.", []),
    ("Sinn\nist nicht bloß Nutzen.", []),
    ("Heute gehe ich einkaufen\n\nMorgen habe ich Zeit.", []),
    ("Eine Aussage.\nEine zweite Aussage.", []),
    ("Wahrnehmung\nKohärenz\nDeutung", []),
    ("Wahrnehmung\nKohärenz und Deutung\nZiele und Werte", []),
    ("Wahrnehmung\nWas ist\nbedeutsam?", ["Wahrnehmung"]),
    ("Wahrnehmung\nKohärenz und Deutung\n\nEine Aussage.", []),
    ("Wahrnehmung\n    - Code", []),
    ("Wahrnehmung", []),
    ("- Wahrnehmung\n- Kohärenz", []),
    ("* Wahrnehmung\n* Kohärenz", []),
    ("+ Wahrnehmung\n+ Kohärenz", []),
    ("1. Wahrnehmung\n2. Kohärenz", []),
    ("1) Wahrnehmung\n2) Kohärenz", []),
    ("a) Wahrnehmung\nb) Kohärenz", []),
    ("• Wahrnehmung\n• Kohärenz", []),
    ("– Wahrnehmung\n– Kohärenz", []),
    ("- [ ] Wahrnehmung\n- [x] Kohärenz", []),
    ("- **Wahrnehmung**\n- Kohärenz", ["Wahrnehmung"]),
    ("> Wahrnehmung\nEin Zitat.", []),
    ("    Wahrnehmung\n    Ein Codeblock.", []),
    ("\x60Wahrnehmung\x60\nEin Beispiel.", []),
    ("[Wahrnehmung](https://example.test)\nEin Beispiel.", []),
    ("\\# Wahrnehmung\nEin Beispiel.", []),
])
def test_legacy_heading_inference_respects_original_source_structure(source, expected_strong):
    plain, ranges = _canvas_markdown_projection(source)
    assert [plain[start:end] for start, end in ranges] == expected_strong


def test_inferred_heading_wraps_as_heading_but_list_items_remain_normal():
    source = {
        "nodes": [{
            "id": "text", "type": "text", "x": 0, "y": 0,
            "width": 200, "height": 450,
            "text": "Dimensionen des Verstehens\n- Wahrnehmung\n- Kohärenz",
        }],
        "edges": [], "schauwerk": {"fontSize": 16, "layoutMode": "manual"},
    }
    texts = _cards(_render(source))["text"].findall(SVG + "text")
    heading = " ".join("".join(t.itertext()) for t in texts if t.get("font-weight") == "700")
    normal = " ".join("".join(t.itertext()) for t in texts if t.get("font-weight") == "500")
    assert heading == "Dimensionen des Verstehens"
    assert normal == "- Wahrnehmung - Kohärenz"
    assert len([t for t in texts if t.get("font-weight") == "700"]) > 1


@pytest.mark.parametrize("size", ["auto", 12, 14, 16, 18, 20, 24])
def test_sinn_single_card_preserves_full_prose_or_marks_fixed_geometry(size):
    nodes = json.loads(FIXTURE.read_bytes())["nodes"]
    node = next(n for n in nodes if n["id"] == "db037f73b7296922")
    node.update(width=140, height=60)
    canvas = {"nodes": [node], "edges": [], "schauwerk": {"fontSize": size}}
    card = _cards(_render(canvas))[node["id"]]
    assert not card.get("data-text-truncated")
    actual = "".join(t.text or "" for t in card.findall(SVG + "text"))
    assert "".join(actual.split()) == "".join(node["text"].split())
    canvas["schauwerk"]["layoutMode"] = "manual"
    fixed = _cards(_render(canvas))[node["id"]]
    assert _box(fixed) == (node["x"], node["y"], 140, 60)
    assert fixed.get("data-text-truncated") == "true"


def test_short_latin_line_balance_is_weight_aware_and_bounded():
    def wrap(value, width, bold=False):
        return _canvas_balanced_wrap(value, size=24, max_width=width, bold=bold)

    assert wrap("Was lässt etwas verständlich, bedeutsam oder lebenswert werden?", 390) == [
        "Was lässt etwas", "verständlich, bedeutsam", "oder lebenswert werden?",
    ]
    assert wrap("Welt Welt", 125) == ["Welt Welt"]
    assert wrap("Welt Welt", 125, True) == ["Welt", "Welt"]
    for value in ("A\u0308 B", "a\u00a0b", "אב", "😀", "W" * 100, ("a " * 28) + "b"):
        assert wrap(value, 300) is None


def test_sinn_a4_overview_fits_the_default_print_target():
    canvas = json.loads(FIXTURE.read_bytes())
    for pref in ("auto", 24):
        canvas["schauwerk"] = {"fontSize": pref}
        root = _render(canvas)
        boxes = [_box(g) for g in root.iter(SVG + "g") if g.get("data-canvas-type")]
        w = max(x + w for x, y, w, h in boxes) - min(x for x, y, w, h in boxes)
        h = max(y + h for x, y, w, h in boxes) - min(y for x, y, w, h in boxes)
        # 5 mm margins, print tolerance and conservative rounding at both edges.
        minimum = min(int(t.get("font-size")) for t in root.iter(SVG + "text"))
        assert minimum * min(287 / (w + 50), 199.5 / (h + 50)) * 72 / 25.4 >= 9
        cards = _cards(root)
        for n in canvas["nodes"]:
            if n["type"] == "text":
                lines = ["".join(t.itertext()) for t in cards[n["id"]].findall(SVG + "text")]
                assert " ".join(lines).split() == n["text"].split()
