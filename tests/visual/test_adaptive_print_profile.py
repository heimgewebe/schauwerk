"""Opt-in adaptive print geometry; semantic source bytes stay unchanged."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from schauwerk.visual.native_diagram import (
    AdaptivePreviewUnavailable,
    AdaptivePrintProfile,
    _adaptive_graph_ranks,
    render_adaptive_knowledge_map,
    render_adaptive_semantic_print,
)
from schauwerk.visual.representation import RepresentationError

FIXTURE = (
    Path(__file__).resolve().parents[2] / "docs/operators/fixtures/golden/system-landscape-v1.json"
)
SVG = "{http://www.w3.org/2000/svg}"


def _model(*, grouped: bool = False):
    model = json.loads(FIXTURE.read_text(encoding="utf-8"))
    if not grouped:
        model.update(
            title="Wissenskarte für Druck",
            purpose="Zusammenhänge klar darstellen",
            groups=[],
            nodes=[
                {"id": f"n{i}", "label": f"Begriff {i}", "kind": "concept",
                 "summary": "Eine kurze Erklärung mit mehreren Wörtern."}
                for i in range(8)
            ],
            edges=[
                {"id": "e", "from": "n0", "to": "n7", "kind": "association",
                 "label": "beeinflusst das Ergebnis"},
            ],
        )
    return model


def _source_items(root):
    return {
        item.get("data-source-id"): item
        for item in root.iter()
        if item.get("data-source-kind") in ("node", "group", "edge")
    }


def _text(element):
    return " ".join(span.text or "" for span in element.findall(SVG + "tspan"))


def _dimensions(root):
    return int(root.get("width")), int(root.get("height"))


@pytest.mark.parametrize("kwargs", [
    {"font_size": True}, {"font_size": 13}, {"font_size": 72},
    {"paper_size": "Letter"}, {"orientation": "diagonal"},
    {"margin_mm": -5}, {"margin_mm": False},
])
def test_print_profile_rejects_invalid_values(kwargs):
    with pytest.raises(RepresentationError):
        AdaptivePrintProfile(**kwargs)


def test_auto_print_profile_uses_effective_size_and_preserves_source():
    from schauwerk.visual.native_viewer import parse_print_profile, print_profile_key

    model = _model()
    profile = parse_print_profile("A4,landscape,5,auto")
    assert print_profile_key(profile) == "A4,landscape,5,auto"

    def minimum_mm(item):
        return min(
            float(text.get("font-size")) for text in item.iter(SVG + "text")
            if text.get("font-size") and "".join(text.itertext()).strip()
        ) * profile.fit_scale(*_dimensions(item))

    manual_roots = []
    for size in (12, 14, 16, 18, 20, 24):
        try:
            manual_roots.append(ET.fromstring(render_adaptive_semantic_print(
                model, print_profile=AdaptivePrintProfile(size, "A4", "landscape", 5),
            )))
        except AdaptivePreviewUnavailable:
            continue
    root = ET.fromstring(render_adaptive_semantic_print(model, print_profile=profile))
    assert manual_roots
    assert root.get("data-print-font-mode") == "auto"
    assert root.get("data-print-font-search-complete") == "true"
    assert minimum_mm(root) >= max(map(minimum_mm, manual_roots))
    assert root.get("data-input-digest") == manual_roots[0].get("data-input-digest")
    assert set(_source_items(root)) == set(_source_items(manual_roots[0]))
    for node in model["nodes"]:
        texts = _source_items(root)[node["id"]].findall(SVG + "text")
        assert _text(texts[0]) == node["label"]
        assert _text(texts[1]) == node["summary"]
    with pytest.raises(AdaptivePreviewUnavailable):
        render_adaptive_semantic_print(model, print_profile=profile, time_budget_seconds=0)


def test_auto_print_prunes_and_certifies_compact_geometry(monkeypatch):
    from schauwerk.visual import native_diagram

    model = _model(grouped=True)
    profile = AdaptivePrintProfile("auto", "A4", "auto", 5)
    manual = render_adaptive_semantic_print(
        model, print_profile=AdaptivePrintProfile(24, "A4", "auto", 5),
    )
    original = native_diagram._build_adaptive_candidate
    full_renderings = []

    def observe(*args, **kwargs):
        if not kwargs.get("estimate_only"):
            full_renderings.append(kwargs.get("compact_corridors", False))
        return original(*args, **kwargs)

    monkeypatch.setattr(native_diagram, "_build_adaptive_candidate", observe)
    automatic = render_adaptive_semantic_print(model, print_profile=profile)
    root = ET.fromstring(automatic)
    baseline = ET.fromstring(manual)
    assert root.get("data-print-corridors") == "compact"
    assert root.get("data-print-font-search-complete") == "true"
    assert root.get("data-input-digest") == baseline.get("data-input-digest")
    assert set(_source_items(root)) == set(_source_items(baseline))
    assert native_diagram._adaptive_print_score(automatic, profile)[0] > (
        native_diagram._adaptive_print_score(manual, profile)[0]
    )
    # Verify a structural reduction in expensive certification rather than
    # timing a shared CI runner.
    assert full_renderings == [False, True]

    def reject_compact(*args, **kwargs):
        if kwargs.get("compact_corridors") and not kwargs.get("estimate_only"):
            raise AdaptivePreviewUnavailable("test: compact relation certificate failed")
        return original(*args, **kwargs)

    monkeypatch.setattr(native_diagram, "_build_adaptive_candidate", reject_compact)
    fallback = ET.fromstring(render_adaptive_semantic_print(model, print_profile=profile))
    assert fallback.get("data-print-corridors") is None
    assert _dimensions(fallback) == _dimensions(baseline)
    assert set(_source_items(fallback)) == set(_source_items(baseline))


def test_print_profile_ranks_complete_page_by_physical_scale():
    model = _model()
    portrait = AdaptivePrintProfile(16, "A4", "portrait", 5)
    landscape = AdaptivePrintProfile(16, "A4", "landscape", 5)
    tall = ET.fromstring(render_adaptive_knowledge_map(model, print_profile=portrait))
    wide = ET.fromstring(render_adaptive_knowledge_map(model, print_profile=landscape))
    assert _dimensions(tall) != _dimensions(wide)
    assert portrait.fit_scale(*_dimensions(tall)) >= portrait.fit_scale(*_dimensions(wide))
    assert landscape.fit_scale(*_dimensions(wide)) >= landscape.fit_scale(*_dimensions(tall))
    assert tall.get("data-input-digest") == wide.get("data-input-digest")
    assert set(_source_items(tall)) == set(_source_items(wide))
    assert not tall.findall(".//" + SVG + "g[@data-source-kind='group']")
    assert (
        AdaptivePrintProfile(16, "A3", "portrait", 5).fit_scale(*_dimensions(tall))
        > portrait.fit_scale(*_dimensions(tall))
    )
    assert (
        AdaptivePrintProfile(16, "A4", "portrait", 0).fit_scale(*_dimensions(tall))
        > portrait.fit_scale(*_dimensions(tall))
    )


@pytest.mark.parametrize("grouped", [False, True])
def test_print_font_size_reflows_complete_visible_text(grouped):
    model = _model(grouped=grouped)
    source = json.dumps(model, sort_keys=True)
    roots = []
    for size in (12, 24):
        profile = AdaptivePrintProfile(size, "A4", "landscape", 5)
        svg = render_adaptive_knowledge_map(model, print_profile=profile)
        root = ET.fromstring(svg)
        roots.append(root)
        assert root.get("data-print-font-size") == str(size)
        items = _source_items(root)
        for node in model["nodes"]:
            texts = items[node["id"]].findall(SVG + "text")
            assert int(texts[0].get("font-size")) == size + 4
            assert _text(texts[0]) == node["label"]
            if node.get("summary"):
                assert int(texts[1].get("font-size")) == size
                assert _text(texts[1]) == node["summary"]
        for edge in model["edges"]:
            text = items[edge["id"]].find(SVG + "text")
            assert int(text.get("font-size")) == size - 1
            assert _text(text) == edge["label"]
        for group in model["groups"]:
            text = items[group["id"]].find(SVG + "text")
            assert _text(text) == group["label"]
        assert svg == render_adaptive_knowledge_map(model, print_profile=profile)
    assert _dimensions(roots[0]) != _dimensions(roots[1])
    assert roots[0].get("data-input-digest") == roots[1].get("data-input-digest")
    assert json.dumps(model, sort_keys=True) == source


def test_grouped_print_profile_improves_physical_font_with_complete_routes():
    model = _model(grouped=True)
    portrait = AdaptivePrintProfile(16, "A4", "portrait", 5)
    landscape = AdaptivePrintProfile(16, "A4", "landscape", 5)
    tall = ET.fromstring(render_adaptive_knowledge_map(model, print_profile=portrait))
    wide = ET.fromstring(render_adaptive_knowledge_map(model, print_profile=landscape))
    # Compare actual certified layouts at identical intrinsic size.
    assert portrait.fit_scale(*_dimensions(tall)) > portrait.fit_scale(*_dimensions(wide))
    assert landscape.fit_scale(*_dimensions(wide)) >= landscape.fit_scale(*_dimensions(tall))
    assert tall.get("data-input-digest") == wide.get("data-input-digest")
    items = _source_items(tall)
    assert set(items) == set(_source_items(wide))
    assert set(items) == {
        item["id"] for kind in ("groups", "nodes", "edges") for item in model[kind]
    }

    def bounds(item):
        rect = item.find(SVG + "rect")
        return tuple(float(rect.get(k)) for k in ("x", "y", "width", "height"))

    group_boxes = {g["id"]: bounds(items[g["id"]]) for g in model["groups"]}
    assert len({box[1] for box in group_boxes.values()}) > 1
    for node in model["nodes"]:
        if node.get("group"):
            gx, gy, gw, gh = group_boxes[node["group"]]
            x, y, w, h = bounds(items[node["id"]])
            assert gx <= x and gy <= y and x + w <= gx + gw and y + h <= gy + gh
    for edge in model["edges"]:
        item = items[edge["id"]]
        assert item.find(SVG + "path").get("d")
        assert item.get("data-route") == "adaptive-label-waypoint"
        assert _text(item.find(SVG + "text")) == edge["label"]
    assert tall.get("data-print-orientation") == "portrait"


def test_print_profile_does_not_silently_truncate_or_fallback():
    model = _model()
    model["nodes"][0]["label"] = "W" * 100
    with pytest.raises(AdaptivePreviewUnavailable, match="text exceeds bounded card plan"):
        render_adaptive_knowledge_map(model, print_profile=AdaptivePrintProfile(24))


def _intent_model(intent):
    if intent in {"process", "narrative"}:
        filename = "decision-flow-v1.json" if intent == "process" else "narrative-journey-v1.json"
        return json.loads((FIXTURE.parent / filename).read_text(encoding="utf-8"))
    model = _model()
    labels = {
        "sequence": ["Anfrage senden", "Antwort prüfen", "Auftrag bestätigen", "Beleg empfangen"],
        "timeline": [
            "Januar · Vorbereitung", "März · Pilot", "Juni · Auswertung", "Dezember · Bilanz",
        ],
        "state": ["Bereit", "Läuft", "Pausiert", "Abgeschlossen"],
    }[intent]
    model.update(
        title={
            "sequence": "Nachrichtenfolge", "timeline": "Jahresverlauf", "state": "Zustandswechsel",
        }[intent],
        purpose="Eine vollständige Darstellung der benannten Beziehungen.",
        intent=intent, groups=[],
        nodes=[
            {"id": f"n{i}", "label": label, "kind": "concept",
             "summary": "Dieser Schritt oder Zustand besitzt eine eigene Bedeutung."}
            for i, label in enumerate(labels)
        ],
        edges=[
            {"id": f"e{i}", "from": f"n{i}", "to": f"n{i+1}",
             "kind": "flow", "label": f"Übergang {i+1}"}
            for i in range(len(labels)-1)
        ],
    )
    if intent == "state":
        model["edges"].extend([
            {"id": "resume", "from": "n2", "to": "n1", "kind": "feedback", "label": "fortsetzen"},
            {"id": "repeat", "from": "n1", "to": "n1", "kind": "flow", "label": "erneut prüfen"},
        ])
    return model


def test_disjoint_rank_groups_can_fold_vertically_for_readable_a4():
    model = _intent_model("process")
    profile = AdaptivePrintProfile(24, "A4", "landscape", 5)
    root = ET.fromstring(render_adaptive_semantic_print(model, print_profile=profile))
    width, height = _dimensions(root)
    # The original horizontal group wrap reached only 7.95pt on this fixture.
    # Require the improvement, rather than a particular strategy name.
    assert 24 * profile.fit_scale(width, height) * 72 / 25.4 >= 9.7
    items = _source_items(root)
    assert set(items) == {
        item["id"] for kind in ("groups", "nodes", "edges") for item in model[kind]
    }
    ranks = _adaptive_graph_ranks(model)
    groups = sorted(
        model["groups"],
        key=lambda group: min(
            ranks[node["id"]] for node in model["nodes"] if node.get("group") == group["id"]
        ),
    )
    assert [group["id"] for group in groups] == [
        group["id"] for group in sorted(
            groups,
            key=lambda group: (_bounds(items[group["id"]])[1], _bounds(items[group["id"]])[0]),
        )
    ]


def _bounds(item):
    rect = item.find(SVG + "rect")
    return tuple(float(rect.get(k)) for k in ("x", "y", "width", "height"))


@pytest.mark.parametrize("intent", ["process", "sequence", "state", "timeline", "narrative"])
def test_semantic_intent_profiles_keep_every_source_item_and_route(intent):
    model = _intent_model(intent)
    source = json.dumps(model, sort_keys=True)
    roots = []
    for orientation in ("portrait", "landscape"):
        profile = AdaptivePrintProfile(24, "A4", orientation, 5)
        svg = render_adaptive_semantic_print(model, print_profile=profile)
        root = ET.fromstring(svg)
        roots.append(root)
        assert root.get("data-intent") == intent
        assert root.get("data-print-orientation") == orientation
        assert root.get("data-print-strategy").startswith(
            "rank-" if intent in {"process", "state"} else "ordered-"
        )
        items = _source_items(root)
        assert set(items) == {
            item["id"] for kind in ("groups", "nodes", "edges") for item in model[kind]
        }
        w, h = _dimensions(root)
        for node in model["nodes"]:
            item = items[node["id"]]
            x, y, nw, nh = _bounds(item)
            assert x >= 0 and y >= 0 and x+nw <= w and y+nh <= h
            texts = item.findall(SVG + "text")
            assert _text(texts[0]) == node["label"]
            assert _text(texts[1]) == node["summary"]
            assert texts[0].get("font-size") == "28"
            assert texts[1].get("font-size") == "24"
            assert len(texts) == 3 and texts[2].get("font-size") == "21"
            assert _text(texts[2]) == {
                "human": "MENSCH", "system": "SYSTEM", "service": "DIENST",
                "store": "SPEICHER", "decision": "ENTSCHEIDUNG", "risk": "RISIKO",
                "action": "HANDLUNG", "evidence": "EVIDENZ", "concept": "KONZEPT",
            }[node["kind"]]
            if node.get("group"):
                gx, gy, gw, gh = _bounds(items[node["group"]])
                assert gx <= x and gy <= y and x+nw <= gx+gw and y+nh <= gy+gh
        for edge in model["edges"]:
            item = items[edge["id"]]
            assert item.get("data-route") == "adaptive-label-waypoint"
            assert _text(item.find(SVG + "text")) == edge["label"]
            assert item.find(SVG + "path").get("d")
            for point in item.get("data-route-points").split(";"):
                x, y = map(float, point.split(","))
                assert 0 <= x <= w and 0 <= y <= h
        assert svg == render_adaptive_semantic_print(model, print_profile=profile)
    assert roots[0].get("data-input-digest") == roots[1].get("data-input-digest")
    assert json.dumps(model, sort_keys=True) == source


@pytest.mark.parametrize("intent", ["sequence", "timeline", "narrative"])
def test_ordered_print_preserves_reading_order_within_group(intent):
    model = _intent_model(intent)
    # Unequal text heights must not reorder the row. The center of every
    # row is shared (up to integer rounding).
    model["nodes"][0]["summary"] += " Eine weitere erklärende Aussage."
    root = ET.fromstring(render_adaptive_semantic_print(
        model, print_profile=AdaptivePrintProfile(24, "A4", "landscape", 5),
    ))
    items = _source_items(root)
    for group_id in {node.get("group") for node in model["nodes"]}:
        ids = [node["id"] for node in model["nodes"] if node.get("group") == group_id]

        def center(node_id):
            x, y, w, h = _bounds(items[node_id])
            return x+w/2, y+h/2

        for first, second in zip(ids, ids[1:]):
            x1, y1 = center(first)
            x2, y2 = center(second)
            assert y2 > y1 + 1 or (abs(y2-y1) <= 1 and x2 > x1)


def test_process_rank_respects_branches_instead_of_input_order():
    model = _intent_model("process")
    model["groups"] = []
    model["nodes"] = [{**node, "group": None} for node in reversed(model["nodes"])]
    root = ET.fromstring(render_adaptive_semantic_print(
        model, print_profile=AdaptivePrintProfile(16, "A4", "landscape", 5),
    ))
    items = _source_items(root)
    axis = 0 if root.get("data-print-strategy") == "rank-horizontal" else 1

    def position(node_id):
        x, y, w, h = _bounds(items[node_id])
        return (x+w/2, y+h/2)[axis]

    for edge in model["edges"]:
        if edge["kind"] != "feedback":
            assert position(edge["from"]) < position(edge["to"])
    assert abs(position("request")-position("live_state")) <= 1


@pytest.mark.parametrize("intent", ["process", "state"])
@pytest.mark.parametrize("orientation", ["portrait", "landscape"])
def test_grouped_graph_preserves_global_rank_axis(intent, orientation):
    model = _intent_model("sequence")
    model["intent"] = intent
    model["groups"] = [{"id": "g1", "label": "Phase A"}, {"id": "g2", "label": "Phase B"}]
    for i, node in enumerate(model["nodes"]):
        node["group"] = "g1" if i < 2 else "g2"
    if intent == "state":
        model["edges"].append({
            "id": "back", "from": "n2", "to": "n1", "kind": "feedback", "label": "zurück",
        })
    root = ET.fromstring(render_adaptive_semantic_print(
        model, print_profile=AdaptivePrintProfile(16, "A4", orientation, 5),
    ))
    items = _source_items(root)
    strategy = root.get("data-print-strategy")
    assert strategy in ("rank-horizontal", "rank-vertical")
    axis = 0 if strategy == "rank-horizontal" else 1
    ranks = _adaptive_graph_ranks(model)

    def center(node_id):
        x, y, w, h = _bounds(items[node_id])
        return (x + w/2, y + h/2)[axis]

    for a, ra in ranks.items():
        for b, rb in ranks.items():
            if ra == rb:
                assert abs(center(a) - center(b)) <= 1
            elif ra < rb:
                assert center(a) < center(b)
    for node in model["nodes"]:
        assert int(items[node["id"]].get("data-print-rank")) == ranks[node["id"]]
        gx, gy, gw, gh = _bounds(items[node["group"]])
        x, y, w, h = _bounds(items[node["id"]])
        assert gx <= x and gy <= y and x+w <= gx+gw and y+h <= gy+gh


@pytest.mark.parametrize("shape,count", [("chain", 16), ("isolated", 16), ("cycle", 12)])
@pytest.mark.parametrize("orientation", ["portrait", "landscape"])
def test_large_rank_graph_wraps_to_readable_paper(shape, count, orientation):
    model = _intent_model("sequence")
    model.update(intent="process" if shape == "chain" else "state", groups=[])
    model["nodes"] = [
        {"id": f"n{i}", "label": f"Zustand {i+1}", "kind": "action",
         "summary": "Kurzer fachlicher Inhalt."}
        for i in range(count)
    ]
    model["edges"] = [
        {"id": f"e{i}", "from": f"n{i}", "to": f"n{(i+1)%count}",
         "label": "weiter", "kind": "flow"}
        for i in range(count if shape == "cycle" else count-1 if shape == "chain" else 0)
    ]
    profile = AdaptivePrintProfile(24, "A4", orientation, 5)
    root = ET.fromstring(render_adaptive_semantic_print(model, print_profile=profile))
    items = _source_items(root)
    assert root.get("data-print-strategy").startswith("rank-wrap-")
    assert profile.fit_scale(*_dimensions(root)) * 24 * 72 / 25.4 >= 8
    assert set(items) == {i["id"] for kind in ("nodes", "edges") for i in model[kind]}
    ranks = _adaptive_graph_ranks(model)
    for node in model["nodes"]:
        assert int(items[node["id"]].get("data-print-rank")) == ranks[node["id"]]
    if shape == "chain":
        for i in range(count-1):
            x1, y1, w1, h1 = _bounds(items[f"n{i}"])
            x2, y2, w2, h2 = _bounds(items[f"n{i+1}"])
            assert y2+h2/2 > y1+h1/2+1 or (
                abs(y2+h2/2-y1-h1/2) <= 1 and x2+w2/2 > x1+w1/2
            )


def test_state_cycles_share_rank_and_all_transitions_survive():
    model = _intent_model("state")
    ranks = _adaptive_graph_ranks(model)
    assert ranks["n0"] < ranks["n1"] == ranks["n2"] < ranks["n3"]
    svg = render_adaptive_semantic_print(model, print_profile=AdaptivePrintProfile(16))
    assert "native-edge-resume" in svg and "native-edge-repeat" in svg


def test_unsupported_print_intent_and_budget_fail_explicitly():
    model = _intent_model("process")
    model["intent"] = "architecture"
    with pytest.raises(AdaptivePreviewUnavailable, match="unsupported intent"):
        render_adaptive_semantic_print(model, print_profile=AdaptivePrintProfile())
    model["intent"] = "process"
    with pytest.raises(AdaptivePreviewUnavailable, match="budget"):
        render_adaptive_semantic_print(
            model, print_profile=AdaptivePrintProfile(), time_budget_seconds=0,
        )
    with pytest.raises(AdaptivePreviewUnavailable, match="requires knowledge_map"):
        render_adaptive_knowledge_map(model)


def test_print_profile_real_browser_text_and_boxes(tmp_path):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            pytest.fail("Chrome required for adaptive print geometry")
        pytest.skip("Chrome unavailable")
    pages = []
    cases = [
        (f"knowledge-{grouped}", _model(grouped=grouped), orientation, size)
        for grouped, orientation in ((False, "landscape"), (True, "landscape"), (True, "portrait"))
        for size in (12, 24)
    ]
    cases.extend((intent, _intent_model(intent), "portrait", 24)
                 for intent in ("process", "sequence", "timeline", "state", "narrative"))
    for name, model, orientation, size in cases:
        svg = render_adaptive_semantic_print(
            model, print_profile=AdaptivePrintProfile(size, "A4", orientation, 5),
        )
        # SVG IDs are local to the individual documents, not duplicated
        # in one shared DOM where clip/marker URL lookup could alias.
        page = tmp_path / f"diagram-{name}-{orientation}-{size}.html"
        page.write_text("<html><body>" + svg + """
<script>
const svg=document.querySelector("svg"), view=svg.viewBox.baseVal;
const boxes=[], groupBoxes=[], issues=[];
const inside=(a,b)=>a.x>=b.x-.2 && a.y>=b.y-.2 &&
  a.x+a.width<=b.x+b.width+.2 && a.y+a.height<=b.y+b.height+.2;
const itemSelector = ['[data-source-kind="node"]', '[data-source-kind="edge"]',
  '[data-source-kind="group"]'].join(",");
for(const g of svg.querySelectorAll(itemSelector)){
  const box=g.querySelector(":scope > rect").getBBox();
  if(!inside(box,view)) issues.push(g.dataset.sourceId+" outside");
  for(const t of g.querySelectorAll(":scope > text"))
    if(!inside(t.getBBox(),box)) issues.push(g.dataset.sourceId+" text outside");
  if(g.dataset.sourceKind==="group"){
    for(const [id,b] of groupBoxes)
      if(Math.min(box.x+box.width,b.x+b.width)-Math.max(box.x,b.x)>2 &&
         Math.min(box.y+box.height,b.y+b.height)-Math.max(box.y,b.y)>2)
        issues.push(g.dataset.sourceId+" overlaps group "+id);
    groupBoxes.push([g.dataset.sourceId,box]);
    continue;
  }
  for(const [id,b] of boxes)
    if(Math.min(box.x+box.width,b.x+b.width)-Math.max(box.x,b.x)>2 &&
       Math.min(box.y+box.height,b.y+b.height)-Math.max(box.y,b.y)>2)
      issues.push(g.dataset.sourceId+" overlaps "+id);
  boxes.push([g.dataset.sourceId,box]);
}
for(const t of svg.querySelectorAll(":scope > text"))
  if(!inside(t.getBBox(),view))issues.push("heading outside");
document.documentElement.dataset.printAudit=issues.length ? issues.join("; ") : "pass";
</script></body></html>""", encoding="utf-8")
        pages.append(page)
    for i, page in enumerate(pages):
        proc = subprocess.run(
            [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--disable-dev-shm-usage", "--disable-background-networking",
             f"--user-data-dir={tmp_path / f'chrome-{i}'}", "--dump-dom", page.as_uri()],
            capture_output=True, text=True, timeout=90,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        assert 'data-print-audit="pass"' in proc.stdout, proc.stdout[:3000]


@pytest.mark.parametrize("intent", ["knowledge_map", "process"])
def test_product_print_profile_switch_pdf_and_rejected_layout(tmp_path, intent):
    import sys

    from test_standalone_editor_single_workspace import _run_workspace_browser_probe

    from schauwerk.visual.standalone_editor import build_standalone_editor

    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("product browser probe runs on the Python 3.12 CI lane")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Chrome required for product print profile")
        pytest.skip("Chrome unavailable")
    output = tmp_path / "editor"
    build_standalone_editor(output)
    probe = r"""
const waitUntil = async (predicate, label) => {
  for (let i=0; i<1500; i++) {
    if (predicate()) return;
    await new Promise(resolve=>setTimeout(resolve,20));
  }
  throw Error(label + ": " + document.querySelector("#status")?.textContent);
};
const frame = () => document.querySelector("#editorFrame");
const svg = () => frame()?.contentDocument?.querySelector("svg[data-input-digest]");
const ready = () => svg() && !frame().inert && frame().contentDocument.readyState==="complete";
const assert = (ok, message) => {if(!ok) throw Error(message)};
try {
  document.querySelector("#sourceInput").value = JSON.stringify(SOURCE);
  document.querySelector("#openPasteButton").click();
  await waitUntil(ready, "standard layout");
  const original = svg().dataset.inputDigest;
  const oldUrl = frame().src;
  assert(!document.querySelector("#semanticPrintControls").hidden,"missing profile controls");
  const autoSelector = document.querySelector("#semanticPrintFont");
  assert(autoSelector.value==="auto","automatic size should be preselected");
  document.querySelector("#pdfOrientation").value="portrait";
  document.querySelector("#semanticPrintButton").click();
  await waitUntil(()=>ready() && svg().dataset.printFontMode==="auto","automatic print layout");
  const autoUrl = frame().src;
  assert(autoUrl!==oldUrl && svg().dataset.inputDigest===original,"automatic identity changed");
  assert(["12","14","16","18","20","24"].includes(svg().dataset.printFontSize),
    "automatic font not resolved");
  assert(document.querySelector("#semanticPrintState").textContent.includes("automatisch"),
    "automatic state missing");
  document.querySelector("#semanticPrintFont").value="24";
  document.querySelector("#pdfOrientation").value="portrait";
  document.querySelector("#semanticPrintButton").click();
  await waitUntil(()=>ready() && svg().dataset.printFontSize==="24","print layout");
  const printUrl = frame().src;
  assert(printUrl!==oldUrl && printUrl!==autoUrl,"render cache alias");
  assert(svg().dataset.inputDigest===original,"semantic digest changed");
  const firstTitle = svg().querySelector('[data-source-kind="node"] > text');
  assert(firstTitle.getAttribute("font-size")==="28","font unchanged");
  const profileState = document.querySelector("#semanticPrintState");
  assert(profileState.textContent.includes("A4 · Hochformat · 5 mm · Schrift 24"),
    "active profile missing");
  const orientation = document.querySelector("#pdfOrientation");
  orientation.value="landscape";
  orientation.dispatchEvent(new Event("change"));
  assert(profileState.textContent.includes("noch nicht angewendet"),"pending profile hidden");
  document.querySelector('[data-export="pdf"]').click();
  assert(document.querySelector("#status").textContent.includes("Druckoptionen geändert"),
    "stale PDF allowed");
  orientation.value="portrait";
  orientation.dispatchEvent(new Event("change"));
  let pdf;
  const create = URL.createObjectURL.bind(URL);
  URL.createObjectURL = (blob) => {
    if(blob.type==="application/pdf")pdf=blob;
    return create(blob);
  };
  document.querySelector('[data-export="pdf"]').click();
  await waitUntil(()=>pdf,"PDF not generated");
  assert((await pdf.text()).includes("/MediaBox [0 0 595.28 841.89]"),"wrong A4 orientation");
  const vectorDoc = document.implementation.createHTMLDocument("Adaptive vector print");
  const originalOpen = window.open;
  window.open = () => ({document: vectorDoc, closed: false, opener: window,
    focus() {}, print() {}});
  try {
    document.querySelector('[data-export="pdf-vector"]').click();
    await waitUntil(()=>vectorDoc.body.querySelector("svg"), "adaptive vector print");
    const printSvg = vectorDoc.body.querySelector("svg");
    assert(!printSvg.hasAttribute("data-input-digest"),"vector export must strip input digest");
    assert(svg().dataset.inputDigest===original,"vector print changed active source");
    const content = (root) => [...root.querySelectorAll("g[data-source-kind][data-source-id]")]
      .map(g=>[g.dataset.sourceKind,g.dataset.sourceId,
        [...g.querySelectorAll(":scope > text")].map(t=>t.textContent)]);
    assert(JSON.stringify(content(printSvg))===JSON.stringify(content(svg())),
      "vector print changed visible semantic content");
    assert(printSvg.dataset.intent===svg().dataset.intent,"vector print changed intent");
    assert(printSvg.querySelectorAll('[data-source-kind="node"]').length===
      svg().querySelectorAll('[data-source-kind="node"]').length,"vector print omitted cards");
    assert(!vectorDoc.querySelector(".print-text-appendix"),
      "complete adaptive text unexpectedly requires appendix");
    assert(frame().src===printUrl,"vector print replaced the active layout");
  } finally { window.open=originalOpen; }
  const fetchOriginal=window.fetch;
  window.fetch=(url,options)=>{
    if(options?.headers?.["X-Schauwerk-Print-Profile"])
      return Promise.resolve(new Response(JSON.stringify({error:"Testable rejected layout"}),{
        status:422,headers:{"Content-Type":"application/json"}}));
    return fetchOriginal(url,options);
  };
  document.querySelector("#semanticPrintFont").value="12";
  document.querySelector("#semanticPrintButton").click();
  await waitUntil(
    ()=>document.querySelector("#status").textContent.includes("Layout nicht geändert"),
    "layout rejection");
  window.fetch=fetchOriginal;
  assert(frame().src===printUrl && ready(),"rejected layout replaced active frame");
  assert(svg().dataset.inputDigest===original,"rejection changed source");
  assert(document.querySelector("#semanticPrintFont").value==="24","rejection left stale options");
  assert(!profileState.textContent.includes("noch nicht angewendet"),
    "rejection left pending layout");
  document.querySelector("#semanticStandardButton").click();
  await waitUntil(()=>ready() && !svg().dataset.printFontSize,"standard restored");
  assert(svg().dataset.inputDigest===original,"standard changed source");
  assert(profileState.textContent.includes("Standardlayout aktiv"),"standard state missing");
  document.documentElement.dataset.printProbe="pass";
} catch(error) {
  document.documentElement.dataset.printError=String(error);
  document.documentElement.dataset.printProbe="fail";
}
""".replace("SOURCE", json.dumps(
        _model() if intent == "knowledge_map" else _intent_model(intent), ensure_ascii=False,
    ))
    (output / "print-probe.js").write_text(probe, encoding="utf-8")
    index = output / "index.html"
    index.write_text(
        index.read_text(encoding="utf-8").replace(
            "</body>", '<script type="module" src="print-probe.js"></script></body>'
        ), encoding="utf-8",
    )
    _run_workspace_browser_probe(
        chrome, output, tmp_path, 1200, 900, "printProbe", "printError",
        timeout_seconds=100,
    )


def test_dense_paper_tiles_preserve_cards_labels_and_navigation(tmp_path):
    """The real OKJA graph must have complete labels at a common page scale."""
    import sys

    from test_standalone_editor_single_workspace import _run_workspace_browser_probe

    from schauwerk.visual.standalone_editor import build_standalone_editor

    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("product browser probe runs on the Python 3.12 CI lane")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Chrome required for dense print regression")
        pytest.skip("Chrome unavailable")
    source = json.loads(
        (Path(__file__).resolve().parents[2] / "tests/fixtures/okja-knowledge-map-v1.json")
        .read_text(encoding="utf-8")
    )
    assert (len(source["nodes"]), len(source["edges"])) == (26, 45)
    output = tmp_path / "editor"
    build_standalone_editor(output)
    probe = r"""
const waitUntil = async (predicate, label) => {
  for (let i=0; i<1800; i++) {
    if (predicate()) return;
    await new Promise(resolve=>setTimeout(resolve,25));
  }
  throw Error(label + ": " + document.querySelector("#status")?.textContent);
};
const frame = () => document.querySelector("#editorFrame");
const svg = () => frame()?.contentDocument?.querySelector("svg[data-input-digest]");
const ready = () => svg() && !frame().inert && frame().contentDocument.readyState==="complete";
const assert = (ok, message) => {if(!ok) throw Error(message)};
try {
  document.querySelector("#sourceInput").value = JSON.stringify(SOURCE);
  document.querySelector("#openPasteButton").click();
  await waitUntil(ready, "standard layout");
  document.querySelector("#semanticPrintFont").value="24";
  document.querySelector("#pdfOrientation").value="landscape";
  document.querySelector("#semanticPrintButton").click();
  await waitUntil(()=>ready() && svg().dataset.printFontSize==="24","print layout");
  const original=svg().dataset.inputDigest, originalUrl=frame().src;
  const draft=localStorage.getItem("schauwerk.native-schaubild.draft.v1");
  const printDoc=document.implementation.createHTMLDocument("Dense print");
  let printed=0;
  const originalOpen=window.open;
  window.open=()=>({document:printDoc,closed:false,opener:window,
    focus(){},print(){printed+=1}});
  try {
    document.querySelector('[data-export="pdf-vector"]').click();
    await waitUntil(()=>printDoc.body.querySelector("svg"),"print overview");
    const detail=[...printDoc.querySelectorAll("button")]
      .find(b=>/^A4-Lesefassung \(/.test(b.textContent));
    assert(detail,"detail option missing");
    assert(printed===0,"overview printed before selection");
    detail.click();
    await waitUntil(()=>printed===1,"detail print");
    const pages=[...printDoc.querySelectorAll(".print-tile-page")];
    assert(pages.length>1&&pages.length<=16,"invalid tile count");
    const views=pages.map((page,i)=>{
      const header=page.querySelector(".print-tile-caption");
      assert(header?.textContent.includes("Seite "+(i+1)+"/"+pages.length),
        "page number missing "+i);
      assert(header.textContent.includes("Zeile ")&&header.textContent.includes("Spalte ")
        &&header.textContent.includes("Anschluss:"),"page navigation missing");
      const tile=page.querySelector("svg");
      assert(tile&&!tile.querySelector("script, image, foreignObject"),"not passive vector");
      return tile.getAttribute("viewBox").split(/\s+/).map(Number);
    });
    assert(views.every(v=>Math.abs(v[2]-views[0][2])<.001
      &&Math.abs(v[3]-views[0][3])<.001),"inconsistent physical scale");
    const root=svg(), inverse=root.getScreenCTM().inverse();
    const points=element=>{
      const b=element.getBBox(),m=inverse.multiply(element.getScreenCTM());
      return [b.x,b.x+b.width].flatMap(x=>[b.y,b.y+b.height]
        .map(y=>[m.a*x+m.c*y+m.e,m.b*x+m.d*y+m.f]));
    };
    const contains=(v,p)=>p.every(([a,z])=>a>=v[0]-.001&&a<=v[0]+v[2]+.001
      &&z>=v[1]-.001&&z<=v[1]+v[3]+.001);
    const nodes=[...root.querySelectorAll('g[data-source-kind="node"]')];
    const labels=[...root.querySelectorAll('g[data-source-kind="edge"] > text')];
    assert(nodes.length===26&&labels.length===45,"unexpected source geometry");
    for(const node of nodes) {
      assert(views.some(v=>contains(v,points(node))),"split card "+node.dataset.sourceId);
    }
    for(const label of labels) {
      const id=label.parentElement.dataset.sourceId,p=points(label);
      assert(views.some((v,i)=>contains(v,p)
        &&[...pages[i].querySelectorAll('g[data-source-kind="edge"]')]
          .some(g=>g.dataset.sourceId===id&&[...g.children]
            .some(t=>t.localName==="text"&&t.textContent===label.textContent))),
        "no complete visible edge label "+id);
      for(let i=0;i<pages.length;i++){
        if(contains(views[i],p))continue;
        assert(![...pages[i].querySelectorAll('g[data-source-kind="edge"]')]
          .some(g=>g.dataset.sourceId===id&&[...g.children]
            .some(t=>t.localName==="text"&&t.textContent===label.textContent)),
          "clipped duplicate edge label "+id);
      }
    }
    const appendix=[...printDoc.querySelectorAll(".print-text-appendix article")];
    const completeText=(kind,id)=>appendix.some(a=>a.dataset.sourceKind===kind
      &&a.dataset.sourceId===id);
    assert(!printDoc.querySelector('.print-tile-appendix [data-source-kind="node"],'
      +'.print-tile-appendix [data-source-kind="edge"]'),"unneeded card/edge seam appendix");
    for(const text of root.querySelectorAll('g[data-source-kind="group"] > text')) {
      const id=text.parentElement.dataset.sourceId;
      assert(views.some(v=>contains(v,points(text)))||completeText("group",id),
        "group label lost "+id);
    }
    for(const text of root.querySelectorAll(":scope > text")) {
      assert(views.some(v=>contains(v,points(text)))||completeText("document",(SOURCE).id),
        "document text lost");
    }
    assert(svg().dataset.inputDigest===original&&frame().src===originalUrl
      &&localStorage.getItem("schauwerk.native-schaubild.draft.v1")===draft,
      "printing changed editor state");
  } finally {window.open=originalOpen;}
  document.documentElement.dataset.tileProbe="pass";
} catch(error) {
  document.documentElement.dataset.tileError=String(error);
  document.documentElement.dataset.tileProbe="fail";
}
""".replace("SOURCE", json.dumps(source, ensure_ascii=False))
    (output / "tile-probe.js").write_text(probe, encoding="utf-8")
    index = output / "index.html"
    index.write_text(
        index.read_text(encoding="utf-8").replace(
            "</body>", '<script type="module" src="tile-probe.js"></script></body>'
        ), encoding="utf-8",
    )
    _run_workspace_browser_probe(
        chrome, output, tmp_path, 1200, 900, "tileProbe", "tileError",
        timeout_seconds=100,
    )
