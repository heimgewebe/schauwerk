from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from schauwerk.visual.native_viewer import build_native_viewer

ROOT = Path(__file__).resolve().parents[2]


def _chrome() -> str | None:
    return shutil.which("google-chrome") or shutil.which("chromium")


def _skip_or_fail_browser(message: str) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        pytest.fail(message)
    pytest.skip(message)


def test_adaptive_preview_budget_falls_back_to_standard_renderer(tmp_path: Path) -> None:
    from schauwerk.visual.native_diagram import render_native_diagram

    source = json.loads(
        (Path(__file__).resolve().parents[2] / "tests/fixtures/okja-knowledge-map-v1.json")
        .read_text(encoding="utf-8")
    )

    build_native_viewer(
        source, tmp_path / "fallback", adaptive_preview=True,
        adaptive_time_budget_seconds=0.0,
    )
    svg = (tmp_path / "fallback" / "diagram.svg").read_text(encoding="utf-8")
    assert svg == render_native_diagram(source)
    index = (tmp_path / "fallback" / "index.html").read_text(encoding="utf-8")
    assert 'data-adaptive-fallback="true"' in index
    assert 'data-adaptive-fallback="true"' not in svg
    app = (tmp_path / "fallback" / "app.js").read_text(encoding="utf-8")
    assert "Standardansicht · adaptive Vorschau nicht verfügbar" in app


def test_adaptive_viewer_drag_is_atomic(tmp_path: Path) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome required for adaptive viewer regression")
        raise AssertionError("unreachable")
    raw = json.loads((ROOT / "tests/fixtures/okja-knowledge-map-v1.json").read_text())
    output = tmp_path / "adaptive"
    build_native_viewer(raw, output, adaptive_preview=True)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
</script>
<script type="module" src="app.js"></script>
<script type="module">
const pause = ms => new Promise(resolve => setTimeout(resolve,ms));
try {
  const svg = document.querySelector("#nativeDiagram");
  const viewport = document.querySelector("#nativeViewport");
  const canvas = document.querySelector("#nativeCanvas");
  const status = document.querySelector("#status");
  for(let i=0;i<100&&!canvas.style.transform.includes("scale(");i++) await pause(25);
  if(!canvas.style.transform.includes("scale(")) throw Error("not initialized");
  if(svg.dataset.layout !== "adaptive-preview") throw Error("wrong layout");
  const node = svg.querySelector('[data-source-id="okja"][data-source-kind="node"]');
  const edge = svg.querySelector('[data-source-id="e_okja_jugend"][data-source-kind="edge"]');
  const path = edge.querySelector(':scope > path');
  const base = path.getAttribute("d");
  const clip = svg.querySelector("#native-clip-edge-label-protection > path");
  const clipBase = clip.getAttribute("d");
  const storageKey = "schauwerk.native-viewer.layout.v1."+svg.dataset.inputDigest+".adaptive";
  const fire = (target,type,x,y) => target.dispatchEvent(new PointerEvent(type,{
    bubbles:true,pointerId:11,pointerType:"mouse",isPrimary:true,
    clientX:x,clientY:y,button:0,buttons:type==="pointerup"?0:1,
  }));
  function drag(dx,dy) {
    const rect=node.getBoundingClientRect();
    const x=(rect.left+rect.right)/2,y=(rect.top+rect.bottom)/2;
    const scale=new DOMMatrixReadOnly(getComputedStyle(canvas).transform).a;
    fire(node,"pointerdown",x,y);
    fire(viewport,"pointermove",x+dx*scale,y+dy*scale);
    fire(viewport,"pointerup",x+dx*scale,y+dy*scale);
  }
  let accepted=false;
  for(const [dx,dy] of [[20,0],[-20,0],[0,20],[0,-20],[30,30],[-30,-30]]) {
    drag(dx,dy);
    if(node.hasAttribute("transform")) {accepted=true;break;}
  }
  if(!accepted) throw Error("all small drags rejected: "+status.textContent);
  if(path.getAttribute("d")===base) throw Error("incident path unchanged");
  if(svg.querySelector('[data-routing-pending="true"],[data-routing-conflict="true"]'))
    throw Error("unsettled route after accepted drag");
  const moved=node.getAttribute("transform");
  const saved=localStorage.getItem(storageKey);
  const updated=path.getAttribute("d");
  if(!saved || !JSON.parse(saved).okja) throw Error("layout not persisted");
  const clone=svg.cloneNode(true);
  for(const e of clone.querySelectorAll("path.native-edge-hit"))e.remove();
  const exported=new DOMParser().parseFromString(
    new XMLSerializer().serializeToString(clone),"image/svg+xml");
  if(exported.querySelector("parsererror") ||
     exported.querySelector('[data-source-id="okja"]').getAttribute("transform")!==moved)
    throw Error("SVG snapshot lost live layout");
  const target=svg.querySelector('[data-source-id="junge_menschen"] > rect');
  const own=node.querySelector(":scope > rect");
  const targetBox=target.getBBox(), ownBox=own.getBBox();
  const matrix=node.transform.baseVal.consolidate().matrix;
  drag(targetBox.x-ownBox.x-matrix.e,targetBox.y-ownBox.y-matrix.f);
  if(node.getAttribute("transform")!==moved || path.getAttribute("d")!==updated ||
     localStorage.getItem(storageKey)!==saved) throw Error("colliding drag not rolled back");
  if(!status.textContent.includes("zurückgenommen")) throw Error("rollback not explicit");
  document.querySelector("#resetLayout").click();
  if(node.hasAttribute("transform") || path.getAttribute("d")!==base ||
     clip.getAttribute("d")!==clipBase) throw Error("reset did not restore base geometry");
  // Reuse the native viewer's navigation, without changing the saved layout
  // or hiding obstacles from the adaptive routing planner.
  const navigation=document.querySelector(".view-mode-controls");
  if(navigation.hidden)throw Error("adaptive search menu hidden");
  const search=document.querySelector("#nodeSearch");
  navigation.open=true;
  search.value="Offene Kinder- und Jugendarbeit";
  search.dispatchEvent(new Event("input",{bubbles:true}));
  document.querySelector("#nodeSearchNext").click();
  if(!node.classList.contains("is-selected"))throw Error("search did not select OKJA");
  if(new DOMMatrixReadOnly(getComputedStyle(canvas).transform).a<.89)
    throw Error("search did not zoom to readable detail");
  document.querySelector("#focusRelations").click();
  const expected=new Set([...svg.querySelectorAll('[data-source-kind="edge"]')]
    .filter(g=>!g.classList.contains("is-muted")).map(g=>g.dataset.sourceId));
  if(!svg.classList.contains("is-relation-focused")||expected.size===0||expected.size>=45)
    throw Error("relation focus did not reduce visual noise");
  if(!expected.has("e_okja_jugend"))throw Error("relation focus lost direct relation");
  if([...svg.querySelectorAll('[data-source-kind="node"]')].some(g=>getComputedStyle(g).display==="none"))
    throw Error("focus removed routing obstacles");
  if(!document.querySelector("#onlyRelevant").hidden)throw Error("unsafe strict filter exposed");
  document.querySelector("#labelsOnDemand").click();
  if(!canvas.classList.contains("is-labels-on-demand"))throw Error("label declutter not active");
  document.querySelector("#focusRelations").click();
  document.querySelector("#labelsOnDemand").click();
  if(svg.classList.contains("is-relation-focused")||canvas.classList.contains("is-labels-on-demand"))
    throw Error("view controls did not restore full map");
  if(path.getAttribute("d")!==base||node.hasAttribute("transform"))
    throw Error("view controls changed geometry");
  document.documentElement.dataset.adaptiveProbe="pass";
} catch(error) {
  document.documentElement.dataset.adaptiveProbeError=String(error);
}
</script>
"""
    assert index.count(app_tag) == 1
    index_path.write_text(index.replace(app_tag, probe), encoding="utf-8")
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--disable-dev-shm-usage", "--disable-background-networking",
             f"--user-data-dir={tmp_path / 'chrome'}", "--window-size=1366,900",
             "--virtual-time-budget=20000", "--dump-dom",
             f"http://127.0.0.1:{server.server_port}/index.html"],
            capture_output=True, text=True, timeout=90,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        error = re.search(r'data-adaptive-probe-error="([^"]*)"', proc.stdout)
        assert 'data-adaptive-probe="pass"' in proc.stdout, (
            error.group(1) if error else proc.stderr[-2000:]
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_adaptive_fallback_status_is_visible_in_browser(tmp_path: Path) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome required for fallback status")
        raise AssertionError("unreachable")
    raw = json.loads(
        (ROOT / "docs/operators/fixtures/golden/system-landscape-v1.json").read_text()
    )
    output = tmp_path / "fallback"
    build_native_viewer(raw, output, adaptive_preview=True, adaptive_time_budget_seconds=0)
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
             "--disable-dev-shm-usage", "--disable-background-networking",
             f"--user-data-dir={tmp_path / 'chrome'}", "--window-size=1024,768",
             "--virtual-time-budget=3000", "--dump-dom",
             f"http://127.0.0.1:{server.server_port}/index.html"],
            capture_output=True, text=True, timeout=90,
        )
        assert proc.returncode == 0, proc.stderr[-2000:]
        status = re.search(r'<span[^>]*id="status"[^>]*>(.*?)</span>', proc.stdout)
        assert status and "Standardansicht · adaptive Vorschau nicht verfügbar" in status[1]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)



def test_adaptive_headers_fit_in_browser(tmp_path: Path) -> None:
    from copy import deepcopy

    from schauwerk.visual.native_diagram import render_adaptive_knowledge_map

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome required for adaptive header geometry")
        raise AssertionError("unreachable")
    source = json.loads(
        (ROOT / "docs/operators/fixtures/golden/system-landscape-v1.json").read_text()
    )
    title = (
        "Eine umfangreiche Überschrift über die Beziehungen zwischen "
        "den beteiligten Systemen und ihren Zuständigkeiten"
    )
    purpose = (
        "Die fachliche Beschreibung erläutert Beziehungen, Verantwortung "
        "und wichtige Widersprüche. " * 5
    )
    grouped = deepcopy(source)
    grouped["title"] = title + " sowie die organisatorische Verantwortung"
    grouped["purpose"] = purpose
    grouped["groups"][0]["label"] = (
        "Eine ausführliche Bezeichnung für den kanonischen Zuständigkeitsbereich"
    )
    small = deepcopy(source)
    small.update(title=title, purpose=purpose, groups=[], nodes=[
        {"id": "a", "label": "Übergreifende 🧑‍🔬 Forschung", "kind": "concept"},
    ], edges=[
        {"id": "loop", "from": "a", "to": "a", "label": "verstärkt sich selbst",
         "kind": "feedback"},
    ])
    empty_group = deepcopy(source)
    empty_group["groups"].append({"id": "empty", "label": "Unbesetzter Bereich"})
    # Emoji fallback glyphs may be wider than one em. This reproduces a
    # real Chromium edge-label overflow that escaped the Latin text fixtures.
    symbol_edge = deepcopy(small)
    symbol_edge.update(nodes=[
        {"id": "a", "label": "Ausgangspunkt", "kind": "concept"},
        {"id": "b", "label": "Folge", "kind": "concept"},
    ], edges=[
        {"id": "e", "from": "a", "to": "b", "label": "⚡" * 10 + " " + "⚡" * 5,
         "kind": "association"},
    ])
    rewrapped = deepcopy(small)
    rewrapped.update(nodes=[{
        "id": "a", "label": "Schutzauftrag nach § 8a SGB VIII", "kind": "concept",
        "summary": (
            "Gewichtige Anhaltspunkte lösen eine fachliche Gefährdungseinschätzung aus. "
            "Die Verantwortung für erforderliche Schutzschritte richtet sich nach "
            "Zuständigkeit und Trägervereinbarung."
        ),
    }], edges=[])
    cases = {
        "grouped": grouped, "small": small, "empty-group": empty_group,
        "symbol-edge": symbol_edge, "rewrapped": rewrapped,
    }
    pages = []
    for name, value in cases.items():
        svg = render_adaptive_knowledge_map(value)
        pages.append(f'<section id="{name}">{svg}</section>')
    probe = r"""
const issues=[];
for(const section of document.querySelectorAll("section")){
  const svg=section.querySelector("svg"),vb=svg.viewBox.baseVal;
  const headerBottom=Number(svg.dataset.adaptiveHeaderBottom);
  const inside=(q,b)=>q.x>=b.x-.1&&q.y>=b.y-.1&&
    q.x+q.width<=b.x+b.width+.1&&q.y+q.height<=b.y+b.height+.1;
  for(const t of svg.querySelectorAll("text")){
    const g=t.closest("[data-source-kind]");
    const r=g?.querySelector(":scope > rect");
    const b=r?r.getBBox():{x:0,y:0,width:vb.width,height:headerBottom};
    const q=t.getBBox();
    if(!inside(q,b))issues.push([section.id,g?.dataset.sourceId||"header",t.textContent]);
    if(g?.dataset.sourceKind==="group"&&
       q.y+q.height>b.y+Number(g.dataset.adaptiveHeaderHeight))
      issues.push([section.id,"caption outside header"]);
  }
  for(const g of svg.querySelectorAll('[data-source-kind="node"]')){
    const b=g.querySelector(":scope > rect").getBBox();
    if(b.y<headerBottom)issues.push([section.id,"node in heading"]);
    const frame=[...svg.querySelectorAll('[data-source-kind="group"]')].find(group=>{
      const r=group.querySelector(":scope > rect").getBBox();
      return b.x>=r.x&&b.x+b.width<=r.x+r.width&&b.y>=r.y&&b.y+b.height<=r.y+r.height;
    });
    if(frame){
      const r=frame.querySelector(":scope > rect").getBBox();
      if(b.y<r.y+Number(frame.dataset.adaptiveHeaderHeight))
        issues.push([section.id,"node in group heading"]);
    }
  }
  for(const p of svg.querySelectorAll('[data-source-kind="edge"] > path')){
    const b=p.getBBox();
    if(b.x<0||b.y<headerBottom||b.x+b.width>vb.width||b.y+b.height>vb.height)
      issues.push([section.id,p.parentNode.dataset.sourceId,"path outside content"]);
  }
}
document.documentElement.dataset.headerProbe=issues.length?"fail":"pass";
document.documentElement.dataset.headerIssues=JSON.stringify(issues);
"""
    page = tmp_path / "header-cases.html"
    page.write_text("<html><body>"+"".join(pages)+"<script>"+probe+"</script></body></html>")
    proc = subprocess.run(
        [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
         "--disable-dev-shm-usage", "--disable-background-networking",
         f"--user-data-dir={tmp_path / 'chrome'}", "--dump-dom", page.as_uri()],
        capture_output=True, text=True, timeout=90,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    issues = re.search(r'data-header-issues="([^"]*)"', proc.stdout)
    assert 'data-header-probe="pass"' in proc.stdout, issues[1] if issues else proc.stderr


@pytest.mark.parametrize("kind", ["star", "okja"])
def test_adaptive_ungrouped_layout_preserves_relations_without_fake_groups(kind: str) -> None:
    import itertools
    import math
    import xml.etree.ElementTree as ET

    from schauwerk.visual.native_diagram import (
        _process_paths_share_physical_stroke,
        _process_svg_path_hits_box,
        _process_svg_stroke_segments,
        render_adaptive_knowledge_map,
    )

    raw = json.loads((ROOT / "tests/fixtures/okja-knowledge-map-v1.json").read_text())
    raw["groups"] = []
    for node in raw["nodes"]:
        node.pop("group", None)
    if kind == "star":
        raw["nodes"] = [
            {"id": f"n{i}", "label": "Zentraler Begriff" if i == 0 else f"Thema {i}",
             "kind": "concept", "summary": "Ein kurzer relevanter Aspekt."}
            for i in range(32)
        ]
        raw["edges"] = [
            {"id": f"e{i}", "from": "n0", "to": f"n{i}", "kind": "association",
             "label": "gehört zu"}
            for i in range(1, 32)
        ]
    root = ET.fromstring(render_adaptive_knowledge_map(raw))
    ns = "{http://www.w3.org/2000/svg}"
    nodes = {}
    labels = {}
    paths = {}
    for element in root.iter():
        role = element.get("data-source-kind")
        assert role != "group"
        if role not in {"node", "edge"}:
            continue
        key = element.get("data-source-id")
        rect = element.find(ns + "rect")
        bounds = tuple(float(rect.get(name)) for name in ("x", "y", "width", "height"))
        if role == "node":
            nodes[key] = bounds
        else:
            labels[key] = bounds
            paths[key] = element.find(ns + "path").get("d")
    assert set(nodes) == {n["id"] for n in raw["nodes"]}
    assert set(paths) == set(labels) == {e["id"] for e in raw["edges"]}
    assert len({box[0] for box in nodes.values()}) > 1
    _, _, width, height = map(float, root.get("viewBox").split())
    assert .7 < width / height < 2
    for edge in raw["edges"]:
        path = paths[edge["id"]]
        for key, rect in nodes.items():
            if key not in {edge["from"], edge["to"]}:
                assert not _process_svg_path_hits_box(path, rect)
        for key, rect in labels.items():
            if key != edge["id"]:
                assert not _process_svg_path_hits_box(path, rect)
    if kind == "star":
        x, _, w, _ = nodes["n0"]
        assert .3 * width < x + w / 2 < .7 * width
        assert sum(
            _process_paths_share_physical_stroke(a, b)
            for a, b in itertools.combinations(paths.values(), 2)
        ) <= 3
        length = sum(
            math.dist(a, b)
            for path in paths.values() for segment in _process_svg_stroke_segments(path)
            for a, b in zip(segment, segment[1:])
        )
        assert length < 40000


@pytest.mark.parametrize(
    ("label", "summary"),
    [
        (
            "Schutzauftrag nach § 8a SGB VIII",
            "Gewichtige Anhaltspunkte lösen eine fachliche Gefährdungseinschätzung aus. "
            "Die Verantwortung für erforderliche Schutzschritte richtet sich nach "
            "Zuständigkeit und Trägervereinbarung.",
        ),
        (
            "Sekundärprävention: frühzeitig eingreifen",
            "Risiken und frühe Gefährdungsanzeichen erkennen, niedrigschwellige "
            "Beratung anbieten, Gefährdungen einschätzen und eine Verschärfung "
            "möglichst verhindern.",
        ),
    ],
)
def test_adaptive_card_rewraps_complete_text_after_initial_estimate_rejection(
    label: str, summary: str,
) -> None:
    from schauwerk.visual.native_diagram import (
        _adaptive_card,
        _adaptive_text_width,
        _whole_word_lines,
    )

    # Reproduce the original failure: every ordinary width candidate
    # contains at least one line outside the conservative browser budget.
    for width in (160, 200, 240, 280, 320, 360, 400, 440):
        assert any(
            _adaptive_text_width(line, size=size) > width - 32
            for value, size in ((label, 20), (summary, 16))
            for line in _whole_word_lines(value, size=size, max_width=width - 32)
        )
    card = _adaptive_card({"label": label, "summary": summary})
    assert " ".join(card.title) == label
    assert " ".join(card.summary) == summary
    assert all(
        _adaptive_text_width(line, size=size) <= card.width - 32
        for lines, size in ((card.title, 20), (card.summary, 16))
        for line in lines
    )


def test_adaptive_card_keeps_overwide_unbreakable_word_rejected() -> None:
    from schauwerk.visual.native_diagram import AdaptivePreviewUnavailable, _adaptive_card

    with pytest.raises(AdaptivePreviewUnavailable, match="text exceeds bounded card plan"):
        _adaptive_card({"label": "W" * 100, "summary": ""})
