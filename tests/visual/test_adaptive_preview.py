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
