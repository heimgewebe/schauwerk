from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import threading
import time
import xml.etree.ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
from urllib.request import urlopen

import pytest

from schauwerk.resources.native_viewer.assets import ASSETS
from schauwerk.visual.native_diagram import render_native_editing_document
from schauwerk.visual.native_document import (
    MAX_NATIVE_ABS_COORDINATE,
    json_canvas_to_editing_document,
)
from schauwerk.visual.native_viewer import build_native_viewer

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "docs/operators/fixtures/golden/system-landscape-v1.json"


def _chrome() -> str | None:
    for candidate in ("google-chrome", "google-chrome-stable"):
        if executable := shutil.which(candidate):
            return executable
    return None


def _skip_or_fail_browser(message: str) -> None:
    if os.environ.get("GITHUB_ACTIONS") == "true":
        pytest.fail(message)
    pytest.skip(message)




def _write_document_probe_host(output: Path, *, full_viewport: bool = False) -> None:
    (output / "host.html").write_text(
        r"""<!doctype html>
<html>
<body>
<iframe id="viewer"></iframe>
<script>
const frame = document.querySelector("#viewer");
window.addEventListener("message", (event) => {
  if (event.source !== frame.contentWindow || event.origin !== window.location.origin) return;
  if (
    event.data?.event === "native-document-change" ||
    event.data?.event === "native-document-rebuild"
  ) {
    frame.contentWindow.postMessage(event.data, window.location.origin);
  }
});
window.setInterval(() => {
  const child = frame.contentDocument?.documentElement;
  if (!child) return;
  for (const key of [
    "canvasBrowserRegression",
    "canvasBrowserRegressionError",
    "canvasDragGeometry",
    "limitBrowserRegression",
    "limitBrowserRegressionError",
    "emptyCanvasBrowserRegression",
    "emptyCanvasBrowserRegressionError",
    "coordinateBrowserRegression",
    "coordinateBrowserRegressionError",
    "freeformCanvasBrowserRegression",
    "freeformCanvasBrowserRegressionError",
    "findFocusBrowserRegression",
    "findFocusBrowserRegressionError",
  ]) {
    if (child.dataset[key]) document.documentElement.dataset[key] = child.dataset[key];
  }
}, 20);
// Install the message listener before navigation so the viewer's initial
// requestAnimationFrame publication cannot outrun the parent harness.
frame.src = "index.html";
</script>
</body>
</html>
""".replace(
            '<iframe id="viewer"></iframe>',
            ('<iframe id="viewer" style="display:block;width:100vw;height:100vh;border:0"></iframe>'
             if full_viewport else '<iframe id="viewer"></iframe>'),
        ),
        encoding="utf-8",
    )


def test_native_viewer_browser_keeps_dragged_nodes_reachable_and_continues_pan_after_pinch(
    tmp_path: Path,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for native viewer browser regression")
        raise AssertionError("unreachable")

    output = tmp_path / "viewer"
    build_native_viewer(json.loads(GOLDEN.read_text(encoding="utf-8")), output)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    browser_probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
const probeSvg = document.querySelector("#nativeDiagram");
const probeNode = probeSvg.querySelector('[data-source-kind="node"]');
localStorage.setItem(
  `schauwerk.native-viewer.layout.v1.${probeSvg.dataset.inputDigest}`,
  JSON.stringify({ [probeNode.dataset.sourceId]: { x: 10000, y: 0 } }),
);
window.__schauwerkOriginalStorageSetItem = Storage.prototype.setItem;
Storage.prototype.setItem = function () {
  throw new Error("blocked for startup repair probe");
};
</script>
<script type="module" src="app.js"></script>
<script type="module">
// Yield to rendering when possible, but keep a timer fallback because Chrome
// --dump-dom virtual time can also starve rAF-only waits.
const waitForViewerReady = async (status, canvas, attempts = 200) => {
  for (let index = 0; index < attempts; index += 1) {
    if (
      status?.textContent?.includes("Speichern nicht möglich") &&
      canvas?.style?.transform?.includes("scale(")
    ) {
      return;
    }
    await new Promise((resolve) => {
      requestAnimationFrame(resolve);
      setTimeout(resolve, 25);
    });
  }
  throw new Error("viewer startup readiness timed out");
};
const firePointer = (target, type, pointerId, clientX, clientY) => target.dispatchEvent(
  new PointerEvent(type, {
    bubbles: true,
    pointerId,
    pointerType: "touch",
    clientX,
    clientY,
    button: 0,
    buttons: type === "pointerup" ? 0 : 1,
    isPrimary: pointerId === 11 || pointerId === 21,
  }),
);
const insideSvg = (node, svg) => {
  const nodeRect = node.getBoundingClientRect();
  const svgRect = svg.getBoundingClientRect();
  return (
    nodeRect.left >= svgRect.left - 1 &&
    nodeRect.right <= svgRect.right + 1 &&
    nodeRect.top >= svgRect.top - 1 &&
    nodeRect.bottom <= svgRect.bottom + 1
  );
};
try {
  const viewport = document.querySelector("#nativeViewport");
  const canvas = document.querySelector("#nativeCanvas");
  const svg = document.querySelector("#nativeDiagram");
  const status = document.querySelector("#status");
  await waitForViewerReady(status, canvas);
  const editControls = document.querySelector(".edit-controls");
  if (
    !(editControls instanceof HTMLElement) ||
    !editControls.hidden ||
    getComputedStyle(editControls).display !== "none"
  ) {
    throw new Error("read-only viewer exposed an empty edit-control group");
  }
  Storage.prototype.setItem = window.__schauwerkOriginalStorageSetItem;
  if (!status?.textContent?.includes("Speichern nicht möglich")) {
    throw new Error("startup repair persistence failure was hidden by fit status");
  }
  if (!canvas.style.transform || !canvas.style.transform.includes("scale(")) {
    throw new Error("startup fit did not run after repair persistence failure");
  }

  const fitViewButton = document.querySelector("#fitView");
  const zoomInButton = document.querySelector("#zoomIn");
  if (
    !(fitViewButton instanceof HTMLButtonElement) ||
    !(zoomInButton instanceof HTMLButtonElement)
  ) {
    throw new Error("viewer fit controls missing");
  }
  const initialClientWidth = viewport.clientWidth;
  const initialFittedTransform = canvas.style.transform;
  Object.defineProperty(viewport, "clientWidth", {
    configurable: true,
    value: Math.max(160, Math.floor(initialClientWidth * 0.58)),
  });
  window.dispatchEvent(new Event("resize"));
  const resizedFittedTransform = canvas.style.transform;
  if (resizedFittedTransform === initialFittedTransform) {
    throw new Error("fitted viewer did not refit after viewport resize");
  }
  zoomInButton.click();
  const manualWidth = viewport.clientWidth;
  const manualMatrix = new DOMMatrixReadOnly(getComputedStyle(canvas).transform);
  const manualWorldCenterX =
    (manualWidth / 2 - manualMatrix.m41) / manualMatrix.a;
  Object.defineProperty(viewport, "clientWidth", {
    configurable: true,
    value: Math.max(120, Math.floor(initialClientWidth * 0.44)),
  });
  window.dispatchEvent(new Event("resize"));
  const resizedManualMatrix = new DOMMatrixReadOnly(getComputedStyle(canvas).transform);
  const resizedWorldCenterX =
    (viewport.clientWidth / 2 - resizedManualMatrix.m41) / resizedManualMatrix.a;
  if (Math.abs(resizedManualMatrix.a - manualMatrix.a) > 0.00001 ||
      Math.abs(resizedWorldCenterX - manualWorldCenterX) > 0.1) {
    throw new Error("manual zoom or world-center was lost after viewport resize");
  }
  delete viewport.clientWidth;
  fitViewButton.click();

  const embeddedModel = JSON.parse(document.querySelector("#nativeModel")?.textContent || "{}");
  const connectedIds = new Set(
    (embeddedModel.edges || []).flatMap((edge) => [String(edge.from), String(edge.to)]),
  );
  const node = [...svg.querySelectorAll('[data-source-kind="node"]')]
    .filter((item) => connectedIds.has(String(item.dataset.sourceId || "")))
    .sort(
      (left, right) =>
        right.getBoundingClientRect().right - left.getBoundingClientRect().right,
    )[0];
  if (!node) throw new Error("browser probe found no connected node");
  const edgeModel = (embeddedModel.edges || []).find(
    (item) =>
      String(item.from) === node.dataset.sourceId ||
      String(item.to) === node.dataset.sourceId,
  );
  const incidentEdge = edgeModel
    ? [...svg.querySelectorAll('[data-source-kind="edge"]')].find(
        (item) => item.dataset.sourceId === String(edgeModel.id),
      )
    : null;
  const edgePath = incidentEdge
    ? [...incidentEdge.children].find((item) => item instanceof SVGPathElement)
    : null;
  const edgeLabelRect = incidentEdge
    ? [...incidentEdge.children].find((item) => item instanceof SVGRectElement)
    : null;
  if (!(edgePath instanceof SVGPathElement) || !(edgeLabelRect instanceof SVGRectElement)) {
    throw new Error("browser probe found no incident edge geometry");
  }
  const baseEdgePath = edgePath.getAttribute("d") || "";
  const baseMarkerEnd = edgePath.getAttribute("marker-end") || "";
  const sharedLabelClip = svg.querySelector(
    "#native-clip-edge-label-protection > path",
  );
  if (!(sharedLabelClip instanceof SVGPathElement)) {
    throw new Error("knowledge-map edge label protection is missing");
  }
  const clipBeforeDrag = sharedLabelClip.getAttribute("d") || "";
  const allNodes = [...svg.querySelectorAll('[data-source-kind="node"]')];
  if (!allNodes.every((item) => insideSvg(item, svg))) {
    throw new Error("persisted out-of-bounds layout was not repaired on load");
  }

  const nodeRect = node.getBoundingClientRect();
  const nodeX = (nodeRect.left + nodeRect.right) / 2;
  const nodeY = (nodeRect.top + nodeRect.bottom) / 2;
  firePointer(node, "pointerdown", 11, nodeX, nodeY);
  firePointer(viewport, "pointermove", 11, nodeX - 2000, nodeY);
  const clampedRect = node.getBoundingClientRect();
  if (!insideSvg(node, svg)) throw new Error("dragged node escaped SVG bounds");
  if (!insideSvg(edgePath, svg)) throw new Error("dragged incident edge escaped SVG bounds");
  if (!insideSvg(edgeLabelRect, svg)) {
    throw new Error("dragged incident edge label escaped SVG bounds");
  }
  if ((edgePath.getAttribute("d") || "") === baseEdgePath) {
    throw new Error("incident edge path did not update during node drag");
  }
  if ((edgePath.getAttribute("marker-end") || "") !== baseMarkerEnd) {
    throw new Error("incident edge arrow marker binding changed during node drag");
  }
  if (!(edgeLabelRect.getAttribute("transform") || "").includes("translate(")) {
    throw new Error("incident edge label did not move during node drag");
  }
  const edgeLabelClip = incidentEdge.querySelector("clipPath > rect");
  if (!(edgeLabelClip instanceof SVGRectElement)) {
    throw new Error("incident edge label clip rectangle missing");
  }
  // SVG clipPath geometry is already in the moved label's user space.
  // Translating the clip rect too clips its moved text a second time.
  if (edgeLabelClip.hasAttribute("transform")) {
    throw new Error("incident edge label clip was translated twice after drag");
  }
  if ((sharedLabelClip.getAttribute("d") || "") === clipBeforeDrag) {
    throw new Error("shared label cutouts did not follow dragged node and edge labels");
  }

  firePointer(viewport, "pointermove", 11, nodeX - 1950, nodeY);
  const reversedRect = node.getBoundingClientRect();
  if (!(reversedRect.left > clampedRect.left + 20)) {
    throw new Error("clamped node stayed sticky after reversing the active drag");
  }
  if (!insideSvg(node, svg)) throw new Error("reversed node escaped SVG bounds");
  if (!insideSvg(edgePath, svg)) throw new Error("reversed incident edge escaped SVG bounds");
  if (!insideSvg(edgeLabelRect, svg)) {
    throw new Error("reversed incident edge label escaped SVG bounds");
  }
  firePointer(viewport, "pointerup", 11, nodeX - 1950, nodeY);

  const storageKeys = Object.keys(localStorage).filter(
    (key) => key.startsWith("schauwerk.native-viewer.layout.v1."),
  );
  if (storageKeys.length !== 1) {
    throw new Error("dragged node layout was not persisted exactly once");
  }
  const stored = JSON.parse(localStorage.getItem(storageKeys[0]));
  const storedOffset = stored[node.dataset.sourceId];
  if (!storedOffset || !Number.isFinite(storedOffset.x) || !Number.isFinite(storedOffset.y)) {
    throw new Error("persisted node offset is invalid");
  }

  const takeoverStartTransform = node.getAttribute("transform") || "";
  const takeoverStartEdgePath = edgePath.getAttribute("d") || "";
  const takeoverStartClip = sharedLabelClip.getAttribute("d") || "";
  const takeoverRect = node.getBoundingClientRect();
  const takeoverX = (takeoverRect.left + takeoverRect.right) / 2;
  const takeoverY = (takeoverRect.top + takeoverRect.bottom) / 2;
  firePointer(node, "pointerdown", 21, takeoverX, takeoverY);
  firePointer(viewport, "pointermove", 21, takeoverX + 80, takeoverY);
  const duringDragTransform = node.getAttribute("transform") || "";
  if (duringDragTransform === takeoverStartTransform) {
    throw new Error("node did not move before pinch takeover");
  }

  const secondX = takeoverX + 200;
  const secondY = takeoverY + 40;
  firePointer(viewport, "pointerdown", 22, secondX, secondY);
  const rollbackTransform = node.getAttribute("transform") || "";
  if (rollbackTransform !== takeoverStartTransform) {
    throw new Error("pinch takeover did not roll node drag back to its original offset");
  }
  if ((edgePath.getAttribute("d") || "") !== takeoverStartEdgePath) {
    throw new Error("pinch takeover did not roll incident edge geometry back");
  }
  if ((sharedLabelClip.getAttribute("d") || "") !== takeoverStartClip) {
    throw new Error("pinch takeover did not restore the label cutouts");
  }

  firePointer(viewport, "pointermove", 22, secondX + 80, secondY);
  const afterPinch = canvas.style.transform;
  firePointer(viewport, "pointerup", 22, secondX + 80, secondY);
  firePointer(viewport, "pointermove", 21, takeoverX + 180, takeoverY + 50);
  const afterRemainingPointerPan = canvas.style.transform;
  if (afterRemainingPointerPan === afterPinch) {
    throw new Error("remaining pointer did not transition from pinch to pan");
  }
  if ((node.getAttribute("transform") || "") !== rollbackTransform) {
    throw new Error("old node drag resumed after pinch transitioned to one-finger pan");
  }
  firePointer(viewport, "pointerup", 21, takeoverX + 180, takeoverY + 50);
  document.documentElement.dataset.browserRegression = "pass";
} catch (error) {
  Storage.prototype.setItem = window.__schauwerkOriginalStorageSetItem;
  document.documentElement.dataset.browserRegression = "fail";
  document.documentElement.dataset.browserRegressionError = String(error?.message || error);
}
</script>
"""
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    f"--user-data-dir={tmp_path / 'chrome-profile'}",
                    "--no-first-run",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=12000",
                    "--dump-dom",
                    f"http://127.0.0.1:{port}/",
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Google Chrome headless probe did not become usable in time")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert 'data-browser-regression="pass"' in completed.stdout, completed.stdout
    assert 'data-browser-regression="fail"' not in completed.stdout, completed.stdout


def test_native_canvas_document_browser_drag_updates_edge_and_document_state(
    tmp_path: Path,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for native canvas browser regression")
        raise AssertionError("unreachable")

    canvas_source = {
        "nodes": [
            {
                "id": "a",
                "type": "text",
                "x": 40,
                "y": 60,
                "width": 180,
                "height": 100,
                "text": "A",
            },
            {
                "id": "b",
                "type": "text",
                "x": 420,
                "y": 160,
                "width": 200,
                "height": 110,
                "text": "B",
            },
            {
                "id": "edge_1",
                "type": "text",
                "x": 700,
                "y": 260,
                "width": 180,
                "height": 100,
                "text": "Ziel",
            },
            {
                "id": "group",
                "type": "group",
                "x": 10,
                "y": 20,
                "width": 900,
                "height": 380,
            },
        ],
        "edges": [
            {
                "id": "e",
                "fromNode": "a",
                "fromSide": "right",
                "fromEnd": "none",
                "toNode": "b",
                "toSide": "left",
                "toEnd": "arrow",
                "label": "W" * 600,
            },
            {
                "id": "node_1",
                "fromNode": "a",
                "toNode": "b",
            },
        ],
    }
    document = json_canvas_to_editing_document(canvas_source, title="Canvas Browser Probe")
    output = tmp_path / "canvas-viewer"
    build_native_viewer(document, output)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    browser_probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
window.__nativeDocumentMessages = [];
window.addEventListener("message", (event) => {
  if (
    event.data?.event === "native-document-change" ||
    event.data?.event === "native-document-rebuild"
  ) {
    window.__nativeDocumentMessages.push(event.data);
  }
});
</script>
<script type="module" src="app.js"></script>
<script type="module">
const waitUntil = async (predicate, label, attempts = 200) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 25));
  }
  throw new Error(label);
};
const firePointer = (target, type, pointerId, clientX, clientY) => target.dispatchEvent(
  new PointerEvent(type, {
    bubbles: true,
    pointerId,
    pointerType: "touch",
    clientX,
    clientY,
    button: 0,
    buttons: type === "pointerup" ? 0 : 1,
    isPrimary: true,
  }),
);
try {
  const viewport = document.querySelector("#nativeViewport");
  const canvas = document.querySelector("#nativeCanvas");
  const svg = document.querySelector("#nativeDiagram");
  const fitViewButton = document.querySelector("#fitView");
  const resetLayoutButton = document.querySelector("#resetLayout");
  if (
    !(fitViewButton instanceof HTMLButtonElement) ||
    !(resetLayoutButton instanceof HTMLButtonElement)
  ) {
    throw new Error("canvas readiness controls missing");
  }
  // Chrome --dump-dom virtual time can starve the viewer's initial rAF.
  // Exercise the real controls after app.js installed its handlers so both
  // view initialization and document publication have deterministic signals.
  fitViewButton.click();
  resetLayoutButton.click();
  await waitUntil(
    () =>
      canvas?.style?.transform?.includes("scale(") &&
      window.__nativeDocumentMessages.length > 0,
    "canvas viewer deterministic readiness timed out",
  );
  const editControls = document.querySelector(".edit-controls");
  if (
    !(editControls instanceof HTMLElement) ||
    editControls.hidden ||
    getComputedStyle(editControls).display === "none"
  ) {
    throw new Error("hosted canvas edit-control group remained hidden");
  }
  const initialAddNode = document.querySelector("#addNode");
  const initialAddEdge = document.querySelector("#addEdge");
  const initialEditText = document.querySelector("#editText");
  const initialReattachSource = document.querySelector("#reattachSource");
  const initialReattachTarget = document.querySelector("#reattachTarget");
  const initialDeleteSelection = document.querySelector("#deleteSelection");
  if (
    !(initialAddNode instanceof HTMLButtonElement) ||
    !(initialAddEdge instanceof HTMLButtonElement) ||
    !(initialEditText instanceof HTMLButtonElement) ||
    !(initialReattachSource instanceof HTMLButtonElement) ||
    !(initialReattachTarget instanceof HTMLButtonElement) ||
    !(initialDeleteSelection instanceof HTMLButtonElement)
  ) {
    throw new Error("hosted canvas contextual controls missing");
  }
  if (initialAddNode.disabled) {
    throw new Error("add-element control was disabled without a product-limit action");
  }
  if (
    !initialAddEdge.disabled ||
    !initialEditText.disabled ||
    !initialReattachSource.disabled ||
    !initialReattachTarget.disabled ||
    !initialDeleteSelection.disabled
  ) {
    throw new Error("selection-dependent controls were active without a selection");
  }
  window.__nativeDocumentMessages.length = 0;

  const node = svg.querySelector('[data-source-kind="node"][data-source-id="a"]');
  const edge = svg.querySelector('[data-source-kind="edge"][data-source-id="e"]');
  const edgePath = edge ? [...edge.children].find((item) => item instanceof SVGPathElement) : null;
  const edgeLabelRect = edge
    ? [...edge.children].find((item) => item instanceof SVGRectElement)
    : null;
  if (
    !(node instanceof SVGGElement) ||
    !(edgePath instanceof SVGPathElement) ||
    !(edgeLabelRect instanceof SVGRectElement)
  ) {
    throw new Error("canvas browser probe DOM contract missing");
  }

  const hitPath = edge.querySelector(":scope > path.native-edge-hit");
  if (
    !(hitPath instanceof SVGPathElement) ||
    hitPath.getAttribute("pointer-events") !== "stroke" ||
    edge.getAttribute("tabindex") !== "0" ||
    edge.getAttribute("role") !== "button" ||
    !edge.getAttribute("aria-label")
  ) {
    throw new Error("Accessible edge hit target was not initialized");
  }
  const basePath = edgePath.getAttribute("d") || "";
  if (hitPath.getAttribute("d") !== basePath) {
    throw new Error("Edge hit target does not initially match the visual curve");
  }
  const screenScale = () => new DOMMatrixReadOnly(
    getComputedStyle(canvas).transform,
  ).a;
  const assertHitWidth = () => {
    const physicalWidth = parseFloat(getComputedStyle(hitPath).strokeWidth) * screenScale();
    if (Math.abs(physicalWidth - 24) > 0.3) {
      throw new Error("Edge hit target failed to preserve 24 screen px at CSS zoom");
    }
  };
  // The first edge has an intentionally 260px-wide label that covers its
  // own 8px offset hit points. Probe the later, unlabeled parallel edge:
  // its transparent path is painted above that label and tests the actual
  // 24px hit area without conflating it with the label rectangle.
  const unobstructedHitPath = svg.querySelector(
    '[data-source-kind="edge"][data-source-id="node_1"] > path.native-edge-hit',
  );
  if (!(unobstructedHitPath instanceof SVGPathElement)) {
    throw new Error("Unlabelled parallel edge hit target is missing");
  }
  const hitDiagnostics = [];
  const acceptsRealOffsetHit = () => {
    const rect = svg.getBoundingClientRect();
    const box = svg.viewBox.baseVal;
    if (!rect.width || !rect.height || !box.width || !box.height) {
      if (!hitDiagnostics.length) {
        hitDiagnostics.push({
          reason: "unmeasurable-svg",
          svgRect: [rect.x, rect.y, rect.width, rect.height],
          viewBox: [box.x, box.y, box.width, box.height],
        });
      }
      return false;
    }
    // The SVG is translated and scaled by an HTML parent, not by its viewBox.
    // Compute screen points from its actual DOM rect; getScreenCTM may omit an
    // ancestor CSS transform in some browser revisions.
    const sx = rect.width / box.width;
    const sy = rect.height / box.height;
    const toScreen = (point) => ({
      x: rect.left + (point.x - box.x) * sx,
      y: rect.top + (point.y - box.y) * sy,
    });
    const length = unobstructedHitPath.getTotalLength();
    for (const t of [0.16, 0.25, 0.34, 0.66, 0.75, 0.84]) {
      const point = unobstructedHitPath.getPointAtLength(length * t);
      const prev = unobstructedHitPath.getPointAtLength(length * (t - 0.015));
      const next = unobstructedHitPath.getPointAtLength(length * (t + 0.015));
      const start = toScreen(prev);
      const end = toScreen(next);
      const center = toScreen(point);
      const lengthPx = Math.hypot(end.x - start.x, end.y - start.y);
      if (lengthPx < 0.2) continue;
      for (const direction of [-1, 1]) {
        const x = center.x - direction * 8 * (end.y - start.y) / lengthPx;
        const y = center.y + direction * 8 * (end.x - start.x) / lengthPx;
        if (x < 3 || y < 3 || x >= innerWidth - 3 || y >= innerHeight - 3) continue;
        // Two intentionally parallel edges share a corridor in this fixture.
        // Their 24px hit zones can overlap; Chrome returns the topmost peer.
        // Check a genuine SVG edge hit target, not a synthetic dispatch.
        const hit = document.elementFromPoint(x, y);
        if (hitDiagnostics.length < 12) {
          hitDiagnostics.push({
            x: Math.round(x), y: Math.round(y),
            tag: hit?.tagName || null,
            clazz: hit?.getAttribute?.("class") || null,
            edge: hit?.closest?.('[data-source-kind="edge"]')?.getAttribute("data-source-id"),
            pathTarget: hit === unobstructedHitPath,
            scale: screenScale(),
          });
        }
        if (
          hit instanceof SVGPathElement &&
          hit === unobstructedHitPath
        ) return true;
      }
    }
    return false;
  };
  assertHitWidth();
  // A CSS-transformed SVG can be layout-ready before Chrome has rebuilt its
  // compositor hit-test tree. Wait for actual pointer hit-testing, not a timer.
  try {
    await waitUntil(
      acceptsRealOffsetHit,
      "Real hit-testing at 8 CSS px missed the native edge",
      80,
    );
  } catch (error) {
    throw new Error(
      String(error?.message || error) + " | " + JSON.stringify(hitDiagnostics),
    );
  }
  const zoomOut = document.querySelector("#zoomOut");
  if (!(zoomOut instanceof HTMLButtonElement)) throw new Error("Zoom-out control missing");
  const initialScale = screenScale();
  for (let i = 0; i < 8; i++) zoomOut.click();
  if (!(screenScale() < initialScale)) throw new Error("Zoom-out did not change CSS zoom");
  assertHitWidth();
  await waitUntil(
    acceptsRealOffsetHit,
    "Real hit-testing missed the edge after zooming out",
    80,
  );
  fitViewButton.click();
  const baseMarker = edgePath.getAttribute("marker-end") || "";
  const rect = node.getBoundingClientRect();
  const x = (rect.left + rect.right) / 2;
  const y = (rect.top + rect.bottom) / 2;
  firePointer(node, "pointerdown", 31, x, y);
  firePointer(viewport, "pointermove", 31, x + 120, y + 45);

  if ((edgePath.getAttribute("d") || "") === basePath) {
    throw new Error("canvas incident edge path did not update during drag");
  }
  if (hitPath.getAttribute("d") !== edgePath.getAttribute("d")) {
    throw new Error("Edge hit target did not follow the live path after drag");
  }
  if ((edgePath.getAttribute("marker-end") || "") !== baseMarker) {
    throw new Error("canvas edge marker binding changed during drag");
  }
  if (!(edgeLabelRect.getAttribute("transform") || "").includes("translate(")) {
    throw new Error("canvas edge label did not follow drag");
  }

  firePointer(viewport, "pointerup", 31, x + 120, y + 45);
  await waitUntil(
    () => window.__nativeDocumentMessages.length > 0,
    "canvas document change message was not published",
  );
  const latest = window.__nativeDocumentMessages.at(-1);
  const movedNode = latest?.document?.nodes?.find((item) => item.id === "a");
  const movedCanvasNode = latest?.canvas?.nodes?.find((item) => item.id === "a");
  if (!movedNode || !movedCanvasNode || movedNode.x === 40 || movedCanvasNode.x !== movedNode.x) {
    throw new Error("canvas document state did not capture dragged geometry");
  }
  const explicitEdge = latest?.canvas?.edges?.find((item) => item.id === "e");
  if (
    !explicitEdge ||
    !Object.prototype.hasOwnProperty.call(explicitEdge, "fromEnd") ||
    explicitEdge.fromEnd !== "none" ||
    !Object.prototype.hasOwnProperty.call(explicitEdge, "toEnd") ||
    explicitEdge.toEnd !== "arrow"
  ) {
    throw new Error("explicit default edge ends were not preserved");
  }
  const groupNode = latest?.canvas?.nodes?.find((item) => item.id === "group");
  if (!groupNode || Object.prototype.hasOwnProperty.call(groupNode, "label")) {
    throw new Error("absent group label was materialized");
  }

  if (
    initialAddEdge.disabled ||
    initialEditText.disabled ||
    initialDeleteSelection.disabled ||
    !initialReattachSource.disabled ||
    !initialReattachTarget.disabled
  ) {
    throw new Error("node selection did not expose exactly the node-valid actions");
  }

  const edgeRectForSelection = edgePath.getBoundingClientRect();
  const edgeSelectX = (edgeRectForSelection.left + edgeRectForSelection.right) / 2;
  const edgeSelectY = (edgeRectForSelection.top + edgeRectForSelection.bottom) / 2;
  firePointer(hitPath, "pointerdown", 32, edgeSelectX, edgeSelectY);
  firePointer(viewport, "pointerup", 32, edgeSelectX, edgeSelectY);
  if (
    !initialAddEdge.disabled ||
    initialEditText.disabled ||
    initialReattachSource.disabled ||
    initialReattachTarget.disabled ||
    initialDeleteSelection.disabled
  ) {
    throw new Error("edge selection did not expose exactly the edge-valid actions");
  }
  if (edge.getAttribute("aria-selected") !== "true") {
    throw new Error("Edge hit-target selection did not expose aria-selected");
  }
  edge.focus();
  edge.dispatchEvent(new KeyboardEvent("keydown", {
    key: "Enter", bubbles: true, cancelable: true,
  }));
  if (edge.getAttribute("aria-selected") !== "true") {
    throw new Error("Keyboard edge selection did not work");
  }

  firePointer(node, "pointerdown", 33, x, y);
  firePointer(viewport, "pointerup", 33, x, y);
  if (
    initialAddEdge.disabled ||
    initialEditText.disabled ||
    initialDeleteSelection.disabled ||
    !initialReattachSource.disabled ||
    !initialReattachTarget.disabled
  ) {
    throw new Error("node reselection did not restore node-valid actions");
  }

  const editButton = document.querySelector("#editText");
  const textDialog = document.querySelector("#textDialog");
  const textInput = document.querySelector("#textInput");
  const saveText = document.querySelector("#saveText");
  const status = document.querySelector("#status");
  if (
    !(editButton instanceof HTMLButtonElement) ||
    !(textDialog instanceof HTMLDialogElement) ||
    !(textInput instanceof HTMLTextAreaElement) ||
    !(saveText instanceof HTMLButtonElement)
  ) {
    throw new Error("canvas text editor controls missing");
  }
  if (editButton.hidden) {
    throw new Error("hosted canvas text editor control remained hidden");
  }
  editButton.click();
  await waitUntil(() => textDialog.open, "canvas text editor did not open");
  const rebuildsBeforeEmptyText = window.__nativeDocumentMessages.filter(
    (message) => message.event === "native-document-rebuild",
  ).length;
  textInput.value = "";
  saveText.click();
  await waitUntil(
    () =>
      window.__nativeDocumentMessages.filter(
        (message) => message.event === "native-document-rebuild",
      ).length > rebuildsBeforeEmptyText,
    "empty text edit did not rebuild document",
  );
  const emptyTextRebuild = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  const emptyTextNode = emptyTextRebuild?.canvas?.nodes?.find((item) => item.id === "a");
  if (!emptyTextNode || emptyTextNode.text !== "") {
    throw new Error("valid empty text was not projected to canvas");
  }
  editButton.click();
  await waitUntil(() => textDialog.open, "canvas text editor did not reopen");
  textInput.value = "Quelle geändert";
  saveText.click();
  await waitUntil(
    () =>
      window.__nativeDocumentMessages.filter(
        (message) => message.event === "native-document-rebuild",
      ).length > rebuildsBeforeEmptyText + 1,
    "valid text edit did not rebuild document",
  );
  const textRebuild = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  const editedNode = textRebuild?.canvas?.nodes?.find((item) => item.id === "a");
  if (!editedNode || editedNode.text !== "Quelle geändert") {
    throw new Error("valid text edit was not projected to canvas");
  }

  const addNodeButton = document.querySelector("#addNode");
  if (!(addNodeButton instanceof HTMLButtonElement)) {
    throw new Error("canvas add-node control missing");
  }
  const rebuildsBeforeAddNode = window.__nativeDocumentMessages.filter(
    (message) => message.event === "native-document-rebuild",
  ).length;
  addNodeButton.click();
  await waitUntil(
    () =>
      window.__nativeDocumentMessages.filter(
        (message) => message.event === "native-document-rebuild",
      ).length > rebuildsBeforeAddNode,
    "add-node did not rebuild document",
  );
  const addNodeRebuild = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  if (addNodeRebuild?.document?.nodes?.some((item) => item.id === "node_1")) {
    throw new Error("new node collided with existing edge id");
  }
  let allIds = [
    ...(addNodeRebuild?.document?.nodes || []).map((item) => item.id),
    ...(addNodeRebuild?.document?.edges || []).map((item) => item.id),
  ];
  if (new Set(allIds).size !== allIds.length) {
    throw new Error("add-node produced duplicate global ids");
  }

  firePointer(node, "pointerdown", 41, x, y);
  firePointer(viewport, "pointerup", 41, x, y);
  const addEdgeButton = document.querySelector("#addEdge");
  if (!(addEdgeButton instanceof HTMLButtonElement) || addEdgeButton.hidden) {
    throw new Error("hosted canvas add-edge control missing");
  }
  const rebuildsBeforeSelfLoop = window.__nativeDocumentMessages.filter(
    (message) => message.event === "native-document-rebuild",
  ).length;
  addEdgeButton.click();
  firePointer(node, "pointerdown", 42, x, y);
  await waitUntil(
    () =>
      window.__nativeDocumentMessages.filter(
        (message) => message.event === "native-document-rebuild",
      ).length > rebuildsBeforeSelfLoop,
    "self-loop add-edge did not rebuild document",
  );
  const selfLoopRebuild = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  if (!selfLoopRebuild?.document?.edges?.some((item) => item.from === "a" && item.to === "a")) {
    throw new Error("self-loop edge was not created");
  }

  firePointer(node, "pointerdown", 43, x, y);
  firePointer(viewport, "pointerup", 43, x, y);
  const edgeIdTarget = svg.querySelector(
    '[data-source-kind="node"][data-source-id="edge_1"]',
  );
  if (!(edgeIdTarget instanceof SVGGElement)) {
    throw new Error("canvas add-edge target missing");
  }
  const rebuildsBeforeAddEdge = window.__nativeDocumentMessages.filter(
    (message) => message.event === "native-document-rebuild",
  ).length;
  addEdgeButton.click();
  const targetRect = edgeIdTarget.getBoundingClientRect();
  firePointer(
    edgeIdTarget,
    "pointerdown",
    44,
    (targetRect.left + targetRect.right) / 2,
    (targetRect.top + targetRect.bottom) / 2,
  );
  await waitUntil(
    () =>
      window.__nativeDocumentMessages.filter(
        (message) => message.event === "native-document-rebuild",
      ).length > rebuildsBeforeAddEdge,
    "add-edge did not rebuild document",
  );
  const addEdgeRebuild = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  const addedEdge = addEdgeRebuild?.document?.edges?.find(
    (item) => item.from === "a" && item.to === "edge_1",
  );
  if (!addedEdge || addedEdge.id === "edge_1") {
    throw new Error("new edge collided with existing node id");
  }
  allIds = [
    ...(addEdgeRebuild?.document?.nodes || []).map((item) => item.id),
    ...(addEdgeRebuild?.document?.edges || []).map((item) => item.id),
  ];
  if (new Set(allIds).size !== allIds.length) {
    throw new Error("add-edge produced duplicate global ids");
  }

  if (
    Object.keys(localStorage).some((key) =>
      key.startsWith("schauwerk.native-viewer.layout.v1."),
    )
  ) {
    throw new Error("document-backed canvas drag leaked into local layout storage");
  }
  document.documentElement.dataset.canvasBrowserRegression = "pass";
} catch (error) {
  document.documentElement.dataset.canvasBrowserRegression = "fail";
  document.documentElement.dataset.canvasBrowserRegressionError = String(error?.message || error);
}
</script>
"""
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")
    _write_document_probe_host(output, full_viewport=True)

    class QuietCanvasHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietCanvasHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--window-size=1280,900",
                    f"--user-data-dir={tmp_path / 'canvas-chrome-profile'}",
                    "--no-first-run",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=12000",
                    "--dump-dom",
                    f"http://127.0.0.1:{port}/host.html",
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Google Chrome canvas probe did not become usable in time")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert 'data-canvas-browser-regression="pass"' in completed.stdout, completed.stdout
    assert 'data-canvas-browser-regression="fail"' not in completed.stdout, completed.stdout




def test_adaptive_canvas_drag_reopens_at_the_visible_geometry(tmp_path: Path) -> None:
    """A deliberate layout edit saves the visible boxes, not stale source offsets."""
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome unavailable for adaptive drag regression")
        raise AssertionError("unreachable")
    source = {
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
    output = tmp_path / "adaptive-drag"
    build_native_viewer(json_canvas_to_editing_document(source), output)
    index = output / "index.html"
    probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
const changes = [];
window.addEventListener("message", event => {
  if (event.data?.event === "native-document-change") changes.push(event.data);
});
</script>
<script type="module" src="app.js"></script>
<script type="module">
const wait = async (test, label) => {
  for (let i = 0; i < 160; i++) {
    if (test()) return;
    await new Promise(resolve => setTimeout(resolve, 25));
  }
  throw Error(label);
};
const pointer = (target, type, x, y) => target.dispatchEvent(new PointerEvent(type, {
  bubbles: true, pointerId: 31, pointerType: "touch", clientX: x, clientY: y,
  button: 0, buttons: type === "pointerup" ? 0 : 1, isPrimary: true,
}));
try {
  const svg = document.querySelector("#nativeDiagram");
  const viewport = document.querySelector("#nativeViewport");
  const canvas = document.querySelector("#nativeCanvas");
  const node = svg.querySelector('[data-source-id="b"][data-source-kind="node"]');
  document.querySelector("#fitView").click();
  document.querySelector("#resetLayout").click();
  await wait(() => changes.length && canvas.style.transform, "startup state missing");
  if (changes.at(-1).canvas.nodes[1].y !== 55)
    throw Error("automatic presentation overwrote source on startup");
  if (svg.dataset.canvasGeometry !== "adaptive") throw Error("missing derived layout");
  const bounds = node.getBoundingClientRect();
  const x = (bounds.left + bounds.right) / 2, y = (bounds.top + bounds.bottom) / 2;
  const scale = new DOMMatrixReadOnly(getComputedStyle(canvas).transform).a;
  changes.length = 0;
  pointer(node, "pointerdown", x, y);
  pointer(viewport, "pointermove", x, y - 20 * scale);
  pointer(viewport, "pointerup", x, y - 20 * scale);
  await wait(() => changes.length, "drag state missing");
  const visible = [...svg.querySelectorAll('[data-canvas-type="text"]')].map(card => {
    const rect = card.querySelector(":scope > rect");
    const matrix = card.transform.baseVal.consolidate()?.matrix;
    return {
      id: card.dataset.sourceId,
      x: Math.round(Number(rect.getAttribute("x")) + (matrix?.e || 0)),
      y: Math.round(Number(rect.getAttribute("y")) + (matrix?.f || 0)),
      width: Number(rect.getAttribute("width")),
      height: Number(rect.getAttribute("height")),
    };
  });
  const saved = changes.at(-1).canvas;
  for (const box of visible) {
    const item = saved.nodes.find(node => node.id === box.id);
    for (const key of ["x", "y", "width", "height"])
      if (item[key] !== box[key]) throw Error("saved layout differs at " + box.id + "." + key);
  }
  document.documentElement.dataset.canvasDragGeometry =
    encodeURIComponent(JSON.stringify({saved, visible}));
  document.documentElement.dataset.canvasBrowserRegression = "pass";
} catch (error) {
  document.documentElement.dataset.canvasBrowserRegression = "fail";
  document.documentElement.dataset.canvasBrowserRegressionError = String(error);
}
</script>
"""
    markup = index.read_text(encoding="utf-8")
    index.write_text(
        markup.replace('<script type="module" src="app.js"></script>', probe),
        encoding="utf-8",
    )
    _write_document_probe_host(output, full_viewport=True)
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        completed = subprocess.run(
            [chrome, "--headless=new", "--window-size=1280,900",
             f"--user-data-dir={tmp_path / 'chrome'}", "--no-first-run",
             "--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox",
             "--run-all-compositor-stages-before-draw", "--virtual-time-budget=12000",
             "--dump-dom", f"http://127.0.0.1:{server.server_address[1]}/host.html"],
            capture_output=True, text=True, timeout=30, check=False,
        )
        assert completed.returncode == 0, completed.stderr
        assert 'data-canvas-browser-regression="pass"' in completed.stdout, completed.stdout
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    result = re.search(r'data-canvas-drag-geometry="([^"]+)"', completed.stdout)
    assert result is not None
    data = json.loads(unquote(result.group(1)))
    # Reopen the actual saved JSON Canvas through the authoritative renderer.
    reopened = render_native_editing_document(json_canvas_to_editing_document(data["saved"]))
    root = ET.fromstring(reopened)
    ns = "{http://www.w3.org/2000/svg}"
    for box in data["visible"]:
        card = root.find(f".//{ns}g[@data-source-id='{box['id']}']")
        assert card is not None
        rect = card.find(ns + "rect")
        assert rect is not None
        assert all(int(rect.get(key)) == box[key] for key in ("x", "y", "width", "height"))


def test_native_canvas_browser_clamps_dragged_coordinates_to_document_budget(
    tmp_path: Path,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for canvas coordinate regression")
        raise AssertionError("unreachable")

    canvas_source = {
        "nodes": [
            {
                "id": "boundary",
                "type": "text",
                "x": MAX_NATIVE_ABS_COORDINATE,
                "y": MAX_NATIVE_ABS_COORDINATE,
                "width": 180,
                "height": 90,
                "text": "Boundary",
            }
        ],
        "edges": [],
    }
    document = json_canvas_to_editing_document(canvas_source)
    output = tmp_path / "canvas-coordinate-viewer"
    build_native_viewer(
        document,
        output,
        serve_binding="127.0.0.1-only",
        public_base_path="",
    )

    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert app_tag in index
    browser_probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
</script>
<script type="module" src="app.js"></script>
<script type="module">
window.__nativeDocumentMessages = [];
window.addEventListener("message", (event) => {
  if (event.origin !== window.location.origin) return;
  if (
    event.data?.event === "native-document-change" ||
    event.data?.event === "native-document-rebuild"
  ) {
    window.__nativeDocumentMessages.push(event.data);
  }
});
const waitUntil = async (predicate, label) => {
  const deadline = performance.now() + 6000;
  while (performance.now() < deadline) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(label);
};
const firePointer = (target, type, pointerId, clientX, clientY) => {
  target.dispatchEvent(new PointerEvent(type, {
    pointerId,
    clientX,
    clientY,
    bubbles: true,
    cancelable: true,
    pointerType: "mouse",
    buttons: type === "pointerup" ? 0 : 1,
  }));
};
try {
  await waitUntil(
    () =>
      document.querySelector('[data-source-kind="node"][data-source-id="boundary"]') &&
      document.querySelector("#nativeCanvas")?.style?.transform?.includes("scale(") &&
      window.__nativeDocumentMessages.length > 0,
    "boundary viewer did not become interaction-ready",
  );
  const node = document.querySelector(
    '[data-source-kind="node"][data-source-id="boundary"]',
  );
  const viewport = document.querySelector("#nativeViewport");
  if (!(node instanceof SVGGElement) || !(viewport instanceof HTMLElement)) {
    throw new Error("coordinate regression controls missing");
  }
  const limits = JSON.parse(document.querySelector("#nativeLimits")?.textContent || "{}");
  const limit = limits.max_abs_coordinate;
  if (!Number.isInteger(limit) || limit < 1) {
    throw new Error("coordinate budget was not embedded");
  }

  window.__nativeDocumentMessages.length = 0;
  const rect = node.getBoundingClientRect();
  const x = (rect.left + rect.right) / 2;
  const y = (rect.top + rect.bottom) / 2;
  firePointer(node, "pointerdown", 71, x, y);
  firePointer(viewport, "pointermove", 71, x + 40, y + 40);
  firePointer(viewport, "pointerup", 71, x + 40, y + 40);
  await waitUntil(
    () => window.__nativeDocumentMessages.some(
      (message) => message.event === "native-document-change",
    ),
    "coordinate drag did not publish document state",
  );
  const latest = window.__nativeDocumentMessages
    .filter((message) => message.event === "native-document-change")
    .at(-1);
  const documentNode = latest?.document?.nodes?.find((item) => item.id === "boundary");
  const canvasNode = latest?.canvas?.nodes?.find((item) => item.id === "boundary");
  if (
    !documentNode ||
    !canvasNode ||
    documentNode.x !== limit ||
    documentNode.y !== limit ||
    canvasNode.x !== limit ||
    canvasNode.y !== limit
  ) {
    throw new Error("drag published coordinates outside the accepted document range");
  }
  document.documentElement.dataset.coordinateBrowserRegression = "pass";
} catch (error) {
  document.documentElement.dataset.coordinateBrowserRegression = "fail";
  document.documentElement.dataset.coordinateBrowserRegressionError = String(
    error?.message || error,
  );
}
</script>
"""
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")
    _write_document_probe_host(output)

    class QuietCoordinateHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietCoordinateHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    f"--user-data-dir={tmp_path / 'coordinate-chrome-profile'}",
                    "--no-first-run",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=8000",
                    "--dump-dom",
                    f"http://127.0.0.1:{port}/host.html",
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Google Chrome coordinate probe did not become usable in time")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert 'data-coordinate-browser-regression="pass"' in completed.stdout, completed.stdout
    assert 'data-coordinate-browser-regression="fail"' not in completed.stdout, completed.stdout


@pytest.mark.parametrize("at_resource_limit", [True, False])
def test_native_canvas_browser_blocks_node_creation_past_product_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, at_resource_limit: bool,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for canvas limit regression")
        raise AssertionError("unreachable")

    # Exercise the hard budget with a small configured cap, and separately
    # prove that the real cap allows editing past the old 128-node threshold.
    initial_count = 128 if at_resource_limit else 129
    if at_resource_limit:
        monkeypatch.setattr("schauwerk.visual.native_viewer.MAX_NATIVE_CANVAS_ITEMS", 128)
    canvas_source = {
        "nodes": [
            {
                "id": f"node-{index}",
                "type": "text",
                "x": (index % 16) * 150,
                "y": (index // 16) * 100,
                "width": 120,
                "height": 70,
                "text": f"Node {index}",
            }
            for index in range(initial_count)
        ]
    }
    document = json_canvas_to_editing_document(
        canvas_source,
        title="Canvas Limit Browser Probe",
    )
    output = tmp_path / "canvas-limit-viewer"
    build_native_viewer(document, output)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    browser_probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
window.__nativeLimitMessages = [];
window.addEventListener("message", (event) => {
  if (
    event.data?.event === "native-document-change" ||
    event.data?.event === "native-document-rebuild"
  ) {
    window.__nativeLimitMessages.push(event.data);
  }
});
</script>
<script type="module" src="app.js"></script>
<script type="module">
const waitUntil = async (predicate, label, attempts = 200) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 25));
  }
  throw new Error(label);
};
try {
  const svg = document.querySelector("#nativeDiagram");
  const atResourceLimit = __AT_RESOURCE_LIMIT__;
  const initialCount = atResourceLimit ? 128 : 129;
  // Chrome --dump-dom virtual time can starve the viewer's one-shot initial
  // requestAnimationFrame publication. Reuse the real hosted reset control
  // after app.js installed its handler to synchronously republish the same
  // authoritative document state before exercising the product-limit path.
  const resetLayoutButton = document.querySelector("#resetLayout");
  if (!(resetLayoutButton instanceof HTMLButtonElement)) {
    throw new Error("limit probe reset control missing");
  }
  resetLayoutButton.click();
  await waitUntil(
    () =>
      svg?.querySelectorAll('[data-source-kind="node"]').length === initialCount &&
      window.__nativeLimitMessages.length > 0,
    "limit probe deterministic startup timed out",
  );
  window.__nativeLimitMessages.length = 0;

  const addNode = document.querySelector("#addNode");
  const status = document.querySelector("#status");
  const deleteSelection = document.querySelector("#deleteSelection");
  if (
    !(addNode instanceof HTMLButtonElement) ||
    !(deleteSelection instanceof HTMLButtonElement) ||
    !(status instanceof HTMLElement)
  ) {
    throw new Error("limit probe controls missing");
  }

  addNode.click();
  await new Promise((resolve) => setTimeout(resolve, 100));
  const blockedRebuilds = window.__nativeLimitMessages.filter(
    (message) => message.event === "native-document-rebuild",
  );
  if (!atResourceLimit) {
    if (svg.dataset.canvasQuality !== "basic")
      throw new Error("old limit did not select basic quality");
    if (document.querySelector("#smartRouting").textContent !== "Kantenführung: vereinfacht")
      throw new Error("basic quality is not indicated");
    const rebuilt = blockedRebuilds.at(-1);
    if (!rebuilt || rebuilt.document.nodes.length !== 130 ||
        rebuilt.canvas.nodes.length !== 130)
      throw new Error("large document could not create another node");
    document.documentElement.dataset.limitBrowserRegression = "pass";
  } else {
  if (blockedRebuilds.length !== 0) {
    throw new Error("129th node escaped the resource-budget precheck");
  }
  if (!status.textContent.includes("maximal 128 Elemente und Verbindungen")) {
    throw new Error("node limit was not explained in the viewer status");
  }
  if (svg.querySelectorAll('[data-source-kind="node"]').length !== 128) {
    throw new Error("blocked node creation mutated the visible generation");
  }

  const survivor = svg.querySelector(
    '[data-source-kind="node"][data-source-id="node-0"]',
  );
  if (!(survivor instanceof SVGGElement)) {
    throw new Error("existing node missing after blocked creation");
  }
  survivor.dispatchEvent(new MouseEvent("dblclick", {
    bubbles: true,
    cancelable: true,
    view: window,
  }));
  const dialog = document.querySelector("#textDialog");
  if (dialog?.open) dialog.close();
  deleteSelection.click();

  await waitUntil(
    () =>
      window.__nativeLimitMessages.some(
        (message) =>
          message.event === "native-document-rebuild" &&
          message.document?.nodes?.length === 127 &&
          message.canvas?.nodes?.length === 127,
      ),
    "valid deletion was not available after blocked node creation",
  );
  const validRebuild = window.__nativeLimitMessages
    .filter((message) => message.event === "native-document-rebuild")
    .at(-1);
  if (
    validRebuild.document.nodes.some((item) => item.id === "node-0") ||
    validRebuild.canvas.nodes.some((item) => item.id === "node-0")
  ) {
    throw new Error("valid post-limit deletion did not reach document/canvas state");
  }

  document.documentElement.dataset.limitBrowserRegression = "pass";
  }
} catch (error) {
  document.documentElement.dataset.limitBrowserRegression = "fail";
  document.documentElement.dataset.limitBrowserRegressionError = String(
    error?.message || error,
  );
}
</script>
"""
    browser_probe = browser_probe.replace("__AT_RESOURCE_LIMIT__", str(at_resource_limit).lower())
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")
    _write_document_probe_host(output)

    class QuietLimitHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietLimitHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    f"--user-data-dir={tmp_path / 'canvas-limit-chrome-profile'}",
                    "--no-first-run",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=12000",
                    "--dump-dom",
                    f"http://127.0.0.1:{port}/host.html",
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Google Chrome canvas limit probe timed out")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert 'data-limit-browser-regression="pass"' in completed.stdout, completed.stdout
    assert 'data-limit-browser-regression="fail"' not in completed.stdout, completed.stdout


def test_native_canvas_document_browser_preserves_absent_empty_arrays(
    tmp_path: Path,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for empty canvas browser regression")
        raise AssertionError("unreachable")

    document = json_canvas_to_editing_document({}, title="Empty Canvas Browser Probe")
    output = tmp_path / "empty-canvas-viewer"
    build_native_viewer(document, output)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    browser_probe = r"""
<script>
window.__nativeEmptyMessages = [];
window.addEventListener("message", (event) => {
  if (event.data?.event === "native-document-change") {
    window.__nativeEmptyMessages.push(event.data);
  }
});
</script>
<script type="module" src="app.js"></script>
<script type="module">
const waitUntil = async (predicate, label, attempts = 200) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 25));
  }
  throw new Error(label);
};
try {
  // The initial requestAnimationFrame publication may be starved by Chrome
  // --dump-dom virtual time. Trigger the existing hosted reset action after
  // app.js has installed its handlers to request the same authoritative state
  // through a deterministic synchronous publication.
  const resetLayoutButton = document.querySelector("#resetLayout");
  if (!(resetLayoutButton instanceof HTMLButtonElement)) {
    throw new Error("empty canvas reset control missing");
  }
  resetLayoutButton.click();
  await waitUntil(
    () => window.__nativeEmptyMessages.length > 0,
    "empty canvas state publication timed out",
  );
  const latest = window.__nativeEmptyMessages.at(-1);
  if (!latest?.canvas || typeof latest.canvas !== "object") {
    throw new Error("empty canvas message missing");
  }
  if (
    Object.prototype.hasOwnProperty.call(latest.canvas, "nodes") ||
    Object.prototype.hasOwnProperty.call(latest.canvas, "edges")
  ) {
    throw new Error("empty canvas materialized optional nodes or edges");
  }
  document.documentElement.dataset.emptyCanvasBrowserRegression = "pass";
} catch (error) {
  document.documentElement.dataset.emptyCanvasBrowserRegression = "fail";
  document.documentElement.dataset.emptyCanvasBrowserRegressionError = String(
    error?.message || error,
  );
}
</script>
"""
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")
    _write_document_probe_host(output)

    class QuietEmptyCanvasHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietEmptyCanvasHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    f"--user-data-dir={tmp_path / 'empty-canvas-chrome-profile'}",
                    "--no-first-run",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--no-sandbox",
                    "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=12000",
                    "--dump-dom",
                    f"http://127.0.0.1:{port}/host.html",
                ],
                check=False,
                text=True,
                capture_output=True,
                timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Google Chrome empty canvas probe did not become usable in time")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert (
        'data-empty-canvas-browser-regression="pass"' in completed.stdout
    ), completed.stdout
    assert (
        'data-empty-canvas-browser-regression="fail"' not in completed.stdout
    ), completed.stdout

@pytest.mark.parametrize(
    ("width", "height", "bottom_y", "right_x", "safe_left", "safe_right", "host_only"),
    [
        (1366, 900, 1280, 0, 0, 0, False),
        (390, 844, 1280, 0, 0, 0, False),
        (390, 844, 4000, 0, 0, 0, False),
        (390, 844, 0, 3000, 80, 64, False),
        (320, 700, 0, 3000, 64, 80, False),
        (640, 720, 0, 3000, 80, 80, False),
        (621, 720, 0, 3000, 80, 80, True),
    ],
)
def test_native_viewer_browser_keeps_standalone_fit_clear_of_overlay_chrome(
    tmp_path: Path,
    width: int,
    height: int,
    bottom_y: int,
    right_x: int,
    safe_left: int,
    safe_right: int,
    host_only: bool,
) -> None:
    from websockets.sync.client import connect

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is unavailable for standalone fit regression")
        raise AssertionError("unreachable")

    source = {
        "nodes": [
            {
                "id": "top",
                "type": "text",
                "x": 0,
                "y": 0,
                "width": 220,
                "height": 120,
                "text": "Top",
            },
            {
                "id": "bottom",
                "type": "text",
                "x": right_x,
                "y": bottom_y,
                "width": 220,
                "height": 120,
                "text": "Bottom",
            },
        ],
        "edges": [],
    }
    document = json_canvas_to_editing_document(
        source,
        title="Standalone Fit Clearance Browser Probe",
    )
    output = tmp_path / "standalone-fit-viewer"
    build_native_viewer(document, output)
    # Emulate CSS safe-area values in the isolated build only.
    styles_path = output / "styles.css"
    styles = styles_path.read_text(encoding="utf-8")
    assert "env(safe-area-inset-left)" in styles
    assert "env(safe-area-inset-right)" in styles
    styles_path.write_text(
        styles.replace("env(safe-area-inset-left)", f"{0 if host_only else safe_left}px")
        .replace("env(safe-area-inset-right)", f"{0 if host_only else safe_right}px"),
        encoding="utf-8",
    )
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    probe = r"""
<script type="module">
const waitUntil = async (predicate, label, attempts = 240) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(label);
};
try {
  const canvas = document.querySelector("#nativeCanvas");
  const svg = document.querySelector("#nativeDiagram");
  const fitButton = document.querySelector("#fitView");
  const bar = document.querySelector(".viewer-bar");
  const foot = document.querySelector(".viewer-foot");
  if (
    !(canvas instanceof HTMLElement) ||
    !(svg instanceof SVGSVGElement) ||
    !(fitButton instanceof HTMLButtonElement) ||
    !(bar instanceof HTMLElement) ||
    !(foot instanceof HTMLElement)
  ) {
    throw new Error("standalone fit probe DOM contract missing");
  }
  await waitUntil(
    () => canvas.style.transform.includes("scale("),
    "standalone viewer did not become fit-ready",
  );
  if (__HOST_ONLY__) {
    document.documentElement.style.setProperty("--host-safe-left", "__SAFE_LEFT__px");
    document.documentElement.style.setProperty("--host-safe-right", "__SAFE_RIGHT__px");
    await new Promise((resolve) => requestAnimationFrame(resolve));
  }
  fitButton.click();
  await new Promise((resolve) => setTimeout(resolve, 20));

  const box = svg.viewBox.baseVal;
  const ns = "http://www.w3.org/2000/svg";
  const marker = (x, y) => {
    const rect = document.createElementNS(ns, "rect");
    rect.setAttribute("x", String(x));
    rect.setAttribute("y", String(y));
    rect.setAttribute("width", "1");
    rect.setAttribute("height", "1");
    svg.appendChild(rect);
    return rect.getBoundingClientRect();
  };
  const topBoundary = marker(box.x, box.y);
  const bottomBoundary = marker(box.x, box.y + box.height - 1);
  const leftBoundary = marker(box.x, box.y + box.height / 2);
  const rightBoundary = marker(box.x + box.width - 1, box.y + box.height / 2);
  const barRect = bar.getBoundingClientRect();
  const footRect = foot.getBoundingClientRect();
  const topClearance = topBoundary.top - barRect.bottom;
  const bottomClearance = footRect.top - bottomBoundary.bottom;
  const leftClearance = leftBoundary.left - barRect.left;
  const rightClearance = barRect.right - rightBoundary.right;
  if (leftClearance < 7.5 || rightClearance < 7.5) {
    throw new Error(
      "standalone fit enters horizontal safe area: "
        + leftClearance.toFixed(2) + "/" + rightClearance.toFixed(2),
    );
  }
  if (topClearance < 8) {
    throw new Error(
      "standalone fit overlaps viewer toolbar: clearance="
        + topClearance.toFixed(2)
        + "px",
    );
  }
  if (bottomClearance < 8) {
    throw new Error(
      "standalone fit overlaps viewer footer: clearance="
        + bottomClearance.toFixed(2)
        + "px",
    );
  }
  // Emulate the widest selection menu (even combinations of available
  // actions). Every actual contextual subset must also fit within safe edges.
  const safeLeft = __SAFE_LEFT__;
  const safeRight = __SAFE_RIGHT__;
  if (innerWidth !== __WIDTH__ || innerHeight !== __HEIGHT__) {
    throw new Error("native fit CDP did not use requested CSS viewport");
  }
  if (safeLeft || safeRight) {
    const editControls = document.querySelector(".edit-controls");
    const editMenu = document.querySelector(".edit-menu");
    if (!(editControls instanceof HTMLDetailsElement) || !(editMenu instanceof HTMLElement)) {
      throw new Error("native edit-menu DOM contract missing");
    }
    editControls.hidden = false;
    editControls.open = true;
    editMenu.querySelectorAll("button").forEach((button) => { button.hidden = false; });
    await new Promise((resolve) => setTimeout(resolve, 30));
    const menuRect = editMenu.getBoundingClientRect();
    if (menuRect.width < 90
        || menuRect.left < safeLeft - 0.5
        || menuRect.right > window.innerWidth - safeRight + 0.5) {
      throw new Error(
        "native edit menu enters horizontal safe area: "
          + menuRect.left.toFixed(2) + "/"
          + menuRect.right.toFixed(2),
      );
    }
    const safeEdge = innerWidth - safeRight;
    const selection = document.querySelector("#selectionStatus");
    selection.textContent = "Element: " + "LangerKnotenname".repeat(25);
    await new Promise((resolve) => setTimeout(resolve, 30));
    const footBounds = foot.getBoundingClientRect();
    if (footBounds.left < safeLeft - 0.5
        || footBounds.right > safeEdge + 0.5
        || foot.scrollWidth > foot.clientWidth + 1) {
      throw new Error("native selection footer escapes horizontal safe area: "
        + footBounds.left.toFixed(2) + "/" + footBounds.right.toFixed(2));
    }
    for (const target of bar.querySelectorAll(
      ".view-controls button, .view-controls output, .edit-controls > summary"
    )) {
      if (!target.getClientRects().length) continue;
      const r = target.getBoundingClientRect();
      if (r.width < 1 || r.height < 1
          || r.left < safeLeft - 0.5 || r.right > safeEdge + 0.5) {
        throw new Error("native toolbar control escapes horizontal safe area: "
          + (target.id || target.tagName) + " " + r.left.toFixed(2) + "/" + r.right.toFixed(2));
      }
    }
    fitButton.click();
    const liveTop = marker(box.x, box.y).top;
    if (liveTop - bar.getBoundingClientRect().bottom < 8) {
      throw new Error("wrapped native toolbar masks fitted diagram content");
    }
  }
  document.documentElement.dataset.standaloneFitClearanceRegression = "pass";
  document.documentElement.dataset.standaloneFitTopClearance =
    topClearance.toFixed(2);
  document.documentElement.dataset.standaloneFitBottomClearance =
    bottomClearance.toFixed(2);
  document.documentElement.dataset.standaloneFitLeftClearance =
    leftClearance.toFixed(2);
  document.documentElement.dataset.standaloneFitRightClearance =
    rightClearance.toFixed(2);
} catch (error) {
  document.documentElement.dataset.standaloneFitClearanceRegression = "fail";
  document.documentElement.dataset.standaloneFitClearanceError =
    error instanceof Error ? error.message : String(error);
}
</script>
"""
    probe = (
        probe.replace("__SAFE_LEFT__", str(safe_left))
        .replace("__SAFE_RIGHT__", str(safe_right))
        .replace("__WIDTH__", str(width))
        .replace("__HEIGHT__", str(height))
        .replace("__HOST_ONLY__", "true" if host_only else "false")
    )
    index_path.write_text(
        index.replace(app_tag, app_tag + probe, 1),
        encoding="utf-8",
    )

    class QuietStandaloneFitHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietStandaloneFitHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    chrome_profile = tmp_path / f"standalone-fit-chrome-{width}x{height}"
    debug_port_file = chrome_profile / "DevToolsActivePort"
    proc = subprocess.Popen(
        [
            chrome, "--headless=new", "--no-first-run", "--disable-gpu",
            "--disable-dev-shm-usage", "--no-sandbox",
            "--remote-allow-origins=http://localhost",
            "--remote-debugging-port=0", f"--user-data-dir={chrome_profile}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        tab = None
        for _ in range(100):
            try:
                port_text = debug_port_file.read_text(encoding="utf-8").splitlines()[0]
                debug_port = int(port_text)
                with urlopen(f"http://127.0.0.1:{debug_port}/json/list", timeout=1) as response:
                    tab = next(
                        (item for item in json.load(response) if item.get("type") == "page"),
                        None,
                    )
                if tab:
                    break
            except (OSError, TimeoutError, ValueError, IndexError):
                pass
            time.sleep(0.12)
        assert tab, "native fit CDP page was not ready"
        with connect(tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            message_id = 0

            def cdp(method: str, parameters: dict | None = None) -> dict:
                nonlocal message_id
                message_id += 1
                current_id = message_id
                ws.send(json.dumps({
                    "id": current_id, "method": method, "params": parameters or {},
                }))
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    incoming = json.loads(ws.recv(timeout=max(0.1, deadline - time.monotonic())))
                    if incoming.get("id") == current_id:
                        assert "error" not in incoming, incoming.get("error")
                        return incoming.get("result", {})
                raise AssertionError("native fit CDP timeout: " + method)

            cdp("Page.enable")
            cdp("Runtime.enable")
            cdp("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": height,
                "deviceScaleFactor": 1, "mobile": False,
            })
            cdp("Page.navigate", {"url": f"http://127.0.0.1:{port}/"})
            for _ in range(120):
                value = cdp("Runtime.evaluate", {
                    "expression": (
                        "({state:document.documentElement.dataset.standaloneFitClearanceRegression||'',"
                        "error:document.documentElement.dataset.standaloneFitClearanceError||''})"
                    ),
                    "returnByValue": True,
                }).get("result", {}).get("value", {})
                if value.get("state") == "fail":
                    pytest.fail(str(value.get("error")))
                if value.get("state") == "pass":
                    break
                time.sleep(0.1)
            else:
                pytest.fail("native fit CDP probe did not complete")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.mark.parametrize("hosted_document", [False, True])
def test_native_viewer_observation_mode_scrolls_without_mutating(
    tmp_path: Path,
    hosted_document: bool,
) -> None:
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Google Chrome is required for observation-mode regression")
        raise AssertionError("unreachable")

    if hosted_document:
        source = {
            "nodes": [
                {"id": "a", "type": "text", "x": 40, "y": 60, "width": 200,
                 "height": 120, "text": "A"},
                {"id": "b", "type": "text", "x": 390, "y": 140, "width": 200,
                 "height": 120, "text": "B"},
            ],
            "edges": [{"id": "ab", "fromNode": "a", "toNode": "b"}],
        }
        model = json_canvas_to_editing_document(source, title="Beobachten")
    else:
        model = json.loads(GOLDEN.read_text(encoding="utf-8"))
    output = tmp_path / "observation-viewer"
    build_native_viewer(model, output)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert index.count(app_tag) == 1

    browser_probe = r"""
<script>
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
</script>
<script type="module" src="app.js"></script>
<script type="module">
const waitUntil = async (predicate, label, attempts = 250) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(label);
};
const firePointer = (target, type, id, x, y) => target.dispatchEvent(
  new PointerEvent(type, {
    bubbles: true, pointerId: id, pointerType: "touch",
    clientX: x, clientY: y, button: 0,
    buttons: type === "pointerup" || type === "pointercancel" ? 0 : 1,
    isPrimary: true,
  }),
);
const mutationMessages = [];
if (window.parent !== window) {
  window.parent.addEventListener("message", (event) => {
    if (event.source === window && (
      event.data?.event === "native-document-change"
      || event.data?.event === "native-document-rebuild"
    )) mutationMessages.push(event.data);
  });
}
const resultRoot = window.parent.document.documentElement;
try {
  const viewport = document.querySelector("#nativeViewport");
  const canvas = document.querySelector("#nativeCanvas");
  const svg = document.querySelector("#nativeDiagram");
  const toggle = document.querySelector("#observationMode");
  const reset = document.querySelector("#resetLayout");
  const edit = document.querySelector(".edit-controls");
  const node = svg.querySelector('[data-source-kind="node"]');
  const edge = svg.querySelector('[data-source-kind="edge"]');
  const editText = document.querySelector("#editText");
  const addNode = document.querySelector("#addNode");
  if (!node || !toggle || !reset || !edge) throw new Error("viewer fixture incomplete");
  const hosted = window.parent !== window;
  const editingLabel = hosted ? "Bearbeiten ⇄" : "Beobachten";
  const observingLabel = hosted ? "Lesen ⇄" : "Bearbeiten";
  await waitUntil(
    () => canvas.style.transform.includes("scale(") && toggle.textContent === editingLabel,
    "initial viewer not ready",
  );
  // A local layout sentinel makes accidental reset/persistence observable.
  const key = "schauwerk.native-viewer.layout.v1." + svg.dataset.inputDigest;
  localStorage.setItem(key, JSON.stringify({ sentinel: { x: 7, y: 13 } }));
  const stored = localStorage.getItem(key);
  const modelBefore = document.querySelector("#nativeModel").textContent;
  const nodeBefore = node.getAttribute("transform");
  if (window.parent !== window) {
    // Initial hosted-document publication is part of startup, not an edit.
    await waitUntil(() => mutationMessages.length > 0, "host did not receive initial state");
  }
  mutationMessages.length = 0;
  const edgePath = edge.querySelector("path");
  const edgeBefore = edgePath?.getAttribute("d");

  toggle.click();
  if (toggle.getAttribute("aria-pressed") !== "true"
      || toggle.textContent !== observingLabel
      || !reset.disabled
      || edit.hidden !== true
      || !viewport.classList.contains("is-observing")) {
    throw new Error("observation-mode controls were not locked");
  }
  if (window.parent !== window && editText && !editText.disabled) {
    throw new Error("text editing remained available while observing");
  }

  const startView = canvas.style.transform;
  firePointer(node, "pointerdown", 81, 180, 170);
  firePointer(viewport, "pointermove", 81, 310, 230);
  firePointer(viewport, "pointerup", 81, 310, 230);
  if (canvas.style.transform === startView) {
    throw new Error("touch pan starting on a node did not navigate");
  }
  const afterTouch = canvas.style.transform;
  node.dispatchEvent(new WheelEvent("wheel", {
    bubbles: true, cancelable: true, deltaY: 140, deltaX: 28,
  }));
  if (canvas.style.transform === afterTouch) {
    throw new Error("mouse wheel over a node did not scroll the viewport");
  }
  const beforeZoom = canvas.style.transform;
  document.querySelector("#zoomIn").click();
  if (canvas.style.transform === beforeZoom) {
    throw new Error("view-only zoom button did not zoom");
  }
  firePointer(node, "pointerdown", 91, 180, 170);
  firePointer(viewport, "pointerdown", 92, 230, 175);
  const beforePinch = canvas.style.transform;
  firePointer(viewport, "pointermove", 92, 340, 175);
  if (canvas.style.transform === beforePinch) {
    throw new Error("view-only two-finger pinch did not zoom");
  }
  firePointer(viewport, "pointerup", 92, 340, 175);
  firePointer(viewport, "pointerup", 91, 180, 170);

  // Even artificially dispatched mutation events must remain harmless.
  for (const id of [
    "resetLayout", "addNode", "addEdge", "editText",
    "reattachSource", "reattachTarget", "deleteSelection", "saveText",
  ]) {
    document.querySelector("#" + id)?.dispatchEvent(
      new MouseEvent("click", { bubbles: true }),
    );
  }
  node.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
  edge.dispatchEvent(new MouseEvent("dblclick", { bubbles: true }));
  node.dispatchEvent(new KeyboardEvent("keydown", {
    bubbles: true, key: "Enter",
  }));
  document.querySelector("#fitView").click();
  if (node.getAttribute("transform") !== nodeBefore
      || edgePath?.getAttribute("d") !== edgeBefore
      || document.querySelector("#nativeModel").textContent !== modelBefore
      || localStorage.getItem(key) !== stored
      || document.querySelector("#textDialog").open
      || document.querySelector("#selectionStatus").textContent !== "Keine Auswahl") {
    throw new Error("observation mode changed diagram state or selection");
  }
  await new Promise((resolve) => setTimeout(resolve, 30));
  if (mutationMessages.length !== 0) {
    throw new Error("observation mode published a document mutation");
  }

  toggle.click();
  if (toggle.getAttribute("aria-pressed") !== "false"
      || toggle.textContent !== editingLabel
      || reset.disabled
      || (edit.hidden && window.parent !== window)) {
    throw new Error("editing was not restored after observation mode");
  }
  const original = node.getAttribute("transform");
  firePointer(node, "pointerdown", 95, 180, 170);
  firePointer(viewport, "pointermove", 95, 215, 205);
  if (node.getAttribute("transform") === original) {
    throw new Error("regular drag did not resume after leaving observation mode");
  }
  // Switching modes in the middle of a drag must roll back its uncommitted edit.
  toggle.click();
  if (node.getAttribute("transform") !== original) {
    throw new Error("entering observation mode did not roll back active drag");
  }
  firePointer(viewport, "pointerup", 95, 215, 205);
  resultRoot.dataset.observerRegression = "pass";
} catch (error) {
  resultRoot.dataset.observerRegression = "fail";
  resultRoot.dataset.observerRegressionError = String(error?.message || error);
}
</script>
"""
    index_path.write_text(index.replace(app_tag, browser_probe), encoding="utf-8")
    if hosted_document:
        _write_document_probe_host(output)

    class QuietObserverHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietObserverHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = int(server.server_address[1])
    try:
        try:
            completed = subprocess.run(
                [
                    chrome, "--headless=new",
                    f"--user-data-dir={tmp_path / 'observation-chrome-profile'}",
                    "--no-first-run", "--disable-gpu", "--disable-dev-shm-usage",
                    "--no-sandbox", "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=12000", "--dump-dom",
                    f"http://127.0.0.1:{port}/"
                    + ("host.html" if hosted_document else ""),
                ],
                check=False, text=True, capture_output=True, timeout=20,
            )
        except subprocess.TimeoutExpired:
            _skip_or_fail_browser("Chrome observation-mode browser probe timed out")
            raise AssertionError("unreachable")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert completed.returncode == 0, completed.stderr
    assert 'data-observer-regression="pass"' in completed.stdout, completed.stdout
    assert 'data-observer-regression="fail"' not in completed.stdout, completed.stdout


@pytest.mark.parametrize("routing", ["simple", "smart_dense"])
def test_native_canvas_browser_extends_freeform_node_beyond_old_viewbox(
    tmp_path: Path, routing: str,
) -> None:
    """Chrome drag must keep nodes and curved/preview edges visible and saved."""
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for freeform node extension E2E")
        raise AssertionError("unreachable")
    source = {"nodes": [
        {"id": "free", "type": "text", "x": 0, "y": 0,
         "width": 180, "height": 100, "text": "Freier Knoten"},
    ], "edges": []}
    if routing == "smart_dense":
        source["nodes"].append({
            "id": "target", "type": "text", "x": 400, "y": 0,
            "width": 180, "height": 100, "text": "Ziel",
        })
        source["nodes"].extend({
            "id": f"extra_{index}", "type": "text",
            "x": 650 + (index % 8) * 32,
            "y": 360 + (index // 8) * 35,
            "width": 90, "height": 60, "text": "Weitere",
        } for index in range(32))
        source["schauwerk"] = {"edgeRouting": "smart"}
        source["edges"] = [{
            "id": "connection", "fromNode": "free", "toNode": "target",
            "label": "Dichte Vorschau", "toEnd": "arrow",
        }]
    else:
        source["nodes"].append({
            "id": "target", "type": "text", "x": -800, "y": 0,
            "width": 100, "height": 80, "text": "Ziel",
        })
        source["edges"] = [{
            "id": "connection", "fromNode": "target", "toNode": "free",
            "fromSide": "bottom", "toSide": "bottom", "toEnd": "arrow",
        }]
    document = json_canvas_to_editing_document(source)
    output = tmp_path / f"freeform-canvas-viewer-{routing}"
    build_native_viewer(
        document, output,
        serve_binding="127.0.0.1-only", public_base_path="",
    )
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    tag = '<script type="module" src="app.js"></script>'
    assert index.count(tag) == 1
    probe = r"""
<script>
Element.prototype.setPointerCapture=function(){};
Element.prototype.releasePointerCapture=function(){};
</script>
<script type="module" src="app.js"></script>
<script type="module">
const denseSmart=__DENSE_SMART__;
const waitUntil=async(predicate,label)=>{
  for(let i=0;i<240;i++){
    if(predicate())return;
    await new Promise(resolve=>setTimeout(resolve,20));
  }
  throw Error(label);
};
const fire=(target,type,x,y)=>target.dispatchEvent(new PointerEvent(type,{
  bubbles:true,cancelable:true,pointerType:"mouse",pointerId:31,
  clientX:x,clientY:y,button:0,buttons:type==="pointerup"?0:1
}));
try {
  await waitUntil(()=>
    document.querySelector('[data-source-id="free"]') &&
    document.querySelector("#nativeCanvas")?.style.transform.includes("scale("),
    "Freeform canvas not interaction ready");
  const svg=document.querySelector("#nativeDiagram");
  const canvas=document.querySelector("#nativeCanvas");
  const viewport=document.querySelector("#nativeViewport");
  const node=document.querySelector('[data-source-kind="node"][data-source-id="free"]');
  const before=svg.viewBox.baseVal;
  const old={x:before.x,y:before.y,width:before.width,height:before.height};
  const parse=()=>{
    const match=canvas.style.transform.match(
      /^translate\(([-\d.]+)px, ([-\d.]+)px\) scale\(([\d.]+)\)$/);
    if(!match)throw Error("Unexpected canvas transform");
    return match.slice(1).map(Number);
  };
  const [tx,ty,scale]=parse();
  const originalScreenX=tx+(0-old.x)*scale;
  const originalScreenY=ty+(0-old.y)*scale;
  const changes=[];
  window.addEventListener("message",event=>{
    if(event.origin===window.location.origin &&
       ["native-document-change","native-document-rebuild"].includes(event.data?.event)){
      changes.push(event.data);
    }
  });
  const rect=node.getBoundingClientRect();
  const x=(rect.left+rect.right)/2,y=(rect.top+rect.bottom)/2;
  fire(node,"pointerdown",x,y);
  fire(viewport,"pointermove",x+650,y+340);
  const next=svg.viewBox.baseVal;
  const path=svg.querySelector('[data-source-kind="edge"] path');
  if(!(path instanceof SVGPathElement))throw Error("Connection path missing");
  const curve=path.getBBox();
  if(next.x>curve.x+1 || next.y>curve.y+1 ||
     next.x+next.width<curve.x+curve.width-1 ||
     next.y+next.height<curve.y+curve.height-1)
    throw Error("Live "+(denseSmart?"deferred smart":"simple Bezier")+" connection is clipped");
  if(denseSmart &&
     svg.querySelector('[data-source-kind="edge"]')?.dataset.routingPending!=="true")
    throw Error("Dense drag did not enter deferred smart routing");
  if(next.x+next.width<=old.x+old.width+110 ||
     next.y+next.height<=old.y+old.height+100)
    throw Error("Node drag still clipped by initial SVG viewBox");
  const [newX,newY,newScale]=parse();
  if(Math.abs(originalScreenX-(newX+(0-next.x)*newScale))>0.01 ||
     Math.abs(originalScreenY-(newY+(0-next.y)*newScale))>0.01 ||
     Math.abs(newScale-scale)>1e-6)
    throw Error("Growing canvas unexpectedly moved the viewport");
  // A second long motion must survive the document-offset budget on
  // canonical save and reload, not merely expand the live SVG transform.
  const beyondLegacy=scale*16000;
  fire(viewport,"pointermove",x+beyondLegacy,y+340);
  const far=svg.viewBox.baseVal;
  if(far.x+far.width<12000)throw Error("Large live drag did not grow");
  fire(viewport,"pointerup",x+beyondLegacy,y+340);
  await waitUntil(()=>changes.some(m=>
    (m.canvas?.nodes||[]).some(n=>n.id==="free"&&n.x>10000)),
    "Native document save silently clamped offset beyond legacy 10k");
  const last=changes.filter(m=>
    (m.canvas?.nodes||[]).some(n=>n.id==="free"&&n.x>10000)).at(-1);
  const canvasX=last.canvas.nodes.find(n=>n.id==="free")?.x;
  const documentX=last.document?.nodes.find(n=>n.id==="free")?.x;
  if(!(canvasX>10000) || canvasX!==documentX)
    throw Error("Native Canvas and document coordinates diverged on save");
  document.documentElement.dataset.freeformCanvasBrowserRegression="pass";
} catch(error){
  document.documentElement.dataset.freeformCanvasBrowserRegression="fail";
  document.documentElement.dataset.freeformCanvasBrowserRegressionError=
    String(error?.message||error);
}
</script>
"""
    probe = probe.replace("__DENSE_SMART__", "true" if routing == "smart_dense" else "false")
    index_path.write_text(index.replace(tag, probe), encoding="utf-8")
    _write_document_probe_host(output, full_viewport=True)

    class QuietFreeformHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    handler = partial(QuietFreeformHandler, directory=str(output))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        completed = subprocess.run(
            [
                chrome, "--headless=new",
                f"--user-data-dir={tmp_path / 'freeform-chrome-profile'}",
                "--no-first-run", "--disable-gpu",
                "--disable-dev-shm-usage", "--no-sandbox",
                "--run-all-compositor-stages-before-draw",
                "--virtual-time-budget=8000", "--dump-dom",
                f"http://127.0.0.1:{server.server_address[1]}/host.html",
            ],
            text=True, capture_output=True, timeout=22, check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert completed.returncode == 0, completed.stderr
    assert 'data-freeform-canvas-browser-regression="pass"' in completed.stdout, (
        completed.stdout[-4000:]
    )
    assert 'data-freeform-canvas-browser-regression="fail"' not in completed.stdout


@pytest.mark.parametrize(
    ("viewport_width", "viewport_height", "safe_left", "safe_right"),
    [
        (320, 700, 64, 80),
        (320, 700, 0, 0),
        (390, 844, 0, 0),
        (810, 1080, 0, 0),
    ],
)
def test_native_canvas_search_and_relation_focus_are_view_only_in_chrome(
    tmp_path: Path, viewport_width: int, viewport_height: int,
    safe_left: int, safe_right: int,
) -> None:
    """Real browser: locate off-screen node and focus its neighbors without edits."""
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for native navigation E2E")
        raise AssertionError("unreachable")
    source = {
        "nodes": [
            {"id": "alpha", "type": "text", "x": 0, "y": 0,
             "width": 180, "height": 90, "text": "Hausgemeinschaft"},
            {"id": "beta", "type": "text", "x": 530, "y": 40,
             "width": 180, "height": 90, "text": "Gemeinschaftsprojekt"},
            {"id": "gamma", "type": "text", "x": 1900, "y": 40,
             "width": 180, "height": 90, "text": "Hausgarten"},
            {"id": "omega", "type": "text", "x": -580, "y": 460,
             "width": 180, "height": 90, "text": "Haushalt"},
            {"id": "delta", "type": "text", "x": 3900, "y": 700,
             "width": 180, "height": 90, "text": "Schleife"},
        ],
        "edges": [
            {"id": "e1", "fromNode": "alpha", "toNode": "beta",
             "label": "Eins", "toEnd": "arrow"},
            {"id": "e2", "fromNode": "beta", "toNode": "gamma",
             "label": "Zwei", "toEnd": "arrow"},
            {"id": "e3", "fromNode": "alpha", "toNode": "omega",
             "label": "Drei", "toEnd": "arrow"},
            {"id": "e4", "fromNode": "delta", "toNode": "delta",
             "label": "Schleifenverbindung mit langem Textfeld", "toEnd": "arrow"},
        ],
    }
    doc = json_canvas_to_editing_document(source)
    output = tmp_path / "navigation-viewer"
    build_native_viewer(doc, output)
    stylesheet = output / "styles.css"
    styles = stylesheet.read_text(encoding="utf-8")
    assert "env(safe-area-inset-left)" in styles
    assert "env(safe-area-inset-right)" in styles
    stylesheet.write_text(
        styles.replace("env(safe-area-inset-left)", f"{safe_left}px")
        .replace("env(safe-area-inset-right)", f"{safe_right}px"),
        encoding="utf-8",
    )
    index_path = output / "index.html"
    html = index_path.read_text(encoding="utf-8")
    tag = '<script type="module" src="app.js"></script>'
    assert html.count(tag) == 1
    probe = r"""
<script type="module" src="app.js"></script>
<script type="module">
const expectedWidth = __VIEWPORT_WIDTH__;
const safeLeft = __SAFE_LEFT__, safeRight = __SAFE_RIGHT__;
const waitUntil = async (fn, msg) => {
  for (let i=0; i<240; i++) {
    if(fn())return;
    await new Promise(done=>setTimeout(done,20));
  }
  throw Error(msg);
};
const node = id => document.querySelector(
  '[data-source-kind="node"][data-source-id="' + id + '"]');
const edge = id => document.querySelector(
  '[data-source-kind="edge"][data-source-id="' + id + '"]');
const selected = id => node(id)?.classList.contains("is-selected");
const muted = id => node(id)?.classList.contains("is-muted");
try {
  await waitUntil(() => document.querySelector("#nativeCanvas")?.style.transform.includes("scale("),
    "Native viewer did not initialize");
  const nav = document.querySelector(".view-mode-controls");
  const input = document.querySelector("#nodeSearch");
  const next = document.querySelector("#nodeSearchNext");
  const focus = document.querySelector("#focusRelations");
  const relevant = document.querySelector("#onlyRelevant");
  const output = document.querySelector("#nodeSearchStatus");
  if(nav?.hidden || !(input instanceof HTMLInputElement) ||
      !(next instanceof HTMLButtonElement) || !(focus instanceof HTMLButtonElement) ||
      !(relevant instanceof HTMLButtonElement))
    throw Error("Navigation controls missing or inaccessible");
  if(document.querySelector(".is-muted"))
    throw Error("Default rendering unexpectedly dimmed nodes");
  const canvas = document.querySelector("#nativeCanvas");
  const before = canvas.style.transform;
  nav.open=true;
  if(Math.abs(window.innerWidth - expectedWidth) > 1)
    throw Error("Wrong CSS viewport width: " + innerWidth + " expected " + expectedWidth);
  const menu = nav.querySelector(".navigation-menu").getBoundingClientRect();
  const minLeft = Math.max(6, safeLeft), maxRight = innerWidth - Math.max(6, safeRight);
  if(menu.left < minLeft - 1 || menu.right > maxRight + 1 ||
     menu.width < 100 || menu.height < 100)
    throw Error("Search popover escaped safe-area toolbar: " +
      JSON.stringify({left:menu.left,right:menu.right,width:innerWidth,
         safeLeft,safeRight}));
  if(output.getClientRects().length===0 || getComputedStyle(output).display==="none")
    throw Error("Search result feedback is hidden on the mobile document editor");
  if(parseFloat(getComputedStyle(input).fontSize)<16)
    throw Error("iOS Safari search input could trigger implicit zoom");
  input.value = "Hausgarten";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  if(!output.textContent.includes("1 Treffer"))throw Error("Search did not count exact match");
  input.dispatchEvent(new KeyboardEvent("keydown",{
    key:"Enter",bubbles:true,cancelable:true
  }));
  if(!selected("gamma"))throw Error("Enter did not select distant matched node");
  if(before === canvas.style.transform)throw Error("Search did not navigate to distant result");
  const vp=document.querySelector("#nativeViewport").getBoundingClientRect();
  const box=node("gamma").getBoundingClientRect();
  const center={x:(box.left+box.right)/2,y:(box.top+box.bottom)/2};
  if(center.x<vp.left+20 || center.x>vp.right-20 ||
     center.y<vp.top+20 || center.y>vp.bottom-20)
    throw Error("Matched node not visible after navigation");
  // The search menu is a floating overlay, not part of viewport bounds.
  // Force a real overlap so a geometry-only visibility test cannot pass.
  const menuOverlay = nav.querySelector(".view-mode-menu");
  const previousOverlayStyle = menuOverlay.getAttribute("style");
  const selectedScale = () =>
    Number(canvas.style.transform.split("scale(")[1]?.split(")")[0]);
  const beforeOcclusionScale = selectedScale();
  if (!Number.isFinite(beforeOcclusionScale) || beforeOcclusionScale <= 0)
    throw Error("Matched node zoom state unavailable");
  const positionMenuOverSelection = () => {
    const target = node("gamma").getBoundingClientRect();
    nav.open = true;
    // Translate from the popup's actual browser box rather than assuming
    // fixed-position coordinates in a transformed/embedded header.
    menuOverlay.style.transform = "";
    const origin = menuOverlay.getBoundingClientRect();
    menuOverlay.style.transform =
      `translate(${target.left - origin.left - 5}px, ${target.top - origin.top - 5}px)`;
    const popup = menuOverlay.getBoundingClientRect();
    const coveredX = Math.max(0, Math.min(target.right, popup.right) -
      Math.max(target.left, popup.left));
    const coveredY = Math.max(0, Math.min(target.bottom, popup.bottom) -
      Math.max(target.top, popup.top));
    if (coveredX * coveredY < target.width * target.height * 0.5)
      throw Error("Occlusion fixture does not cover selection: " +
        JSON.stringify({target:[target.left,target.top,target.width,target.height],
          popup:[popup.left,popup.top,popup.width,popup.height],open:nav.open}));
  };
  positionMenuOverSelection();
  next.click();
  if (nav.open) throw Error("Finding left the selected node under search popover");
  if (!selected("gamma") || Math.abs(selectedScale() - beforeOcclusionScale) > 0.00001)
    throw Error("Popover dismissal changed selection or manually chosen zoom");
  positionMenuOverSelection();
  window.dispatchEvent(new Event("resize"));
  if (nav.open) throw Error("Responsive resize left selected node under search popover");
  if (!selected("gamma") || Math.abs(selectedScale() - beforeOcclusionScale) > 0.00001)
    throw Error("Responsive popover dismissal lost selected node or zoom");
  if (previousOverlayStyle === null) menuOverlay.removeAttribute("style");
  else menuOverlay.setAttribute("style", previousOverlayStyle);
  focus.click();
  if(focus.getAttribute("aria-pressed")!=="true" ||
      !document.querySelector("#nativeDiagram")?.classList.contains("is-relation-focused"))
    throw Error("Relation focus not enabled");
  if(muted("gamma") || muted("beta") || !muted("alpha") || !muted("omega"))
    throw Error("Selected node neighborhood is incorrect");
  if(edge("e2")?.classList.contains("is-muted") ||
     !edge("e1")?.classList.contains("is-muted") ||
     !edge("e3")?.classList.contains("is-muted"))
    throw Error("Incident edge highlighting is incorrect");
  const display = element => getComputedStyle(element).display;
  relevant.click();
  if(relevant.getAttribute("aria-pressed") !== "true" ||
     !document.querySelector("#nativeDiagram")?.classList.contains("is-relevance-only") ||
     display(node("alpha")) !== "none" || display(node("omega")) !== "none" ||
     display(edge("e1")) !== "none" || display(edge("e3")) !== "none" ||
     display(node("gamma")) === "none" || display(node("beta")) === "none" ||
     display(edge("e2")) === "none")
    throw Error("Native relevance filter did not isolate the selected neighborhood");
  // "Einpassen" must use the visible relation, not the giant hidden graph.
  const fitButton = document.querySelector("#fitView");
  if (!(fitButton instanceof HTMLButtonElement) ||
      fitButton.title !== "Sichtbare Beziehungen einpassen")
    throw Error("Focused fit control lacks a scoped description");
  const canvasScale = () =>
    Number(canvas.style.transform.split("scale(")[1]?.split(")")[0]);
  const fitsViewport = id => {
    const rect = node(id).getBoundingClientRect();
    const vp = document.querySelector("#nativeViewport").getBoundingClientRect();
    return rect.width > 1 && rect.height > 1 &&
      rect.left >= vp.left - 2 && rect.right <= vp.right + 2 &&
      rect.top >= vp.top - 2 && rect.bottom <= vp.bottom + 2;
  };
  fitButton.click();
  const relevantScale = canvasScale();
  if (!fitsViewport("gamma") || !fitsViewport("beta") ||
      !Number.isFinite(relevantScale) || relevantScale <= 0)
    throw Error("Einpassen did not show the entire selected neighborhood");
  relevant.click();
  if (fitButton.title !== "Gesamtes Schaubild einpassen")
    throw Error("Full-graph fit description was not restored");
  fitButton.click();
  if (!(canvasScale() < relevantScale * 0.9) ||
      !fitsViewport("alpha") || !fitsViewport("omega"))
    throw Error("Einpassen did not restore the full-graph extent");
  // A selected isolated self-loop is larger than its endpoint rectangle.
  // Its real SVG curve and label must both remain inside the focused viewport.
  input.value = "Schleife";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  next.click();
  if (!selected("delta")) throw Error("Isolated loop node not searchable");
  relevant.click();
  fitButton.click();
  const loopPath = edge("e4")?.querySelector("path");
  const loopLabel = [...(edge("e4")?.children || [])]
    .find(child => child instanceof SVGRectElement);
  if (!(loopPath instanceof SVGPathElement) || !(loopLabel instanceof SVGRectElement))
    throw Error("Self-loop path or label missing");
  const visibleGeometry = element => {
    const rect = element.getBoundingClientRect();
    const viewport = document.querySelector("#nativeViewport").getBoundingClientRect();
    return rect.width > 1 && rect.height > 1 &&
      rect.left >= viewport.left - 2 && rect.right <= viewport.right + 2 &&
      rect.top >= viewport.top - 2 && rect.bottom <= viewport.bottom + 2;
  };
  if (!fitsViewport("delta") || !visibleGeometry(loopPath) || !visibleGeometry(loopLabel))
    throw Error("Einpassen clipped the focused self-loop or its label: " +
      JSON.stringify({
        focus:relevant.getAttribute("aria-pressed"),selection:selected("delta"),
        n:node("delta").getBoundingClientRect().toJSON(),
        path:loopPath.getBoundingClientRect().toJSON(),
        label:loopLabel.getBoundingClientRect().toJSON(),
        viewport:document.querySelector("#nativeViewport").getBoundingClientRect().toJSON(),
        scale:canvasScale(),
        pSvg:loopPath.getBBox(),
        lSvg:loopLabel.getBBox()
      }));
  edge("e4").dispatchEvent(new KeyboardEvent("keydown",{
    key:"Enter",bubbles:true,cancelable:true
  }));
  fitButton.click();
  if (!visibleGeometry(loopPath) || !visibleGeometry(loopLabel))
    throw Error("Einpassen clipped the explicitly selected edge");
  relevant.click();
  if(relevant.getAttribute("aria-pressed") !== "false" ||
     document.querySelector("#nativeDiagram")?.classList.contains("is-relevance-only") ||
     display(node("alpha")) === "none" || !muted("alpha"))
    throw Error("Turning off strict filter did not restore dimmed context");
  edge("e1").dispatchEvent(new KeyboardEvent("keydown",{
    key:"Enter",bubbles:true,cancelable:true
  }));
  if(muted("alpha") || muted("beta") || !muted("gamma") || !muted("omega"))
    throw Error("Selected edge endpoints were not focused");
  relevant.click();
  if(display(node("alpha")) === "none" || display(node("beta")) === "none" ||
     display(edge("e1")) === "none" || display(node("gamma")) !== "none" ||
     display(edge("e2")) !== "none")
    throw Error("Strict filter did not follow selected edge endpoints");
  input.value="Haus";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  if(!output.textContent.includes("3 Treffer"))throw Error("Search matches not re-evaluated");
  next.click();
  const reached = document.querySelector('[data-source-kind="node"].is-selected');
  if(!reached || display(reached) === "none")
    throw Error("Strict filter did not reveal a node found through search");
  relevant.click();
  next.click();
  const first = document.querySelector('[data-source-kind="node"].is-selected')?.dataset.sourceId;
  next.click();
  const second = document.querySelector('[data-source-kind="node"].is-selected')?.dataset.sourceId;
  if(!first || !second || first===second) throw Error("Next did not cycle matches");
  input.value="nicht vorhanden";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  if(!output.textContent.includes("Kein Treffer"))throw Error("No-match not announced");
  const still = document.querySelector('[data-source-kind="node"].is-selected')?.dataset.sourceId;
  next.click();
  if(still !== document.querySelector('[data-source-kind="node"].is-selected')?.dataset.sourceId)
    throw Error("No-match changed selection");
  focus.click();
  if(document.querySelector("#nativeDiagram")?.classList.contains("is-relation-focused") ||
     document.querySelector(".is-muted"))
    throw Error("Focus off did not restore canonical diagram visibility");
  // Enabling the strict filter automatically enables relation focus.
  relevant.click();
  if(focus.getAttribute("aria-pressed") !== "true" ||
     relevant.getAttribute("aria-pressed") !== "true")
    throw Error("Strict filter did not enable the required relation focus");
  focus.click();
  if(relevant.getAttribute("aria-pressed") !== "false" ||
     document.querySelector("#nativeDiagram")?.classList.contains("is-relevance-only") ||
     document.querySelector(".is-muted"))
    throw Error("Turning off focus did not also restore hidden elements");
  const hybrid = document.querySelector("#hybridPreview");
  if (!(hybrid instanceof HTMLButtonElement) || hybrid.hidden)
    throw Error("HTML/SVG preview unavailable for native canvas test document");
  hybrid.click();
  const layer = document.querySelector(".hybrid-layer");
  if (!(layer instanceof HTMLElement))
    throw Error("HTML/SVG preview layer not initialized");
  input.value="Hausgarten";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  next.click();
  if (!selected("gamma")) throw Error("Finding in HTML preview did not select node");
  focus.click();
  const htmlNode = id => layer.querySelector('.hybrid-node[data-source-id="' + id + '"]');
  const htmlEdge = id => layer.querySelector('.hybrid-edge-label[data-source-id="' + id + '"]');
  if(!layer.classList.contains("is-relation-focused") ||
     !htmlNode("gamma") || !htmlNode("alpha") ||
     !htmlEdge("e2") || !htmlEdge("e1"))
    throw Error("HTML relation focus controls missing");
  const opacity = element => Number.parseFloat(getComputedStyle(element).opacity);
  if(opacity(htmlNode("alpha"))>0.3 || opacity(htmlNode("gamma"))<0.9 ||
     opacity(htmlNode("beta"))<0.9 || opacity(htmlEdge("e1"))>0.3 ||
     opacity(htmlEdge("e2"))<0.9)
    throw Error("Hybrid labels failed to mirror SVG relation dimming");
  relevant.click();
  if(!layer.classList.contains("is-relevance-only") ||
     display(htmlNode("alpha")) !== "none" || display(htmlEdge("e1")) !== "none" ||
     display(htmlNode("gamma")) === "none" || display(htmlEdge("e2")) === "none")
    throw Error("HTML labels did not mirror strict relevance visibility");
  focus.click();
  if(layer.classList.contains("is-relation-focused") ||
     layer.classList.contains("is-relevance-only") ||
     relevant.getAttribute("aria-pressed") !== "false" ||
     display(htmlNode("alpha")) === "none" || display(htmlEdge("e1")) === "none" ||
     opacity(htmlNode("alpha"))<0.9 || opacity(htmlEdge("e1"))<0.9)
    throw Error("HTML preview text did not restore after focus off");
  hybrid.click();
  if(document.querySelector(".hybrid-layer"))
    throw Error("Hybrid overlay remained active after return to Native");
  input.dispatchEvent(new KeyboardEvent("keydown",{
    key:"Escape",bubbles:true,cancelable:true
  }));
  if(input.value !== "") throw Error("Escape did not clear search input");
  input.dispatchEvent(new KeyboardEvent("keydown",{
    key:"Escape",bubbles:true,cancelable:true
  }));
  if(nav.open) throw Error("Escape did not close navigation menu");
  const edits=(window.parent.__navigationMessages||[]).filter(
    event=>["native-document-change","native-document-rebuild"].includes(event?.event)
      && event.startup !== true);
  if(edits.length)throw Error("View-only actions mutated the native document");
  document.documentElement.dataset.findFocusBrowserRegression="pass";
} catch(error) {
  document.documentElement.dataset.findFocusBrowserRegression="fail";
  document.documentElement.dataset.findFocusBrowserRegressionError=String(error?.message||error);
}
</script>
"""
    probe = (
        probe.replace("__VIEWPORT_WIDTH__", str(viewport_width))
        .replace("__SAFE_LEFT__", str(safe_left))
        .replace("__SAFE_RIGHT__", str(safe_right))
    )
    index_path.write_text(html.replace(tag, probe), encoding="utf-8")
    _write_document_probe_host(output, full_viewport=True)
    host = output / "host.html"
    hosted = host.read_text(encoding="utf-8")
    assert hosted.count('window.addEventListener("message", (event) => {') == 1
    host.write_text(hosted.replace(
        'window.addEventListener("message", (event) => {',
        'window.__navigationMessages=[];'
        'window.addEventListener("message", (event) => {'
        'window.__navigationMessages.push(event.data);',
        1,
    ), encoding="utf-8")

    class QuietNavigationHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(
        QuietNavigationHandler, directory=str(output),
    ))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    from websockets.sync.client import connect

    profile = tmp_path / "navigation-profile"
    debugger_file = profile / "DevToolsActivePort"
    proc = subprocess.Popen(
        [
            chrome, "--headless=new", "--no-first-run", "--disable-gpu",
            "--disable-dev-shm-usage", "--no-sandbox",
            "--remote-allow-origins=http://localhost",
            "--remote-debugging-port=0", f"--user-data-dir={profile}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        tab = None
        for _ in range(100):
            try:
                debug_port = int(
                    debugger_file.read_text(encoding="utf-8").splitlines()[0]
                )
                with urlopen(
                    f"http://127.0.0.1:{debug_port}/json/list", timeout=1,
                ) as response:
                    tab = next(
                        (row for row in json.load(response) if row.get("type") == "page"),
                        None,
                    )
                if tab:
                    break
            except (OSError, TimeoutError, ValueError, IndexError):
                pass
            time.sleep(0.12)
        assert tab is not None, "navigation CDP browser did not become ready"
        with connect(tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            request_id = 0

            def cdp(method: str, params: dict | None = None) -> dict:
                nonlocal request_id
                request_id += 1
                current = request_id
                ws.send(json.dumps({
                    "id": current, "method": method, "params": params or {},
                }))
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    packet = json.loads(ws.recv(timeout=max(
                        0.1, deadline - time.monotonic(),
                    )))
                    if packet.get("id") == current:
                        assert "error" not in packet, packet.get("error")
                        return packet.get("result", {})
                raise AssertionError("navigation CDP timeout: " + method)

            cdp("Page.enable")
            cdp("Runtime.enable")
            cdp("Emulation.setDeviceMetricsOverride", {
                "width": viewport_width, "height": viewport_height,
                "deviceScaleFactor": 1, "mobile": False,
            })
            cdp("Page.navigate", {
                "url": f"http://127.0.0.1:{server.server_address[1]}/host.html",
            })
            for _ in range(140):
                state = cdp("Runtime.evaluate", {
                    "expression": (
                        "({width:window.innerWidth,"
                        "state:document.documentElement.dataset.findFocusBrowserRegression||'',"
                        "error:document.documentElement.dataset.findFocusBrowserRegressionError||''})"
                    ),
                    "returnByValue": True,
                }).get("result", {}).get("value", {})
                if state.get("state") == "fail":
                    pytest.fail(str(state.get("error")))
                if state.get("state") == "pass":
                    assert state.get("width") == viewport_width, state
                    break
                time.sleep(0.1)
            else:
                pytest.fail("navigation E2E did not finish at actual CSS viewport")
            if viewport_width == 810:
                # Real responsive orientation/width change after a manual
                # search. Earlier, only 40.7% of the selected node remained
                # visible at 390px on production after the resize settled.
                script = (
                    "(()=>{const d=document.querySelector('#viewer').contentDocument;"
                    "const n=d.querySelector('#nodeSearch');"
                    "n.value='Hausgarten';n.dispatchEvent(new Event('input',{bubbles:true}));"
                    "d.querySelector('#nodeSearchNext').click();"
                    "const selected=d.querySelector('[data-source-kind=node].is-selected');"
                    "return selected?.dataset.sourceId;})()"
                )
                found = cdp("Runtime.evaluate", {
                    "expression": script, "returnByValue": True,
                }).get("result", {}).get("value")
                assert found == "gamma", found
                measure = (
                    "(()=>{const d=document.querySelector('#viewer').contentDocument;"
                    "const n=d.querySelector('[data-source-id=gamma][data-source-kind=node]');"
                    "const v=d.querySelector('#nativeViewport').getBoundingClientRect();"
                    "const b=n.getBoundingClientRect();"
                    "const canvas=d.querySelector('#nativeCanvas');"
                    "const match=canvas.style.transform.match(/scale\\(([^)]+)\\)/);"
                    "return{width:d.defaultView.innerWidth,"
                    "fraction:Math.max(0,Math.min(b.right,v.right)-Math.max(b.left,v.left))/"
                    "Math.max(1,b.width),scale:match?Number(match[1]):null,"
                    "selected:n.classList.contains('is-selected'),"
                    "node:[b.left,b.right],viewport:[v.left,v.right]};})()"
                )
                def read_selected_visibility() -> dict:
                    data = cdp("Runtime.evaluate", {
                        "expression": measure, "returnByValue": True,
                    })
                    assert "exceptionDetails" not in data, data
                    return data.get("result", {}).get("value", {})

                start = read_selected_visibility()
                assert start["width"] == 810 and start["fraction"] >= 0.99, start
                assert start["selected"] and start["scale"] > 0, start
                cdp("Emulation.setDeviceMetricsOverride", {
                    "width": 390, "height": 844,
                    "deviceScaleFactor": 1, "mobile": False,
                })
                for _ in range(24):
                    narrow = read_selected_visibility()
                    if narrow.get("width") == 390 and narrow["fraction"] >= 0.99:
                        break
                    time.sleep(0.1)
                else:
                    pytest.fail("Manual search target clipped after portrait resize: "
                                + json.dumps(narrow, sort_keys=True))
                assert narrow["selected"] and narrow["scale"] == pytest.approx(
                    start["scale"], rel=1e-6,
                ), (start, narrow)
                cdp("Emulation.setDeviceMetricsOverride", {
                    "width": 810, "height": 1080,
                    "deviceScaleFactor": 1, "mobile": False,
                })
                for _ in range(24):
                    restored = read_selected_visibility()
                    if restored.get("width") == 810 and restored["fraction"] >= 0.99:
                        break
                    time.sleep(0.1)
                else:
                    pytest.fail("Search target did not recover after landscape resize: "
                                + json.dumps(restored, sort_keys=True))
                assert restored["selected"] and restored["scale"] == pytest.approx(
                    start["scale"], rel=1e-6,
                ), (start, restored)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)

def test_knowledge_map_saved_nudges_keep_certified_edge_paths(tmp_path: Path) -> None:
    """An actual stored drag must not replace card-safe gutters with cubics."""
    import runpy

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for Sinn saved-drag regression")
        raise AssertionError("unreachable")
    model = runpy.run_path(
        str(ROOT / "tests/visual/test_sinn_knowledge_map.py")
    )["_reported_sinn_19_26_model"]()
    output = tmp_path / "sinn"
    build_native_viewer(model, output)
    index = output / "index.html"
    source = index.read_text(encoding="utf-8")
    marker = '<script type="module" src="app.js"></script>'
    assert source.count(marker) == 1
    injection = r"""
<script>
const nativeSvg = document.querySelector("#nativeDiagram");
const offsets = {
  sinn: { x: 0, y: 0.9589207469713837 },
  beitrag: { x: -20.435381347809084, y: -21.517259393761293 },
  deutung: { x: 6.584346872295868, y: -30.626012619494364 },
  zufall: { x: -4.641270515548179, y: -1.7255868435150954 },
};
localStorage.setItem(
  "schauwerk.native-viewer.layout.v1." + nativeSvg.dataset.inputDigest,
  JSON.stringify(offsets)
);
</script>
<script type="module" src="app.js"></script>
<script type="module">
try {
  for (let i = 0; i < 180; i++) {
    if (document.querySelector("#nativeCanvas")?.style.transform.includes("scale(")
      && document.querySelector("#native-node-deutung")?.hasAttribute("transform")) break;
    await new Promise(done => setTimeout(done, 30));
  }
  const svg = document.querySelector("#nativeDiagram");
  if (!svg.querySelector("#native-node-deutung")?.hasAttribute("transform"))
    throw new Error("stored node offset not applied");
  for (const id of ["e11", "e20", "e26"]) {
    const path = svg.querySelector("#native-edge-" + id + " > path");
    if (!path?.getAttribute("d")?.includes(" L "))
      throw new Error(id + " corridor was replaced by cubic: " + path?.getAttribute("d"));
  }
  const edges = [...svg.querySelectorAll('[data-source-kind="edge"]')];
  const source = JSON.parse(document.querySelector("#nativeModel").textContent);
  const pairs = new Map(source.edges.map(e => [String(e.id), [String(e.from), String(e.to)]]));
  const cards = [...svg.querySelectorAll('[data-source-kind="node"]')].map(node => [
    node.dataset.sourceId, node.querySelector(":scope > rect").getBoundingClientRect()
  ]);
  for (const edge of edges) {
    const path = [...edge.children].find(el => el instanceof SVGPathElement);
    const pair = pairs.get(edge.dataset.sourceId);
    const total = path.getTotalLength();
    const matrix = path.getScreenCTM();
    for (let j = 1, n = Math.ceil(total / 8); j < n; j++) {
      const point = path.getPointAtLength(total * j / n).matrixTransform(matrix);
      for (const [id, rect] of cards) {
        if (pair.includes(id)) continue;
        if (point.x > rect.left + 2 && point.x < rect.right - 2
          && point.y > rect.top + 2 && point.y < rect.bottom - 2)
          throw new Error(edge.dataset.sourceId + " pierces " + id);
      }
    }
  }
  const labels = edges.map(edge => [
    edge.dataset.sourceId,
    [...edge.children].find(el => el instanceof SVGRectElement).getBoundingClientRect()
  ]);
  const overlap = (a,b) =>
    Math.min(a.right,b.right)-Math.max(a.left,b.left)>2 &&
    Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2;
  for (const [edge,label] of labels) for (const [id,card] of cards)
    if (overlap(label,card)) throw new Error(edge + " label overlaps " + id);
  for (let i = 0; i < labels.length; i++) for (let j = i+1; j < labels.length; j++)
    if (overlap(labels[i][1],labels[j][1]))
      throw new Error(labels[i][0] + " label overlaps " + labels[j][0]);
  document.documentElement.dataset.savedDragRegression = "pass";
} catch(error) {
  document.documentElement.dataset.savedDragRegression = "fail";
  document.documentElement.dataset.savedDragRegressionError = String(error?.message || error);
}
</script>
"""
    index.write_text(source.replace(marker, injection), encoding="utf-8")
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [chrome, "--headless=new",
             f"--user-data-dir={tmp_path / 'profile'}", "--no-first-run",
             "--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox",
             "--virtual-time-budget=18000", "--dump-dom",
             f"http://127.0.0.1:{server.server_address[1]}/"],
            capture_output=True, text=True, timeout=40, check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert proc.returncode == 0, proc.stderr
    assert 'data-saved-drag-regression="pass"' in proc.stdout, (
        proc.stdout[-2400:] + proc.stderr[-1200:]
    )





@pytest.mark.parametrize("storage_blocked", [False, True])
def test_knowledge_map_large_move_rechecks_foreign_routes_and_labels(
    tmp_path: Path, storage_blocked: bool,
) -> None:
    """A displaced hub must not cover unrelated labels or preserve pierced routes."""
    import html
    import re
    import runpy

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for Knowledge Map drag collision test")
        raise AssertionError("unreachable")
    model = runpy.run_path(
        str(ROOT / "tests/visual/test_sinn_knowledge_map.py")
    )["_reported_sinn_16_24_model"]()
    assert len(model["nodes"]) == 16 and len(model["edges"]) == 24
    output = tmp_path / "sinn"
    build_native_viewer(model, output)
    index = output / "index.html"
    source = index.read_text(encoding="utf-8")
    app_tag = '<script type="module" src="app.js"></script>'
    assert source.count(app_tag) == 1
    injection = r"""
<script>
// This large user-controlled move originally made e01's label overlap
// Beziehungen, then let unrelated e09 go straight through the moved Sinn.
const svg = document.querySelector("#nativeDiagram");
localStorage.setItem(
  "schauwerk.native-viewer.layout.v1." + svg.dataset.inputDigest,
  JSON.stringify({ sinn: { x: 0, y: 750 } })
);
Element.prototype.setPointerCapture = function () {};
Element.prototype.releasePointerCapture = function () {};
</script>
<script type="module" src="app.js"></script>
<script type="module">
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
try {
  const root = document.querySelector("#nativeDiagram");
  const canvas = document.querySelector("#nativeCanvas");
  const viewport = document.querySelector("#nativeViewport");
  const moved = document.querySelector("#native-node-sinn");
  for (let i = 0; i < 200; i++) {
    if (moved?.getAttribute("transform")?.includes("750") &&
        canvas?.style?.transform?.includes("scale(")) break;
    await delay(30);
  }
  if (!moved?.getAttribute("transform")?.includes("750"))
    throw new Error("stored hub offset missing");
  const source = JSON.parse(document.querySelector("#nativeModel").textContent);
  const endpoints = new Map(
    source.edges.map(e => [String(e.id), [String(e.from), String(e.to)]])
  );
  const inspect = () => {
    const cards = [...root.querySelectorAll('[data-source-kind="node"]')].map(n => [
      n.dataset.sourceId, n.querySelector(":scope > rect").getBoundingClientRect()
    ]);
    const edges = [...root.querySelectorAll('[data-source-kind="edge"]')];
    if (cards.length !== 16 || edges.length !== 24)
      throw new Error("source ids or relationships lost");
    const labels = edges.map(e => [
      e.dataset.sourceId,
      [...e.children].find(n => n instanceof SVGRectElement).getBoundingClientRect()
    ]);
    const overlaps = (a, b) =>
      Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 &&
      Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
    for (const [id, label] of labels) {
      for (const [nodeId, card] of cards)
        if (overlaps(label, card))
          throw new Error("label-card:" + id + ":" + nodeId);
    }
    for (let i = 0; i < labels.length; i++)
      for (let j = i + 1; j < labels.length; j++)
        if (overlaps(labels[i][1], labels[j][1]))
          throw new Error("label-label:" + labels[i][0] + ":" + labels[j][0]);
    for (const edge of edges) {
      const id = edge.dataset.sourceId;
      if (edge.dataset.routingConflict === "true" ||
          edge.dataset.labelConflict === "true")
        throw new Error("unresolved routing/label conflict:" + id);
      const path = [...edge.children].find(n => n instanceof SVGPathElement);
      if (!path) throw new Error("missing path:" + id);
      const length = path.getTotalLength();
      const matrix = path.getScreenCTM();
      if (!(length > 0 && matrix)) throw new Error("empty path:" + id);
      const n = Math.min(750, Math.max(2, Math.ceil(length / 7)));
      for (let k = 1; k < n; k++) {
        const point = path.getPointAtLength(length * k / n)
          .matrixTransform(matrix);
        for (const [nodeId, card] of cards) {
          if (endpoints.get(id).includes(nodeId)) continue;
          if (point.x > card.left + 1 && point.x < card.right - 1 &&
              point.y > card.top + 1 && point.y < card.bottom - 1)
            throw new Error("path-card:" + id + ":" + nodeId);
        }
      }
    }
  };
  inspect();
  // The release path must also recertify an unrelated edge that now touches
  // a moved card; startup-only repair is insufficient.
  const target = moved.querySelector(":scope > rect");
  const bounds = target.getBoundingClientRect();
  const x = bounds.left + bounds.width / 2;
  const y = bounds.top + bounds.height / 2;
  const type = "touch", pointerId = 37;
  const fire = (element, eventType, dy) => element.dispatchEvent(
    new PointerEvent(eventType, {
      bubbles: true, pointerId, pointerType: type, isPrimary: true,
      clientX: x, clientY: y + dy, button: 0,
      buttons: eventType === "pointerup" ? 0 : 1,
    })
  );
  const originalTransform = moved.getAttribute("transform");
  fire(target, "pointerdown", 0);
  fire(viewport, "pointermove", 42);
  fire(viewport, "pointerup", 42);
  if (moved.getAttribute("transform") === originalTransform)
    throw new Error("pointer drag did not move hub");
  await delay(25);
  inspect();
  document.documentElement.dataset.sinnMoveCollisionRegression = "pass";
} catch(error) {
  document.documentElement.dataset.sinnMoveCollisionRegression = "fail";
  document.documentElement.dataset.sinnMoveCollisionError =
    String(error?.message || error);
}
</script>
"""
    if storage_blocked:
        # The view must stay collision-free even when localStorage refuses
        # the drag receipt; persistence and render correctness are separate.
        needle = '  fire(target, "pointerdown", 0);'
        assert injection.count(needle) == 1
        injection = injection.replace(
            needle,
            '  Storage.prototype.setItem = () => { throw new Error("blocked"); };\n'
            + needle,
            1,
        )
    index.write_text(source.replace(app_tag, injection, 1), encoding="utf-8")

    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [chrome, "--headless=new",
             f"--user-data-dir={tmp_path / 'profile'}", "--no-first-run",
             "--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox",
             "--virtual-time-budget=23000", "--dump-dom",
             f"http://127.0.0.1:{server.server_address[1]}/"],
            capture_output=True, text=True, timeout=50, check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert proc.returncode == 0, proc.stderr[-1700:]
    if 'data-sinn-move-collision-regression="pass"' not in proc.stdout:
        message = re.search(
            r'data-sinn-move-collision-error="([^"]*)"', proc.stdout
        )
        pytest.fail(
            "real Chrome Sinn node move collision regression: " +
            (html.unescape(message.group(1)) if message else proc.stdout[-1300:])
        )




def test_knowledge_map_relocated_labels_remain_inside_svg_viewbox(
    tmp_path: Path,
) -> None:
    """A shifted label must neither cover a node nor escape the SVG canvas."""
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for viewBox label boundary")
        raise AssertionError("unreachable")

    app = ASSETS["app.js"]
    start = app.index("function relocateLiveEdgeLabels() {")
    end = app.index("function previouslyRoutedEdges(", start)
    solver = app[start:end]
    output = tmp_path / "label-boundary.html"
    output.write_text(
        """<!doctype html><html><meta charset="utf-8"><body>
<svg id="canvas" xmlns="http://www.w3.org/2000/svg"
     width="500" height="240" viewBox="0 0 500 240">
  <rect id="card" x="200" y="0" width="100" height="100"/>
  <rect id="label" x="200" y="5" width="100" height="30"/>
</svg>
<script>
const documentMode = false, knowledgeMapOverview = true, basicCanvasQuality = false;
const svg = document.getElementById("canvas");
const card = document.getElementById("card");
const label = document.getElementById("label");
const nodes = new Map([["node", card]]);
const edge = {labelRect:label, baseLabelX:250, baseLabelY:20,
  naturalLabelX:250, naturalLabelY:20,
  element:document.createElement("div")};
const edges = new Map([["edge", edge]]);
function liveBounds() {return {x:200,y:0,width:100,height:100};}
function nodeModelsAtLiveCoordinates() {return [];}
function placeLiveLabel(state,x,y) {
  label.setAttribute("transform", "translate("+(x-250)+" "+(y-20)+")");
}
function refreshSharedLabelCutout() {}
""" + solver + """
try {
  relocateLiveEdgeLabels();
  const labelBox = label.getBoundingClientRect();
  const canvas = svg.getBoundingClientRect();
  const cardBox = card.getBoundingClientRect();
  if (labelBox.left < canvas.left || labelBox.top < canvas.top ||
      labelBox.right > canvas.right || labelBox.bottom > canvas.bottom)
    throw new Error("label escaped viewBox");
  if (Math.min(labelBox.right,cardBox.right)-Math.max(labelBox.left,cardBox.left)>1 &&
      Math.min(labelBox.bottom,cardBox.bottom)-Math.max(labelBox.top,cardBox.top)>1)
    throw new Error("label still overlaps card");
  if (edge.element.dataset.labelConflict === "true")
    throw new Error("label marked conflict despite clear location");
  document.documentElement.dataset.boundaryLabel="pass";
} catch(e) {
  document.documentElement.dataset.boundaryLabel="fail";
  document.documentElement.dataset.boundaryError=String(e.message||e);
}
</script></body></html>
""",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [chrome, "--headless=new", "--no-first-run", "--no-sandbox",
         "--disable-gpu", "--disable-dev-shm-usage", "--dump-dom",
         output.as_uri()],
        capture_output=True, text=True, timeout=30, check=False,
    )
    assert proc.returncode == 0, proc.stderr[-1200:]
    assert 'data-boundary-label="pass"' in proc.stdout, proc.stdout[-1600:]

def test_knowledge_map_paths_must_not_pierce_own_endpoint_cards(
    tmp_path: Path,
) -> None:
    """The real SVG guard rejects source- and target-card interior crossings."""
    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for own-card route guard")
        raise AssertionError("unreachable")

    app = ASSETS["app.js"]
    start = app.index("function knowledgePathAvoidsCards(")
    end = app.index("function updateEdgeGeometry(", start)
    actual_guard = app[start:end]
    html = (
        '<!doctype html><html><body>'
        '<svg xmlns="http://www.w3.org/2000/svg" width="2000" height="1200"'
        ' viewBox="0 0 2000 1200">'
        '<path id="route" d="M 1497 343 L 1545 442.5" fill="none"/>'
        '<rect id="label" width="70" height="20"/></svg><script>'
        'const nodes=new Map([["sinn",{}],["orientierung",{}]]);'
        'const liveBounds=id=>id==="sinn"?'
        '{x:1521,y:244,width:250,height:166}:'
        '{x:300,y:200,width:100,height:140};'
        + actual_guard
        + 'const edge={from:"sinn",to:"orientierung",'
        'path:document.getElementById("route"),'
        'labelRect:document.getElementById("label")};'
        'const insideSource=knowledgePathAvoidsCards('
        'edge,"M 1497 343 L 1545 442.5",1000,800);'
        'const insideTarget=knowledgePathAvoidsCards('
        'edge,"M 250 150 L 350 280",1000,800);'
        'const safeBoundary=knowledgePathAvoidsCards('
        'edge,"M 1521 343 L 1490 343",1000,800);'
        'document.documentElement.dataset.ownCardRoute='
        '(!insideSource && !insideTarget && safeBoundary)?"pass":"fail";'
        '</script></body></html>'
    )
    case = tmp_path / "own-card.html"
    case.write_text(html, encoding="utf-8")
    result = subprocess.run(
        [
            chrome, "--headless=new", "--no-first-run", "--no-sandbox",
            "--disable-gpu", "--disable-dev-shm-usage",
            f"--user-data-dir={tmp_path / 'chrome-profile'}",
            "--virtual-time-budget=1500", "--dump-dom", case.as_uri(),
        ],
        capture_output=True, text=True, check=False, timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert 'data-own-card-route="pass"' in result.stdout, result.stdout[-1700:]


def test_knowledge_map_nudged_cubic_label_follows_both_endpoints(
    tmp_path: Path,
) -> None:
    """The label must follow the curve when both endpoint cards move together."""
    import runpy

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for cubic label regression")
        raise AssertionError("unreachable")
    model = runpy.run_path(
        str(ROOT / "tests/visual/test_sinn_knowledge_map.py")
    )["_sinn_model"]()
    output = tmp_path / "sinn"
    build_native_viewer(model, output)
    index = output / "index.html"
    source = index.read_text(encoding="utf-8")
    marker = '<script type="module" src="app.js"></script>'
    assert source.count(marker) == 1
    injection = r"""
<script>
const svg = document.querySelector("#nativeDiagram");
const original = svg.querySelector("#native-edge-e01 > path");
if (!original.getAttribute("d").includes(" C ")) {
  throw new Error("e01 fixture is not cubic");
}
window.__baseMidY = original.getPointAtLength(original.getTotalLength()/2).y;
localStorage.setItem(
  "schauwerk.native-viewer.layout.v1." + svg.dataset.inputDigest,
  JSON.stringify({erfahrung:{x:0,y:48},deutung:{x:0,y:48}})
);
</script>
<script type="module" src="app.js"></script>
<script type="module">
try {
  for (let i = 0; i < 180; i++) {
    if (document.querySelector("#native-node-erfahrung")?.hasAttribute("transform")
        && document.querySelector("#native-node-deutung")?.hasAttribute("transform"))
      break;
    await new Promise(resolve => setTimeout(resolve, 30));
  }
  const edge = document.querySelector("#native-edge-e01");
  const curve = [...edge.children].find(child => child instanceof SVGPathElement);
  const rect = [...edge.children].find(child => child instanceof SVGRectElement);
  if (!curve.getAttribute("d").includes(" C ")) {
    throw new Error("e01 moved route is no longer cubic");
  }
  const newMidY = curve.getPointAtLength(curve.getTotalLength()/2).y;
  const dyCurve = newMidY - window.__baseMidY;
  const dyLabel = rect.transform.baseVal.consolidate()?.matrix.f ?? 0;
  if (Math.abs(dyCurve - 48) > 3) {
    throw new Error("e01 path is not translated: dy=" + dyCurve +
      " route=" + edge.dataset.route);
  }
  if (Math.abs(dyLabel - dyCurve) > 5) {
    throw new Error("e01 label detached from cubic: path dy=" +
      dyCurve + " label dy=" + dyLabel);
  }
  document.documentElement.dataset.cubicLabelDragRegression = "pass";
} catch (error) {
  document.documentElement.dataset.cubicLabelDragRegression = "fail";
  document.documentElement.dataset.cubicLabelDragError =
    String(error?.message || error);
}
</script>
"""
    index.write_text(source.replace(marker, injection), encoding="utf-8")
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [
                chrome, "--headless=new",
                f"--user-data-dir={tmp_path / 'profile'}", "--no-first-run",
                "--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox",
                "--virtual-time-budget=18000", "--dump-dom",
                f"http://127.0.0.1:{server.server_address[1]}/",
            ],
            capture_output=True, text=True, timeout=40, check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert proc.returncode == 0, proc.stderr
    import re

    error = re.search(r'data-cubic-label-drag-error="([^"]+)"', proc.stdout)
    assert 'data-cubic-label-drag-regression="pass"' in proc.stdout, (
        (error.group(1) if error else "missing Chrome status") + proc.stderr[-450:]
    )

def test_knowledge_map_nudged_polyline_label_follows_both_endpoints(
    tmp_path: Path,
) -> None:
    """The label must follow the curve when both endpoint cards move together."""
    import runpy

    chrome = _chrome()
    if chrome is None:
        _skip_or_fail_browser("Chrome unavailable for polyline label regression")
        raise AssertionError("unreachable")
    model = runpy.run_path(
        str(ROOT / "tests/visual/test_sinn_knowledge_map.py")
    )["_sinn_model"]()
    output = tmp_path / "sinn"
    build_native_viewer(model, output)
    index = output / "index.html"
    source = index.read_text(encoding="utf-8")
    marker = '<script type="module" src="app.js"></script>'
    assert source.count(marker) == 1
    injection = r"""
<script>
const svg = document.querySelector("#nativeDiagram");
const original = svg.querySelector("#native-edge-e13 > path");
if (!original.getAttribute("d").includes(" L ")) {
  throw new Error("e13 fixture is not polyline");
}
window.__baseMidY = original.getPointAtLength(original.getTotalLength()/2).y;
localStorage.setItem(
  "schauwerk.native-viewer.layout.v1." + svg.dataset.inputDigest,
  JSON.stringify({handeln:{x:0,y:-48},wirksamkeit:{x:0,y:-48}})
);
</script>
<script type="module" src="app.js"></script>
<script type="module">
try {
  for (let i = 0; i < 180; i++) {
    if (document.querySelector("#native-node-handeln")?.hasAttribute("transform")
        && document.querySelector("#native-node-wirksamkeit")?.hasAttribute("transform"))
      break;
    await new Promise(resolve => setTimeout(resolve, 30));
  }
  const edge = document.querySelector("#native-edge-e13");
  const curve = [...edge.children].find(child => child instanceof SVGPathElement);
  const rect = [...edge.children].find(child => child instanceof SVGRectElement);
  if (!curve.getAttribute("d").includes(" L ")) {
    throw new Error("e13 moved route is no longer polyline");
  }
  const newMidY = curve.getPointAtLength(curve.getTotalLength()/2).y;
  const dyCurve = newMidY - window.__baseMidY;
  const dyLabel = rect.transform.baseVal.consolidate()?.matrix.f ?? 0;
  if (Math.abs(dyCurve + 48) > 3) {
    throw new Error("e13 path is not translated: dy=" + dyCurve +
      " route=" + edge.dataset.route);
  }
  if (Math.abs(dyLabel - dyCurve) > 5) {
    throw new Error("e13 label detached from polyline: path dy=" +
      dyCurve + " label dy=" + dyLabel);
  }
  document.documentElement.dataset.polylineLabelDragRegression = "pass";
} catch (error) {
  document.documentElement.dataset.polylineLabelDragRegression = "fail";
  document.documentElement.dataset.polylineLabelDragError =
    String(error?.message || error);
}
</script>
"""
    index.write_text(source.replace(marker, injection), encoding="utf-8")
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        proc = subprocess.run(
            [
                chrome, "--headless=new",
                f"--user-data-dir={tmp_path / 'profile'}", "--no-first-run",
                "--disable-gpu", "--disable-dev-shm-usage", "--no-sandbox",
                "--virtual-time-budget=18000", "--dump-dom",
                f"http://127.0.0.1:{server.server_address[1]}/",
            ],
            capture_output=True, text=True, timeout=40, check=False,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
    assert proc.returncode == 0, proc.stderr
    import re

    error = re.search(r'data-polyline-label-drag-error="([^"]+)"', proc.stdout)
    assert 'data-polyline-label-drag-regression="pass"' in proc.stdout, (
        (error.group(1) if error else "missing Chrome status") + proc.stderr[-450:]
    )
