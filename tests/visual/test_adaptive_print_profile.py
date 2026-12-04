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
    render_adaptive_knowledge_map,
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


def test_print_profile_real_browser_text_and_boxes(tmp_path):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("GITHUB_ACTIONS") == "true":
            pytest.fail("Chrome required for adaptive print geometry")
        pytest.skip("Chrome unavailable")
    pages = []
    for grouped, orientation in ((False, "landscape"), (True, "landscape"), (True, "portrait")):
        for size in (12, 24):
            svg = render_adaptive_knowledge_map(
                _model(grouped=grouped),
                print_profile=AdaptivePrintProfile(size, "A4", orientation, 5),
            )
            # SVG IDs are local to the individual documents, not duplicated
            # in one shared DOM where clip/marker URL lookup could alias.
            page = tmp_path / f"diagram-{grouped}-{orientation}-{size}.html"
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


def test_product_print_profile_switch_pdf_and_rejected_layout(tmp_path):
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
  document.querySelector("#semanticPrintFont").value="24";
  document.querySelector("#pdfOrientation").value="portrait";
  document.querySelector("#semanticPrintButton").click();
  await waitUntil(()=>ready() && svg().dataset.printFontSize==="24","print layout");
  const printUrl = frame().src;
  assert(printUrl!==oldUrl,"render cache alias");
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
""".replace("SOURCE", json.dumps(_model(), ensure_ascii=False))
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
