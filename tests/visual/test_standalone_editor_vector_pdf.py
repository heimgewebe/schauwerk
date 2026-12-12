# ruff: noqa: E501
from __future__ import annotations

import base64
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
from websockets.sync.client import connect

from schauwerk.visual.standalone_editor import _EditorRequestHandler, build_standalone_editor


def test_vector_pdf_print_is_separate_from_raster_download(tmp_path: Path) -> None:
    output = tmp_path / "editor"
    build_standalone_editor(output)
    html = (output / "index.html").read_text()
    css = (output / "styles.css").read_text()
    js = (output / "app.js").read_text()
    assert html.count('data-export="pdf"') == 1
    assert html.count('data-export="pdf-vector"') == 1
    assert 'PDF (Bild)' in html and 'PDF (Vektor)' in html
    assert 'body.schaubild-vector-print' in css
    assert 'body.schaubild-vector-print > svg' in css
    assert 'body.schaubild-vector-print svg.is-relation-focused' in css
    assert '[data-source-kind].is-muted {\n  opacity: 0.17;' in css
    assert 'body.schaubild-vector-print svg.is-relevance-only' in css
    assert '[data-source-kind].is-muted {\n  display: none;' in css
    assert 'body.schaubild-vector-print > .print-instruction,' in css
    assert 'body.schaubild-vector-print > .print-button { display: none' in css
    assert 'function buildPrintTextAppendix(printDocument, vector, representation)' in js
    assert 'body.schaubild-vector-print > .print-text-appendix' in css
    assert 'function printNativeVectorPdf()' in js
    assert 'if (format === "pdf-vector")' in js
    assert 'printNativeVectorPdf();' in js
    assert 'new DOMParser().parseFromString(liveSvg, "image/svg+xml")' in js
    assert 'printDocument.importNode(vector, true)' in js
    assert 'manualPrint.addEventListener("click"' in js
    assert 'for (const element of [vector, ...vector.querySelectorAll("*")])' in js
    assert 'printWindow.print()' in js
    assert 'window.open("", "_blank")' in js
    assert '@page schauwerk-a4-portrait-5 { size: A4 portrait; margin: 5mm; }' in css
    assert '@page schauwerk-a3-landscape-0 { size: A3 landscape; margin: 0mm; }' in css
    assert 'page: schauwerk-a4-portrait-5;' in css
    assert 'height: calc(var(--print-content-height) - .5mm);' in css
    assert 'id="pdfPaperSize"' in html and 'id="pdfMargin"' in html
    assert 'id="pdfTargetFont"' in html
    assert '<option value="9" selected>9 pt</option>' in html
    assert 'Gesamtübersicht: kleinste Schrift rechnerisch ca.' in js
    assert 'body.schaubild-vector-print-tiled .print-tile-page' in css
    assert 'function planReadableTiles(svg, options)' in js
    assert 'function buildReadableTiles(printDocument, vector, plan)' in js
    assert 'options.size + "-Lesefassung ("' in js
    assert 'printDocument.body.classList.add("schaubild-vector-print-tiled")' in js
    assert 'renderedImageToPdfBlob(' in js  # existing image-PDF unaffected
    assert 'jpegToPdfBlob(bytes, canvas.width, canvas.height, options)' in js


def test_readable_tile_plan_has_finite_limits(tmp_path: Path) -> None:
    if not shutil.which("node"):
        pytest.skip("Node.js is unavailable")
    output = tmp_path / "editor"
    build_standalone_editor(output)
    source = (output / "app.js").read_text(encoding="utf-8")
    begin = source.index("function printOverviewMetrics(")
    end = source.index("/** Only the print copy", begin)
    helper = (output / "canvas-import.js").read_text(encoding="utf-8")
    page_start = helper.index("export function pdfPageGeometry(")
    page_end = helper.index("/** Wrap a browser-encoded JPEG", page_start)
    logic = helper[page_start:page_end].replace("export function", "function") + source[begin:end]
    script = logic + """
function svg(bounds, font = 14) {
  return {
    getAttribute() { return bounds; },
    classList: { contains() { return false; } },
    querySelectorAll() { return [{getAttribute() { return String(font); }}]; },
  };
}
const plan = (bounds, size = "A4", targetFont = 9) =>
  planReadableTiles(svg(bounds), {size, marginMm: 5, targetFont});
const compact = printOverviewMetrics(svg("-25 -25 2293 1573", 24), {size: "A4", marginMm: 5},
  {width: 5200, height: 3567});
if (Math.abs(compact.minimumPt - 8.515) > 0.01)
  throw Error("compact A4 raster text estimate is incorrect");
// Central cards straddle the natural seam. A4 portrait covers them
// on two sheets at 10 pt. At 12 pt those sheets would split the cards.
const center = {kind: "node", id: "center", left: 816, right: 1235, top: 430, bottom: 576};
const pages = (targetFont, orientation = "auto") =>
  planReadableTiles(svg("-25 -25 2100 1461", 24), {
    size: "A4", marginMm: 5, targetFont, orientation, protectedBoxes: [center],
  });
const portrait = pages(10);
if (pages(9) !== null || portrait.columns !== 2 || portrait.rows !== 1
    || portrait.pageClass !== "schauwerk-a4-portrait-5" || portrait.uncovered.length
    || portrait.x.some(([a,b]) => a > center.left || b < center.right || b - a > 1361))
  throw Error("automatic readable orientation or seam coverage lost");
if (pages(10, "landscape").pageClass !== "schauwerk-a4-landscape-5"
    || pages(12, "portrait").uncovered.length !== 1
    || pages(12).pageClass !== "schauwerk-a4-landscape-5" || pages(12).uncovered.length)
  throw Error("explicit orientation or complete-card priority lost");
const dense = "0 0 1800 1700";
const a4 = plan(dense);
const a3 = plan(dense, "A3");
const larger = plan(dense, "A4", 12);
const count = (value) => value ? value.rows * value.columns : 1;
if (!a4 || a4.tooDense || count(a4) <= count(a3)
    || (!larger.tooDense && count(larger) <= count(a4)))
  throw Error("paper size and physical text target must change tile plan");
for (const invalid of ["0 0 -3 100", "0 0 NaN 100", "", "0 0 100 100"]) {
  if (plan(invalid) !== null) throw Error("invalid or small viewBox accepted");
}
if (!plan("0 0 1000000 1000000")?.tooDense)
  throw Error("excessive tile plan must be reported");
// This one-page portrait overview fits at 9 pt but not if a tile caption
// is reserved. The overview must win instead of requiring a second page.
const boundary = "0 0 700 1250";
const metrics = printOverviewMetrics(svg(boundary), {size: "A4", marginMm: 5});
if (!metrics || metrics.minimumPt < 9 || metrics.minimumPt >= 10)
  throw Error("physical one-page text estimate is incorrect");
if (plan(boundary) !== null || !plan(boundary, "A4", 10))
  throw Error("only insufficiently readable overviews should require tiles");
if (printOverviewMetrics(svg(boundary, "none"), {size: "A4"}).minimumPt !== null)
  throw Error("missing nominal font metric must not be reported as measured");
"""
    result = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("width,height", [(1280, 800), (390, 844)])
def test_native_vector_pdf_print_browser_preserves_document(
    tmp_path: Path, width: int, height: int,
) -> None:
    if os.environ.get("CI") and sys.version_info[:2] != (3, 12):
        pytest.skip("browser print gate is exercised in Python 3.12 CI")
    chrome = (
        shutil.which("google-chrome")
        or shutil.which("chromium")
        or shutil.which("chromium-browser")
    )
    if chrome is None:
        pytest.skip("Chrome browser not available")

    output = tmp_path / "editor"
    build_standalone_editor(output)
    script = r"""
const wait = async (pred, label) => {
  for (let n = 0; n < 400; n++) {
    if (pred()) return;
    await new Promise((done) => setTimeout(done, 35));
  }
  throw new Error("timeout: " + label);
};
(async () => {
  const input = {
    nodes: [
      {id: "section", type: "group", x: -20, y: -64, width: 590, height: 284, label: "Gruppe"},
      {id: "start", type: "text", x: 0, y: 0, width: 230, height: 100, text: "Start"},
      {id: "end", type: "text", x: 320, y: 100, width: 230, height: 100, text: "Ziel"}
    ],
    edges: [{id: "flow", fromNode: "start", toNode: "end", label: "Verbindung"}],
    // Fixed source geometry is the explicit manual-mode contract.
    schauwerk: {layoutMode: "manual"}
  };
  await wait(() => document.querySelector("#openPasteButton"), "open button");
  await new Promise((done) => setTimeout(done, 150));
  document.querySelector("#sourceInput").value = JSON.stringify(input);
  document.querySelector("#openPasteButton").click();
  let frame = document.querySelector("#editorFrame");
  await wait(() => frame.contentDocument?.querySelector("#nativeViewport")
    && !document.querySelector("#workspace").hidden, "native viewport");
  // The SVG arrives before its JavaScript and the hosted history handshake.
  await wait(() => frame.contentDocument?.readyState === "complete"
    && !frame.inert && frame.contentDocument?.querySelector("path.native-edge-hit"), "initial canvas ready");
  // Exercise the real host, server renderer, persisted source and undo.
  const fontSelector = frame.contentDocument.querySelector("#canvasFontSize");
  if (!fontSelector || fontSelector.disabled || fontSelector.value !== "auto"
      || fontSelector.closest("#canvasTypography").hidden)
    throw new Error("native Canvas font control unavailable");
  const originalNode = frame.contentDocument.querySelector('[data-source-id="start"] > rect');
  const originalGeometry = ["x", "y", "width", "height"].map(key => originalNode.getAttribute(key));
  const initialFontFrame = frame;
  fontSelector.value = "16";
  fontSelector.dispatchEvent(new frame.contentWindow.Event("change", { bubbles: true }));
  await wait(() => {
    frame = document.querySelector("#editorFrame");
    return frame !== initialFontFrame && !frame.inert
      && frame.contentDocument?.querySelector("#canvasFontSize")?.value === "16"
      && frame.contentDocument?.querySelector('[data-source-id="start"] > text')?.getAttribute("font-size") === "16"
      && !document.querySelector("#nativeUndoButton").disabled;
  }, "native typography rerender");
  const resizedNode = frame.contentDocument.querySelector('[data-source-id="start"] > rect');
  const resizedGeometry = ["x", "y", "width", "height"].map(key => resizedNode.getAttribute(key));
  if (JSON.stringify(originalGeometry) !== JSON.stringify(resizedGeometry)
      || frame.contentDocument.querySelector('[data-source-id="flow"] > text')?.getAttribute("font-size") !== "14"
      || !localStorage.getItem("schauwerk.native-schaubild.draft.v1")?.includes('"fontSize":16'))
    throw new Error("typography changed geometry or was not saved");
  const changedFontFrame = frame;
  document.querySelector("#nativeUndoButton").click();
  await wait(() => {
    frame = document.querySelector("#editorFrame");
    return frame !== changedFontFrame && !frame.inert
      && frame.contentDocument?.querySelector("#canvasFontSize")?.value === "auto"
      && frame.contentDocument?.querySelector('[data-source-id="start"] > text')?.getAttribute("font-size") === "24"
      && !document.querySelector("#nativeRedoButton").disabled;
  }, "native typography undo");
  const beforeAutoFrame = frame;
  const autoSelector = frame.contentDocument.querySelector("#canvasFontSize");
  autoSelector.value = "auto";
  autoSelector.dispatchEvent(new frame.contentWindow.Event("change", { bubbles: true }));
  await wait(() => {
    frame = document.querySelector("#editorFrame");
    return frame !== beforeAutoFrame && !frame.inert
      && frame.contentDocument?.querySelector("#canvasFontSize")?.value === "auto"
      && frame.contentDocument?.querySelector('[data-source-id="start"] > text')?.getAttribute("font-size") === "24"
      && !document.querySelector("#nativeUndoButton").disabled;
  }, "automatic Canvas typography");
  if (!localStorage.getItem("schauwerk.native-schaubild.draft.v1")?.includes('"fontSize":"auto"')
      || JSON.stringify(["x", "y", "width", "height"].map(key =>
        frame.contentDocument.querySelector('[data-source-id="start"] > rect').getAttribute(key)))
        !== JSON.stringify(originalGeometry))
    throw new Error("automatic typography changed geometry or was not saved");
  const autoFrame = frame;
  document.querySelector("#nativeUndoButton").click();
  await wait(() => {
    frame = document.querySelector("#editorFrame");
    return frame !== autoFrame && !frame.inert
      && frame.contentDocument?.querySelector("#canvasFontSize")?.value === "auto"
      && !document.querySelector("#nativeRedoButton").disabled;
  }, "automatic typography undo");
  // The group is translucent, the cards and the printed page are light.
  const groupTitle = '[data-canvas-type="group"] > text[data-node-label]';
  const heading = frame.contentDocument.querySelector(groupTitle);
  const card = frame.contentDocument.querySelector('[data-source-id="start"] > text');
  const dark = frame.contentWindow.matchMedia("(prefers-color-scheme: dark)").matches;
  const ink = getComputedStyle(frame.contentDocument.documentElement).color;
  const cardInk = getComputedStyle(card).fill;
  if (dark !== (innerWidth < 500) || cardInk !== "rgb(23, 32, 51)"
      || getComputedStyle(heading).fill !== (dark ? ink : cardInk))
    throw new Error("group or card contrast lost in the Canvas viewer");
  const sourceBounds = frame.contentDocument.querySelector("#nativeDiagram").getAttribute("viewBox");
  const previousFrame = frame.getAttribute("src");
  const previousDraft = localStorage.getItem("schauwerk.native-schaubild.draft.v1");
  const previousUndo = document.querySelector("#nativeUndoButton").disabled;
  const originalOpen = window.open;
  const childDoc = document.implementation.createHTMLDocument("Vector-PDF-Test");
  const child = {document: childDoc, closed: false, opener: window,
    focused: false, printed: 0, focus() {this.focused = true;},
    print() {this.printed += 1;}};
  window.open = () => child;
  try {
    const button = document.querySelector('[data-export="pdf-vector"]');
    button.closest("details").open = true;
    button.click();
    await wait(() => childDoc.body.querySelector("svg"), "vector SVG");
    const link = childDoc.querySelector("link[rel=stylesheet]");
    if (!link) throw new Error("print stylesheet missing");
    if (!/kleinste Schrift rechnerisch ca\. \d+,\d pt \(Ziel 9 pt\)/.test(
          childDoc.querySelector(".print-instruction")?.textContent || "")) {
      throw new Error("physical overview font estimate missing");
    }
    link.dispatchEvent(new Event("load"));
    await wait(() => child.printed === 1, "print call");
    const fallbackButton = childDoc.body.querySelector("button.print-button");
    if (!fallbackButton) throw new Error("manual Safari print fallback missing");
    fallbackButton.click();
    await wait(() => child.printed === 2, "manual print call");
    if (childDoc.body.querySelector(".print-text-appendix")) {
      throw new Error("JSON Canvas unexpectedly received semantic appendix");
    }
    const svg = childDoc.body.querySelector("svg");
    const paperHeading = svg.querySelector(groupTitle);
    if (paperHeading?.getAttribute("fill") !== card.getAttribute("fill")
        || paperHeading.hasAttribute("stroke") || paperHeading.style.fill)
      throw new Error("screen theme leaked into vector output");
    const originalBounds = sourceBounds.split(/\s+/).map(Number);
    const compactBounds = svg.getAttribute("viewBox").split(/\s+/).map(Number);
    if (!(compactBounds[2] < originalBounds[2] && compactBounds[3] < originalBounds[3])
        || frame.contentDocument.querySelector("#nativeDiagram").getAttribute("viewBox") !== sourceBounds) {
      throw new Error("export did not remove the editor-only margin without mutating the source");
    }
    if (svg.namespaceURI !== "http://www.w3.org/2000/svg"
        || svg.querySelector("image, script, foreignObject")
        || !svg.querySelector("rect")
        || !svg.querySelector("text")) {
      throw new Error("pure vector SVG missing");
    }
    if (!child.focused || child.opener !== null) throw new Error("print popup not isolated");
    if (!document.body.textContent.includes("Vektor-PDF: Im Druckdialog")) {
      throw new Error("print workflow explanation missing");
    }
    if (frame.getAttribute("src") !== previousFrame
        || localStorage.getItem("schauwerk.native-schaubild.draft.v1") !== previousDraft
        || document.querySelector("#nativeUndoButton").disabled !== previousUndo) {
      throw new Error("native state changed during vector PDF print");
    }
    // The print tab does not load the native viewer's CSS: its own stylesheet
    // must dim relation-focus classes carried by a copied SVG.
    const sourceSvgForFocus = frame.contentDocument.querySelector("#nativeDiagram");
    const mutedNode = sourceSvgForFocus.querySelector('g[data-source-kind="node"]');
    const mutedEdge = sourceSvgForFocus.querySelector('g[data-source-kind="edge"]');
    if (!mutedNode || !mutedEdge) throw new Error("focus source fixture missing");
    sourceSvgForFocus.classList.add("is-relation-focused");
    sourceSvgForFocus.classList.add("is-relevance-only");
    mutedNode.classList.add("is-muted");
    mutedEdge.classList.add("is-muted");
    const focusDoc = document.implementation.createHTMLDocument("Vector-PDF-Focus");
    const focusWindow = {document: focusDoc, closed: false, opener: window,
      focus() {}, print() {}};
    window.open = () => focusWindow;
    try {
      button.click();
      await wait(() => focusDoc.body.querySelector("svg"), "focus vector SVG");
      const printSvg = focusDoc.body.querySelector("svg");
      if (!printSvg.classList.contains("is-relevance-only")
          || !printSvg.classList.contains("is-relation-focused")
          || !printSvg.querySelector('g.is-muted[data-source-kind="node"]')
          || !printSvg.querySelector('g.is-muted[data-source-kind="edge"]')
          || !focusDoc.querySelector('link[rel="stylesheet"]')) {
        throw new Error("print lost relation-focus vector state");
      }
    } finally {
      sourceSvgForFocus.classList.remove("is-relevance-only");
      sourceSvgForFocus.classList.remove("is-relation-focused");
      mutedNode.classList.remove("is-muted");
      mutedEdge.classList.remove("is-muted");
    }
    window.open = () => null;
    button.click();
    await wait(() => document.body.textContent.includes("Druckfenster blockiert"),
      "blocked popup feedback");

    // A very dense SVG must offer readable A4 details without silently
    // changing the original source, and it must wait for an explicit choice.
    const sourceSvg = frame.contentDocument.querySelector("#nativeDiagram");
    const originalViewBox = sourceSvg.getAttribute("viewBox");
    sourceSvg.setAttribute("viewBox", "-546 -916 1800 1700");
    const denseDoc = document.implementation.createHTMLDocument("A4-Details");
    const denseWindow = {document: denseDoc, closed: false, opener: window,
      printed: 0, focus() {}, print() {this.printed += 1;}};
    window.open = () => denseWindow;
    try {
      button.click();
      await wait(() => denseDoc.body.querySelector(".print-button")
        && denseDoc.body.querySelectorAll("svg").length === 1,
        "dense vector print window");
      const detailButton = [...denseDoc.body.querySelectorAll("button")]
        .find((item) => /^A4-Lesefassung \(/.test(item.textContent));
      const pageCount = Number(detailButton?.textContent.match(/\d+(?= Seiten)/)?.[0]);
      if (!(pageCount > 1 && pageCount <= 16) || denseWindow.printed !== 0
          || !denseDoc.body.classList.contains("schauwerk-a4-landscape-5")
          || !denseDoc.querySelector(".print-instruction")?.textContent.includes("Unter Zielschrift.")) {
        throw new Error("dense print did not offer an explicit A4 detail choice");
      }
      detailButton.click();
      await wait(() => denseDoc.body.querySelectorAll(".print-tile-page svg").length === pageCount
        && denseWindow.printed === 1, "A4 vector detail pages");
      const sheets = [...denseDoc.body.querySelectorAll(".print-tile-page svg")];
      if (new Set(sheets.map((sheet) => sheet.getAttribute("viewBox"))).size !== pageCount
          || sheets.some((sheet) => !sheet.querySelector("text")
            || sheet.querySelector("image, script, foreignObject"))) {
        throw new Error("A4 print pages are missing passive vector content");
      }
      if (sourceSvg.getAttribute("viewBox") !== "-546 -916 1800 1700"
          || frame.getAttribute("src") !== previousFrame
          || localStorage.getItem("schauwerk.native-schaubild.draft.v1") !== previousDraft
          || document.querySelector("#nativeUndoButton").disabled !== previousUndo) {
        throw new Error("readable A4 print changed editor state");
      }
      denseDoc.body.querySelector("button.print-button").click();
      await wait(() => denseWindow.printed === 2
        && !denseDoc.body.classList.contains("schaubild-vector-print-tiled")
        && denseDoc.body.classList.contains("schauwerk-a4-landscape-5"),
        "overview print remains available");
    } finally {
      if (originalViewBox === null) sourceSvg.removeAttribute("viewBox");
      else sourceSvg.setAttribute("viewBox", originalViewBox);
    }
    // A real semantic import exercises standard layout truncation. Verify
    // the actual print tab, not a fabricated graph or detached HTML document.
    const originalConfirm = window.confirm;
    // The test has no user data. Accept an unsaved synthetic Canvas prompt
    // without blocking the browser's CDP event loop.
    window.confirm = () => true;
    try {
      document.querySelector("#workspaceCloseButton").click();
    } finally {
      window.confirm = originalConfirm;
    }
    await wait(() => document.querySelector("#workspace").hidden, "start view");
    // Import a genuine clipped Canvas. Preserve its geometry, offer the
    // complete vector version and do not send hidden text to the appendix.
    const prose = "Sinn ist nicht bloß Nutzen, Erfolg oder Glück. Auch Schmerz und Mühe können als sinnvoll erlebt werden.";
    const tiny = {type: "text", x: 0, y: 0, width: 140, height: 60, text: prose};
    document.querySelector("#sourceInput").value = JSON.stringify({
      nodes: [{...tiny, id: "prose"}, {...tiny, id: "hidden", x: 240, text: prose + " Geheim"}],
      schauwerk: {layoutMode: "manual"}
    });
    document.querySelector("#openPasteButton").click();
    const clipped = () => document.querySelector("#editorFrame").contentDocument?.querySelector("#nativeDiagram");
    await wait(() => clipped()?.querySelector('[data-source-id="prose"][data-text-truncated="true"]')
      && !document.querySelector("#editorFrame").inert, "manual clipped canvas");
    clipped().classList.add("is-relevance-only");
    clipped().querySelector('[data-source-id="hidden"]').classList.add("is-muted");
    const canvasDoc = document.implementation.createHTMLDocument("Clipped canvas");
    const canvasWindow = {document: canvasDoc, closed: false, focus() {}, print() {}};
    let warning = "";
    window.open = () => canvasWindow;
    window.confirm = text => { warning = text; return true; };
    try {
      document.querySelector('[data-export="pdf"]').click();
      await wait(() => canvasDoc.querySelector(".print-text-appendix article"), "canvas appendix");
      if (!warning.includes("prose") || warning.includes("hidden")
          || canvasDoc.querySelector(".print-text-appendix p").textContent !== prose
          || canvasDoc.querySelectorAll(".print-text-appendix article").length !== 1)
        throw new Error("Missing Canvas text or hidden text disclosed");
      document.querySelector("#workspaceCloseButton").click();
    } finally {
      window.confirm = originalConfirm;
      window.open = originalOpen;
    }
    await wait(() => document.querySelector("#workspace").hidden, "close manual canvas");
    const fullLabel = "Institutionelle Verantwortung und beteiligungsorientierte Schutzkonzepte im pädagogischen Alltag";
    const fullSummary = ("Verantwortung für nachvollziehbare Entscheidungen und die kontinuierliche Überprüfung von fachlichen Voraussetzungen. ".repeat(3)
      + "Abschlusssatz <wörtlich> und unverändert.").trim();
    const fullRelation = "Begründet die Entscheidung unter Berücksichtigung der institutionellen Zuständigkeit und fachlichen Abwägung";
    const representation = {
      schema_version: "schauwerk-representation-input.v1",
      id: "print_longtext", title: "Langtextprüfung", purpose: "Vollständige Druckfassung",
      intent: "knowledge_map", groups: [{id: "theme", label: "Kurze Gruppe"}],
      nodes: [
        {id: "long", kind: "concept", label: fullLabel, summary: fullSummary},
        {id: "short", kind: "concept", group: "theme", label: "Entscheidung", summary: "Folgen"}
      ],
      edges: [{id: "relation", from: "long", to: "short", kind: "association", label: fullRelation}],
      requirements: {}, requested_formats: []
    };
    document.querySelector("#sourceInput").value = JSON.stringify(representation);
    document.querySelector("#openPasteButton").click();
    const currentSvg = () => document.querySelector("#editorFrame").contentDocument?.querySelector("#nativeDiagram");
    await wait(() => !document.querySelector("#workspace").hidden
      && currentSvg()?.querySelector('[data-source-id="long"]'), "semantic graph");
    // This semantic fixture has no saved layout and announces its initial fit.
    // Wait for the actual module/fit, not merely the already parsed static SVG.
    await wait(() => {
      const doc = document.querySelector("#editorFrame").contentDocument;
      return doc?.readyState === "complete"
        && doc.querySelector("path.native-edge-hit")
        && doc.querySelector("#status")?.textContent.startsWith("Ansicht angepasst");
    }, "semantic viewer initialized");
    const source = currentSvg();
    const groupCaption = source.querySelector('[data-source-kind="group"][data-source-id="theme"] > text');
    if (groupCaption?.textContent.trim() !== "Kurze Gruppe") {
      throw new Error("complete standard group caption missing");
    }
    // Auto-fit can legitimately resize invisible edge hit targets when the
    // print tab opens or the host toolbar wraps. Keep the synchronous full
    // markup check and compare the persistent graph after asynchronous print.
    const graphMarkup = () => {
      const clone = source.cloneNode(true);
      clone.classList.remove("is-compact-overview");
      clone.querySelectorAll("path.native-edge-hit").forEach((path) => path.removeAttribute("stroke-width"));
      return clone.outerHTML;
    };
    const sourceMarkup = source.outerHTML;
    const sourceGraphMarkup = graphMarkup();
    const sourceFrame = document.querySelector("#editorFrame").getAttribute("src");
    const sourceDraft = localStorage.getItem("schauwerk.native-schaubild.draft.v1");
    // SVG title/desc preserve source text but are not rendered text.
    const longCard = source.querySelector('[data-source-id="long"]');
    const visibleText = [...longCard.querySelectorAll("text")]
      .map((element) => element.textContent).join(" ");
    const compact = (value) => value.replace(/\s/gu, "");
    if (compact(visibleText).includes(compact(fullSummary))) {
      throw new Error("long-text fixture no longer establishes truncated visible text");
    }
    let actualChild;
    window.open = (...args) => {
      actualChild = originalOpen.apply(window, args);
      if (actualChild) actualChild.print = () => {};
      return actualChild;
    };
    document.querySelector('[data-export="pdf-vector"]').click();
    if (source.outerHTML !== sourceMarkup) throw new Error("synchronous export mutated source SVG");
    await wait(() => actualChild?.document.querySelector(".print-text-appendix"), "actual appendix");
    const appendix = actualChild.document.querySelector(".print-text-appendix");
    const longArticle = appendix.querySelector('[data-source-kind="node"][data-source-id="long"]');
    const relationArticle = appendix.querySelector('[data-source-kind="edge"][data-source-id="relation"]');
    if (longArticle?.querySelector("h3").textContent !== fullLabel
        || longArticle?.querySelector("p").textContent !== fullSummary
        || relationArticle?.querySelector("p").textContent !== fullRelation
        || appendix.querySelector('[data-source-id="short"]')
        || appendix.querySelector('[data-source-kind="group"]')
        || appendix.querySelector("script, wörtlich")) {
      throw new Error("appendix text mismatch: " + JSON.stringify({
        label: longArticle?.querySelector("h3").textContent,
        summary: longArticle?.querySelector("p").textContent,
        relation: relationArticle?.querySelector("p").textContent,
        completeCardPresent: Boolean(appendix.querySelector('[data-source-id="short"]')),
        completeGroupPresent: Boolean(appendix.querySelector('[data-source-kind="group"]')),
      }));
    }
    await wait(() => actualChild.document.styleSheets.length > 0, "actual print CSS");
    if (actualChild.getComputedStyle(appendix).display === "none") {
      throw new Error("appendix hidden");
    }
    if (actualChild.getComputedStyle(longArticle).breakInside !== "avoid") {
      throw new Error("appendix unpaginated");
    }
    const afterGraphMarkup = graphMarkup();
    if (afterGraphMarkup !== sourceGraphMarkup) {
      let pos = 0;
      while (pos < sourceGraphMarkup.length && pos < afterGraphMarkup.length
          && sourceGraphMarkup[pos] === afterGraphMarkup[pos]) pos++;
      throw new Error("asynchronous print changed graph markup at " + pos
        + ": BEFORE " + sourceGraphMarkup.slice(Math.max(0, pos - 60), pos + 160)
        + " AFTER " + afterGraphMarkup.slice(Math.max(0, pos - 60), pos + 160));
    }
    if (document.querySelector("#editorFrame").getAttribute("src") !== sourceFrame) {
      throw new Error("print replaced editor frame");
    }
    if (localStorage.getItem("schauwerk.native-schaubild.draft.v1") !== sourceDraft) {
      throw new Error("print changed saved draft");
    }
    actualChild.document.title = "Schauwerk longtext PDF regression";
    // Strict focus must not disclose omitted semantic content in the appendix.
    const mutedLong = source.querySelector('[data-source-kind="node"][data-source-id="long"]');
    const mutedRelation = source.querySelector('[data-source-kind="edge"][data-source-id="relation"]');
    source.classList.add("is-relevance-only");
    mutedLong.classList.add("is-muted");
    mutedRelation.classList.add("is-muted");
    const filteredDoc = document.implementation.createHTMLDocument("Strict print");
    window.open = () => ({document: filteredDoc, closed: false, opener: window,
      focus() {}, print() {}});
    try {
      document.querySelector('[data-export="pdf-vector"]').click();
      await wait(() => filteredDoc.body.querySelector("svg"), "strict semantic print");
      const filtered = filteredDoc.querySelector(".print-text-appendix");
      if (filtered?.textContent.includes(fullSummary) || filtered?.textContent.includes(fullRelation)) {
        throw new Error("strict focus leaked hidden text into print appendix");
      }
    } finally {
      source.classList.remove("is-relevance-only");
      mutedLong.classList.remove("is-muted");
      mutedRelation.classList.remove("is-muted");
    }
    document.documentElement.dataset.vectorPdfPrintRegression = "pass";
  } finally {
    window.open = originalOpen;
  }
})().catch((error) => {
  document.documentElement.dataset.vectorPdfPrintRegression = "fail";
  document.documentElement.dataset.vectorPdfPrintError = String(error?.message || error);
});
"""
    (output / "vector-pdf-smoke.js").write_text(script)
    index = output / "index.html"
    markup = index.read_text()
    assert markup.count("</body>") == 1
    index.write_text(markup.replace(
        "</body>", '<script type="module" src="vector-pdf-smoke.js"></script></body>'
    ))
    class DelayedViewerHandler(_EditorRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            # Reproduce the formerly timing-dependent initialization race:
            # the static SVG is available before its native viewer module.
            if self.path.startswith("/native/") and self.path.endswith("/app.js"):
                time.sleep(0.8)
            super().do_GET()

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(DelayedViewerHandler, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    profile = tmp_path / "chrome-profile"
    proc = subprocess.Popen(
        [
            chrome, "--headless=new", "--no-first-run", "--disable-gpu",
            "--disable-dev-shm-usage", "--no-sandbox",
            "--disable-background-networking", "--disable-popup-blocking",
            "--remote-allow-origins=http://localhost",
            "--remote-debugging-port=0", f"--user-data-dir={profile}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        tab = None
        for _ in range(120):
            if proc.poll() is not None:
                pytest.fail("Chrome exited before CDP startup")
            try:
                port = int((profile / "DevToolsActivePort").read_text().splitlines()[0])
                with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as response:
                    tab = next(
                        (item for item in json.load(response) if item.get("type") == "page"),
                        None,
                    )
                if tab:
                    break
            except (OSError, ValueError, IndexError, TimeoutError):
                pass
            time.sleep(0.12)
        assert tab is not None, "Chrome CDP endpoint failed to launch"
        with connect(tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            next_id = 0

            def cdp(method: str, parameters: dict | None = None) -> dict:
                nonlocal next_id
                next_id += 1
                request_id = next_id
                ws.send(json.dumps({
                    "id": request_id, "method": method, "params": parameters or {},
                }))
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    message = json.loads(ws.recv(timeout=max(0.1, deadline - time.monotonic())))
                    if message.get("id") == request_id:
                        assert "error" not in message, message.get("error")
                        return message.get("result", {})
                raise AssertionError("CDP request timed out: " + method)

            cdp("Page.enable")
            cdp("Runtime.enable")
            cdp("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": height, "deviceScaleFactor": 1, "mobile": width < 500,
            })
            cdp("Emulation.setEmulatedMedia", {"features": [
                {"name": "prefers-color-scheme", "value": "dark" if width < 500 else "light"},
            ]})
            cdp("Page.navigate", {"url": f"http://127.0.0.1:{server.server_address[1]}/"})
            outcome = {}
            for _ in range(160):
                evaluated = cdp("Runtime.evaluate", {
                    "expression": (
                        "({state:document.documentElement.dataset.vectorPdfPrintRegression||'',"
                        "error:document.documentElement.dataset.vectorPdfPrintError||''})"
                    ),
                    "returnByValue": True,
                })
                outcome = evaluated.get("result", {}).get("value", {})
                if outcome.get("state") == "fail":
                    pytest.fail("Vector PDF E2E: " + str(outcome.get("error")))
                if outcome.get("state") == "pass":
                    break
                time.sleep(0.1)
            else:
                pytest.fail("Vector PDF E2E CDP timed out: " + str(outcome))
        # Print the actual popup with Chromium's print engine. Poppler is
        # optional in CI; when available also prove visible PDF text survival.
        with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as response:
            print_tab = next(
                item for item in json.load(response)
                if item.get("title") == "Schauwerk longtext PDF regression"
            )
        with connect(print_tab["webSocketDebuggerUrl"], origin="http://localhost") as ws:
            pdf = cdp("Page.printToPDF", {"preferCSSPageSize": True, "printBackground": True})
        pdf_path = tmp_path / "longtext.pdf"
        pdf_path.write_bytes(base64.b64decode(pdf["data"]))
        assert pdf_path.read_bytes().startswith(b"%PDF-")
        if shutil.which("pdfinfo"):
            info = subprocess.run(
                ["pdfinfo", str(pdf_path)], capture_output=True,
                text=True, timeout=15, check=True,
            ).stdout
            page_size = next(line for line in info.splitlines() if line.startswith("Page size:"))
            dimensions = page_size.split(":", 1)[1].split()
            # Chromium can round CSS paper dimensions slightly.
            assert sorted([float(dimensions[0]), float(dimensions[2])]) == pytest.approx(
                [595.28, 841.89], abs=2
            )
        if shutil.which("pdftotext"):
            extracted = subprocess.run(
                ["pdftotext", str(pdf_path), "-"], capture_output=True,
                text=True, timeout=15, check=True,
            ).stdout
            text = " ".join(extracted.split())
            expected_summary = (
                "Verantwortung für nachvollziehbare Entscheidungen und die kontinuierliche "
                "Überprüfung von fachlichen Voraussetzungen. " * 3
                + "Abschlusssatz <wörtlich> und unverändert."
            )
            assert expected_summary in text
            assert "Institutionelle Verantwortung und beteiligungsorientierte Schutzkonzepte im pädagogischen Alltag" in text
            assert "Begründet die Entscheidung unter Berücksichtigung der institutionellen Zuständigkeit und fachlichen Abwägung" in text
            assert len([page for page in extracted.split("\f") if page.strip()]) >= 2
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=6)
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
