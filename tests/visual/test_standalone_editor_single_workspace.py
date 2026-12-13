# ruff: noqa: E501
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

import pytest

from schauwerk.visual.standalone_editor import _EditorRequestHandler, build_standalone_editor


def _run_workspace_browser_probe(
    chrome: str,
    output: Path,
    tmp_path: Path,
    width: int,
    height: int,
    result_key: str,
    error_key: str,
    *,
    timeout_seconds: float,
    handler_class: type[_EditorRequestHandler] = _EditorRequestHandler,
) -> None:
    """Wait for the probe, not for unrelated external iframe load completion."""
    from websockets.sync.client import connect

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(handler_class, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    chrome_profile = tmp_path / "chrome-profile"
    debug_port_file = chrome_profile / "DevToolsActivePort"
    chrome_env = dict(os.environ)
    if not os.environ.get("CI"):
        chrome_env.update({
            "HOME": str(tmp_path / "home"),
            "XDG_CONFIG_HOME": str(tmp_path / "xdg-config"),
            "XDG_CACHE_HOME": str(tmp_path / "xdg-cache"),
        })
    proc = None
    try:
        proc = subprocess.Popen(
            [
                chrome, "--headless=new", "--no-first-run", "--disable-gpu",
                "--disable-dev-shm-usage", "--no-sandbox", "--disable-background-networking",
                "--remote-allow-origins=http://localhost", "--remote-debugging-port=0",
                f"--user-data-dir={chrome_profile}", "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=chrome_env,
        )
        tab = None
        for _ in range(100):
            assert proc.poll() is None, "Chrome exited before DevTools startup"
            try:
                debug_port = int(debug_port_file.read_text(encoding="utf-8").splitlines()[0])
                if not 1 <= debug_port <= 65535:
                    raise ValueError("invalid Chrome debugging port")
                with urlopen(f"http://127.0.0.1:{debug_port}/json/list", timeout=1) as response:
                    tabs = json.load(response)
                tab = next((item for item in tabs if item.get("type") == "page"), None)
                if tab:
                    break
            except (OSError, TimeoutError, ValueError, IndexError):
                pass
            time.sleep(0.12)
        assert tab, "Chrome DevTools page was not ready"

        with connect(tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            message_id = 0

            def cdp(method: str, parameters: dict | None = None) -> dict:
                nonlocal message_id
                message_id += 1
                expected_id = message_id
                ws.send(json.dumps({
                    "id": expected_id, "method": method, "params": parameters or {},
                }))
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    timeout = min(10, max(0.1, deadline - time.monotonic()))
                    try:
                        message = json.loads(ws.recv(timeout=timeout))
                    except TimeoutError:
                        continue
                    if message.get("id") == expected_id:
                        assert "error" not in message, message.get("error")
                        return message.get("result", {})
                raise AssertionError("Chrome DevTools response timed out: " + method)

            cdp("Page.enable")
            cdp("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": height,
                "deviceScaleFactor": 1, "mobile": False,
            })
            cdp("Page.navigate", {"url": f"http://127.0.0.1:{server.server_address[1]}/"})
            expression = (
                "({state:document.documentElement?.dataset[" + json.dumps(result_key) + "]||'',"
                "error:document.documentElement?.dataset[" + json.dumps(error_key) + "]||'',"
                "width:innerWidth,height:innerHeight})"
            )
            deadline = time.monotonic() + timeout_seconds
            result = {}
            while time.monotonic() < deadline:
                evaluated = cdp("Runtime.evaluate", {
                    "expression": expression, "returnByValue": True,
                })
                result = evaluated.get("result", {}).get("value", {})
                if result.get("state") == "fail":
                    pytest.fail(str(result.get("error")))
                if result.get("state") == "pass":
                    assert (result["width"], result["height"]) == (width, height)
                    return
                time.sleep(0.1)
            pytest.fail(f"real workspace probe {result_key} did not finish: {result}")
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.mark.parametrize(
    ("width", "height", "bottom_y"),
    [
        (1366, 900, 1280),
        (1024, 768, 1280),
        (844, 390, 1280),
        (768, 1024, 1280),
        (431, 844, 1280),
        (390, 844, 1280),
        (390, 844, 4000),
        (390, 844, 5000),
    ],
)
def test_single_workspace_browser_uses_full_canvas_and_keeps_native_actions_reachable(
    tmp_path: Path,
    width: int,
    height: int,
    bottom_y: int,
) -> None:
    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("single-workspace browser geometry is covered on the Python 3.12 CI lane")

    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Chrome/Chromium is required in CI for single-workspace geometry")
        pytest.skip("Chrome/Chromium is not installed")

    output = tmp_path / "editor"
    build_standalone_editor(output)

    probe_js = r"""
const waitUntil = async (predicate, label, attempts = 600) => {
  for (let index = 0; index < attempts; index += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(label);
};
const almost = (actual, expected, tolerance = 2) =>
  Math.abs(Number(actual) - Number(expected)) <= tolerance;

try {
  const source = {
    nodes: [
      {id: "a", type: "text", x: 0, y: 0, width: 220, height: 120, text: "Alpha"},
      {id: "b", type: "text", x: 0, y: 640, width: 220, height: 120, text: "Beta"},
      {id: "c", type: "text", x: 0, y: __BOTTOM_Y__, width: 220, height: 120, text: "Gamma"},
    ],
    edges: [
      {id: "ab", fromNode: "a", toNode: "b", toEnd: "arrow", label: "verbindet"},
      {id: "bc", fromNode: "b", toNode: "c", toEnd: "arrow", label: "führt zu"},
    ],
  };
  document.querySelector("#sourceInput").value = JSON.stringify(source);
  document.querySelector("#openPasteButton").click();

  await waitUntil(() => {
    const frame = document.querySelector("#editorFrame");
    return (
      !document.querySelector("#workspace").hidden &&
      document.querySelector("#startView").hidden &&
      frame?.src?.includes("/native/") &&
      frame.contentDocument?.readyState === "complete" &&
      frame.contentDocument?.querySelector("#nativeViewport") &&
      frame.contentDocument?.querySelector('[data-source-id="a"]')
    );
  }, "native single workspace did not become ready");

  const workspace = document.querySelector("#workspace");
  const stage = document.querySelector(".editor-stage");
  const frame = document.querySelector("#editorFrame");
  const workspaceRect = workspace.getBoundingClientRect();
  const stageRect = stage.getBoundingClientRect();
  const frameRect = frame.getBoundingClientRect();

  if (document.querySelector("#fullscreenButton")) {
    throw new Error("fullscreen toggle survived in the product workspace");
  }
  if (!almost(workspaceRect.width, innerWidth) || !almost(workspaceRect.height, innerHeight)) {
    throw new Error(`workspace does not fill viewport: ${workspaceRect.width}x${workspaceRect.height} vs ${innerWidth}x${innerHeight}`);
  }
  if (!almost(stageRect.width, innerWidth) || !almost(stageRect.height, innerHeight)) {
    throw new Error(`editor stage does not fill viewport: ${stageRect.width}x${stageRect.height}`);
  }
  if (!almost(frameRect.width, stageRect.width) || !almost(frameRect.height, stageRect.height)) {
    throw new Error("editor iframe does not fill the single workspace stage");
  }

  const exportMenu = document.querySelector(".workspace-export-menu");
  exportMenu.open = true;
  const projectButton = document.querySelector("#projectButton");
  const pngButton = document.querySelector('[data-export="png"]');
  const svgButton = document.querySelector('[data-export="svg"]');
  if (projectButton.textContent.trim() !== "Canvas") {
    throw new Error(`native Canvas export mislabeled as ${projectButton.textContent}`);
  }
  // Native PNG is now available alongside SVG; only a hidden export is a regression.
  if (pngButton.hidden || svgButton.hidden) {
    throw new Error("native export capability visibility drifted");
  }
  const exportSummaryRect = exportMenu.querySelector("summary").getBoundingClientRect();
  if (exportSummaryRect.height < 40) {
    throw new Error("export touch target is too small");
  }

  const viewer = frame.contentDocument;
  const nativeStage = viewer.querySelector(".viewer-stage");
  const nativeRect = nativeStage.getBoundingClientRect();
  if (
    !almost(nativeRect.width, frame.contentWindow.innerWidth) ||
    !almost(nativeRect.height, frame.contentWindow.innerHeight)
  ) {
    throw new Error("native canvas stage is still reduced by permanent header/footer chrome");
  }

  exportMenu.open = false;
  // Emulate a runner/font-dependent status reflow during the first fit.
  const statusGrowthProbe = source.nodes.some((node) => node.y >= 4000);
  const growingStatus = viewer.querySelector("#status");
  if (statusGrowthProbe) {
    growingStatus.textContent = "OK";
    growingStatus.style.maxWidth = "110px";
    growingStatus.style.fontSize = "17px";
    growingStatus.style.lineHeight = "42px";
  }
  if (source.nodes.some((node) => node.y >= 5000)) {
    document.body.style.setProperty("--workspace-bar-bottom", "44px");
    const hostBarBottom = document.querySelector(".workspace-bar").getBoundingClientRect().bottom;
    if (Math.abs(innerHeight - hostBarBottom - 44) > 1) {
      throw new Error("safe-area test did not move host bar 44 CSS px");
    }
  }
  viewer.querySelector("#fitView").click();
  await new Promise((resolve) => setTimeout(resolve, 20));
  const fittedItems = Array.from(
    viewer.querySelectorAll('[data-source-kind="node"], [data-source-kind="edge"]')
  ).map((element) => element.getBoundingClientRect());
  if (!fittedItems.length) {
    throw new Error("native fit produced no measurable graph content");
  }
  const fittedTop = frameRect.top + Math.min(...fittedItems.map((rect) => rect.top));
  const fittedBottom = frameRect.top + Math.max(...fittedItems.map((rect) => rect.bottom));
  const fitBarRect = document.querySelector(".workspace-bar").getBoundingClientRect();
  const fitStatusRect = document.querySelector("#status").getBoundingClientRect();
  const hostChromeTop = Math.min(fitBarRect.top, fitStatusRect.top);
  const hostChromeClearance = hostChromeTop - fittedBottom;
  if (hostChromeClearance < 8) {
    throw new Error(
      `fitted native content overlaps host chrome: clearance=${hostChromeClearance.toFixed(2)}px`
    );
  }
  const nativeBarBottom = frameRect.top + viewer.querySelector(".viewer-bar").getBoundingClientRect().bottom;
  const nativeBarClearance = fittedTop - nativeBarBottom;
  if (nativeBarClearance < 6) {
    throw new Error(
      `fitted native content overlaps native toolbar: clearance=${nativeBarClearance.toFixed(2)}px`
    );
  }
  if (statusGrowthProbe) {
    if (growingStatus.textContent.trim() !== "Ansicht angepasst") {
      throw new Error("status growth probe did not trigger final fit instruction");
    }
    growingStatus.removeAttribute("style");
    viewer.querySelector("#fitView").click();
  }
  if (source.nodes.some((node) => node.y >= 4000)) {
    const canvas = viewer.querySelector("#nativeCanvas");
    // CSSOM string serialization rounds to six significant digits.
    // Read the scale component via Typed OM without loosening the tolerance.
    const scaleNow = () => {
      const component = [...canvas.attributeStyleMap.get("transform")]
        .find((item) => item instanceof frame.contentWindow.CSSScale);
      if (!component) throw new Error("Missing CSS scale component");
      return component.x.value;
    };
    const fitScale = scaleNow();
    if (!(fitScale > 0 && fitScale < 0.25)) {
      throw new Error("tall diagram was not fitted below interactive zoom minimum");
    }
    viewer.querySelector("#zoomOut").click();
    if (scaleNow() > fitScale + 1e-9) {
      throw new Error("zoom-out increased scale after sub-minimum auto-fit");
    }
    viewer.querySelector("#fitView").click();
    viewer.querySelector("#zoomIn").click();
    if (Math.abs(scaleNow() - fitScale * 1.2) > 1e-6) {
      throw new Error(
        "zoom-in snapped to interactive minimum instead of advancing smoothly"
        + " fit=" + fitScale.toFixed(9)
        + " actual=" + scaleNow().toFixed(9)
        + " expected=" + (fitScale * 1.2).toFixed(9)
      );
    }
    viewer.querySelector("#zoomOut").click();
    if (Math.abs(scaleNow() - fitScale) > 1e-6) {
      throw new Error("zoom-in then zoom-out cannot restore sub-minimum fit scale");
    }
    viewer.querySelector("#fitView").click();
    const pinchViewport = viewer.querySelector("#nativeViewport");
    // Chrome synthetic pointer IDs need the existing viewer-test capture shim.
    frame.contentWindow.Element.prototype.setPointerCapture = function () {};
    frame.contentWindow.Element.prototype.releasePointerCapture = function () {};
    const fireTouch = (type, id, x, y) => pinchViewport.dispatchEvent(
      new frame.contentWindow.PointerEvent(type, {
        bubbles: true,
        cancelable: true,
        pointerId: id,
        pointerType: "touch",
        clientX: x,
        clientY: y,
        button: 0,
        buttons: type === "pointerup" ? 0 : 1,
        isPrimary: id === 31,
      }),
    );
    fireTouch("pointerdown", 31, 130, 420);
    fireTouch("pointerdown", 32, 270, 420);
    fireTouch("pointermove", 32, 250, 420);
    if (scaleNow() > fitScale + 1e-9) {
      throw new Error("inward pinch increased sub-minimum fitted zoom");
    }
    fireTouch("pointermove", 32, 310, 420);
    if (Math.abs(scaleNow() - fitScale * (180 / 140)) > 1e-6) {
      throw new Error(
        "outward pinch jumped to the manual zoom floor instead of scaling smoothly"
        + " fit=" + fitScale.toFixed(9)
        + " actual=" + scaleNow().toFixed(9)
        + " expected=" + (fitScale * (180 / 140)).toFixed(9)
      );
    }
    fireTouch("pointerup", 32, 310, 420);
    fireTouch("pointerup", 31, 130, 420);
    // Starting a second gesture must not ratchet the zoom floor upward.
    fireTouch("pointerdown", 31, 130, 420);
    fireTouch("pointerdown", 32, 310, 420);
    fireTouch("pointermove", 32, 270, 420);
    if (Math.abs(scaleNow() - fitScale) > 1e-6) {
      throw new Error("separate inward pinch cannot undo earlier outward pinch");
    }
    fireTouch("pointerup", 32, 270, 420);
    fireTouch("pointerup", 31, 130, 420);
    viewer.querySelector("#fitView").click();
    document.body.style.removeProperty("--workspace-bar-bottom");
  }
  // Reading is a view operation, not a document edit. Focus must actually
  // enlarge a card, even when the complete document is very tall.
  const svg = viewer.querySelector("#nativeDiagram");
  const sourceDigest = svg.dataset.inputDigest;
  const sourceGeometry = Array.from(svg.querySelectorAll('[data-source-kind="node"]'))
    .map(node => [node.dataset.sourceId, node.getAttribute("transform"), node.textContent]);
  const focusText = svg.querySelector('[data-source-id="a"] text');
  const readFont = () => {
    const m = focusText.getScreenCTM();
    return Number(focusText.getAttribute("font-size")) * Math.hypot(m.a, m.b);
  };
  const undo = document.querySelector("#nativeUndoButton");
  const redo = document.querySelector("#nativeRedoButton");
  if (!undo.getClientRects().length || !redo.getClientRects().length || !undo.disabled || !redo.disabled) {
    throw new Error("History not directly available in new workspace");
  }
  const modeButton = viewer.querySelector("#observationMode");
  const focusButton = viewer.querySelector("#readFocus");
  if (!modeButton.getAttribute("aria-label").startsWith("Bearbeiten")
      || !focusButton.getAttribute("aria-label").startsWith(focusButton.textContent.trim())) {
    throw new Error("Reading controls do not expose their visible labels");
  }
  modeButton.click();
  if (!modeButton.getAttribute("aria-label").startsWith("Lesen")) {
    throw new Error("Observation mode lacks the visible accessible label");
  }
  if (viewer.querySelector("#observationMode").getAttribute("aria-pressed") !== "true"
      || !viewer.querySelector("#addNode").hidden) {
    throw new Error("Reading mode does not suppress creation");
  }
  viewer.querySelector("#readFocus").click();
  if (readFont() < 13.99) throw new Error("Readable focus below 14 CSS px: " + readFont());
  if (svg.dataset.inputDigest !== sourceDigest
      || JSON.stringify(sourceGeometry) !== JSON.stringify(Array.from(svg.querySelectorAll('[data-source-kind="node"]'))
        .map(node => [node.dataset.sourceId, node.getAttribute("transform"), node.textContent])) || !undo.disabled) {
    throw new Error("Reading focus changed source geometry or history");
  }
  viewer.querySelector("#observationMode").click();
  viewer.querySelector("#fitView").click();
  // Finish the previous viewer interaction (including its posted menu-dismissal)
  // before performing the next, independent host action.
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  exportMenu.querySelector("summary").click();
  await waitUntil(
    () => exportMenu.open && document.querySelector("#pdfPreviewSummary")?.textContent?.includes("Gesamtübersicht: 1 Grafikseite"),
    "native export summary did not report existing print geometry",
  ).catch(error => {
    throw new Error(error.message + ": open=" + exportMenu.open
      + ", summary=" + document.querySelector("#pdfPreviewSummary")?.textContent);
  });
  exportMenu.open = false;

  viewer.querySelector("#resetLayout").click();
  const editMenu = viewer.querySelector(".edit-controls");
  if (editMenu.hidden) {
    throw new Error("native editing trigger is not reachable");
  }
  editMenu.open = true;
  const editSummaryRect = editMenu.querySelector("summary").getBoundingClientRect();
  if (editSummaryRect.height < 40) {
    throw new Error("native edit touch target is too small");
  }
  const addNode = viewer.querySelector("#addNode");
  if (addNode.hidden || addNode.disabled) {
    throw new Error("add-element action is not reachable");
  }

  const nodeA = viewer.querySelector('[data-source-id="a"]');
  exportMenu.open = true;
  nodeA.dispatchEvent(new MouseEvent("dblclick", {
    bubbles: true,
    cancelable: true,
    view: frame.contentWindow,
  }));
  await waitUntil(
    () => nodeA.classList.contains("is-selected"),
    "native node selection did not activate contextual edit actions",
  );
  const textDialog = viewer.querySelector("#textDialog");
  await waitUntil(() => textDialog?.open && !exportMenu.open,
    "host export menu obstructs native text editing");
  if (textDialog?.open) textDialog.close();
  const addEdgeButton = viewer.querySelector("#addEdge");
  if (addEdgeButton.hidden || viewer.querySelector("#editText").hidden) {
    throw new Error("selection-dependent native edit actions stayed hidden");
  }
  // Selection commands must remain reachable without a layout popover.
  editMenu.open = false;
  for (const action of [addEdgeButton, viewer.querySelector("#editText")]) {
    const rect = action.getBoundingClientRect();
    const hit = viewer.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    if (rect.height < 36 || !hit || !action.contains(hit)) {
      throw new Error("Context action unreachable without opening layout: " + action.id);
    }
  }

  addEdgeButton.click();
  if (editMenu.open) {
    throw new Error("native edit popover still overlays canvas during target selection");
  }
  await waitUntil(
    () => viewer.querySelector("#status").textContent.trim() === "Ziel für die neue Verbindung auswählen",
    "native process status did not report the pending edge action",
  );
  const nativeStatusRect = viewer.querySelector("#status").getBoundingClientRect();
  if (nativeStatusRect.width < 1 || nativeStatusRect.height < 1) {
    throw new Error("native process status is not visible in the hosted workspace");
  }
  if (innerWidth <= 980) {
    const statusStyle = frame.contentWindow.getComputedStyle(viewer.querySelector("#status"));
    const nativeStatus = viewer.querySelector("#status");
    if (
      statusStyle.whiteSpace !== "normal" ||
      statusStyle.textOverflow === "ellipsis" ||
      nativeStatus.scrollWidth > nativeStatus.clientWidth + 1 ||
      nativeStatus.scrollHeight > nativeStatus.clientHeight + 1
    ) {
      throw new Error("native process instruction is clipped or ellipsized on mobile");
    }
  }
  frame.contentWindow.dispatchEvent(new frame.contentWindow.KeyboardEvent("keydown", {
    key: "Escape",
    bubbles: true,
  }));
  await waitUntil(
    () => viewer.querySelector("#status").textContent.trim() === "Verbindungsaktion abgebrochen",
    "native edge action did not cancel cleanly",
  );

  exportMenu.open = true;
  if (!exportMenu.open) {
    throw new Error("export popover could not be opened before export");
  }
  svgButton.click();
  await waitUntil(
    () => !document.querySelector("#downloadLink").hidden,
    "native SVG export did not prepare a download in the same workspace",
  );
  if (exportMenu.open) {
    throw new Error("export popover stayed open after choosing an export action");
  }
  const barRect = document.querySelector(".workspace-bar").getBoundingClientRect();
  const downloadRect = document.querySelector("#downloadLink").getBoundingClientRect();
  if (barRect.height > 54 || downloadRect.height < 40) {
    throw new Error("prepared download expanded the compact workspace chrome");
  }
  const toolsMenu = document.querySelector(".workspace-tools-menu");
  if (!toolsMenu.hidden && getComputedStyle(toolsMenu).display !== "none") {
    toolsMenu.open = true;
    const toolsPopoverRect = toolsMenu.querySelector(".workspace-popover").getBoundingClientRect();
    if (toolsPopoverRect.left < -0.5 || toolsPopoverRect.right > innerWidth + 0.5) {
      throw new Error(
        "workspace tools popover leaves viewport: left=" +
        toolsPopoverRect.left.toFixed(2) +
        " right=" +
        toolsPopoverRect.right.toFixed(2) +
        " viewport=" +
        innerWidth
      );
    }
    const toolsPopoverGap = barRect.top - toolsPopoverRect.bottom;
    if (toolsPopoverGap < 6 || (innerWidth <= 760 && toolsPopoverGap > 14)) {
      throw new Error(
        "workspace tools popover is detached from workspace bar: gap=" +
        toolsPopoverGap.toFixed(2)
      );
    }
    toolsMenu.open = false;
  }
  const stageAfterExport = stage.getBoundingClientRect();
  if (!almost(stageAfterExport.width, innerWidth) || !almost(stageAfterExport.height, innerHeight)) {
    throw new Error("prepared export reduced canvas geometry");
  }

  document.querySelector("#workspaceCloseButton").click();
  await waitUntil(
    () => document.querySelector("#workspace").hidden && !document.querySelector("#startView").hidden,
    "back action did not return to start view",
  );

  if (innerWidth <= 420) {
    const drawioSource = '<mxGraphModel><root><mxCell id="0"/>'
      + '<mxCell id="1" parent="0"/>'
      + '<mxCell id="a" value="Ali" vertex="1" parent="1">'
      + '<mxGeometry x="20" y="20" width="140" height="60" as="geometry"/>'
      + '</mxCell></root></mxGraphModel>';
    document.querySelector("#sourceInput").value = drawioSource;
    document.querySelector("#openPasteButton").click();
    await waitUntil(
      () => !document.querySelector("#workspace").hidden
        && document.querySelector("#projectButton").textContent.trim() === "Original"
        && document.querySelector("#editorFrame").src.includes("/native/"),
      "draw.io original import did not enter native workspace",
    );
    const originalMenu = document.querySelector(".workspace-export-menu");
    originalMenu.open = true;
    document.querySelector("#projectButton").click();
    await waitUntil(
      () => document.querySelector("#downloadLink .download-caption")?.textContent.trim()
        === "Originalprojekt speichern"
        && !document.querySelector("#downloadLink").hidden,
      "draw.io original download did not become available",
    );
    const legacyToolsMenu = document.querySelector(".workspace-tools-menu");
    if (legacyToolsMenu.hidden || getComputedStyle(legacyToolsMenu).display === "none") {
      throw new Error("draw.io compatibility tools menu not visible");
    }
    legacyToolsMenu.open = true;
    const bar = document.querySelector(".workspace-bar").getBoundingClientRect();
    const popover = legacyToolsMenu.querySelector(".workspace-popover").getBoundingClientRect();
    const compatibility = document.querySelector("#legacyEditButton").getBoundingClientRect();
    if (
      popover.left < -0.5 || popover.right > innerWidth + 0.5 ||
      compatibility.left < -0.5 || compatibility.right > innerWidth + 0.5 ||
      bar.top - popover.bottom < 6
    ) {
      throw new Error(
        "draw.io tools popover clipped after original export: left="
        + popover.left.toFixed(2) + " gap=" + (bar.top - popover.bottom).toFixed(2)
      );
    }
    legacyToolsMenu.open = false;
  }

  document.querySelector("#legacyBlankButton").click();
  // The external legacy iframe navigation runs in requestAnimationFrame; Chrome
  // virtual time can delay it. Host/footer geometry does not depend on that navigation.
  await waitUntil(
    () => !document.querySelector("#workspace").hidden
      && document.body.classList.contains("engine-legacy")
      && document.querySelector("#editorFrame") instanceof HTMLIFrameElement,
    "legacy compatibility workspace did not open",
  );
  const legacyToolsMenu = document.querySelector(".workspace-tools-menu");
  if (legacyToolsMenu.hidden || getComputedStyle(legacyToolsMenu).display === "none") {
    throw new Error("P2: legacy font/layout tools inaccessible");
  }
  const legacyActions = [
    "#fontDecreaseButton", "#fontIncreaseButton",
    "#fontPanelButton", "#fontAllButton", "#layoutButton",
  ].map((selector) => document.querySelector(selector));
  if (legacyActions.some((action) => !action || action.hidden || action.disabled)) {
    throw new Error("P2: legacy font/layout controls remain disabled or hidden");
  }
  legacyToolsMenu.open = true;
  await waitUntil(
    () => document.body.classList.contains("workspace-menu-open"),
    "legacy tools menu failed to open",
  );
  for (const action of legacyActions) {
    const rect = action.getBoundingClientRect();
    const hit = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2);
    if (rect.width < 38 || rect.height < 40 || !hit || !action.contains(hit)) {
      throw new Error("legacy tools action unreachable: " + action.id);
    }
  }
  legacyToolsMenu.open = false;
  await waitUntil(
    () => !document.body.classList.contains("workspace-menu-open"),
    "legacy tools menu failed to close",
  );
  const legacyStage = document.querySelector(".editor-stage").getBoundingClientRect();
  const legacyFrame = document.querySelector("#editorFrame").getBoundingClientRect();
  const legacyBar = document.querySelector(".workspace-bar").getBoundingClientRect();
  if (
    !almost(legacyStage.width, innerWidth) || !almost(legacyStage.height, innerHeight)
    || !almost(legacyFrame.width, innerWidth) || !almost(legacyFrame.height, innerHeight)
  ) {
    throw new Error("legacy canvas lost full viewport geometry");
  }
  if (innerHeight - legacyBar.bottom < 40) {
    throw new Error("legacy host action bar overlaps the draw.io footer strip");
  }
  if (innerWidth <= 760) {
    const legacyExportMenu = document.querySelector(".workspace-export-menu");
    legacyExportMenu.open = true;
    const legacyPopover = legacyExportMenu.querySelector(".workspace-popover").getBoundingClientRect();
    const legacyPopoverGap = legacyBar.top - legacyPopover.bottom;
    if (
      legacyPopoverGap < 6 || legacyPopoverGap > 14 ||
      legacyPopover.left < -0.5 || legacyPopover.right > innerWidth + 0.5
    ) {
      throw new Error(
        "legacy export popover is detached or outside viewport: gap="
        + legacyPopoverGap.toFixed(2)
      );
    }
    const hostStatus = document.querySelector("body.workspace-active .status");
    const statusRect = hostStatus.getBoundingClientRect();
    const statusVisible = getComputedStyle(hostStatus).visibility === "visible";
    const intersectionWidth = Math.min(statusRect.right, legacyPopover.right)
      - Math.max(statusRect.left, legacyPopover.left);
    const intersectionHeight = Math.min(statusRect.bottom, legacyPopover.bottom)
      - Math.max(statusRect.top, legacyPopover.top);
    if (statusVisible && intersectionWidth > 0.5 && intersectionHeight > 0.5) {
      throw new Error("mobile export menu overlaps visible host status pill");
    }
    legacyExportMenu.open = false;
    if (getComputedStyle(hostStatus).visibility !== "visible") {
      throw new Error("host status did not reappear after closing export menu");
    }
  }
  if (
    document.querySelector("#projectButton").textContent.trim() !== "Projekt"
    || document.querySelector('[data-export="png"]').hidden
  ) {
    throw new Error("legacy export capabilities changed");
  }

  document.documentElement.dataset.singleWorkspaceBrowserRegression = "pass";
  document.documentElement.dataset.singleWorkspaceViewport = `${innerWidth}x${innerHeight}`;
  document.documentElement.dataset.singleWorkspaceFitClearance = hostChromeClearance.toFixed(2);
  document.documentElement.dataset.singleWorkspaceNativeBarClearance = nativeBarClearance.toFixed(2);
} catch (error) {
  document.documentElement.dataset.singleWorkspaceBrowserRegression = "fail";
  document.documentElement.dataset.singleWorkspaceBrowserRegressionError = String(
    error?.message || error
  );
}
"""
    assert probe_js.count("__BOTTOM_Y__") == 1
    probe_js = probe_js.replace("__BOTTOM_Y__", str(bottom_y))
    (output / "single-workspace-browser.js").write_text(probe_js, encoding="utf-8")
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index_path.write_text(
        index.replace(
            "</body>",
            '<script type="module" src="single-workspace-browser.js"></script></body>',
        ),
        encoding="utf-8",
    )

    _run_workspace_browser_probe(
        chrome, output, tmp_path, width, height,
        "singleWorkspaceBrowserRegression", "singleWorkspaceBrowserRegressionError",
        timeout_seconds=30,
    )


@pytest.mark.parametrize(
    ("width", "height", "inset_left", "inset_right"),
    [
        (320, 700, 64, 80),
        (320, 700, 64, 32),
        (320, 700, 0, 0),
        (320, 700, 44, 0),
        (320, 700, 0, 44),
        (390, 844, 44, 0),
        (390, 844, 0, 44),
    ],
)
def test_single_workspace_mobile_320_prepared_download_is_readable_and_clickable(
    tmp_path: Path,
    width: int,
    height: int,
    inset_left: int,
    inset_right: int,
) -> None:
    """Use actual CDP CSS viewports, including simulated left/right screen safe areas."""
    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("mobile browser smoke runs only in the Python 3.12 CI lane")

    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Chrome/Chromium is required for the mobile 320px browser smoke")
        pytest.skip("Chrome/Chromium is unavailable")

    output = tmp_path / "editor"
    build_standalone_editor(output)
    # Chrome desktop does not expose hardware-notch env() values; substitute
    # the exact CSS safe-area values in the isolated build, never the repo.
    styles_path = output / "styles.css"
    styles = styles_path.read_text(encoding="utf-8")
    assert "env(safe-area-inset-left)" in styles
    assert "env(safe-area-inset-right)" in styles
    styles = styles.replace("env(safe-area-inset-left)", f"{inset_left}px")
    styles = styles.replace("env(safe-area-inset-right)", f"{inset_right}px")
    # Simulate a browser without :has() in this isolated Chrome build.
    styles = styles.replace(":has(", ":unsupported-pseudo(")
    styles_path.write_text(styles, encoding="utf-8")
    probe_js = r"""
const wait = async (predicate, label) => {
  for (let attempt = 0; attempt < 350; attempt += 1) {
    if (predicate()) return;
    await new Promise((resolve) => setTimeout(resolve, 20));
  }
  throw new Error(label);
};
(async () => {
  const xml = '<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
    + '<mxCell id="a" value="Ali" vertex="1" parent="1">'
    + '<mxGeometry x="20" y="20" width="140" height="60" as="geometry"/>'
    + '</mxCell></root></mxGraphModel>';
  document.querySelector("#sourceInput").value = xml;
  document.querySelector("#openPasteButton").click();
  await wait(
    () => !document.querySelector("#workspace").hidden
      && document.querySelector("#projectButton").textContent.trim() === "Original"
      && document.querySelector("#editorFrame").src.includes("/native/"),
    "native draw.io import did not become ready",
  );
  const exportMenu = document.querySelector(".workspace-export-menu");
  exportMenu.open = true;
  document.querySelector("#projectButton").click();
  const download = document.querySelector("#downloadLink");
  await wait(
    () => !download.hidden && download.querySelector(".download-caption")?.textContent.trim()
      === "Originalprojekt speichern",
    "prepared original download did not appear",
  );
  const fullDownloadCaption = download.querySelector(".download-caption");
  const shortCaption = download.querySelector(".download-short-caption");
  if (!fullDownloadCaption
      || fullDownloadCaption.textContent.trim() !== "Originalprojekt speichern"
      || getComputedStyle(fullDownloadCaption).display !== "none"
      || !shortCaption || shortCaption.textContent.trim() !== "Speichern"
      || getComputedStyle(shortCaption).display !== "block") {
    throw new Error("mobile original download captions have incorrect visibility");
  }
  const shortStyle = getComputedStyle(shortCaption);
  if (shortStyle.textOverflow !== "ellipsis" || shortStyle.overflowX !== "hidden") {
    throw new Error("mobile short caption does not own controlled text truncation");
  }
  // Measure available button interior, not the font-dependent span width.
  const downloadStyle = getComputedStyle(download);
  const textRoom = download.clientWidth
    - parseFloat(downloadStyle.paddingLeft) - parseFloat(downloadStyle.paddingRight);
  if (textRoom < 66) {
    throw new Error("P2: Speichern action lacks system-font width reserve: "
      + textRoom + "px");
  }
  if (shortCaption.scrollWidth > shortCaption.clientWidth + 1) {
    throw new Error("P2: visible Speichern caption is shortened: "
      + shortCaption.clientWidth + "/" + shortCaption.scrollWidth);
  }
  if (!(download.getAttribute("aria-label") || "").startsWith(shortCaption.textContent.trim())) {
    throw new Error("P2: accessible save name lacks visible Speichern prefix");
  }
  const safeLeft = __LEFT__;
  const safeRight = __RIGHT__;
  if (innerWidth !== __WIDTH__ || innerHeight !== __HEIGHT__) {
    throw new Error("Chrome did not use the requested CSS viewport");
  }
  const toolsMenu = document.querySelector(".workspace-tools-menu");
  if (toolsMenu.hidden) {
    throw new Error("native draw.io tools menu was hidden despite compatibility action");
  }
  for (const label of [
    toolsMenu.querySelector(".workspace-menu-label"),
    exportMenu.querySelector(".workspace-menu-label"),
  ]) {
    if (!label || !label.textContent.trim()) {
      throw new Error("mobile action has no accessible text label");
    }
    const style = getComputedStyle(label);
    if (style.display !== "block" || style.textOverflow !== "ellipsis"
        || style.overflowX !== "hidden") {
      throw new Error("mobile summary uses ineffective flex-box text truncation");
    }
    if (label.scrollWidth > label.clientWidth + 1) {
      throw new Error("P2: mobile menu label is visibly shortened: "
        + label.textContent.trim() + ", available=" + label.clientWidth
        + ", needed=" + label.scrollWidth);
    }
    const summary = label.closest("summary");
    const visibleName = label.textContent.trim();
    const accessibleName = (summary?.getAttribute("aria-label") || visibleName).trim();
    if (!accessibleName.startsWith(visibleName)) {
      throw new Error("P2: mobile menu accessible name lacks visible label: "
        + accessibleName + " / " + visibleName);
    }
    if (!summary || parseFloat(getComputedStyle(summary).fontSize) < 12) {
      throw new Error("P2: mobile menu font is too small at " + innerWidth + "px");
    }
  }
  const close = document.querySelector("#workspaceCloseButton");
  if (!close?.getAttribute("aria-label")?.startsWith(close.textContent.trim())) {
    throw new Error("P2: Back button accessible name lacks visible label");
  }
  const bar = document.querySelector(".workspace-bar");
  await wait(() => Math.abs(
    parseFloat(getComputedStyle(document.body).getPropertyValue("--workspace-bar-height"))
      - bar.getBoundingClientRect().height,
  ) <= 1, "mobile bar height did not synchronize after prepared download");
  const controls = [
    toolsMenu.querySelector("summary"),
    exportMenu.querySelector("summary"),
    download,
    document.querySelector("#workspaceCloseButton"),
  ];
  const rects = controls.map((control) => control.getBoundingClientRect());
  const barRect = bar.getBoundingClientRect();
  // The added 224px safe viewport wraps draw.io's four labeled actions,
  // but native history + Export + Back still fit before adding Download.
  const nativeWrapProbe = innerWidth === 320 && safeLeft === 64 && safeRight === 32;
  const dualNotch = innerWidth - safeLeft - safeRight < 210 || nativeWrapProbe;
  if (
    barRect.height > (dualNotch ? 108 : 54)
    || (dualNotch && barRect.height < 80)
    || barRect.left < safeLeft - 0.5
    || barRect.right > innerWidth - safeRight + 0.5
  ) {
    throw new Error("mobile workspace action bar enters safe area or fails to wrap: "
      + JSON.stringify({bar: barRect.toJSON(), controls: rects.map(rect => rect.toJSON())}));
  }
  const hostTopline = document.querySelector("body.workspace-active .topline")
    .getBoundingClientRect();
  // The status pill must not protrude beyond either host safe area.
  const hostStatusRect = document.querySelector("body.workspace-active .status")
    .getBoundingClientRect();
  if (hostStatusRect.left < safeLeft - 0.5
      || hostStatusRect.right > innerWidth - safeRight + 0.5) {
    throw new Error("P2: host status enters horizontal safe area: "
      + hostStatusRect.left.toFixed(1) + "/" + hostStatusRect.right.toFixed(1)
      + " allowed=" + safeLeft + "/" + (innerWidth - safeRight));
  }
  if (hostTopline.bottom > barRect.top - 6) {
    throw new Error("mobile host status overlaps wrapped workspace action bar");
  }
  for (let i = 0; i < controls.length; i += 1) {
    const rect = rects[i];
    const control = controls[i];
    if (rect.width < 38 || rect.height < 40
        || rect.left < safeLeft - 0.5
        || rect.right > innerWidth - safeRight + 0.5) {
      throw new Error("mobile action is clipped or too small: " + i);
    }
    // A flex container must not pass merely because it declares ellipsis:
    // the inner block span now owns the actual text clipping.
    if (control.scrollWidth > control.clientWidth + 1) {
      throw new Error("mobile action text escapes its hit target: " + i);
    }
    const hit = document.elementFromPoint(
      rect.left + rect.width / 2, rect.top + rect.height / 2,
    );
    if (!hit || !control.contains(hit)) {
      throw new Error("mobile action is not the top pointer hit: " + i);
    }
    for (let j = 0; j < i; j += 1) {
      const other = rects[j];
      const overlapWidth = Math.max(
        0, Math.min(rect.right, other.right) - Math.max(rect.left, other.left),
      );
      const overlapHeight = Math.max(
        0, Math.min(rect.bottom, other.bottom) - Math.max(rect.top, other.top),
      );
      if (overlapWidth > 0.5 && overlapHeight > 0.5) {
        throw new Error("mobile action touch targets overlap: " + i + "/" + j);
      }
    }
  }
  if (download.getAttribute("aria-label") !== "Speichern: Originalprojekt") {
    throw new Error("compact download lacks its full accessible name");
  }
  if (innerWidth <= 420 && getComputedStyle(download, "::after").content !== "none") {
    throw new Error("anonymous flex pseudo-caption can escape narrow hit target");
  }
  const visibleShort = shortCaption.getBoundingClientRect();
  const downloadRect = download.getBoundingClientRect();
  if (visibleShort.width < 20 || visibleShort.left < downloadRect.left - 0.5
      || visibleShort.right > downloadRect.right + 0.5) {
    throw new Error("real short caption is clipped outside download action");
  }
  const stage = document.querySelector(".editor-stage").getBoundingClientRect();
  if (Math.abs(stage.width - innerWidth) > 1 || Math.abs(stage.height - innerHeight) > 1) {
    throw new Error("mobile action bar reduced the actual canvas viewport");
  }
  toolsMenu.open = true;
  await wait(
    () => document.body.classList.contains("workspace-menu-open"),
    "menu-open fallback did not update without :has()",
  );
  // The isolated page deliberately omits details[name], emulating engines
  // without native mutual exclusion. JS must close the first menu itself.
  exportMenu.open = true;
  await wait(
    () => !toolsMenu.open && exportMenu.open,
    "unsupported details[name] left both workspace menus open",
  );
  exportMenu.open = false;
  await wait(
    () => !document.body.classList.contains("workspace-menu-open"),
    "closing sibling popover did not restore status",
  );
  toolsMenu.open = true;
  await wait(
    () => document.body.classList.contains("workspace-menu-open"),
    "tools popover did not reopen after sibling closure",
  );
  const popover = toolsMenu.querySelector(".workspace-popover").getBoundingClientRect();
  const gap = barRect.top - popover.bottom;
  if (
    gap < 6 || gap > 14
    || popover.left < safeLeft - 0.5
    || popover.right > innerWidth - safeRight + 0.5
  ) {
    throw new Error("mobile tools popover enters the safe area or detaches from the bar");
  }
  const status = document.querySelector("body.workspace-active .status");
  if (getComputedStyle(status).visibility !== "hidden") {
    throw new Error("mobile status overlaps the open tools menu");
  }
  toolsMenu.open = false;
  await wait(
    () => !document.body.classList.contains("workspace-menu-open"),
    "menu-closed fallback did not restore status",
  );
  if (getComputedStyle(status).visibility !== "visible") {
    throw new Error("mobile status did not return after menu close");
  }
  exportMenu.open = true;
  const exportPopover = exportMenu.querySelector(".workspace-popover").getBoundingClientRect();
  if (
    exportPopover.left < safeLeft - 0.5
    || exportPopover.right > innerWidth - safeRight + 0.5
  ) {
    throw new Error("mobile export popover enters the safe area");
  }
  exportMenu.open = false;
  await wait(
    () => !document.body.classList.contains("workspace-menu-open"),
    "export menu did not close",
  );

  // An active native retry and the host status require distinct overlay rows.
  const retry = document.querySelector("#nativeRetryButton");
  const priorStatus = status.textContent;
  retry.hidden = false;
  status.textContent = "Native Änderung nicht neu gerendert · Neu rendern zum Wiederholen";
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const statusRect = status.getBoundingClientRect();
  const retryRect = retry.getBoundingClientRect();
  const collisionWidth = Math.max(0,
    Math.min(statusRect.right, retryRect.right) - Math.max(statusRect.left, retryRect.left));
  const collisionHeight = Math.max(0,
    Math.min(statusRect.bottom, retryRect.bottom) - Math.max(statusRect.top, retryRect.top));
  if (collisionWidth > 0.5 && collisionHeight > 0.5) {
    throw new Error("native retry button covers workspace error status");
  }
  retry.hidden = true;
  status.textContent = priorStatus;

  // The active native-editing prompt must remain visible and clear of controls.
  document.querySelector("#workspaceCloseButton").click();
  await wait(
    () => document.querySelector("#workspace").hidden
      && !document.querySelector("#startView").hidden,
    "could not return to start for hosted native-editor status check",
  );
  document.querySelector("#sourceInput").value = JSON.stringify({
    nodes: [
      {id: "a", type: "text", x: 0, y: 0, width: 220, height: 120, text: "Alpha"},
      {id: "b", type: "text", x: 20, y: 5000, width: 220, height: 120, text: "Beta"},
    ],
    edges: [],
  });
  document.querySelector("#openPasteButton").click();
  await wait(() => {
    const frame = document.querySelector("#editorFrame");
    return !document.querySelector("#workspace").hidden
      && frame?.contentDocument?.body?.classList.contains("document-editor-hosted")
      && frame.contentDocument.querySelector('[data-source-id="a"]');
  }, "editable native diagram did not load");
  const nativeFrame = document.querySelector("#editorFrame");
  const nativeDoc = nativeFrame.contentDocument;
  const nativeStatus = nativeDoc.querySelector("#status");
  // Real hosted geometry: the iframe's env(safe-area-*) can differ from host.
  const nativeFrameRect = nativeFrame.getBoundingClientRect();
  const nativeInteractiveControls = [
    nativeDoc.querySelector("#zoomOut"),
    nativeDoc.querySelector("#zoomIn"),
    nativeDoc.querySelector("#fitView"),
    nativeDoc.querySelector("#resetLayout"),
    nativeDoc.querySelector(".edit-controls > summary"),
  ];
  const hostedSafeLeft = __LEFT__;
  const hostedSafeRight = __RIGHT__;
  for (const nativeControl of nativeInteractiveControls) {
    if (!nativeControl || !nativeControl.getClientRects().length) continue;
    const nativeRect = nativeControl.getBoundingClientRect();
    if (nativeFrameRect.left + nativeRect.left < hostedSafeLeft - 0.5
        || nativeFrameRect.left + nativeRect.right > innerWidth - hostedSafeRight + 0.5) {
      throw new Error("P2: embedded Native control enters host horizontal safe area: "
        + (nativeControl.id || nativeControl.tagName) + " "
        + (nativeFrameRect.left + nativeRect.left).toFixed(1) + "/"
        + (nativeFrameRect.left + nativeRect.right).toFixed(1)
        + " host-right=" + document.querySelector(".workspace-bar").getBoundingClientRect().right.toFixed(1)
        + " child-right-var=" + nativeDoc.documentElement.style.getPropertyValue("--host-safe-right")
        + " child-left-var=" + nativeDoc.documentElement.style.getPropertyValue("--host-safe-left")
        + " frame=" + nativeFrameRect.left.toFixed(1) + "/" + nativeFrameRect.right.toFixed(1));
    }
  }
  const nativeSelectionFooter = nativeDoc.querySelector(".viewer-foot");
  if (!nativeSelectionFooter.hidden || nativeSelectionFooter.getClientRects().length) {
    throw new Error("P2: contextual Native footer is visible without a selection");
  }
  const selectionWindow = nativeFrame.contentWindow;
  const selectionViewport = nativeDoc.querySelector("#nativeViewport");
  const selectionNode = nativeDoc.querySelector('[data-source-id="a"]');
  const selectAt = target => {
    const rect = target.getBoundingClientRect();
    const capture = selectionWindow.Element.prototype.setPointerCapture;
    const release = selectionWindow.Element.prototype.releasePointerCapture;
    selectionWindow.Element.prototype.setPointerCapture = function () {};
    selectionWindow.Element.prototype.releasePointerCapture = function () {};
    try {
      for (const type of ["pointerdown", "pointerup"]) {
        target.dispatchEvent(new selectionWindow.PointerEvent(type, {
          bubbles: true, cancelable: true, pointerId: 71, pointerType: "mouse",
          isPrimary: true, button: 0, buttons: type === "pointerup" ? 0 : 1,
          clientX: rect.left + rect.width / 2, clientY: rect.top + rect.height / 2,
        }));
      }
    } finally {
      selectionWindow.Element.prototype.setPointerCapture = capture;
      selectionWindow.Element.prototype.releasePointerCapture = release;
    }
  };
  selectAt(selectionNode);
  await wait(() => !nativeSelectionFooter.hidden && nativeSelectionFooter.getClientRects().length,
    "P2: selecting a Native node did not expose its contextual footer");
  const nativeFooterRect = nativeSelectionFooter.getBoundingClientRect();
  if (nativeFrameRect.left + nativeFooterRect.left < hostedSafeLeft - 0.5
      || nativeFrameRect.left + nativeFooterRect.right > innerWidth - hostedSafeRight + 0.5) {
    throw new Error("P2: embedded Native selection footer enters host safe area");
  }
  const hostToolbarRect = document.querySelector(".workspace-bar").getBoundingClientRect();
  const footerOverlapWidth = Math.max(0,
    Math.min(nativeFrameRect.left + nativeFooterRect.right, hostToolbarRect.right)
    - Math.max(nativeFrameRect.left + nativeFooterRect.left, hostToolbarRect.left));
  const footerOverlapHeight = Math.max(0,
    Math.min(nativeFrameRect.top + nativeFooterRect.bottom, hostToolbarRect.bottom)
    - Math.max(nativeFrameRect.top + nativeFooterRect.top, hostToolbarRect.top));
  if (footerOverlapWidth > 0.5 && footerOverlapHeight > 0.5) {
    throw new Error("P2: host workspace toolbar obscures Native selection footer");
  }
  selectAt(selectionViewport);
  await wait(() => nativeSelectionFooter.hidden && !nativeSelectionFooter.getClientRects().length,
    "P2: deselecting a Native node did not hide its contextual footer");
  const emptyNativeTools = document.querySelector(".workspace-tools-menu");
  if (!emptyNativeTools.hidden || getComputedStyle(emptyNativeTools).display !== "none") {
    throw new Error("native canvas shows an empty tools menu without :has()");
  }
  // A failed in-place Native rebuild can expose a persistent Retry row.
  // Its upper bound must reserve fitted diagram content, not just the host status.
  nativeDoc.querySelector("#fitView").click();
  const retryFit = document.querySelector("#nativeRetryButton");
  const retrySvg = nativeDoc.querySelector("#nativeDiagram");
  const retryBounds = retrySvg.viewBox.baseVal;
  const retryMarker = nativeDoc.createElementNS("http://www.w3.org/2000/svg", "rect");
  retryMarker.setAttribute("x", String(retryBounds.x + retryBounds.width / 2));
  retryMarker.setAttribute("y", String(retryBounds.y + retryBounds.height - 1));
  retryMarker.setAttribute("width", "1");
  retryMarker.setAttribute("height", "1");
  retrySvg.appendChild(retryMarker);
  retryFit.hidden = false;
  await new Promise((resolve) => setTimeout(resolve, 120));
  const visibleRetry = retryFit.getBoundingClientRect();
  const contentBottom = nativeFrame.getBoundingClientRect().top
    + retryMarker.getBoundingClientRect().bottom;
  const retryClearance = visibleRetry.top - contentBottom;
  if (visibleRetry.width < 1 || retryClearance < 8) {
    throw new Error("P2: persistent retry row masks fitted Native diagram: "
      + retryClearance.toFixed(2) + "px");
  }
  retryFit.hidden = true;
  retryMarker.remove();
  await new Promise((resolve) => setTimeout(resolve, 200));
  // Live CSS viewport, real editable JSON canvas and actual production limit message.
  nativeDoc.querySelector("#fitView").click();
  const barBeforeGrowth = nativeDoc.querySelector(".viewer-bar").getBoundingClientRect().bottom;
  const firstNode = nativeDoc.querySelector('[data-source-id="a"]');
  const limits = JSON.parse(nativeDoc.querySelector("#nativeLimits").textContent);
  nativeStatus.textContent = "Produktgrenze erreicht · maximal " + limits.max_edges
    + " Kanten und " + limits.max_routing_pairs + " Routing-Paare";
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const barAfterGrowth = nativeDoc.querySelector(".viewer-bar").getBoundingClientRect().bottom;
  const topNodeAfterGrowth = firstNode.getBoundingClientRect().top;
  if (barAfterGrowth <= barBeforeGrowth + 1) {
    throw new Error("long real status did not expand native overlay: "
      + barBeforeGrowth.toFixed(2) + "/" + barAfterGrowth.toFixed(2));
  }
  if (topNodeAfterGrowth < barAfterGrowth + 8) {
    throw new Error("auto-fit top node obscured by grown status overlay: "
      + topNodeAfterGrowth.toFixed(2) + "/" + barAfterGrowth.toFixed(2));
  }
  nativeDoc.querySelector("#fitView").click();
  nativeStatus.textContent = "Ziel f\u00fcr die neue Verbindung ausw\u00e4hlen";
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  const promptRect = nativeStatus.getBoundingClientRect();
  const nativeControlsRect = nativeDoc.querySelector(".controls").getBoundingClientRect();
  const promptIntersectionX = Math.max(0,
    Math.min(promptRect.right, nativeControlsRect.right)
    - Math.max(promptRect.left, nativeControlsRect.left));
  const promptIntersectionY = Math.max(0,
    Math.min(promptRect.bottom, nativeControlsRect.bottom)
    - Math.max(promptRect.top, nativeControlsRect.top));
  if (promptIntersectionX > 0.5 && promptIntersectionY > 0.5) {
    throw new Error("native editing process instruction is hidden under zoom/edit controls");
  }
  if (
    nativeStatus.scrollWidth > nativeStatus.clientWidth + 1
    || nativeStatus.scrollHeight > nativeStatus.clientHeight + 1
    || (innerWidth <= 360 && promptRect.width < 160)
  ) {
    throw new Error("native editing process instruction is too narrow or clipped");
  }
  const nativeStage = nativeDoc.querySelector(".viewer-stage").getBoundingClientRect();
  if (
    Math.abs(nativeStage.width - innerWidth) > 1
    || Math.abs(nativeStage.height - innerHeight) > 1
  ) {
    throw new Error("native editing process status reduced the full canvas viewport");
  }
  // A status change between pointer moves may grow the native toolbar.
  // The freeform canvas may expand and rebase its SVG origin during a drag.
  // Test actual world-to-screen coordinates, not CSS transform text alone.
  if (innerWidth === 390) {
    const nativeWin = nativeFrame.contentWindow;
    const dragViewport = nativeDoc.querySelector("#nativeViewport");
    const dragCanvas = nativeDoc.querySelector("#nativeCanvas");
    const visualViewport = () => {
      const matrix = new nativeWin.DOMMatrix(
        nativeWin.getComputedStyle(dragCanvas).transform
      );
      const box = nativeDoc.querySelector("#nativeDiagram").viewBox.baseVal;
      return {
        x: matrix.m41 - box.x * matrix.a,
        y: matrix.m42 - box.y * matrix.d,
        scale: matrix.a,
      };
    };
    const sameVisibleView = (before, after) =>
      Math.abs(before.x - after.x) < 0.1
      && Math.abs(before.y - after.y) < 0.1
      && Math.abs(before.scale - after.scale) < 1e-6;
    const dragNode = nativeDoc.querySelector('[data-source-id="a"]');
    nativeWin.Element.prototype.setPointerCapture = function () {};
    nativeWin.Element.prototype.releasePointerCapture = function () {};
    nativeDoc.querySelector("#fitView").click();
    const waitFrame = () => new Promise((resolve) => nativeWin.requestAnimationFrame(
      () => nativeWin.requestAnimationFrame(resolve)
    ));
    await waitFrame();
    let nodeRect = dragNode.getBoundingClientRect();
    let startX = nodeRect.left + Math.max(1, nodeRect.width / 2);
    let startY = nodeRect.top + Math.max(1, nodeRect.height / 2);
    const fireDrag = (target, type, x, y) => target.dispatchEvent(
      new nativeWin.PointerEvent(type, {
        bubbles: true, cancelable: true, pointerId: 73, pointerType: "mouse",
        isPrimary: true, button: 0, buttons: type === "pointerup" ? 0 : 1,
        clientX: x, clientY: y,
      })
    );
    // Interruptions must not commit canceled edits or allow background re-fit
    // while the user's pointer gesture has already taken ownership.
    const limitsNow = JSON.parse(nativeDoc.querySelector("#nativeLimits").textContent);
    const longStatus = "Produktgrenze erreicht · maximal " + limitsNow.max_edges
      + " Kanten und " + limitsNow.max_routing_pairs + " Routing-Paare";
    const resetFit = async () => {
      nativeDoc.querySelector("#fitView").click();
      await waitFrame();
      nodeRect = dragNode.getBoundingClientRect();
      startX = nodeRect.left + Math.max(1, nodeRect.width / 2);
      startY = nodeRect.top + Math.max(1, nodeRect.height / 2);
    };
    await resetFit();
    const holdView = dragCanvas.style.transform;
    fireDrag(dragNode, "pointerdown", startX, startY);
    nativeStatus.textContent = longStatus;
    await waitFrame();
    if (dragCanvas.style.transform !== holdView) {
      throw new Error("pre-threshold node hold allowed status re-fit: "
        + holdView + " => " + dragCanvas.style.transform);
    }
    fireDrag(dragViewport, "pointercancel", startX, startY);
    await resetFit();

    const startNodeOffset = dragNode.getAttribute("transform");
    const startNodeLeft = dragNode.getBoundingClientRect().left;
    fireDrag(dragNode, "pointerdown", startX, startY);
    fireDrag(dragViewport, "pointermove", startX + 24, startY + 3);
    await waitFrame();
    if (dragNode.getBoundingClientRect().left < startNodeLeft + 8) {
      throw new Error("cancel test did not perform a real node drag");
    }
    fireDrag(dragViewport, "pointercancel", startX + 24, startY + 3);
    await waitFrame();
    if (dragNode.getAttribute("transform") !== startNodeOffset) {
      throw new Error("pointercancel committed a moved node instead of rollback");
    }
    await resetFit();

    const touch = (type, id, cx, cy) => dragViewport.dispatchEvent(
      new nativeWin.PointerEvent(type, {
        bubbles: true, cancelable: true, pointerId: id, pointerType: "touch",
        isPrimary: id === 82, button: 0, buttons: type === "pointerup" ? 0 : 1,
        clientX: cx, clientY: cy,
      })
    );
    const pinchBefore = dragCanvas.style.transform;
    touch("pointerdown", 82, 120, 420);
    touch("pointerdown", 83, 255, 420);
    nativeStatus.textContent = longStatus;
    await waitFrame();
    if (dragCanvas.style.transform !== pinchBefore) {
      throw new Error("pinch initiation allowed status re-fit before pointer movement");
    }
    touch("pointerup", 83, 255, 420);
    touch("pointerup", 82, 120, 420);
    await resetFit();

    // Background pan owns its view before a first move, even during status growth.
    const heldPanView = dragCanvas.style.transform;
    fireDrag(dragViewport, "pointerdown", 280, 400);
    nativeStatus.textContent = longStatus;
    await waitFrame();
    if (dragCanvas.style.transform !== heldPanView) {
      throw new Error("held background pan allowed auto-fit before first move: "
        + heldPanView + " => " + dragCanvas.style.transform);
    }
    fireDrag(dragViewport, "pointercancel", 280, 400);
    await resetFit();

    // Taking a dragged node over into pinch rolls the offset and status back.
    const takeoverInitialTransform = dragNode.getAttribute("transform");
    fireDrag(dragNode, "pointerdown", startX, startY);
    fireDrag(dragViewport, "pointermove", startX + 24, startY + 3);
    await waitFrame();
    if (nativeStatus.textContent.trim() !== "Position geändert · Verbindungen angepasst") {
      throw new Error("takeover test did not start from an active node drag");
    }
    touch("pointerdown", 82, 255, 420);
    await waitFrame();
    if (dragNode.getAttribute("transform") !== takeoverInitialTransform) {
      throw new Error("pinch takeover did not rollback dragged node");
    }
    if (nativeStatus.textContent.trim() !== "Verschieben abgebrochen") {
      throw new Error("pinch takeover retained stale drag mutation status");
    }
    touch("pointerup", 82, 255, 420);
    fireDrag(dragViewport, "pointerup", startX + 24, startY + 3);
    await resetFit();

    // The interrupted gestures above change selection and fit reservations.
    // The invariant is the world position immediately before this new drag.
    const barBeforeDrag = nativeDoc.querySelector(".viewer-bar").getBoundingClientRect().bottom;
    const viewBeforeDrag = visualViewport();
    fireDrag(dragNode, "pointerdown", startX, startY);
    fireDrag(dragViewport, "pointermove", startX + 24, startY + 3);
    await waitFrame();
    const dragStatus = nativeStatus.textContent.trim();
    const barDuringDrag = nativeDoc.querySelector(".viewer-bar").getBoundingClientRect().bottom;
    if (dragStatus !== "Position geändert · Verbindungen angepasst") {
      throw new Error("node drag did not set expected live status: " + dragStatus);
    }
    if (barDuringDrag <= barBeforeDrag + 1) {
      throw new Error("drag status did not expand overlay in 390px regression: "
        + barBeforeDrag.toFixed(2) + "/" + barDuringDrag.toFixed(2));
    }
    if (!sameVisibleView(viewBeforeDrag, visualViewport())) {
      throw new Error("dragging node visibly moved or refit the world after status growth: "
        + JSON.stringify(viewBeforeDrag) + " => "
        + JSON.stringify(visualViewport()));
    }
    fireDrag(dragViewport, "pointermove", startX + 37, startY + 3);
    await waitFrame();
    if (!sameVisibleView(viewBeforeDrag, visualViewport())) {
      throw new Error("native drag visibly shifted the world between pointer moves");
    }
    fireDrag(dragViewport, "pointerup", startX + 37, startY + 3);
  }
  // Revealing Download can wrap the host bar, without resizing the iframe.
  // The Native viewer must then remeasure its footer and fitted content.
  if (nativeWrapProbe || (innerWidth === 320 && safeLeft === 64 && safeRight === 80)) {
    nativeDoc.querySelector("#fitView").click();
    const oldHostFooter = parseFloat(
      nativeDoc.documentElement.style.getPropertyValue("--host-footer-bottom"));
    const oldHostBarHeight = document.querySelector(".workspace-bar")
      .getBoundingClientRect().height;
    const fitExport = document.querySelector(".workspace-export-menu");
    fitExport.open = true;
    document.querySelector('[data-export="svg"]').click();
    await wait(() => !document.querySelector("#downloadLink").hidden,
      "P2: Native SVG download could not be prepared");
    await wait(() => !fitExport.open, "P2: export menu obscures prepared download");
    // A very narrow dual notch already wraps because of the history buttons.
    // Preserve that case's real download and safe-area checks, and exercise
    // the original height-growth invariant on the separate 224px viewport.
    if (nativeWrapProbe) {
      await wait(() => document.querySelector(".workspace-bar").getBoundingClientRect().height
        > oldHostBarHeight + 20, "P2: prepared download did not wrap host actions");
      await wait(() => parseFloat(
        nativeDoc.documentElement.style.getPropertyValue("--host-footer-bottom"))
        > oldHostFooter + 30, "P2: Native fit still reserves the old host footer");
    }
    const currentHostBar = document.querySelector(".workspace-bar").getBoundingClientRect();
    const currentHostStatus = document.querySelector(".topline").getBoundingClientRect();
    const requiredFooter = Math.ceil(nativeFrame.getBoundingClientRect().bottom
      - Math.min(currentHostBar.top, currentHostStatus.top)) + 8;
    await wait(() => parseFloat(nativeDoc.documentElement.style.getPropertyValue("--host-footer-bottom"))
      >= requiredFooter, "P2: Native fit does not reserve the actual host overlay");
    const currentDownload = document.querySelector("#downloadLink");
    const downloadBox = currentDownload.getBoundingClientRect();
    const downloadHit = document.elementFromPoint(
      downloadBox.left + downloadBox.width / 2, downloadBox.top + downloadBox.height / 2);
    if (currentHostBar.left < safeLeft - 0.5
        || currentHostBar.right > innerWidth - safeRight + 0.5
        || downloadBox.width < 38 || downloadBox.height < 40
        || !currentDownload.contains(downloadHit)) {
      throw new Error("P2: native prepared download is outside safe area or not clickable");
    }
  }
  // Legacy font/layout actions must remain reachable in the exact dual-notch
  // viewport, not merely in the native draw.io compatibility workspace.
  document.querySelector("#workspaceCloseButton").click();
  await wait(
    () => document.querySelector("#workspace").hidden
      && !document.querySelector("#startView").hidden,
    "legacy tools test could not return to start",
  );
  document.querySelector("#legacyBlankButton").click();
  await wait(
    () => !document.querySelector("#workspace").hidden
      && document.body.classList.contains("engine-legacy"),
    "legacy blank workspace did not open",
  );
  const legacyTools = document.querySelector(".workspace-tools-menu");
  if (legacyTools.hidden || getComputedStyle(legacyTools).display === "none") {
    throw new Error("P2: legacy tools remain invisible on notched mobile viewport");
  }
  const legacyActions = [
    "#fontDecreaseButton", "#fontIncreaseButton",
    "#fontPanelButton", "#fontAllButton", "#layoutButton",
  ].map((selector) => document.querySelector(selector));
  if (legacyActions.some((action) => !action || action.hidden || action.disabled)) {
    throw new Error("P2: enabled legacy font/layout controls are hidden or disabled");
  }
  legacyTools.open = true;
  await wait(
    () => document.body.classList.contains("workspace-menu-open"),
    "legacy tools popup did not open on mobile",
  );
  const legacyPop = legacyTools.querySelector(".workspace-popover").getBoundingClientRect();
  if (legacyPop.left < safeLeft - 0.5 || legacyPop.right > innerWidth - safeRight + 0.5) {
    throw new Error("P2: legacy tools popover escapes horizontal safe areas");
  }
  for (const action of legacyActions) {
    const r = action.getBoundingClientRect();
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    if (
      r.width < 38 || r.height < 40
      || r.left < safeLeft - 0.5 || r.right > innerWidth - safeRight + 0.5
      || !hit || !action.contains(hit)
    ) {
      throw new Error("P2: legacy tool not reachable in safe viewport: " + action.id);
    }
  }
  legacyTools.open = false;
  await wait(
    () => !document.body.classList.contains("workspace-menu-open"),
    "legacy tools popup failed to close",
  );
  document.documentElement.dataset.mobileBar320Smoke = "pass";
})().catch((error) => {
  document.documentElement.dataset.mobileBar320Smoke = "fail";
  document.documentElement.dataset.mobileBar320Error = String(error?.message || error);
});
"""
    probe_js = (
        probe_js.replace("__WIDTH__", str(width))
        .replace("__HEIGHT__", str(height))
        .replace("__LEFT__", str(inset_left))
        .replace("__RIGHT__", str(inset_right))
    )
    (output / "mobile-bar-320.js").write_text(probe_js, encoding="utf-8")
    index = output / "index.html"
    original_markup = index.read_text(encoding="utf-8")
    assert original_markup.count(' name="workspace-menu"') == 2
    without_native_exclusivity = original_markup.replace(' name="workspace-menu"', "")
    index.write_text(
        without_native_exclusivity.replace(
            "</body>", '<script type="module" src="mobile-bar-320.js"></script></body>',
        ),
        encoding="utf-8",
    )

    _run_workspace_browser_probe(
        chrome, output, tmp_path, width, height,
        "mobileBar320Smoke", "mobileBar320Error", timeout_seconds=12,
    )


@pytest.mark.parametrize(
    ("fixture", "node_id", "edge_id"),
    [
        ("docs/operators/fixtures/golden/system-landscape-v1.json", "world", "land01"),
        ("tests/fixtures/okja-knowledge-map-v1.json", "okja", "e_okja_jugend"),
    ],
)
def test_adaptive_hosted_workspace_export_and_reload(
    tmp_path: Path, fixture: str, node_id: str, edge_id: str,
) -> None:
    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("hosted browser regression runs on the Python 3.12 lane")
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        if os.environ.get("CI"):
            pytest.fail("Chrome required for hosted adaptive workspace")
        pytest.skip("Chrome unavailable")
    output = tmp_path / "editor"
    build_standalone_editor(output)
    root = Path(__file__).resolve().parents[2]
    raw = json.loads((root / fixture).read_text())
    probe = r"""
const pause = ms => new Promise(resolve=>setTimeout(resolve,ms));
async function waitFor(fn,message) {
  for(let i=0;i<1800;i++) {
    if(fn())return;
    await pause(25);
  }
  throw Error(message + " · "+document.querySelector("#status")?.textContent);
}
try {
  const phase=sessionStorage.getItem("adaptive-hosted-phase");
  if(phase==="reload") {
    await waitFor(()=>!document.querySelector("#restoreButton").hidden,"draft not available");
    document.querySelector("#restoreButton").click();
  } else {
    document.querySelector("#sourceInput").value=JSON.stringify(__SOURCE__);
    document.querySelector("#openPasteButton").click();
  }
  const frame=document.querySelector("#editorFrame");
  await waitFor(()=>frame.contentDocument?.querySelector("#nativeDiagram")?.dataset.layout==="adaptive-preview"
      &&frame.contentDocument.querySelector("#nativeCanvas")?.style.transform.includes("scale("),
      "adaptive hosted frame not ready");
  const d=frame.contentDocument,w=frame.contentWindow;
  const svg=d.querySelector("#nativeDiagram");
  const node=svg.querySelector('[data-source-id="__NODE__"][data-source-kind="node"]');
  const edge=svg.querySelector('[data-source-id="__EDGE__"][data-source-kind="edge"]');
  const path=edge.querySelector(":scope > path");
  if(phase!=="reload") {
    const base=path.getAttribute("d");
    w.Element.prototype.setPointerCapture=function(){};
    w.Element.prototype.releasePointerCapture=function(){};
    const fire=(target,type,x,y)=>target.dispatchEvent(new w.PointerEvent(type,{
      bubbles:true,pointerId:11,pointerType:"mouse",isPrimary:true,
      clientX:x,clientY:y,button:0,buttons:type==="pointerup"?0:1,
    }));
    const viewport=d.querySelector("#nativeViewport"),canvas=d.querySelector("#nativeCanvas");
    for(const [dx,dy] of [[20,0],[-20,0],[0,20],[0,-20],[30,30],[-30,-30]]) {
      const r=node.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
      const scale=new w.DOMMatrixReadOnly(w.getComputedStyle(canvas).transform).a;
      fire(node,"pointerdown",x,y);
      fire(viewport,"pointermove",x+dx*scale,y+dy*scale);
      fire(viewport,"pointerup",x+dx*scale,y+dy*scale);
      if(node.hasAttribute("transform"))break;
    }
    if(!node.hasAttribute("transform")||path.getAttribute("d")===base)throw Error("drag rejected");
    sessionStorage.setItem("adaptive-hosted-transform",node.getAttribute("transform"));
    sessionStorage.setItem("adaptive-hosted-path",path.getAttribute("d"));
  } else {
    if(node.getAttribute("transform")!==sessionStorage.getItem("adaptive-hosted-transform"))
      throw Error("reload lost position");
    if(path.getAttribute("d")!==sessionStorage.getItem("adaptive-hosted-path"))
      throw Error("reload lost certified path");
  }
  let exportedBlob=null;
  const createObjectURL=URL.createObjectURL;
  URL.createObjectURL=function(blob) {
    exportedBlob=blob;
    return createObjectURL.call(URL,blob);
  };
  document.querySelector('[data-export="svg"]').click();
  const link=document.querySelector("#downloadLink");
  await waitFor(()=>!link.hidden&&link.href.startsWith("blob:"),"SVG download unavailable");
  if(!(exportedBlob instanceof Blob))throw Error("download blob unavailable");
  const payload=await exportedBlob.text();
  URL.createObjectURL=createObjectURL;
  const out=new DOMParser().parseFromString(payload,"image/svg+xml");
  if(out.querySelector("parsererror") || out.documentElement.dataset.layout!=="adaptive-preview")
    throw Error("download is not adaptive SVG");
  if(out.querySelector('[data-source-id="__NODE__"]').getAttribute("transform")!==node.getAttribute("transform"))
    throw Error("download lost position");
  if(out.querySelector('[data-source-id="__EDGE__"] > path').getAttribute("d")!==path.getAttribute("d"))
    throw Error("download lost route");
  if(out.querySelector("path.native-edge-hit"))throw Error("download retains viewer-only hit path");
  if(phase!=="reload") {
    sessionStorage.setItem("adaptive-hosted-phase","reload");
    location.reload();
  } else {
    sessionStorage.removeItem("adaptive-hosted-phase");
    document.documentElement.dataset.adaptiveHosted="pass";
  }
} catch(error) {
  document.documentElement.dataset.adaptiveHostedError=String(error);
  document.documentElement.dataset.adaptiveHosted="fail";
}
""".replace("__SOURCE__",json.dumps(raw,ensure_ascii=False)).replace(
        "__NODE__", node_id
    ).replace("__EDGE__", edge_id)
    index_path = output / "index.html"
    index = index_path.read_text(encoding="utf-8")
    (output / "adaptive-hosted-probe.js").write_text(probe, encoding="utf-8")
    index_path.write_text(index.replace("</body>", '<script type="module" src="adaptive-hosted-probe.js"></script></body>'), encoding="utf-8")
    handler = type("AdaptiveHandler", (_EditorRequestHandler,), {"adaptive_preview": True})
    _run_workspace_browser_probe(
        chrome, output, tmp_path, 1024, 768, "adaptiveHosted", "adaptiveHostedError",
        timeout_seconds=110, handler_class=handler,
    )
