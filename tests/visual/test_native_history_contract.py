"""Regression boundaries for bounded JSON Canvas undo/redo."""
from __future__ import annotations

from pathlib import Path

from schauwerk.visual.standalone_editor import build_standalone_editor


def test_native_history_protocol_and_limits(tmp_path: Path) -> None:
    output = tmp_path / "editor"
    build_standalone_editor(output)
    html = (output / "index.html").read_text(encoding="utf-8")
    host = (output / "app.js").read_text(encoding="utf-8")
    viewer = (output / "native").exists()
    assert 'id="nativeHistoryControls"' in html
    assert 'id="nativeUndoButton"' in html
    assert 'id="nativeRedoButton"' in html
    assert "NATIVE_HISTORY_MAX_STATES = 24" in host
    assert "NATIVE_HISTORY_MAX_TOTAL_CHARS = 8 * 1024 * 1024" in host
    assert "nativeHistoryObservationMode" in host
    assert "let nativeFrameReady = false;" in host
    assert "!nativeFrameReady || !editorReady || nativeCanvasRenderStale" in host
    assert 'if (startupSync && activeEngine === "native" && !nativeCanvasRenderStale)' in host
    assert "nativeFrameReady = true;" in host
    assert "pendingNativeReadyStatus = null;" in host
    assert "readyStatus = pendingNativeReadyStatus;" in host
    assert 'setStatus("Ansicht wird geladen …");' in host
    assert "if (!preserveActiveFrame) resetNativeHistory();" in host
    assert 'message.event === "native-document-rebuild"' in host
    assert 'message.event === "native-document-change"' in host
    assert 'message.event === "native-observation-mode"' in host
    assert 'message.event === "native-history-command"' in host
    assert "pendingNativeRebuildHistory = pendingRebuild;" in host
    assert "if (pendingNativeRebuildHistory !== pendingRebuild) return;" in host
    assert "pushNativeHistory(nativeUndoStack, pendingRebuild.previous);" in host
    assert "nativeUndoStack = [];" in host
    assert "nativeRedoStack = [];" in host
    assert not viewer  # Native viewer remains served by the API, not bundled in the shell.


def test_native_viewer_exposes_observer_and_history_keyboard_contract() -> None:
    from schauwerk.resources.native_viewer.assets import ASSETS

    script = ASSETS["app.js"]
    if isinstance(script, bytes):
        script = script.decode("utf-8")
    assert 'event: "native-observation-mode"' in script
    assert 'event: "native-history-command"' in script
    assert 'window.parent.postMessage(' in script
    assert 'event.altKey || event.isComposing || textDialog?.open' in script



def test_native_history_browser_undo_redo(tmp_path: Path, monkeypatch) -> None:
    """Exercise actual Canvas edits, history and observer mode through the served shell."""
    import json
    import os
    import shutil
    import subprocess
    import threading
    import time
    from functools import partial
    from http.server import ThreadingHTTPServer
    from urllib.request import urlopen

    import pytest
    from websockets.sync.client import connect

    from schauwerk.visual.standalone_editor import _EditorRequestHandler

    if os.environ.get("CI") and __import__("sys").version_info[:2] != (3, 12):
        pytest.skip("full Chrome native history runs in the 3.12 CI lane")
    chrome = shutil.which("google-chrome") or shutil.which("google-chrome-stable")
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Google Chrome required in the native history CI lane")
        pytest.skip("Google Chrome unavailable")

    # The API spawns an isolated native-viewer process; both processes must
    # import *this checkout*, not a previously editable-installed repository.
    monkeypatch.setenv("PYTHONPATH", str(Path(__file__).resolve().parents[2] / "src"))
    output = tmp_path / "editor"
    build_standalone_editor(output)
    probe = r"""
const wait = async (predicate, label) => {
  for (let attempt = 0; attempt < 450; attempt += 1) {
    try { if (predicate()) return; } catch (_) { /* frame is being replaced */ }
    await new Promise((resolve) => setTimeout(resolve, 25));
  }
  throw new Error(label + " | state=" + JSON.stringify({
    nodeCount: nodeCount(),
    undoDisabled: document.querySelector("#nativeUndoButton")?.disabled,
    redoDisabled: document.querySelector("#nativeRedoButton")?.disabled,
    frameReadyState: frameDoc()?.readyState,
    frameStatus: frameDoc()?.querySelector("#status")?.textContent,
    frameAddDisabled: frameDoc()?.querySelector("#addNode")?.disabled,
    status: document.querySelector("#status")?.textContent,
    error: document.querySelector("#error")?.textContent,
    frameInert: document.querySelector("#editorFrame")?.inert,
    frameUrl: frameDoc()?.URL,
  }));
};
const frameDoc = () => document.querySelector("#editorFrame")?.contentDocument;
const nodeCount = () => frameDoc()?.querySelectorAll('[data-source-kind="node"]').length;
try {
  const undo = document.querySelector("#nativeUndoButton");
  const redo = document.querySelector("#nativeRedoButton");
  const menu = document.querySelector(".workspace-tools-menu");
  if (!undo || !redo || !menu) throw new Error("History buttons are missing");
  document.querySelector("#blankButton").click();
  if (!document.querySelector("#editorFrame")?.inert) {
    throw new Error("Canvas became interactive before its initial history snapshot");
  }
  await wait(() => {
    const frame = document.querySelector("#editorFrame");
    const viewer = frameDoc();
    const add = viewer?.querySelector("#addNode");
    return frame && !frame.inert && viewer?.readyState === "complete" && add &&
      !add.hidden && !add.disabled &&
      viewer.querySelector("#status")?.textContent?.includes("Ansicht angepasst");
  }, "Native viewer startup acknowledgement did not unlock editing");
  if (!menu.hidden || !undo.disabled || !redo.disabled
      || !undo.getClientRects().length || !redo.getClientRects().length) {
    throw new Error("Empty native workspace exposed enabled history");
  }
  if (!frameDoc().querySelector("#observationMode")) {
    throw new Error("Current native viewer observation mode is missing");
  }

  frameDoc().querySelector("#addNode").click();
  await wait(() => nodeCount() === 0 && undo.disabled &&
    !document.querySelector("#nativeRetryButton")?.hidden &&
    document.querySelector("#editorFrame")?.inert,
    "Rejected rebuild did not expose an inert original frame and retry");
  const pendingDraft = JSON.parse(
    localStorage.getItem("schauwerk.native-schaubild.draft.v1") || "null"
  );
  if (pendingDraft?.nativeCanvas?.nodes?.length !== 1) {
    throw new Error("Failed rebuild did not preserve its edited candidate");
  }
  document.querySelector("#nativeRetryButton").click();
  await wait(() => nodeCount() === 1 && !undo.disabled &&
    document.querySelector("#nativeRetryButton")?.hidden &&
    !document.querySelector("#editorFrame")?.inert,
    "Successful rebuild retry did not commit the undo preimage");
  if (!menu.hidden || !redo.disabled
      || !undo.getClientRects().length || !redo.getClientRects().length) {
    throw new Error("Direct edit history state invalid");
  }

  // A rejected user import must preserve the currently active history.
  document.querySelector("#sourceInput").value = "{invalid json";
  document.querySelector("#openPasteButton").click();
  if (nodeCount() !== 1 || undo.disabled || !redo.disabled ||
      !document.querySelector("#error")?.textContent?.includes("Format nicht erkannt")) {
    throw new Error("Invalid import discarded active native document or history");
  }

  // The test server also rejects the first undo render once. The original
  // rendered frame, history entry and locally saved draft must survive.
  undo.click();
  await wait(() => nodeCount() === 1 && !undo.disabled && redo.disabled &&
    !document.querySelector("#editorFrame")?.inert &&
    document.querySelector("#nativeRetryButton")?.hidden &&
    document.querySelector("#error")?.textContent?.includes(
      "Rückgängig konnte nicht übernommen werden"),
    "Rejected undo did not restore the previous live state");
  const retainedDraft = JSON.parse(
    localStorage.getItem("schauwerk.native-schaubild.draft.v1") || "null"
  );
  if (retainedDraft?.nativeCanvas?.nodes?.length !== 1) {
    throw new Error("Rejected undo lost the previous saved document");
  }

  // Manual zoom/pan is view-only. Undo and Redo must retain its exact
  // transform even though the native renderer replaces the document iframe.
  const priorFitView = frameDoc().querySelector("#nativeCanvas").style.transform;
  frameDoc().querySelector("#zoomIn").click();
  const manualView = frameDoc().querySelector("#nativeCanvas").style.transform;
  if (!manualView || manualView === priorFitView) {
    throw new Error("Manual zoom did not change the native viewport");
  }
  undo.click();
  await wait(() => nodeCount() === 0 && !redo.disabled &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform === manualView,
    "Undo lost the user's manual viewport");
  redo.click();
  await wait(() => nodeCount() === 1 && !undo.disabled &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform === manualView,
    "Redo lost the user's manual viewport");
  undo.click();
  await wait(() => nodeCount() === 0 && !redo.disabled &&
    !document.querySelector("#editorFrame")?.inert &&
    frameDoc()?.querySelector("#addNode")?.disabled === false &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform === manualView,
    "Second undo did not preserve the manual viewport or an editable Canvas");
  frameDoc().querySelector("#addNode").click();
  await wait(() => nodeCount() === 1 && redo.disabled && !undo.disabled,
    "New branch kept stale redo");

  const viewer = frameDoc();
  const source = viewer.querySelector("#nativeModel").textContent;
  viewer.querySelector("#observationMode").click();
  await wait(() => undo.disabled, "Observation did not disable undo");
  if (viewer.querySelector("#nativeModel").textContent !== source) {
    throw new Error("Observation changed document source");
  }
  viewer.querySelector("#observationMode").click();
  await wait(() => !undo.disabled, "Editing mode did not reenable undo");

  frameDoc().defaultView.dispatchEvent(new KeyboardEvent("keydown", {
    key: "z", ctrlKey: true, bubbles: true, cancelable: true,
  }));
  await wait(() => nodeCount() === 0 && !redo.disabled &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform === manualView,
    "Ctrl+Z from viewer lost the manual view");
  // Starting a separate diagram must not inherit the previous document's zoom.
  document.querySelector("#homeLink").click();
  await wait(() => document.querySelector("#startView")?.hidden === false,
    "Returning home did not close the old native document");
  document.querySelector("#blankButton").click();
  await wait(() => frameDoc()?.readyState === "complete" &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform &&
    frameDoc()?.querySelector("#nativeCanvas")?.style.transform !== manualView,
    "A new diagram incorrectly inherited the previous document's manual view");

  // A failed render keeps the old iframe inert and exposes Retry. Leaving for
  // a NEW diagram must not transfer this abandoned view to that document.
  frameDoc().querySelector("#zoomIn").click();
  const abandonedView = frameDoc().querySelector("#nativeCanvas").style.transform;
  document.querySelector("#editorFrame").inert = true;
  document.querySelector("#nativeRetryButton").hidden = false;
  document.querySelector("#homeLink").click();
  await wait(() => document.querySelector("#startView")?.hidden === false,
    "Failed-render navigation did not return home");
  document.querySelector("#blankButton").click();
  await wait(() => frameDoc()?.readyState === "complete" &&
    frameDoc()?.querySelector("#addNode")?.disabled === false &&
    document.querySelector("#status")?.textContent?.includes("Bereit"),
    "Native viewer did not restart after abandoning the failed render");
  if (frameDoc().querySelector("#nativeCanvas").style.transform === abandonedView) {
    throw new Error("New diagram inherited abandoned failed-render viewport");
  }

  // The actual product shell must admit, edit, save and export a Canvas
  // exceeding all former quality thresholds, without losing its extensions.
  const large = {
    schauwerk: {edgeRouting: "smart", customPreference: "preserve"},
    customTopLevel: {keep: true},
    nodes: [
      ...Array.from({length: 33}, (_, i) => ({
        id: "g" + i, type: "group", label: "Gruppe " + i,
        x: i * 350, y: -300, width: 320, height: 250,
      })),
      ...Array.from({length: 129}, (_, i) => ({
        id: "n" + i, type: "text", text: "Knoten " + i,
        x: (i % 20) * 300, y: Math.floor(i / 20) * 180,
        width: 240, height: 130, custom: i,
      })),
    ],
    edges: Array.from({length: 257}, (_, i) => ({
      id: "e" + i, fromNode: "n" + (i % 129), toNode: "n" + ((i + 1) % 129),
      label: "Kante " + i, customEdge: {i},
    })),
  };
  const canonical = value => JSON.stringify(value, (_key, v) =>
    v && typeof v === "object" && !Array.isArray(v)
      ? Object.fromEntries(Object.keys(v).sort().map(key => [key, v[key]])) : v);
  const model = () => JSON.parse(frameDoc()?.querySelector("#nativeModel")?.textContent || "{}");
  const saved = () => JSON.parse(
    localStorage.getItem("schauwerk.native-schaubild.draft.v1") || "null"
  )?.nativeCanvas;
  const isReady = () => !document.querySelector("#editorFrame")?.inert &&
    frameDoc()?.readyState === "complete" &&
    frameDoc()?.querySelector("#addNode")?.disabled === false;
  const openCanvas = async (value, label) => {
    document.querySelector("#homeLink").click();
    await wait(() => document.querySelector("#startView")?.hidden === false, "Large Canvas home");
    document.querySelector("#sourceInput").value = JSON.stringify(value);
    document.querySelector("#openPasteButton").click();
    await wait(() => isReady() && canonical(model().source) === canonical(value), label);
  };
  // Cross the quality threshold in the actual served editor and back via
  // history. A static SVG-only test cannot prove a fresh viewer tier.
  const boundary = {
    schauwerk: {edgeRouting: "smart"},
    nodes: Array.from({length: 128}, (_, i) => ({
      id: "b" + i, type: "text", text: "Grenze " + i,
      x: (i % 16) * 300, y: Math.floor(i / 16) * 180,
      width: 240, height: 130,
    })),
    edges: [],
  };
  const quality = () => frameDoc()?.querySelector("#nativeDiagram")?.dataset.canvasQuality;
  const routing = () => frameDoc()?.querySelector("#smartRouting");
  const regularSmart = () => isReady() && !quality() &&
    routing()?.disabled === false && routing()?.getAttribute("aria-pressed") === "true";
  const basicSmart = () => isReady() && quality() === "basic" &&
    routing()?.disabled === true &&
    routing()?.textContent === "Kantenführung: vereinfacht" &&
    routing()?.getAttribute("aria-label")?.includes("Kantenführung: vereinfacht") &&
    routing()?.getAttribute("aria-label")?.includes(
      "Gespeicherte intelligente Kantenführung: Ein") &&
    !routing()?.hasAttribute("aria-pressed");
  await openCanvas(boundary, "Threshold boundary import");
  await wait(regularSmart, "128 nodes must retain smart routing");
  frameDoc().querySelector("#addNode").click();
  await wait(() => basicSmart() && model().nodes?.length === 129 && !undo.disabled &&
    saved()?.nodes?.length === 129, "129th node must rebuild into basic quality");
  const beforeDisabledClick = canonical(model().source);
  routing().click();
  await new Promise(resolve => setTimeout(resolve, 25));
  if (canonical(model().source) !== beforeDisabledClick ||
      canonical(saved()) !== beforeDisabledClick ||
      model().source.schauwerk.edgeRouting !== "smart")
    throw new Error("disabled quality status changed persisted routing preference");
  undo.click();
  await wait(() => regularSmart() && canonical(model().source) === canonical(boundary) &&
    canonical(saved()) === canonical(boundary) && !redo.disabled,
    "Undo across threshold must restore smart routing");
  redo.click();
  await wait(() => basicSmart() && canonical(model().source) === beforeDisabledClick &&
    canonical(saved()) === beforeDisabledClick, "Redo across threshold must restore basic quality");
  await openCanvas(large, "Large Canvas import lost content or failed");
  if (frameDoc().querySelector("#nativeDiagram")?.dataset.canvasQuality !== "basic" ||
      frameDoc().querySelector("#smartRouting")?.textContent !== "Kantenführung: vereinfacht")
    throw new Error("Large Canvas quality fallback is not visible");
  frameDoc().querySelector("#addNode").click();
  await wait(() => isReady() && model().nodes?.length === 163 && !undo.disabled &&
    saved()?.nodes?.length === 163, "Large Canvas create and local save");
  const editedLarge = model().source;
  if (canonical(editedLarge.nodes.slice(0, -1)) !== canonical(large.nodes) ||
      canonical(editedLarge.edges) !== canonical(large.edges) ||
      canonical(editedLarge.schauwerk) !== canonical(large.schauwerk) ||
      canonical(editedLarge.customTopLevel) !== canonical(large.customTopLevel) ||
      canonical(saved()) !== canonical(editedLarge))
    throw new Error("Large Canvas edit changed unrelated source or save");
  undo.click();
  await wait(() => isReady() && canonical(model().source) === canonical(large) &&
    canonical(saved()) === canonical(large) && !redo.disabled, "Large Canvas undo");
  redo.click();
  await wait(() => isReady() && canonical(model().source) === canonical(editedLarge) &&
    canonical(saved()) === canonical(editedLarge) && !undo.disabled, "Large Canvas redo");
  // The product CSP intentionally does not allow fetching blob: URLs.
  // Capture the exact download Blob created by the real export handler.
  const realCreateObjectURL = URL.createObjectURL;
  let exportBlob = null, exportUrl = null;
  URL.createObjectURL = function(blob) {
    exportBlob = blob;
    exportUrl = realCreateObjectURL.call(URL, blob);
    return exportUrl;
  };
  document.querySelector(".workspace-export-menu").open = true;
  try {
    document.querySelector("#projectButton").click();
    await wait(() => exportBlob && !document.querySelector("#downloadLink").hidden &&
      document.querySelector("#downloadLink").href === exportUrl, "Large Canvas export");
  } finally { URL.createObjectURL = realCreateObjectURL; }
  const exportedLarge = JSON.parse(await exportBlob.text());
  if (canonical(exportedLarge) !== canonical(editedLarge))
    throw new Error("Large Canvas export lost content");
  await openCanvas(exportedLarge, "Large Canvas exported file did not reimport");
  document.documentElement.dataset.nativeHistoryBrowser = "pass";
} catch (error) {
  document.documentElement.dataset.nativeHistoryBrowser = "fail";
  document.documentElement.dataset.nativeHistoryError = String(error?.message || error);
}
"""
    class _OneTransientHistoryFailure(_EditorRequestHandler):
        render_requests = 0

        def do_POST(self) -> None:  # noqa: N802
            if self.path == "/api/native-viewer":
                type(self).render_requests += 1
                if type(self).render_requests in {2, 4}:
                    self._send_json(503, {"error": "synthetic transient render failure"})
                    return
            super().do_POST()

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(_OneTransientHistoryFailure, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    profile = tmp_path / "chrome-profile"
    active_port = profile / "DevToolsActivePort"
    proc = subprocess.Popen(
        [
            chrome, "--headless=new", "--no-first-run", "--no-sandbox",
            "--disable-gpu", "--disable-dev-shm-usage",
            "--remote-allow-origins=http://localhost",
            "--remote-debugging-port=0", f"--user-data-dir={profile}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        tab = None
        for _ in range(100):
            try:
                port = int(active_port.read_text(encoding="utf-8").splitlines()[0])
                with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as response:
                    pages = json.load(response)
                tab = next((item for item in pages if item.get("type") == "page"), None)
                if tab is not None:
                    break
            except (OSError, ValueError, IndexError):
                pass
            time.sleep(0.12)
        assert tab is not None, "Chrome did not launch"

        with connect(tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            counter = 0

            def cdp(method: str, params: dict) -> dict:
                nonlocal counter
                counter += 1
                expected = counter
                ws.send(json.dumps({"id": expected, "method": method, "params": params}))
                deadline = time.monotonic() + 75
                while time.monotonic() < deadline:
                    try:
                        message = json.loads(ws.recv(timeout=10))
                    except TimeoutError:
                        continue
                    if message.get("id") == expected:
                        assert "error" not in message, message["error"]
                        return message.get("result", {})
                raise AssertionError("Chrome CDP timed out: " + method)

            cdp("Page.navigate", {"url": f"http://127.0.0.1:{server.server_address[1]}/"})
            expression = (
                "(async()=>{ await new Promise(resolve=>{"
                "if(document.readyState==='complete')resolve();"
                "else window.addEventListener('load',resolve,{once:true});"
                "});" + probe
                + "return {state:document.documentElement.dataset.nativeHistoryBrowser,"
                "error:document.documentElement.dataset.nativeHistoryError};})()"
            )
            evaluated = cdp("Runtime.evaluate", {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": True,
            })
            assert "exceptionDetails" not in evaluated, evaluated.get("exceptionDetails")
            result = evaluated.get("result", {}).get("value", {})
            if result.get("state") != "pass":
                print("BROWSER_DIAG", json.dumps(result, ensure_ascii=False), flush=True)
            assert result.get("state") == "pass", result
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


def test_hosted_native_viewer_serves_every_browser_import() -> None:
    """The hosted API must not 404 modules emitted by the viewer bundler."""
    from schauwerk.resources.native_viewer.assets import ASSETS
    from schauwerk.visual.standalone_editor import _NATIVE_BUNDLE_FILES

    for name in (
        "app.js", "hybrid-preview.js", "interaction.js", "smart-router.js", "styles.css",
    ):
        assert name in ASSETS
        assert _NATIVE_BUNDLE_FILES[name] == name
