"""Regression tests for long labels seen on a tablet knowledge-map preview."""

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from schauwerk.visual.native_diagram import render_native_diagram

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "docs/operators/fixtures/golden/system-landscape-v1.json"
)
SVG = "{http://www.w3.org/2000/svg}"


def _visible_lines(item: ET.Element) -> list[str]:
    return [
        "".join(span.itertext())
        for text in item.findall(SVG + "text")
        for span in text.findall(SVG + "tspan")
    ]


def test_knowledge_map_long_titles_descriptions_and_group_headers_remain_complete():
    model = json.loads(FIXTURE.read_text(encoding="utf-8"))
    group_label = "Philosophische & psychologische Ansätze"
    titles_and_copy = {
        "world": (
            "Logotherapie (Viktor Frankl)",
            "Die Suche nach Sinn als primäre Antriebskraft des Menschen.",
        ),
        "catalog": (
            "Existenzialismus",
            "Ansatz (u. a. Sartre, Camus), dass Sinn durch "
            "eigenverantwortliches Handeln selbst geschaffen wird.",
        ),
        "bureau": (
            "Sinn",
            "Das zentrale Gefühl von Bedeutung, Zweck und innerer Ausrichtung.",
        ),
    }
    model["groups"][0]["label"] = group_label
    for node in model["nodes"]:
        if node["id"] in titles_and_copy:
            node["label"], node["summary"] = titles_and_copy[node["id"]]
    model["edges"][7]["label"] = "motiviert"

    svg = render_native_diagram(model)
    root = ET.fromstring(svg)
    groups = {
        elem.attrib["data-source-id"]: elem
        for elem in root.iter()
        if elem.attrib.get("data-source-kind") == "group"
    }
    assert " ".join(_visible_lines(groups["truth"])) == group_label

    nodes = {
        elem.attrib["data-source-id"]: elem
        for elem in root.iter()
        if elem.attrib.get("data-source-kind") == "node"
    }
    for node_id, (title, summary) in titles_and_copy.items():
        rendered = nodes[node_id].findall(SVG + "text")
        assert len(rendered) >= 3
        assert " ".join(
            "".join(span.itertext()) for span in rendered[1].findall(SVG + "tspan")
        ) == title
        assert " ".join(
            "".join(span.itertext()) for span in rendered[2].findall(SVG + "tspan")
        ) == summary
        assert "…" not in " ".join(_visible_lines(nodes[node_id]))

    edges = {
        elem.attrib["data-source-id"]: elem
        for elem in root.iter()
        if elem.attrib.get("data-source-kind") == "edge"
    }
    assert _visible_lines(edges["land08"]) == ["motiviert"]

    # SVG structure, geometry and source data still have a stable readback.
    assert svg == render_native_diagram(model)
    assert root.attrib["data-intent"] == "knowledge_map"


def test_knowledge_map_card_and_group_clip_keep_glyph_ascenders():
    # Chromium measured title ascenders 2-3 SVG units outside the old top.
    # Check the clip rectangle expands upward only, never into other cards.
    model = json.loads(FIXTURE.read_text(encoding="utf-8"))
    root = ET.fromstring(render_native_diagram(model))

    def clip_and_card(kind: str, item_id: str):
        group = next(
            item for item in root.iter()
            if item.attrib.get("data-source-kind") == kind
            and item.attrib.get("data-source-id") == item_id
        )
        clip = group.find("./" + SVG + "defs/" + SVG + "clipPath/" + SVG + "rect")
        card = group.find(SVG + "rect")
        assert clip is not None and card is not None
        return clip, card

    for node in model["nodes"]:
        clip, card = clip_and_card("node", node["id"])
        assert float(clip.attrib["y"]) - float(card.attrib["y"]) == 28
        assert (
            float(clip.attrib["y"]) + float(clip.attrib["height"])
            == float(card.attrib["y"]) + float(card.attrib["height"]) - 2
        )
    for group in model["groups"]:
        clip, card = clip_and_card("group", group["id"])
        assert float(clip.attrib["y"]) - float(card.attrib["y"]) == 6
        assert float(clip.attrib["y"]) + float(clip.attrib["height"]) == float(
            card.attrib["y"]
        ) + 50

def _long_text_model():
    model = json.loads(FIXTURE.read_text(encoding="utf-8"))
    model.update(
        intent="knowledge_map",
        groups=[],
        nodes=[
            {
                "id": "a",
                "kind": "concept",
                "label": (
                    "Institutionelle Verantwortung und beteiligungsorientierte "
                    "Schutzkonzepte im pädagogischen Alltag"
                ),
                "summary": (
                    "Verantwortung für nachvollziehbare Entscheidungen und die "
                    "kontinuierliche Überprüfung von fachlichen Voraussetzungen. " * 4
                ).strip(),
            },
            {"id": "b", "kind": "concept", "label": "Entscheidung",
             "summary": "Folgen und Alternativen"},
        ],
        edges=[{
            "id": "e", "from": "a", "to": "b", "kind": "association",
            "label": (
                "Begründet die Entscheidung unter Berücksichtigung der "
                "institutionellen Zuständigkeit und fachlichen Abwägung"
            ),
        }],
    )
    return model


def test_standard_long_text_projection_retains_source_text_and_marks_overflow():
    from schauwerk.visual.representation import validate_representation_input

    for intent in ("knowledge_map", "process", "narrative"):
        model = _long_text_model()
        model["intent"] = intent
        validate_representation_input(model)
        root = ET.fromstring(render_native_diagram(model))
        by_id = {g.get("data-source-id"): g for g in root.iter()
                 if g.get("data-source-kind") in ("node", "edge")}
        assert by_id["a"].get("data-text-overflow") == "label summary"
        assert by_id["a"].findtext(SVG + "title") == model["nodes"][0]["label"]
        assert by_id["a"].findtext(SVG + "desc") == model["nodes"][0]["summary"]
        assert by_id["e"].get("data-text-overflow") == "label"
        assert by_id["e"].findtext(SVG + "title") == model["edges"][0]["label"]
        assert by_id["b"].get("data-text-overflow") is None


def test_adaptive_long_text_layout_retains_all_visible_words():
    from schauwerk.visual.native_diagram import render_adaptive_knowledge_map

    model = _long_text_model()
    svg = render_adaptive_knowledge_map(model)
    root = ET.fromstring(svg)
    assert root.get("data-layout") == "adaptive-preview"
    by_id = {g.get("data-source-id"): g for g in root.iter()
             if g.get("data-source-kind") in ("node", "edge")}
    assert set(by_id) == {"a", "b", "e"}
    for node in model["nodes"]:
        texts = by_id[node["id"]].findall(SVG + "text")
        assert " ".join(span.text for span in texts[0].findall(SVG + "tspan")) == node["label"]
        assert " ".join(span.text for span in texts[1].findall(SVG + "tspan")) == node["summary"]
    assert " ".join(_visible_lines(by_id["e"])) == model["edges"][0]["label"]
    assert svg == render_adaptive_knowledge_map(model)


def test_adaptive_long_text_layout_fits_real_browser_geometry(tmp_path):
    import os
    import shutil
    import subprocess

    import pytest

    from schauwerk.visual.native_diagram import render_adaptive_knowledge_map

    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            pytest.fail("Chrome required for real long-text geometry")
        pytest.skip("Chrome unavailable")
    svg = render_adaptive_knowledge_map(_long_text_model())
    page = tmp_path / "long.html"
    page.write_text("<html><body>" + svg + """
<script>
const svg=document.querySelector("svg"), view=svg.viewBox.baseVal;
const boxes=[];
const issues=[];
for (const g of svg.querySelectorAll('[data-source-kind="node"],[data-source-kind="edge"]')) {
 const box=g.querySelector(":scope > rect").getBBox();
 const inside=(a,b)=>a.x>=b.x-.1 && a.y>=b.y-.1 &&
   a.x+a.width<=b.x+b.width+.1 && a.y+a.height<=b.y+b.height+.1;
 if(!inside(box,view)) issues.push(g.dataset.sourceId+" outside");
 for(const t of g.querySelectorAll("text"))
   if(!inside(t.getBBox(),box)) issues.push(g.dataset.sourceId+" text outside");
 for(const [id,b] of boxes)
   if(Math.min(box.x+box.width,b.x+b.width)-Math.max(box.x,b.x)>2 &&
      Math.min(box.y+box.height,b.y+b.height)-Math.max(box.y,b.y)>2)
     issues.push(g.dataset.sourceId+" overlaps "+id);
 boxes.push([g.dataset.sourceId,box]);
}
document.documentElement.dataset.longTextAudit=issues.length ? issues.join("; ") : "pass";
</script></body></html>""", encoding="utf-8")
    result = subprocess.run(
        [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
         "--disable-dev-shm-usage", "--disable-background-networking",
         f"--user-data-dir={tmp_path / 'chrome'}", "--dump-dom", page.as_uri()],
        capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert 'data-long-text-audit="pass"' in result.stdout, result.stdout[-3000:]
