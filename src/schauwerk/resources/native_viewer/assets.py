"""No-build browser assets for the Phase-2 native interaction proof."""
# ruff: noqa: E501

from __future__ import annotations

from .hybrid_preview import HYBRID_PREVIEW_CSS, HYBRID_PREVIEW_JS
from .smart_router import SMART_ROUTER_JS

INDEX_HTML = r"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <title>__SCHAUWERK_NATIVE_TITLE__</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main class="viewer-shell">
    <header class="viewer-bar">
      <div class="viewer-heading">
        <div class="viewer-title">
          <span class="eyebrow">Arbeitsfläche</span>
          <strong>__SCHAUWERK_NATIVE_TITLE__</strong>
        </div>
        <span class="status" id="status" role="status" aria-live="polite">Bereit</span>
      </div>

      <div class="controls" aria-label="Schaubild steuern">
        <div class="view-controls" role="group" aria-label="Ansicht">
          <button id="zoomOut" class="icon-control" type="button" aria-label="Verkleinern" title="Verkleinern">−</button>
          <output id="zoomValue" aria-label="Zoomstufe">100 %</output>
          <button id="zoomIn" class="icon-control" type="button" aria-label="Vergrößern" title="Vergrößern">+</button>
          <button id="fitView" type="button">Einpassen</button>
          <button id="smartRouting" class="document-only" type="button" aria-pressed="false" aria-label="Intelligente Kantenführung einschalten" hidden>Intelligente Kantenführung: Aus</button>
          <button id="readFocus" class="document-only" type="button" aria-label="Fokus: Element lesbar vergrößern" title="Ausgewähltes oder erstes Element lesbar vergrößern" hidden>Fokus</button>
          <button id="observationMode" type="button" aria-pressed="false" aria-label="Beobachtungsmodus einschalten" title="Schaubild nur betrachten, ohne Elemente zu verändern">Beobachten</button>
          <button id="resetLayout" class="icon-control" type="button" aria-label="Positionen zurücksetzen" title="Positionen zurücksetzen">↺</button>
          <details class="view-mode-controls document-only" hidden>
            <summary aria-label="Suchen und Beziehungsfokus" title="Suche und Beziehungsfokus">Suchen</summary>
            <div class="view-mode-menu" role="group" aria-label="Ansicht und Orientierung">
              <button id="hybridPreview" type="button" aria-pressed="false" aria-label="HTML-Vorschau einschalten (schreibgeschützt)" title="Vorschau: Text als HTML darstellen. Nur lesen; Bearbeiten ist gesperrt, bis Sie zu Native zurückkehren." hidden>HTML-Vorschau</button>
              <div class="navigation-menu" role="group" aria-label="Suchen und Orientierung">
                <label for="nodeSearch">Element suchen</label>
                <div class="navigation-search">
                  <input id="nodeSearch" type="search" autocomplete="off" maxlength="160" placeholder="Name oder Inhalt" aria-label="Knoten suchen">
                  <button id="nodeSearchNext" type="button">Weiter</button>
                </div>
                <output id="nodeSearchStatus" aria-live="polite">Suchbegriff eingeben</output>
                <button id="focusRelations" type="button" aria-pressed="false" title="Nur das ausgewählte Element, seine Nachbarn und direkte Verbindungen hervorheben">Beziehungsfokus: Aus</button>
                <button id="onlyRelevant" type="button" aria-pressed="false" title="Andere Elemente und Verbindungen ausblenden, ohne das Dokument zu ändern">Nur relevante Beziehungen: Aus</button>
                <button id="labelsOnDemand" type="button" aria-pressed="false" title="Kantenbeschriftungen nur beim Zeigen auf eine Linie, bei Tastaturfokus oder Auswahl anzeigen; Dokument und Exporte bleiben unverändert">Beschriftungen bei Bedarf: Aus</button>
              </div>
            </div>
          </details>
        </div>
        <details class="edit-controls document-only" hidden>
          <summary>Layout</summary>
          <div class="edit-menu" role="group" aria-label="Bearbeiten">
            <div class="edge-port-controls document-only" id="canvasTypography" hidden>
              <label for="canvasLayoutMode">Layout</label>
              <select id="canvasLayoutMode" aria-label="Layout des Canvas" title="Automatisch optimiert die Darstellung, manuell bewahrt die Quellgeometrie.">
                <option value="auto" selected>Automatisch</option>
                <option value="manual">Quelllayout (manuell)</option>
              </select>
              <label for="canvasFontSize">Schrift-Zielgröße</label>
              <select id="canvasFontSize" aria-label="Schrift-Zielgröße des Canvas" title="Knotenschrift wird bei Bedarf an den vorhandenen Platz angepasst; Kantenbeschriftungen werden neu angeordnet.">
                <option value="auto" selected>Automatisch (12–24 px)</option>
                <option value="12">12 px</option>
                <option value="14">14 px</option>
                <option value="16">16 px</option>
                <option value="18">18 px</option>
                <option value="20">20 px</option>
                <option value="24">24 px</option>
              </select>
            </div>
            <button id="reattachSource" class="document-only" type="button" aria-label="Anfang ändern" title="Zuerst eine Verbindung auswählen" hidden>Anfang</button>
            <button id="reattachTarget" class="document-only" type="button" aria-label="Ende ändern" title="Zuerst eine Verbindung auswählen" hidden>Ende</button>
            <div id="edgePorts" class="edge-port-controls document-only" hidden>
              <label for="edgeFromPort">Anfangsseite</label>
              <select id="edgeFromPort" aria-label="Anschlussseite am Anfang">
                <option value="">Auto</option>
                <option value="left">Links</option>
                <option value="right">Rechts</option>
                <option value="top">Oben</option>
                <option value="bottom">Unten</option>
              </select>
              <label for="edgeToPort">Zielseite</label>
              <select id="edgeToPort" aria-label="Anschlussseite am Ziel">
                <option value="">Auto</option>
                <option value="left">Links</option>
                <option value="right">Rechts</option>
                <option value="top">Oben</option>
                <option value="bottom">Unten</option>
              </select>
              <label for="edgeFromEnd">Startpfeil</label>
              <select id="edgeFromEnd" aria-label="Pfeilrichtung am Anfang">
                <option value="none">Keiner</option>
                <option value="arrow">Pfeil</option>
              </select>
              <label for="edgeToEnd">Zielpfeil</label>
              <select id="edgeToEnd" aria-label="Pfeilrichtung am Ziel">
                <option value="none">Keiner</option>
                <option value="arrow">Pfeil</option>
              </select>
              <label for="edgeKind">Beziehung</label>
              <select id="edgeKind" aria-label="Beziehungstyp">
                <option value="flow">Verbindung</option>
                <option value="association">Assoziation</option>
                <option value="feedback">Rückkopplung</option>
              </select>
            </div>
            <button id="deleteSelection" class="document-only destructive-control" type="button" aria-label="Auswahl löschen" title="Zuerst ein Element oder eine Verbindung auswählen" hidden>Löschen</button>
          </div>
        </details>
      </div>
    </header>

    <section class="viewer-stage" id="nativeViewport" aria-label="Interaktives Schaubild">
      <div class="native-canvas" id="nativeCanvas">
__SCHAUWERK_NATIVE_SVG__
      </div>
    </section>

    <footer class="viewer-foot">
      <span id="selectionStatus">Keine Auswahl</span>
      <div id="selectionActions" class="selection-actions" role="group" aria-label="Aktionen für die Auswahl" hidden>
        <button id="addNode" class="document-only" type="button" aria-label="Element hinzufügen" title="Element hinzufügen" hidden>+ Element</button>
        <button id="addEdge" class="document-only" type="button" aria-label="Verbindung hinzufügen" title="Zuerst ein Element auswählen" hidden>+ Verbindung</button>
        <button id="editText" class="document-only" type="button" aria-label="Text bearbeiten" title="Zuerst ein Element oder eine Verbindung auswählen" hidden>Text</button>
      </div>
      <span id="interactionHint">Verschieben · Zoomen · Auswählen</span>
      <span id="authorityHint">Änderungen bleiben lokal</span>
    </footer>
  </main>

  <dialog id="textDialog" class="text-dialog">
    <form method="dialog">
      <label for="textInput">Text bearbeiten</label>
      <textarea id="textInput" rows="5"></textarea>
      <div class="dialog-actions">
        <button id="cancelText" value="cancel" type="button">Abbrechen</button>
        <button id="saveText" class="primary-control" value="default" type="button">Übernehmen</button>
      </div>
    </form>
  </dialog>

  <script id="nativeLimits" type="application/json">__SCHAUWERK_NATIVE_LIMITS__</script>
  <script id="nativeModel" type="application/json">__SCHAUWERK_NATIVE_MODEL__</script>
  <script type="module" src="app.js"></script>
</body>
</html>
"""

STYLES_CSS = r""":root {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  color-scheme: light;
  color: #171927;
  background: #edf0f6;
  font-synthesis: none;
  --surface: rgba(255, 255, 255, 0.94);
  --surface-soft: #f4f5f9;
  --ink: #171927;
  --muted: #6f7280;
  --line: #dfe2ea;
  --line-strong: #cfd3df;
  --accent: #635bff;
  --accent-soft: #efeeff;
  --danger: #a93333;
  --stage: #f4f6fa;
}

* { box-sizing: border-box; }
[hidden] { display: none !important; }
html, body { width: 100%; height: 100%; margin: 0; overflow: hidden; }
button, output, textarea { font: inherit; }

button {
  min-width: 36px;
  min-height: 36px;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  padding: 6px 10px;
  color: #343746;
  background: rgba(255, 255, 255, 0.9);
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  cursor: pointer;
  touch-action: manipulation;
  transition: border-color 120ms ease, background 120ms ease, transform 120ms ease;
}
button:hover {
  border-color: #bfc3d0;
  background: #ffffff;
  transform: translateY(-1px);
}
button:active { transform: translateY(0); }
button:disabled {
  border-color: transparent;
  color: #9a9da9;
  background: transparent;
  cursor: default;
  transform: none;
  opacity: 0.5;
}
button:disabled:hover {
  border-color: transparent;
  background: transparent;
  transform: none;
}
button:focus-visible {
  outline: 3px solid rgba(99, 91, 255, 0.28);
  outline-offset: 2px;
}
.icon-control {
  width: 36px;
  padding-inline: 0;
  font-size: 1rem;
}
.primary-control {
  border-color: var(--accent);
  color: #fff;
  background: var(--accent);
}
.destructive-control { color: var(--danger); }

.viewer-shell {
  position: relative;
  height: 100vh;
  height: 100dvh;
}
.viewer-bar {
  position: absolute;
  z-index: 3;
  top: max(7px, env(safe-area-inset-top));
  left: max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px));
  right: max(7px, env(safe-area-inset-right), var(--host-safe-right, 0px));
  min-height: 0;
  padding: 0;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  border: 0;
  background: transparent;
  pointer-events: none;
}
.viewer-heading {
  min-width: 0;
  max-width: min(42vw, 460px);
  padding: 4px 6px;
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: 0 4px 16px rgba(25, 28, 42, 0.12);
  backdrop-filter: blur(14px) saturate(140%);
  pointer-events: auto;
}
.viewer-title {
  min-width: 0;
  display: grid;
  gap: 1px;
}
.viewer-title strong {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.84rem;
}
.eyebrow {
  color: var(--accent);
  font-size: 0.58rem;
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}
.status {
  min-width: 0;
  max-width: min(30vw, 360px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 5px 8px;
  color: var(--muted);
  background: var(--surface-soft);
  font-size: 0.68rem;
  font-weight: 680;
}
.controls {
  min-width: 0;
  max-width: 100%;
  display: flex;
  align-items: flex-start;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 5px;
  pointer-events: auto;
}
.view-controls {
  min-width: 0;
  max-width: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface);
  box-shadow: 0 4px 16px rgba(25, 28, 42, 0.12);
  backdrop-filter: blur(14px) saturate(140%);
}
.controls output {
  min-width: 48px;
  text-align: center;
  color: var(--muted);
  font-size: 0.72rem;
  font-variant-numeric: tabular-nums;
}
.view-controls button {
  border-color: transparent;
  background: transparent;
}
.view-controls button:hover {
  border-color: var(--line);
  background: #fff;
}
.view-controls button:disabled:hover {
  border-color: transparent;
  background: transparent;
}
.view-controls #observationMode[aria-pressed="true"] {
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}
.edit-controls, .view-mode-controls {
  position: relative;
  min-width: 0;
}
.view-controls:has(.view-mode-controls[open]) { position: relative; z-index: 4; }
.edit-controls > summary,
.view-mode-controls > summary {
  min-height: 42px;
  border: 1px solid var(--line);
  border-radius: 11px;
  padding: 6px 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  list-style: none;
  color: #343746;
  background: var(--surface);
  box-shadow: 0 4px 16px rgba(25, 28, 42, 0.12);
  backdrop-filter: blur(14px) saturate(140%);
  font-size: 0.8rem;
  font-weight: 700;
  cursor: pointer;
  user-select: none;
}
.edit-controls > summary::-webkit-details-marker,
.view-mode-controls > summary::-webkit-details-marker { display: none; }
.view-controls .view-mode-controls > summary {
  min-width: 42px;
  padding-inline: 5px;
  border-color: transparent;
  box-shadow: none;
  background: transparent;
}
.edit-controls[open] > summary,
.view-mode-controls[open] > summary {
  border-color: var(--line-strong);
  background: var(--surface-soft);
}
.edit-menu { position: absolute; }
.view-mode-menu { position: absolute; }
/* A closed details menu must not contribute measurable or interactive boxes. */
.view-mode-controls:not([open]) > .view-mode-menu { display: none; }
.edit-menu, .view-mode-menu {
  top: calc(100% + 6px);
  right: 0;
  width: max-content;
  max-width: min(
    520px,
    calc(
      100vw - max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px))
      - max(7px, env(safe-area-inset-right), var(--host-safe-right, 0px))
    )
  );
  padding: 5px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 4px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
  box-shadow: 0 8px 26px rgba(25, 28, 42, 0.18);
  backdrop-filter: blur(14px) saturate(140%);
}
.edit-menu button, .view-mode-menu button {
  border-color: transparent;
  background: transparent;
}
.edit-menu button:hover, .view-mode-menu button:hover {
  border-color: var(--line);
  background: #fff;
}
/* Search shares the existing view-mode dropdown so it adds no second
   toolbar control in short landscape editor viewports. */
.view-mode-menu:has(.navigation-menu) {
  display: grid;
  width: min(
    340px,
    calc(
      100vw - max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px))
      - max(7px, env(safe-area-inset-right), var(--host-safe-right, 0px))
    )
  );
  justify-items: stretch;
}
.navigation-search input:focus-visible {
  outline: 3px solid rgba(99, 91, 255, 0.45);
  outline-offset: 2px;
}
.navigation-menu {
  position: static;
  width: 100%;
  min-width: 0;
  display: grid;
  gap: 8px;
  padding: 6px;
  color: var(--ink);
}
.navigation-menu label { font-size: 0.75rem; font-weight: 700; }
.navigation-search { display: flex; gap: 6px; }
.navigation-search input {
  width: 100%;
  min-width: 0;
  min-height: 42px;
  border: 1px solid var(--line-strong);
  border-radius: 8px;
  padding: 5px 9px;
  background: var(--surface-soft);
  color: var(--ink);
  font: inherit;
  font-size: 16px; /* Prevent implicit iOS Safari zoom when searching. */
}
.navigation-menu output { color: var(--muted); font-size: 0.75rem; text-align: left; }
.navigation-menu #focusRelations[aria-pressed="true"],
.navigation-menu #onlyRelevant[aria-pressed="true"],
.navigation-menu #labelsOnDemand[aria-pressed="true"] {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--accent);
}
.native-diagram.is-relation-focused [data-source-kind="node"].is-muted,
.native-diagram.is-relation-focused [data-source-kind="edge"].is-muted {
  opacity: 0.17;
}
/* HTML labels are in a separate preview layer. Match the native focus. */
.hybrid-layer.is-relation-focused .hybrid-node.is-muted,
.hybrid-layer.is-relation-focused .hybrid-edge-label.is-muted {
  opacity: 0.17;
}
/* Optional visual de-cluttering affects only labels. Full edge geometry,
   markers, pointer hit paths, SVG/PDF exports and source data remain intact.
   Keyboard focus and touch selection reveal the relevant label. */
.native-canvas.is-labels-on-demand .native-diagram
[data-source-kind="edge"]:not(.is-selected):not(:hover):not(:focus-visible) > rect,
.native-canvas.is-labels-on-demand .native-diagram
[data-source-kind="edge"]:not(.is-selected):not(:hover):not(:focus-visible) > text {
  opacity: 0;
  pointer-events: none;
}
/* The strict view is only a display filter; geometry and saved data stay intact. */
.native-diagram.is-relevance-only [data-source-kind].is-muted,
.hybrid-layer.is-relevance-only .is-muted {
  display: none;
}
.edge-port-controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  padding: 4px 6px;
}
.edge-port-controls label { font-size: 0.74rem; font-weight: 650; }
.edge-port-controls select {
  min-height: 38px;
  padding: 4px;
  border: 1px solid var(--line-strong);
  border-radius: 8px;
  color: var(--ink);
  background: var(--surface);
}
.view-controls #smartRouting[aria-pressed="true"] {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: var(--accent);
}
.document-editor-hosted .viewer-title { display: none; }
.document-editor-hosted .viewer-heading {
  max-width: min(32vw, 320px);
  padding: 0;
  border-color: transparent;
  background: transparent;
  box-shadow: none;
}
.document-editor-hosted .status { max-width: min(32vw, 320px); }

.viewer-stage {
  position: absolute;
  inset: 0;
  min-height: 0;
  overflow: hidden;
  background:
    linear-gradient(rgba(99, 91, 255, 0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(99, 91, 255, 0.035) 1px, transparent 1px),
    var(--stage);
  background-size: 24px 24px;
  cursor: grab;
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
}
.viewer-stage.is-panning { cursor: grabbing; }
.native-canvas {
  position: absolute;
  left: 0;
  top: 0;
  transform-origin: 0 0;
  will-change: transform;
}
.native-diagram { display: block; max-width: none; max-height: none; }
.native-diagram.is-compact-overview [data-source-kind="group"] > rect,
.native-diagram.is-compact-overview [data-source-kind="group"] > text {
  cursor: zoom-in;
}
.native-diagram [data-source-kind="node"] { cursor: grab; outline: none; }
.native-diagram [data-source-kind="node"].is-dragging { cursor: grabbing; }
.native-diagram [data-source-kind="node"].is-selected > rect {
  stroke-width: 4px !important;
  filter: drop-shadow(0 0 5px rgba(99, 91, 255, 0.52));
}
.native-diagram [data-source-kind="node"]:focus-visible > rect {
  stroke-width: 4px !important;
  filter: drop-shadow(0 0 5px rgba(99, 91, 255, 0.42));
}
.native-diagram [data-source-kind="edge"] { cursor: pointer; }
.native-diagram [data-source-kind="edge"] > path.native-edge-hit {
  fill: none;
  stroke: transparent !important;
  pointer-events: stroke;
  filter: none !important;
}
.native-diagram [data-source-kind="edge"]:focus-visible > path:not(.native-edge-hit) {
  stroke-width: 4px !important;
  filter: drop-shadow(0 0 4px rgba(99, 91, 255, 0.46));
}
.viewer-stage.is-observing .native-diagram [data-source-kind="node"],
.viewer-stage.is-observing .native-diagram [data-source-kind="edge"] { cursor: grab; }
.viewer-stage.is-observing.is-panning .native-diagram [data-source-kind="node"],
.viewer-stage.is-observing.is-panning .native-diagram [data-source-kind="edge"] { cursor: grabbing; }
.native-diagram [data-source-kind="edge"].is-selected > path:not(.native-edge-hit) {
  stroke-width: 4px !important;
  filter: drop-shadow(0 0 4px rgba(99, 91, 255, 0.46));
}
.native-diagram [data-label-conflict="true"] > rect {
  fill: #ffedd5;
  stroke: #c2410c;
  stroke-width: 1px;
}
.native-diagram [data-connection-handles] .native-connection-handle {
  fill: #fff;
  stroke: var(--accent);
  stroke-width: 2px;
  cursor: crosshair;
  pointer-events: all;
}
.native-diagram [data-connection-handles] .native-connection-create {
  fill: var(--accent-soft);
}
.native-diagram [data-connection-handles] .native-connection-preview {
  fill: none;
  stroke: var(--accent);
  stroke-width: 2.5px;
  stroke-dasharray: 6 5;
  pointer-events: none;
}

.text-dialog {
  width: min(560px, calc(100vw - 28px));
  border: 1px solid var(--line-strong);
  border-radius: 16px;
  padding: 18px;
  color: var(--ink);
  background: #fff;
  box-shadow: 0 24px 70px rgba(30, 32, 48, 0.22);
}
.text-dialog::backdrop { background: rgba(15, 18, 30, 0.46); backdrop-filter: blur(3px); }
.text-dialog form { display: grid; gap: 12px; }
.text-dialog label { font-weight: 760; }
.text-dialog textarea {
  width: 100%;
  min-height: 120px;
  resize: vertical;
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  padding: 10px;
  color: var(--ink);
  background: var(--surface-soft);
}
.dialog-actions { display: flex; justify-content: flex-end; gap: 8px; }

.viewer-foot {
  position: absolute;
  z-index: 3;
  left: max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px));
  bottom: max(7px, env(safe-area-inset-bottom), var(--host-footer-bottom, 0px));
  min-height: 0;
  max-width: calc(
    100vw - max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px))
    - max(7px, env(safe-area-inset-right), var(--host-safe-right, 0px))
  );
  padding: 6px 8px;
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--muted);
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 11px;
  box-shadow: 0 4px 16px rgba(25, 28, 42, 0.12);
  backdrop-filter: blur(14px) saturate(140%);
  font-size: 0.68rem;
  pointer-events: none;
}
.viewer-foot span:first-child {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--ink);
  font-weight: 700;
}
.viewer-foot span:last-child { margin-left: auto; }
.document-editor-hosted .viewer-foot span:not(:first-child) { display: none; }
.selection-actions { display: flex; align-items: center; gap: 4px; pointer-events: auto; }
.selection-actions button { min-height: 36px; border-color: var(--line); background: var(--surface-soft); }
.document-editor-hosted .viewer-foot {
  max-width: min(700px, calc(
    100vw - max(7px, env(safe-area-inset-left), var(--host-safe-left, 0px))
    - max(7px, env(safe-area-inset-right), var(--host-safe-right, 0px))
  ));
}
.document-editor-hosted .viewer-foot:has(.selection-actions:not([hidden])) { pointer-events: auto; }
.document-editor-hosted .view-controls > .edit-controls > summary { border-color: transparent; background: transparent; box-shadow: none; }
.document-editor-hosted .view-controls > .edit-controls[open] > summary { border-color: var(--line); background: var(--surface-soft); }
.document-editor-hosted .viewer-foot #selectionStatus { flex: 1 1 0; min-width: 0; }
.document-editor-hosted .controls #readFocus { white-space: nowrap; }
.document-editor-hosted .controls #observationMode { border-color: var(--line); }
.document-editor-hosted .controls #observationMode[aria-pressed="false"] { background: var(--surface-soft); }
@media (pointer: coarse) {
  .document-editor-hosted .controls button,
  .document-editor-hosted .controls summary,
  .selection-actions button { min-height: 44px; min-width: 44px; }
  .document-editor-hosted .controls select { min-height: 44px; }
}
@media (max-width: 620px) {
  .document-editor-hosted .viewer-foot { flex-wrap: wrap; gap: 5px; }
  .document-editor-hosted .viewer-foot #selectionStatus { flex-basis: 100%; }
  .document-editor-hosted .selection-actions { flex-wrap: wrap; min-width: 0; max-width: 100%; }
  .document-editor-hosted .controls .view-controls { justify-content: flex-start; }
  .document-editor-hosted .controls #zoomValue { display: inline-block; min-width: 34px; }
}

@media (max-width: 980px) {
  .viewer-bar { gap: 6px; }
  .viewer-heading { max-width: min(46vw, 360px); }
  .status { max-width: min(42vw, 300px); }
  .controls { gap: 4px; }
  .document-editor-hosted .viewer-heading { max-width: min(30vw, 240px); }
  .document-editor-hosted .status {
    max-width: min(30vw, 240px);
    white-space: normal;
    overflow: visible;
    text-overflow: clip;
    overflow-wrap: anywhere;
    line-height: 1.3;
  }
}
@media (max-width: 620px) {
  button { min-width: 42px; min-height: 42px; }
  .viewer-bar {
    top: max(6px, env(safe-area-inset-top));
    left: max(6px, env(safe-area-inset-left), var(--host-safe-left, 0px));
    right: max(6px, env(safe-area-inset-right), var(--host-safe-right, 0px));
    flex-wrap: wrap;
    gap: 4px;
  }
  .viewer-heading .eyebrow { display: none; }
  .viewer-heading { max-width: 34vw; }
  .status {
    max-width: 100%;
    padding-inline: 7px;
  }
  .controls { margin-left: auto; gap: 3px; }
  .view-controls { padding: 2px; gap: 2px; }
  /* The search dropdown follows the safe-area toolbar, not the narrow
     search trigger. An open backdrop-filter creates a containing block,
     so remove it while anchoring this menu to the positioned viewer bar. */
  .view-controls:has(.view-mode-controls[open]) {
    position: static;
    backdrop-filter: none;
  }
  .view-mode-controls[open] { position: static; }
  .view-mode-menu:has(.navigation-menu) {
    right: 0;
    width: min(340px, 100%);
    max-width: 100%;
  }
  .edit-controls > summary { min-height: 42px; padding-inline: 8px; }
  .edit-menu, .view-mode-menu {
    max-width: calc(
      100vw - max(6px, env(safe-area-inset-left), var(--host-safe-left, 0px))
      - max(6px, env(safe-area-inset-right), var(--host-safe-right, 0px))
    );
  }
  .viewer-foot {
    left: max(6px, env(safe-area-inset-left), var(--host-safe-left, 0px));
    bottom: max(6px, env(safe-area-inset-bottom), var(--host-footer-bottom, 0px));
    max-width: calc(
      100vw - max(6px, env(safe-area-inset-left), var(--host-safe-left, 0px))
      - max(6px, env(safe-area-inset-right), var(--host-safe-right, 0px))
    );
  }
}
@media (max-width: 430px) {
  .document-editor-hosted .viewer-heading { max-width: min(34vw, 128px); }
  .document-editor-hosted .status { max-width: 100%; }
  /* Keep the zoom and search feedback visible in the compact controls. */
  .document-editor-hosted .controls #zoomValue { min-width: 34px; }
  .viewer-foot span:nth-child(2),
  .viewer-foot span:last-child { display: none; }
}

@media (max-width: 360px) {
  /* A live editing instruction must not sit underneath zoom/edit controls. */
  .viewer-bar { flex-wrap: wrap; gap: 4px; }
  .controls {
    order: 0;
    width: 100%;
    margin-left: 0;
    justify-content: flex-end;
  }
  .viewer-heading,
  .document-editor-hosted .viewer-heading {
    order: 1;
    flex: 0 0 100%;
    width: 100%;
    max-width: 100%;
    margin-top: 2px;
  }
  .document-editor-hosted .status {
    width: fit-content;
    max-width: 100%;
  }
}

@media (pointer: coarse) {
  .document-editor-hosted .controls .icon-control { min-width: 44px; min-height: 44px; }
  .document-editor-hosted .controls summary { min-height: 44px; }
  .document-editor-hosted .controls select, .text-dialog textarea { font-size: 16px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition: none !important; }
}
/* The SVG carries dark ink for paper. Only translucent groups show the
   dark stage through their fill. Outline their titles over nested groups. */
@media screen and (prefers-color-scheme: dark) {
  .native-diagram [data-canvas-type="group"] > text[data-node-label] {
    fill: var(--ink);
    stroke: var(--stage);
    stroke-width: 0.16em;
    stroke-linejoin: round;
    paint-order: stroke;
  }
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    color: #f1f2f7;
    background: #10121a;
    --surface: rgba(18, 20, 29, 0.94);
    --surface-soft: #1d202b;
    --ink: #f1f2f7;
    --muted: #a4a8b8;
    --line: #2c303d;
    --line-strong: #3b4050;
    --accent: #8a83ff;
    --accent-soft: #29264c;
    --danger: #ffabab;
    --stage: #111621;
  }
  button { color: #e9eaf2; background: #242733; }
  button:hover { border-color: #4d5262; background: #2b2f3c; }
  .view-controls button:hover,
  .edit-menu button:hover, .view-mode-menu button:hover { background: #292d39; }
  .edit-controls > summary, .view-mode-controls > summary,
  .edit-menu, .view-mode-menu { color: var(--ink); background: rgba(18, 20, 29, 0.94); }
  .hybrid-node[data-canvas-type="group"] .hybrid-node-text { color: #f1f2f7; }
  .text-dialog { color: var(--ink); background: #181b24; }
  .text-dialog textarea { color: var(--ink); background: #10131b; }
}
"""

INTERACTION_JS = r"""export const MIN_SCALE = 0.25;
export const MAX_SCALE = 4;
export const MAX_LAYOUT_OFFSET = 10000;

function finite(value, fallback = 0) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function boundedOffset(value, maxAbs = MAX_LAYOUT_OFFSET) {
  const limit = Math.max(1, Math.min(20_000_000, finite(maxAbs, MAX_LAYOUT_OFFSET)));
  return Math.max(-limit, Math.min(limit, finite(value)));
}

export function clampScale(value) {
  return Math.max(MIN_SCALE, Math.min(MAX_SCALE, finite(value, 1)));
}

export function normalizeView(value = {}) {
  const scale = finite(value.scale, 1);
  return {
    x: finite(value.x),
    y: finite(value.y),
    scale: scale > 0 ? Math.min(MAX_SCALE, scale) : MIN_SCALE,
  };
}

export function panBy(view, dx, dy) {
  const current = normalizeView(view);
  return { ...current, x: current.x + finite(dx), y: current.y + finite(dy) };
}

export function interactionScale(startScale, requestedScale, minimumScale = startScale) {
  const requested = finite(requestedScale, startScale);
  // A fitted scale below 25% is the floor for the full zoom/pinch session,
  // not a new floor to ratchet upward on every interaction.
  const floor = Math.min(MIN_SCALE, Math.max(Number.MIN_VALUE, finite(minimumScale, startScale)));
  return Math.max(floor, Math.min(MAX_SCALE, requested));
}

export function zoomAt(view, requestedScale, anchor, minimumScale = view.scale) {
  const current = normalizeView(view);
  const scale = interactionScale(current.scale, requestedScale, minimumScale);
  const anchorX = finite(anchor?.x);
  const anchorY = finite(anchor?.y);
  const diagramX = (anchorX - current.x) / current.scale;
  const diagramY = (anchorY - current.y) / current.scale;
  return {
    x: anchorX - diagramX * scale,
    y: anchorY - diagramY * scale,
    scale,
  };
}

export function screenDeltaToSvg(view, dx, dy) {
  const scale = normalizeView(view).scale;
  return { x: finite(dx) / scale, y: finite(dy) / scale };
}

export function fitView(contentWidth, contentHeight, viewportWidth, viewportHeight, padding = 28) {
  const width = Math.max(1, finite(contentWidth, 1));
  const height = Math.max(1, finite(contentHeight, 1));
  const viewportWidthValue = finite(viewportWidth, 1);
  const viewportHeightValue = finite(viewportHeight, 1);
  const uniformPadding = Math.max(0, finite(padding));
  const insetPadding = (
    padding && typeof padding === "object" && !Array.isArray(padding)
      ? {
          top: Math.max(0, finite(padding.top)),
          right: Math.max(0, finite(padding.right)),
          bottom: Math.max(0, finite(padding.bottom)),
          left: Math.max(0, finite(padding.left)),
        }
      : {
          top: uniformPadding,
          right: uniformPadding,
          bottom: uniformPadding,
          left: uniformPadding,
        }
  );
  const availableWidth = Math.max(
    1,
    viewportWidthValue - insetPadding.left - insetPadding.right,
  );
  const availableHeight = Math.max(
    1,
    viewportHeightValue - insetPadding.top - insetPadding.bottom,
  );
  const scale = Math.min(MAX_SCALE, availableWidth / width, availableHeight / height);
  return {
    x: insetPadding.left + (availableWidth - width * scale) / 2,
    y: insetPadding.top + (availableHeight - height * scale) / 2,
    scale,
  };
}

export function sanitizeOverrides(value) {
  const output = Object.create(null);
  if (!value || typeof value !== "object" || Array.isArray(value)) return output;
  for (const [sourceId, offset] of Object.entries(value).slice(0, 10000)) {
    if (!sourceId || !offset || typeof offset !== "object" || Array.isArray(offset)) continue;
    const x = Number(offset.x);
    const y = Number(offset.y);
    if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
    output[sourceId] = { x: boundedOffset(x), y: boundedOffset(y) };
  }
  return output;
}

export function nodeOffset(overrides, sourceId, maxAbs = MAX_LAYOUT_OFFSET) {
  const offset = overrides?.[sourceId];
  if (!offset || typeof offset !== "object" || Array.isArray(offset)) return { x: 0, y: 0 };
  const x = Number(offset.x);
  const y = Number(offset.y);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return { x: 0, y: 0 };
  return { x: boundedOffset(x, maxAbs), y: boundedOffset(y, maxAbs) };
}

export function updateNodeOffset(overrides, sourceId, x, y, maxAbs = MAX_LAYOUT_OFFSET) {
  const working = overrides && typeof overrides === "object" && !Array.isArray(overrides)
    ? overrides
    : Object.create(null);
  if (!sourceId) return working;
  working[sourceId] = { x: boundedOffset(x, maxAbs), y: boundedOffset(y, maxAbs) };
  return working;
}

function normalizedBounds(value) {
  const x = finite(value?.x);
  const y = finite(value?.y);
  const width = Math.max(1, finite(value?.width, 1));
  const height = Math.max(1, finite(value?.height, 1));
  return {
    x,
    y,
    width,
    height,
    left: x,
    right: x + width,
    top: y,
    bottom: y + height,
    cx: x + width / 2,
    cy: y + height / 2,
  };
}

function sideAnchor(bounds, side, toward) {
  if (side === "left") return { x: bounds.left, y: bounds.cy };
  if (side === "right") return { x: bounds.right, y: bounds.cy };
  if (side === "top") return { x: bounds.cx, y: bounds.top };
  if (side === "bottom") return { x: bounds.cx, y: bounds.bottom };
  const dx = toward.cx - bounds.cx;
  const dy = toward.cy - bounds.cy;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return dx >= 0
      ? { x: bounds.right, y: bounds.cy }
      : { x: bounds.left, y: bounds.cy };
  }
  return dy >= 0
    ? { x: bounds.cx, y: bounds.bottom }
    : { x: bounds.cx, y: bounds.top };
}

function canvasAnchor(bounds, side, toward) {
  const chosen = side || (() => {
    const dx = toward.cx - bounds.cx;
    const dy = toward.cy - bounds.cy;
    if (Math.abs(dx) >= Math.abs(dy)) return dx >= 0 ? "right" : "left";
    return dy >= 0 ? "bottom" : "top";
  })();
  if (chosen === "left") return { x: bounds.left, y: bounds.cy, vx: -1, vy: 0 };
  if (chosen === "right") return { x: bounds.right, y: bounds.cy, vx: 1, vy: 0 };
  if (chosen === "top") return { x: bounds.cx, y: bounds.top, vx: 0, vy: -1 };
  return { x: bounds.cx, y: bounds.bottom, vx: 0, vy: 1 };
}

function anchorPair(source, target) {
  const dx = target.cx - source.cx;
  const dy = target.cy - source.cy;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return dx >= 0
      ? [{ x: source.right, y: source.cy }, { x: target.left, y: target.cy }, "horizontal"]
      : [{ x: source.left, y: source.cy }, { x: target.right, y: target.cy }, "horizontal"];
  }
  return dy >= 0
    ? [{ x: source.cx, y: source.bottom }, { x: target.cx, y: target.top }, "vertical"]
    : [{ x: source.cx, y: source.top }, { x: target.cx, y: target.bottom }, "vertical"];
}

function cubicPoint(start, c1, c2, end) {
  return {
    x: (start.x + 3 * c1.x + 3 * c2.x + end.x) / 8,
    y: (start.y + 3 * c1.y + 3 * c2.y + end.y) / 8,
  };
}

export function liveEdgeGeometry(sourceBounds, targetBounds, options = {}) {
  const source = normalizedBounds(sourceBounds);
  const target = normalizedBounds(targetBounds);
  const route = typeof options.route === "string" ? options.route : "standard";
  const kind = typeof options.kind === "string" ? options.kind : "flow";
  const lane = finite(options.lane);
  const canvasWidth = Math.max(1, finite(options.canvasWidth, 1));
  const canvasHeight = Math.max(1, finite(options.canvasHeight, 1));
  const selfLoop = Boolean(options.selfLoop);

  if (selfLoop && route === "canvas-self-loop") {
    const reach = 66 + Math.abs(lane);
    const fromSide = options.fromSide || null;
    const toSide = options.toSide || null;
    if (fromSide || toSide) {
      const loopAnchor = (side, fraction) => {
        const chosen = side || "right";
        if (chosen === "left") {
          return { x: source.left, y: source.y + source.height * fraction, vx: -1, vy: 0 };
        }
        if (chosen === "right") {
          return { x: source.right, y: source.y + source.height * fraction, vx: 1, vy: 0 };
        }
        if (chosen === "top") {
          return { x: source.x + source.width * fraction, y: source.top, vx: 0, vy: -1 };
        }
        return { x: source.x + source.width * fraction, y: source.bottom, vx: 0, vy: 1 };
      };
      const start = loopAnchor(fromSide, 0.35);
      const end = loopAnchor(toSide, 0.72);
      let c1 = {
        x: start.x + start.vx * reach,
        y: start.y + start.vy * reach,
      };
      let c2 = {
        x: end.x + end.vx * reach,
        y: end.y + end.vy * reach,
      };
      const sidePair = new Set([fromSide || "right", toSide || "right"]);
      if (sidePair.has("top") && sidePair.has("bottom")) {
        const outsideBias = reach + source.width / 2;
        c1 = { x: c1.x + outsideBias, y: c1.y };
        c2 = { x: c2.x + outsideBias, y: c2.y };
      } else if (sidePair.has("left") && sidePair.has("right")) {
        const outsideBias = reach + source.height / 2;
        c1 = { x: c1.x, y: c1.y - outsideBias };
        c2 = { x: c2.x, y: c2.y - outsideBias };
      }
      const label = cubicPoint(start, c1, c2, end);
      return {
        path: "M " + start.x.toFixed(1) + " " + start.y.toFixed(1)
          + " C " + c1.x.toFixed(1) + " " + c1.y.toFixed(1)
          + ", " + c2.x.toFixed(1) + " " + c2.y.toFixed(1)
          + ", " + end.x.toFixed(1) + " " + end.y.toFixed(1),
        labelX: label.x + 9 * (start.vx + end.vx),
        labelY: label.y + 9 * (start.vy + end.vy),
      };
    }
    const start = { x: source.right, y: source.y + source.height * 0.35 };
    const end = { x: source.right, y: source.y + source.height * 0.72 };
    const c1 = { x: start.x + reach, y: source.y - 18 };
    const c2 = { x: end.x + reach, y: source.bottom + 18 };
    const label = cubicPoint(start, c1, c2, end);
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${c1.x.toFixed(1)} ${c1.y.toFixed(1)}, ${c2.x.toFixed(1)} ${c2.y.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: label.x + 18,
      labelY: label.y,
    };
  }

  if (selfLoop) {
    const reach = 66 + Math.min(120, Math.abs(lane));
    const start = { x: source.right, y: source.y + source.height * 0.35 };
    const end = { x: source.right, y: source.y + source.height * 0.72 };
    const controlX = Math.min(canvasWidth - 8, source.right + reach);
    const c1 = { x: controlX, y: source.y - 18 - Math.abs(lane) * 0.12 };
    const c2 = { x: controlX, y: source.bottom + 18 + Math.abs(lane) * 0.12 };
    const label = cubicPoint(start, c1, c2, end);
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${c1.x.toFixed(1)} ${c1.y.toFixed(1)}, ${c2.x.toFixed(1)} ${c2.y.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: Math.min(canvasWidth - 12, label.x + 18),
      labelY: label.y,
    };
  }

  if (kind === "feedback" || route === "feedback-return") {
    const start = { x: source.cx, y: source.bottom };
    const end = { x: target.cx, y: target.bottom };
    const requestedBaseline = Math.max(source.bottom, target.bottom) + 34 + Math.abs(lane);
    const baseline = Math.max(
      Math.max(source.bottom, target.bottom) + 12,
      Math.min(canvasHeight - 12, requestedBaseline),
    );
    const bend = 24;
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${start.x.toFixed(1)} ${(start.y + bend).toFixed(1)}, ${start.x.toFixed(1)} ${baseline.toFixed(1)}, ${start.x.toFixed(1)} ${baseline.toFixed(1)} L ${end.x.toFixed(1)} ${baseline.toFixed(1)} C ${end.x.toFixed(1)} ${baseline.toFixed(1)}, ${end.x.toFixed(1)} ${(end.y + bend).toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: (start.x + end.x) / 2,
      labelY: baseline,
    };
  }

  if (route === "process-row-gutter") {
    const start = { x: source.cx, y: source.top };
    const end = { x: target.cx, y: target.top };
    const railY = Math.max(12, Math.min(source.top, target.top) - 30 - Math.abs(lane));
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${start.x.toFixed(1)} ${railY.toFixed(1)}, ${start.x.toFixed(1)} ${railY.toFixed(1)}, ${start.x.toFixed(1)} ${railY.toFixed(1)} L ${end.x.toFixed(1)} ${railY.toFixed(1)} C ${end.x.toFixed(1)} ${railY.toFixed(1)}, ${end.x.toFixed(1)} ${railY.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: (start.x + end.x) / 2,
      labelY: railY,
    };
  }

  if (route === "vertical") {
    const down = target.cy >= source.cy;
    const start = { x: source.cx, y: down ? source.bottom : source.top };
    const end = { x: target.cx, y: down ? target.top : target.bottom };
    const midY = (start.y + end.y) / 2;
    const laneX = (start.x + end.x) / 2 + lane;
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${start.x.toFixed(1)} ${midY.toFixed(1)}, ${laneX.toFixed(1)} ${midY.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: laneX + 12,
      labelY: midY,
    };
  }

  if (route === "narrative-parallel") {
    const leftToRight = target.cx >= source.cx;
    const start = { x: leftToRight ? source.right : source.left, y: source.cy };
    const end = { x: leftToRight ? target.left : target.right, y: target.cy };
    const lift = 42 + Math.abs(lane);
    const railY = Math.max(12, Math.min(source.top, target.top) - lift);
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${start.x.toFixed(1)} ${railY.toFixed(1)}, ${end.x.toFixed(1)} ${railY.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: (start.x + end.x) / 2,
      labelY: railY,
    };
  }

  if (route === "canvas-cubic") {
    const start = canvasAnchor(source, options.fromSide, target);
    const end = canvasAnchor(target, options.toSide, source);
    const dx = end.x - start.x;
    const dy = end.y - start.y;
    const distance = Math.max(42, Math.min(160, Math.hypot(dx, dy) * 0.35));
    let c1 = { x: start.x + start.vx * distance, y: start.y + start.vy * distance };
    let c2 = { x: end.x + end.vx * distance, y: end.y + end.vy * distance };
    if (lane) {
      const magnitude = Math.max(1, Math.hypot(dx, dy));
      const nx = -dy / magnitude;
      const ny = dx / magnitude;
      c1 = { x: c1.x + nx * lane, y: c1.y + ny * lane };
      c2 = { x: c2.x + nx * lane, y: c2.y + ny * lane };
    }
    const label = cubicPoint(start, c1, c2, end);
    return {
      path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${c1.x.toFixed(1)} ${c1.y.toFixed(1)}, ${c2.x.toFixed(1)} ${c2.y.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
      labelX: label.x,
      labelY: label.y,
    };
  }

  const explicitSides = options.fromSide || options.toSide;
  const start = explicitSides
    ? sideAnchor(source, options.fromSide, target)
    : anchorPair(source, target)[0];
  const end = explicitSides
    ? sideAnchor(target, options.toSide, source)
    : anchorPair(source, target)[1];
  const axis = Math.abs(end.x - start.x) >= Math.abs(end.y - start.y)
    ? "horizontal"
    : "vertical";
  let c1;
  let c2;
  if (axis === "horizontal") {
    const midX = (start.x + end.x) / 2;
    c1 = { x: midX, y: start.y + lane };
    c2 = { x: midX, y: end.y + lane };
  } else {
    const midY = (start.y + end.y) / 2;
    c1 = { x: start.x + lane, y: midY };
    c2 = { x: end.x + lane, y: midY };
  }
  const label = cubicPoint(start, c1, c2, end);
  return {
    path: `M ${start.x.toFixed(1)} ${start.y.toFixed(1)} C ${c1.x.toFixed(1)} ${c1.y.toFixed(1)}, ${c2.x.toFixed(1)} ${c2.y.toFixed(1)}, ${end.x.toFixed(1)} ${end.y.toFixed(1)}`,
    labelX: label.x,
    labelY: label.y,
  };
}
"""

APP_JS = r"""import { smartEdgeGeometry } from "./smart-router.js";
import { createHybridPreview, hybridPreviewSupported } from "./hybrid-preview.js";
import {
  MAX_SCALE,
  MIN_SCALE,
  clampScale,
  fitView,
  interactionScale,
  liveEdgeGeometry,
  nodeOffset,
  panBy,
  sanitizeOverrides,
  screenDeltaToSvg,
  updateNodeOffset,
  zoomAt,
} from "./interaction.js";

const viewport = document.querySelector("#nativeViewport");
const canvas = document.querySelector("#nativeCanvas");
const svg = document.querySelector("#nativeDiagram");
const status = document.querySelector("#status");
const selectionStatus = document.querySelector("#selectionStatus");
const zoomValue = document.querySelector("#zoomValue");
const zoomIn = document.querySelector("#zoomIn");
const zoomOut = document.querySelector("#zoomOut");
const fitButton = document.querySelector("#fitView");
const resetLayout = document.querySelector("#resetLayout");
const observationButton = document.querySelector("#observationMode");
const smartRoutingButton = document.querySelector("#smartRouting");
const hybridButton = document.querySelector("#hybridPreview");
const edgePorts = document.querySelector("#edgePorts");
const edgeFromPort = document.querySelector("#edgeFromPort");
const edgeToPort = document.querySelector("#edgeToPort");
const edgeFromEnd = document.querySelector("#edgeFromEnd");
const edgeToEnd = document.querySelector("#edgeToEnd");
const edgeKind = document.querySelector("#edgeKind");
const editControls = document.querySelector(".edit-controls");
const viewModeControls = document.querySelector(".view-mode-controls");
const navigationControls = viewModeControls;
const navigationMenu = document.querySelector(".navigation-menu");
const nodeSearch = document.querySelector("#nodeSearch");
const nodeSearchNext = document.querySelector("#nodeSearchNext");
const nodeSearchStatus = document.querySelector("#nodeSearchStatus");
const focusRelationsButton = document.querySelector("#focusRelations");
const onlyRelevantButton = document.querySelector("#onlyRelevant");
const labelsOnDemandButton = document.querySelector("#labelsOnDemand");
const addNodeButton = document.querySelector("#addNode");
const addEdgeButton = document.querySelector("#addEdge");
const editTextButton = document.querySelector("#editText");
const reattachSourceButton = document.querySelector("#reattachSource");
const reattachTargetButton = document.querySelector("#reattachTarget");
const deleteSelectionButton = document.querySelector("#deleteSelection");
const interactionHint = document.querySelector("#interactionHint");
const authorityHint = document.querySelector("#authorityHint");
const textDialog = document.querySelector("#textDialog");
const textInput = document.querySelector("#textInput");
const saveTextButton = document.querySelector("#saveText");
const limitsElement = document.querySelector("#nativeLimits");
const modelElement = document.querySelector("#nativeModel");

if (!(viewport instanceof HTMLElement) || !(canvas instanceof HTMLElement) || !(svg instanceof SVGSVGElement)) {
  throw new Error("Native viewer DOM contract is incomplete");
}
if (!(limitsElement instanceof HTMLScriptElement) || !(modelElement instanceof HTMLScriptElement)) {
  throw new Error("Native viewer model contract is incomplete");
}
let editingLimits;
let sourceModel;
try {
  editingLimits = JSON.parse(limitsElement.textContent || "{}");
  sourceModel = JSON.parse(modelElement.textContent || "{}");
} catch (_) {
  throw new Error("Native viewer embedded model is invalid");
}
for (const key of ["max_abs_coordinate", "max_canvas_items", "max_edges", "max_groups", "max_nodes", "max_routing_pairs"]) {
  if (!Number.isInteger(editingLimits?.[key]) || editingLimits[key] < 1) {
    throw new Error("Native viewer product-limit contract is incomplete");
  }
}
if (!Array.isArray(sourceModel?.nodes) || !Array.isArray(sourceModel?.edges)) {
  throw new Error("Native viewer embedded model is incomplete");
}
const documentMode = sourceModel.schema_version === "schauwerk-native-editing-document.v1";
const basicCanvasQuality = documentMode && svg.dataset.canvasQuality === "basic";
// Native documents use the validated 10m-coordinate range; read-only viewer layout keeps its 10k offset cap.
const documentOffsetBudget = documentMode ? editingLimits.max_abs_coordinate * 2 : undefined;
const embeddedNativeViewer = window.parent !== window;
const documentEditorHosted = documentMode && embeddedNativeViewer;
document.body.classList.toggle("embedded-native-viewer", embeddedNativeViewer);
document.body.classList.toggle("document-editor-hosted", documentEditorHosted);

const inputDigest = svg.dataset.inputDigest || "";
if (!/^[0-9a-f]{64}$/.test(inputDigest)) {
  throw new Error("Native viewer input digest is missing or invalid");
}
const adaptivePreview = !documentMode && svg.dataset.layout === "adaptive-preview";
const printVariant = adaptivePreview && svg.dataset.printPaper
  ? [svg.dataset.printPaper, svg.dataset.printOrientation, svg.dataset.printMarginMm, svg.dataset.printFontSize].join(",")
  : "";
if (printVariant && !/^(A4|A3),(auto|portrait|landscape),(0|5),(12|14|16|18|20|24)$/.test(printVariant)) {
  throw new Error("Invalid native print layout identity");
}
const automaticPrint = printVariant && svg.dataset.printFontMode === "auto";
const autoPrintSuffix = automaticPrint
  ? ".auto." + (svg.dataset.printCorridors === "compact" ? "compact" : "standard") : "";
const STORAGE_KEY = `schauwerk.native-viewer.layout.v1.${inputDigest}${adaptivePreview ? ".adaptive" : ""}${printVariant ? ".print." + printVariant : ""}${autoPrintSuffix}`;
const nodes = new Map();
const baseTransforms = new Map();
const edges = new Map();
const maxLaneByPair = new Map();
const incidentEdges = new Map();
const lastRouteObstacles = new Map();
let handleLayer = null;
let connectionPreview = null;
let view = { x: 0, y: 0, scale: 1 };
// A manually navigated view follows the same world point when its viewport
// changes size (for example, after rotating an iPad). Toolbar-only layout
// changes must not cause a pan or undo the user's manual zoom.
let previousViewportSize = {
  width: viewport.clientWidth,
  height: viewport.clientHeight,
};
let fitScaleFloor = MIN_SCALE;
let autoFitActive = true;
let overrides = documentMode ? Object.create(null) : readOverrides();
let selectedId = null;
let selectedEdgeId = null;
let relationFocusEnabled = false; // Session-only view state, never saved.
let relevanceOnlyEnabled = false; // Hides non-neighbors, never edits the model.
let labelsOnDemandEnabled = false; // Session-only label visibility, never source state.
let edgeCreateSource = null;
let edgeReattach = null;
let keyboardRebuildFocusId = null;
let rebuildFocusRequestId = null;
let textEditTarget = null;
let gesture = null;
let observationMode = false;
const activePointers = new Map();
// Restore automatic fitting after a motionless pointer sequence, never after a manual view change.
let pointerAutoFitBefore = null;
let pointerChangedView = false;
let pointerMovedNode = false;
let pointerFitPending = false;
let bulkEdgeUpdate = false;
let pendingSmartRouteGeneration = 0;
const DRAG_THRESHOLD_PX = 4;
const COMPACT_OVERVIEW_SCALE = 0.9;
const READABLE_DETAIL_SCALE = 1.1;
const knowledgeMapOverview = !documentMode && svg.dataset.intent === "knowledge_map";
// Preserve responsive pointer input in dense documents. Certified routes are
// recomputed by the authoritative native renderer after every completed drag.
const MAX_SYNC_SMART_DRAG_NODES = 32;
const MAX_SYNC_SMART_DRAG_EDGES = 24;
const MAX_SYNC_SMART_DRAG_INCIDENT = 8;
const EDGE_HIT_TARGET_SCREEN_PX = 24;
const BOUNDS_EPSILON = 0.01;
const VIEWPORT_FIT_PADDING = 48;
const FIT_OVERLAY_CLEARANCE = 8;
const EMBEDDED_VIEWPORT_FIT_PADDING = Object.freeze({
  top: 60,
  right: VIEWPORT_FIT_PADDING,
  bottom: 104,
  left: VIEWPORT_FIT_PADDING,
});

function setStatus(message) {
  status.textContent = svg.dataset.adaptiveFallback === "true"
    ? "Standardansicht · adaptive Vorschau nicht verfügbar · " + message
    : message;
}

function viewportFitPadding(minimumPadding) {
  const barRect = document.querySelector(".viewer-bar")?.getBoundingClientRect();
  const footRect = document.querySelector(".viewer-foot")?.getBoundingClientRect();
  const top = Math.max(
    minimumPadding.top,
    Math.ceil(barRect?.bottom || 0) + FIT_OVERLAY_CLEARANCE,
  );
  const bottom = Math.max(
    minimumPadding.bottom,
    Math.ceil(viewport.clientHeight - (footRect?.height > 0 ? footRect.top : viewport.clientHeight))
      + FIT_OVERLAY_CLEARANCE,
  );
  // Measure the same safe-area-shifted bar used by the viewer controls.
  // A fixed 48px margin can otherwise fit nodes under a landscape notch.
  const left = Math.max(
    minimumPadding.left,
    Math.ceil(barRect?.left || 0) + FIT_OVERLAY_CLEARANCE,
  );
  const right = Math.max(
    minimumPadding.right,
    Math.ceil(viewport.clientWidth - (barRect?.right ?? viewport.clientWidth))
      + FIT_OVERLAY_CLEARANCE,
  );
  return { top, right, bottom, left };
}

function standaloneViewportFitPadding() {
  return viewportFitPadding({
    top: VIEWPORT_FIT_PADDING,
    right: VIEWPORT_FIT_PADDING,
    bottom: VIEWPORT_FIT_PADDING,
    left: VIEWPORT_FIT_PADDING,
  });
}

function syncEmbeddedHostOverlays() {
  if (!embeddedNativeViewer) return;
  try {
    const frame = window.frameElement?.getBoundingClientRect();
    const host = window.parent.document;
    if (!frame || !host.body.classList.contains("workspace-active")) return;
    const bar = host.querySelector(".workspace-bar")?.getBoundingClientRect();
    const status = host.querySelector(".topline")?.getBoundingClientRect();
    const retry = host.querySelector("#nativeRetryButton");
    const retryRect = retry && !retry.hidden ? retry.getBoundingClientRect() : null;
    if (!bar || !status || !bar.width || !status.width) return;
    const overlayTop = Math.min(
      bar.top,
      status.top,
      retryRect?.height > 0 ? retryRect.top : Infinity,
    );
    const margins = {
      "--host-safe-left": Math.ceil(Math.max(0, status.left - frame.left)),
      "--host-safe-right": Math.ceil(Math.max(0, frame.right - bar.right)),
      // Native selection must remain above both host status and action bar.
      "--host-footer-bottom": Math.ceil(Math.max(0, frame.bottom - overlayTop))
        + FIT_OVERLAY_CLEARANCE,
    };
    for (const [name, px] of Object.entries(margins)) {
      const value = px + "px";
      if (document.documentElement.style.getPropertyValue(name) !== value) {
        document.documentElement.style.setProperty(name, value);
      }
    }
  } catch (_) {
    // Cross-origin embedding cannot read the hosting overlays.
  }
}

function embeddedViewportFitPadding() {
  // The host moves its status and workspace bar for bottom safe-area insets.
  // Read actual overlay bounds instead of adding a fixed gutter on all devices.
  let bottom = EMBEDDED_VIEWPORT_FIT_PADDING.bottom;
  try {
    const frameRect = window.frameElement?.getBoundingClientRect();
    const host = window.parent.document;
    if (frameRect && host.body.classList.contains("workspace-active")) {
      for (const selector of [".topline", ".workspace-bar", "#nativeRetryButton"]) {
        const overlay = host.querySelector(selector);
        const rect = overlay?.getBoundingClientRect();
        if (rect && rect.width > 0 && rect.height > 0) {
          bottom = Math.max(
            bottom,
            Math.ceil(frameRect.bottom - rect.top) + FIT_OVERLAY_CLEARANCE,
          );
        }
      }
    }
  } catch (_) {
    // A cross-origin embed has no access to Schauwerk host overlay geometry.
  }
  return viewportFitPadding({ ...EMBEDDED_VIEWPORT_FIT_PADDING, bottom });
}

function readOverrides() {
  try {
    return sanitizeOverrides(JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}"));
  } catch (_) {
    return {};
  }
}

function persistOverrides() {
  if (documentMode) return true;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(sanitizeOverrides(overrides)));
    return true;
  } catch (_) {
    setStatus("Position geändert · lokales Speichern nicht möglich");
    return false;
  }
}

function cloneJson(value) {
  return JSON.parse(JSON.stringify(value));
}

function uniqueId(prefix, values) {
  const existing = new Set(values.map((item) => String(item.id || "")));
  let index = 1;
  while (existing.has(`${prefix}${index}`)) index += 1;
  return `${prefix}${index}`;
}

function documentMutationWithinProductLimits(document, { addNodes = 0, addEdges = 0 } = {}) {
  const count = document.nodes.length + document.edges.length + addNodes + addEdges;
  if (count > editingLimits.max_canvas_items) {
    setStatus("Ressourcengrenze erreicht · maximal " +
      editingLimits.max_canvas_items + " Elemente und Verbindungen zusammen");
    return false;
  }
  return true;
}

function boundedDocumentOffset(sourceId, x, y) {
  if (!documentMode) return { x, y };
  const sourceNode = sourceModel.nodes.find(
    (item) => String(item.id) === String(sourceId),
  );
  if (!sourceNode) return { x: 0, y: 0 };
  const limit = editingLimits.max_abs_coordinate;
  const base = canvasBaseGeometry(sourceNode);
  const baseX = base.x;
  const baseY = base.y;
  return {
    x: Math.max(-limit - baseX, Math.min(limit - baseX, x)),
    y: Math.max(-limit - baseY, Math.min(limit - baseY, y)),
  };
}

function setNodeOffset(sourceId, x, y) {
  const bounded = boundedDocumentOffset(sourceId, x, y);
  overrides = updateNodeOffset(overrides, sourceId, bounded.x, bounded.y, documentOffsetBudget);
}

function boundedDocumentState(document) {
  if (!document || document.schema_version !== "schauwerk-native-editing-document.v1") {
    return document;
  }
  const bounded = cloneJson(document);
  const limit = editingLimits.max_abs_coordinate;
  for (const node of bounded.nodes) {
    node.x = Math.max(-limit, Math.min(limit, Math.round(Number(node.x))));
    node.y = Math.max(-limit, Math.min(limit, Math.round(Number(node.y))));
  }
  return bounded;
}

function canvasBaseGeometry(node) {
  // Read the same base rectangle used by the renderer and live routing.
  const rect = svg.dataset.canvasGeometry === "adaptive"
    ? nodes.get(String(node.id))?.querySelector(":scope > rect") : null;
  return Object.fromEntries(["x", "y", "width", "height"].map(key =>
    [key, Number(rect ? rect.getAttribute(key) : node[key])]));
}

function documentSnapshot({ materializeGeometry = false } = {}) {
  if (!documentMode) return null;
  const snapshot = cloneJson(sourceModel);
  // Import, observation, fit and ordinary text/font changes are not layout
  // edits. Once a user moves a card (or inserts one at view coordinates),
  // persist the entire visible layout so a second expansion cannot move it.
  const hasMove = snapshot.nodes.some(node => {
    const offset = nodeOffset(overrides, String(node.id), documentOffsetBudget);
    return offset.x !== 0 || offset.y !== 0;
  });
  const materialize = svg.dataset.canvasGeometry === "adaptive"
    && (materializeGeometry || hasMove);
  for (const node of snapshot.nodes) {
    const offset = nodeOffset(overrides, String(node.id), documentOffsetBudget);
    if (materialize) Object.assign(node, canvasBaseGeometry(node));
    node.x = Math.round(Number(node.x) + offset.x);
    node.y = Math.round(Number(node.y) + offset.y);
  }
  if (materialize || hasMove) {
    snapshot.source.schauwerk = { ...(snapshot.source.schauwerk || {}), layoutMode: "manual" };
  }
  return boundedDocumentState(snapshot);
}

function canvasFromDocument(document) {
  if (!document || document.schema_version !== "schauwerk-native-editing-document.v1") return null;
  const source = document.source || {};
  const canvas = cloneJson(source);
  const outputNodes = document.nodes.map((item) => {
    const node = cloneJson(item.source || {});
    node.id = String(item.id);
    node.type = String(item.type || node.type || "text");
    node.x = Math.round(Number(item.x));
    node.y = Math.round(Number(item.y));
    node.width = Math.max(1, Math.round(Number(item.width)));
    node.height = Math.max(1, Math.round(Number(item.height)));
    const label = String(item.label ?? "");
    if (node.type === "text") node.text = label;
    else if (node.type === "group") {
      if (label || Object.prototype.hasOwnProperty.call(node, "label")) node.label = label;
      else delete node.label;
    } else if (node.type === "file") node.file = label;
    else if (node.type === "link") node.url = label;
    return node;
  });
  const outputEdges = document.edges.map((item) => {
    const edge = cloneJson(item.source || {});
    edge.id = String(item.id);
    edge.fromNode = String(item.from);
    edge.toNode = String(item.to);
    const label = String(item.label ?? "");
    if (label || Object.prototype.hasOwnProperty.call(edge, "label")) edge.label = label;
    else delete edge.label;
    for (const [internal, external, defaultValue] of [
      ["from_side", "fromSide", null],
      ["to_side", "toSide", null],
      ["from_end", "fromEnd", "none"],
      ["to_end", "toEnd", "arrow"],
    ]) {
      const value = item[internal];
      const hadExternal = Object.prototype.hasOwnProperty.call(edge, external);
      if (value === null || value === undefined) delete edge[external];
      else if (value === defaultValue && !hadExternal) delete edge[external];
      else edge[external] = value;
    }
    return edge;
  });
  if (outputNodes.length || Object.prototype.hasOwnProperty.call(source, "nodes")) {
    canvas.nodes = outputNodes;
  } else {
    delete canvas.nodes;
  }
  if (outputEdges.length || Object.prototype.hasOwnProperty.call(source, "edges")) {
    canvas.edges = outputEdges;
  } else {
    delete canvas.edges;
  }
  return canvas;
}

function publishDocumentState(eventName = "native-document-change", document = documentSnapshot(), { startup = false } = {}) {
  if (observationMode || !documentEditorHosted || !document) return;
  const boundedDocument = boundedDocumentState(document);
  const canvasState = canvasFromDocument(boundedDocument);
  if (!canvasState) return;
  window.parent.postMessage(
    {
      event: eventName, document: boundedDocument, canvas: canvasState,
      ...(startup ? { startup: true } : {}),
      ...(startup && rebuildFocusRequestId ? { restoreFocus: true } : {}),
    },
    window.location.origin,
  );
}

function rebuildDocument(document, { keyboardFocusId = null } = {}) {
  if (observationMode || !documentEditorHosted || !document) return;
  keyboardRebuildFocusId = keyboardFocusId;
  sourceModel = boundedDocumentState(document);
  overrides = Object.create(null);
  publishDocumentState("native-document-rebuild", sourceModel);
}

function applyView() {
  canvas.style.transform = `translate(${view.x}px, ${view.y}px) scale(${view.scale})`;
  // Canvas zoom is a CSS transform on the wrapping DIV, not SVG viewBox
  // scaling. An SVG non-scaling stroke does not compensate this zoom.
  // Keep the pointer target 24 actual CSS pixels wide at every zoom level.
  const hitWidth = EDGE_HIT_TARGET_SCREEN_PX / view.scale;
  for (const edgeState of edges.values()) {
    edgeState.hitPath.setAttribute("stroke-width", hitWidth.toFixed(3));
  }
  zoomValue.value = `${Math.round(view.scale * 100)} %`;
  zoomValue.textContent = zoomValue.value;
  if (knowledgeMapOverview) {
    svg.classList.toggle("is-compact-overview", view.scale < COMPACT_OVERVIEW_SCALE);
    if (fitButton instanceof HTMLButtonElement) {
      const readingEntry = autoFitActive && view.scale < COMPACT_OVERVIEW_SCALE;
      fitButton.textContent = readingEntry ? "Lesen" : autoFitActive ? "Einpassen" : "Übersicht";
      fitButton.title = readingEntry
        ? "Den ersten Bereich zum Lesen vergrößern"
        : autoFitActive ? "Gesamtes Schaubild einpassen"
        : "Zur gesamten Schaubild-Übersicht zurückkehren";
      fitButton.setAttribute("aria-label", readingEntry
        ? "Bereich lesbar vergrößern"
        : autoFitActive ? "Gesamtes Schaubild einpassen"
        : "Zur gesamten Schaubild-Übersicht zurückkehren");
    }
  }
  if (handleLayer && gesture?.kind !== "connection") refreshConnectionHandles();
}

function applyNodeTransform(sourceId) {
  const node = nodes.get(sourceId);
  if (!node) return;
  const offset = nodeOffset(overrides, sourceId, documentOffsetBudget);
  const base = baseTransforms.get(sourceId) || "";
  if (offset.x === 0 && offset.y === 0) {
    if (base) node.setAttribute("transform", base);
    else node.removeAttribute("transform");
    if (!bulkEdgeUpdate) updateIncidentEdges(sourceId);
    return;
  }
  const translated = `translate(${offset.x} ${offset.y})`;
  node.setAttribute("transform", base ? `${translated} ${base}` : translated);
  if (!bulkEdgeUpdate) updateIncidentEdges(sourceId);
}

function applyAllNodeTransforms() {
  // Reset or a new source render supersedes every prior deferred task.
  ++pendingSmartRouteGeneration;
  bulkEdgeUpdate = true;
  try {
    for (const sourceId of nodes.keys()) applyNodeTransform(sourceId);
  } finally {
    bulkEdgeUpdate = false;
  }
  if (adaptivePreview) {
    if (!refreshAdaptiveRoutes()) {
      // Stored coordinates are a proposal, not authority to corrupt the graph.
      overrides = Object.create(null);
      bulkEdgeUpdate = true;
      try {
        for (const id of nodes.keys()) applyNodeTransform(id);
      } finally { bulkEdgeUpdate = false; }
      refreshAdaptiveRoutes();
      persistOverrides();
      setStatus("Gespeicherte Positionen nicht konfliktfrei · zurückgesetzt");
    }
    return;
  }
  const unchangedSmartCanvas = documentMode && routingMode() === "smart" &&
    [...nodes.keys()].every(sourceId => {
      const offset = nodeOffset(overrides, sourceId, documentOffsetBudget);
      return offset.x === 0 && offset.y === 0;
    });
  if (unchangedSmartCanvas) {
    // On initial load (and Reset), use the *already certified* source SVG.
    // Recomputing every route here would freeze dense viewers at startup.
    for (const edge of edges.values()) {
      edge.path.setAttribute("d", edge.basePath);
      edge.hitPath.setAttribute("d", edge.basePath);
      edge.naturalLabelX = edge.baseLabelX;
      edge.naturalLabelY = edge.baseLabelY;
      edge.routeBounds = null;
      edge.routePoints = edge.baseRoutePoints;
      resetEdgeLabel(edge);
      placeLiveEdgeConflict(edge, edge.route === "canvas-smart-conflict");
    }
  } else {
    for (const edgeId of edges.keys()) updateEdgeGeometry(edgeId);
  }
  lastRouteObstacles.clear();
  if (documentMode && routingMode() === "smart") {
    for (const node of nodeModelsAtLiveCoordinates()) {
      lastRouteObstacles.set(node.id, [
        node.x - 24, node.y - 24,
        node.x + node.width + 24, node.y + node.height + 24,
      ]);
    }
  }
  relocateLiveEdgeLabels();
}

function nodeBoundsInSvg(node) {
  const geometryElement = (
    (documentMode || adaptivePreview) &&
    node.dataset.sourceKind === "node"
      ? Array.from(node.children).find((child) => child instanceof SVGRectElement)
      : null
  );
  const box = (geometryElement || node).getBBox();
  const nodeMatrix = node.getCTM();
  const rootMatrix = svg.getCTM();
  if (!nodeMatrix || !rootMatrix) return null;
  let matrix;
  try {
    matrix = rootMatrix.inverse().multiply(nodeMatrix);
  } catch (_) {
    return null;
  }
  const corners = [
    [box.x, box.y],
    [box.x + box.width, box.y],
    [box.x, box.y + box.height],
    [box.x + box.width, box.y + box.height],
  ].map(([x, y]) => {
    const point = svg.createSVGPoint();
    point.x = x;
    point.y = y;
    return point.matrixTransform(matrix);
  });
  return {
    minX: Math.min(...corners.map((point) => point.x)),
    maxX: Math.max(...corners.map((point) => point.x)),
    minY: Math.min(...corners.map((point) => point.y)),
    maxY: Math.max(...corners.map((point) => point.y)),
  };
}

function mergeSvgBounds(left, right) {
  if (!left) return right;
  if (!right) return left;
  return {
    minX: Math.min(left.minX, right.minX),
    maxX: Math.max(left.maxX, right.maxX),
    minY: Math.min(left.minY, right.minY),
    maxY: Math.max(left.maxY, right.maxY),
  };
}

function incidentEdgeBoundsInSvg(sourceId) {
  let combined = null;
  for (const edgeId of incidentEdges.get(sourceId) || []) {
    const edgeState = edges.get(edgeId);
    if (!edgeState) continue;
    const pathBounds = nodeBoundsInSvg(edgeState.path);
    const labelBounds = edgeState.labelRect
      ? nodeBoundsInSvg(edgeState.labelRect)
      : null;
    combined = mergeSvgBounds(combined, pathBounds);
    combined = mergeSvgBounds(combined, labelBounds);
  }
  return combined;
}

function liveBounds(sourceId) {
  const node = nodes.get(sourceId);
  const bounds = node ? nodeBoundsInSvg(node) : null;
  if (!bounds) return null;
  return {
    x: bounds.minX,
    y: bounds.minY,
    width: bounds.maxX - bounds.minX,
    height: bounds.maxY - bounds.minY,
  };
}

function addIncidentEdge(sourceId, edgeId) {
  if (!incidentEdges.has(sourceId)) incidentEdges.set(sourceId, new Set());
  incidentEdges.get(sourceId).add(edgeId);
}

const sharedLabelCutout = svg.querySelector(
  "#native-clip-edge-label-protection > path",
);
function refreshSharedLabelCutout() {
  if (!(sharedLabelCutout instanceof SVGPathElement)) return;
  const frame = svg.viewBox.baseVal;
  const left = frame.x, top = frame.y;
  const right = left + frame.width, bottom = top + frame.height;
  if (![left, top, right, bottom].every(Number.isFinite) ||
      !(right > left && bottom > top)) return;

  // Use the actual transformed label rectangles, not their initial source
  // positions: moving a node changes both routes and label positions.
  const boxes = [];
  for (const { labelRect } of edges.values()) {
    if (!(labelRect instanceof SVGRectElement)) continue;
    let bounds;
    try { bounds = nodeBoundsInSvg(labelRect); }
    catch (_) { return; }
    if (!bounds || ![bounds.minX, bounds.minY, bounds.maxX, bounds.maxY]
        .every(Number.isFinite)) return;
    const rect = [
      Math.max(left, bounds.minX - 2), Math.max(top, bounds.minY - 2),
      Math.min(right, bounds.maxX + 2), Math.min(bottom, bounds.maxY + 2),
    ];
    if (rect[2] > rect[0] && rect[3] > rect[1]) boxes.push(rect);
  }

  // The SVG clip uses even-odd holes. Overlapping label holes must be
  // merged before painting, otherwise their intersection becomes visible.
  boxes.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2] || a[3] - b[3]);
  const merged = [];
  for (let box of boxes) {
    let index = 0;
    while (index < merged.length) {
      const peer = merged[index];
      if (box[0] < peer[2] && box[2] > peer[0] &&
          box[1] < peer[3] && box[3] > peer[1]) {
        box = [
          Math.min(box[0], peer[0]), Math.min(box[1], peer[1]),
          Math.max(box[2], peer[2]), Math.max(box[3], peer[3]),
        ];
        merged.splice(index, 1);
        index = 0;
      } else index += 1;
    }
    merged.push(box);
  }
  const fmt = n => n.toFixed(1);
  const holes = merged.map(([x0, y0, x1, y1]) =>
    `M ${fmt(x0)} ${fmt(y0)} H ${fmt(x1)} V ${fmt(y1)} H ${fmt(x0)} Z`
  ).join(" ");
  const geometry = `M ${fmt(left)} ${fmt(top)} H ${fmt(right)} ` +
    `V ${fmt(bottom)} H ${fmt(left)} Z ${holes}`;
  if (sharedLabelCutout.getAttribute("d") !== geometry)
    sharedLabelCutout.setAttribute("d", geometry);
}

function placeLiveLabel(edgeState, x, y) {
  const transform = "translate(" +
    (x - edgeState.baseLabelX) + " " + (y - edgeState.baseLabelY) + ")";
  for (const element of edgeState.labelElements) element.setAttribute("transform", transform);
  // SVG clipPath geometry already follows the transformed label's user space.
  // Translating the clip rectangle too crops the moved text a second time.
}
function resetEdgeLabel(edgeState) {
  edgeState.naturalLabelX = edgeState.baseLabelX;
  edgeState.naturalLabelY = edgeState.baseLabelY;
  for (const element of edgeState.labelElements) element.removeAttribute("transform");
  edgeState.clipRect?.removeAttribute("transform");
}
function nodeModelsAtLiveCoordinates() {
  return sourceModel.nodes.map(node => {
    const delta = nodeOffset(overrides, String(node.id), documentOffsetBudget);
    const base = canvasBaseGeometry(node);
    return {
      id: String(node.id), type: String(node.type),
      x: Math.round(base.x + delta.x), y: Math.round(base.y + delta.y),
      width: base.width, height: base.height,
    };
  });
}
function placeLiveEdgeConflict(edgeState, conflict) {
  edgeState.element.removeAttribute("data-routing-pending");
  if (conflict) {
    edgeState.element.dataset.routingConflict = "true";
    edgeState.path.setAttribute("stroke", "#c2410c");
    edgeState.path.setAttribute("stroke-dasharray", "6 4");
  } else {
    edgeState.element.removeAttribute("data-routing-conflict");
    edgeState.path.setAttribute("stroke", edgeState.originalStroke);
    if (edgeState.originalDash) {
      edgeState.path.setAttribute("stroke-dasharray", edgeState.originalDash);
    } else edgeState.path.removeAttribute("stroke-dasharray");
  }
}
function refreshProcessLocalSelfLoops() {
  if (documentMode || svg.dataset.intent !== "process") return;
  const loops = [...edges.values()].filter(edge => edge.route === "process-local-self-loop");
  const mixed = [...edges.values()].filter(edge => edge.route === "process-mixed-card-safe");
  if (!loops.length) return;
  const frame = svg.viewBox.baseVal;
  const cards = [...nodes.keys()].map(id => [id, liveBounds(id)]).filter(([, b]) => b);
  const rect = (x, y, w, h) => [x, y, x + w, y + h];
  const labelBox = (x, y, w, h) => rect(x - w / 2, y - h / 2, w, h);
  const intersects = (a, b, pad = 2) => a[0] < b[2] + pad && a[2] > b[0] - pad &&
    a[1] < b[3] + pad && a[3] > b[1] - pad;
  // Exact line/rectangle clipping, also used for sampled nonlocal curves.
  const hits = (a, b, box, pad = 0) => {
    let lo = 0, hi = 1;
    for (let axis = 0; axis < 2; axis++) {
      const d = b[axis] - a[axis];
      const min = box[axis] - pad, max = box[axis + 2] + pad;
      if (Math.abs(d) < 1e-9) {
        if (a[axis] <= min || a[axis] >= max) return false;
      } else {
        const p = (min - a[axis]) / d, q = (max - a[axis]) / d;
        lo = Math.max(lo, Math.min(p, q)); hi = Math.min(hi, Math.max(p, q));
        if (hi <= lo) return false;
      }
    }
    return hi > lo;
  };
  const segments = points => points.slice(1).map((p, i) => [points[i], p]);
  const pathHits = (points, box, pad = 0) => segments(points).some(([a, b]) => hits(a, b, box, pad));
  const sharedStroke = (points, other) => segments(points).some(([a,b]) =>
    segments(other).some(([c,d]) => [0,1].some(axis => {
      const cross = 1-axis;
      return Math.abs(a[cross]-b[cross]) < .01 && Math.abs(c[cross]-d[cross]) < .01 &&
        Math.abs(a[cross]-c[cross]) < .5 &&
        Math.min(Math.max(a[axis],b[axis]),Math.max(c[axis],d[axis])) -
        Math.max(Math.min(a[axis],b[axis]),Math.min(c[axis],d[axis])) > 2;
    }))
  );
  const pathPoints = path => {
    if (!/^[ML0-9.,\s-]+$/.test(path)) return null;
    const parts = [...path.matchAll(/([ML])\s*([^ML]*)/g)];
    if (parts.length < 2 || parts.length > 128 || parts[0][1] !== "M" ||
        parts.slice(1).some(part => part[1] !== "L")) return null;
    const points = parts.map(part => (part[2].match(/-?(?:\d+(?:\.\d*)?|\.\d+)/g) || []).map(Number));
    return points.every(p => p.length === 2 && p.every(Number.isFinite)) ? points : null;
  };
  // Generated routes contain absolute M/L/C commands. Flatten their curves
  // once instead of repeatedly asking the SVG engine for arc-length samples.
  // Each subdivided cubic's control hull stays within the chord tolerance.
  const curveTolerance = .2;
  const flattenCurvePath = path => {
    if (!/^[MLC0-9+.,\s-]+$/.test(path)) return null;
    const chunks = [...path.matchAll(/([MLC])\s*([^MLC]*)/g)];
    if (chunks.length < 2 || chunks.length > 128 || chunks[0][1] !== "M" ||
        chunks.slice(1).some(part => part[1] === "M")) return null;
    const values = chunks.map(part =>
      (part[2].match(/[+-]?(?:\d+(?:\.\d*)?|\.\d+)/g) || []).map(Number));
    if (!values.every((v,i) => v.length === (chunks[i][1] === "C" ? 6 : 2) &&
        v.every(Number.isFinite))) return null;
    const points = [values[0]];
    const mid = (a,b) => [(a[0]+b[0])/2,(a[1]+b[1])/2];
    const deviationSq = (p,a,b) => {
      const dx=b[0]-a[0],dy=b[1]-a[1],d=dx*dx+dy*dy;
      const t=d ? Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) : 0;
      return (p[0]-a[0]-t*dx)**2+(p[1]-a[1]-t*dy)**2;
    };
    const append = p => { if (points.length >= 512) return false; points.push(p); return true; };
    const cubic = (a,b,c,d,depth) => {
      if (Math.max(deviationSq(b,a,d),deviationSq(c,a,d)) <= curveTolerance**2)
        return append(d);
      if (depth >= 10) return false;
      const ab=mid(a,b),bc=mid(b,c),cd=mid(c,d);
      const abc=mid(ab,bc),bcd=mid(bc,cd),centre=mid(abc,bcd);
      return cubic(a,ab,abc,centre,depth+1) && cubic(centre,bcd,cd,d,depth+1);
    };
    for (let i=1;i<chunks.length;i++) {
      const v=values[i];
      if (chunks[i][1] === "L") {
        if (!append(v)) return null;
      } else if (!cubic(points[points.length-1],v.slice(0,2),v.slice(2,4),v.slice(4,6),0)) {
        return null;
      }
    }
    // Keep a useful label-search density on long straight pieces without
    // discarding any vertices of the bounded curve approximation.
    const lengths = points.slice(1).map((p,i) => Math.hypot(p[0]-points[i][0],p[1]-points[i][1]));
    const spacing = Math.max(6,lengths.reduce((a,b)=>a+b,0)/128);
    const dense = [points[0]];
    for (let i=1;i<points.length;i++) {
      const a=points[i-1],b=points[i],n=Math.max(1,Math.ceil(lengths[i-1]/spacing));
      for (let j=1;j<=n;j++) dense.push([a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n]);
    }
    return dense;
  };
  const sampledPath = (edge,path) => {
    const linear=pathPoints(path);
    if (linear) return {points:linear,error:0};
    const flattened=flattenCurvePath(path);
    if (flattened) return {points:flattened,error:curveTolerance};
    // Unrecognized/over-budget geometry retains the previous browser path.
    const old=edge.path.getAttribute("d");
    try {
      edge.path.setAttribute("d",path);
      const length=edge.path.getTotalLength();
      const count=Math.max(2,Math.min(128,Math.ceil(length/6)));
      return {points:Array.from({length:count+1},(_,i)=>{
        const p=edge.path.getPointAtLength(length*i/count);
        return [p.x,p.y];
      }),error:null};
    } catch (_) { return {points:[],error:null}; }
    finally { edge.path.setAttribute("d",old||""); }
  };
  const serialize = points => points.map((p, i) =>
    (i === 0 ? "M " : "L ") + p.map(v => v.toFixed(1)).join(" ")
  ).join(" ");
  const bounds = cards.map(([id,b]) => [id, rect(b.x,b.y,b.width,b.height)]);
  const header = svg.querySelector("#native-clip-purpose rect");
  const headerBottom = header
    ? Number(header.getAttribute("y")) + Number(header.getAttribute("height"))
    : 104;
  const inside = box => box[0] >= frame.x + 8 && box[1] >= Math.max(frame.y + 8, headerBottom) &&
    box[2] <= frame.x + frame.width - 8 && box[3] <= frame.y + frame.height - 8;
  const unchanged = cards.every(([id]) => {
    const off = nodeOffset(overrides, id, documentOffsetBudget);
    return off.x === 0 && off.y === 0;
  });
  const reserved = [];
  for (const peer of edges.values()) {
    if (peer.route === "process-local-self-loop" || peer.route === "process-mixed-card-safe") continue;
    const w = Number(peer.labelRect?.getAttribute("width") || 0);
    const h = Number(peer.labelRect?.getAttribute("height") || 0);
    if (!w || !h) continue;
    const {points}=sampledPath(peer,peer.path.getAttribute("d")||"");
    reserved.push({edge:peer,points,box:labelBox(peer.naturalLabelX,peer.naturalLabelY,w,h)});
  }
  for (const edge of loops) {
    const base = pathPoints(edge.basePath);
    const card = cards.find(([id]) => id === edge.from)?.[1];
    const w = Number(edge.labelRect?.getAttribute("width") || 0);
    const h = Number(edge.labelRect?.getAttribute("height") || 0);
    if (!base || !card || !w || !h) continue;
    if (unchanged) {
      edge.path.setAttribute("d", edge.basePath);
      edge.hitPath.setAttribute("d", edge.basePath);
      resetEdgeLabel(edge);
      placeLiveEdgeConflict(edge, false);
      edge.element.removeAttribute("data-label-conflict");
      continue;
    }
    const offset = nodeOffset(overrides, edge.from, documentOffsetBudget);
    const translated = {points:base.map(([x,y]) => [x+offset.x,y+offset.y]),
      x:edge.baseLabelX+offset.x,y:edge.baseLabelY+offset.y};
    const boxFor = c => labelBox(c.x,c.y,w,h);
    const fits = c => inside(boxFor(c)) && c.points.every(([x,y]) =>
      x >= frame.x && x <= frame.x+frame.width && y >= headerBottom &&
      y <= frame.y+frame.height);
    const clear = c => {
      const box = boxFor(c);
      return fits(c) && !bounds.some(([id,b]) => intersects(box,b) ||
        (id !== edge.from && pathHits(c.points,b,1))) &&
        !reserved.some(peer => intersects(box,peer.box) || pathHits(c.points,peer.box,2) ||
          pathHits(peer.points,box,2) || sharedStroke(c.points,peer.points));
    };
    let chosen = clear(translated) ? translated : null;
    let fallback = fits(translated) ? translated : null;
    if (!chosen) {
      // Use the same local rail geometry as the server. Reorient the complete
      // labelled loop, never drop back to an unrelated unlabelled Bezier.
      outer: for (const extra of [0,12,24,40,64,88,116,148,184]) {
        for (const side of ["bottom","right","top","left"]) {
          const horizontal = side === "top" || side === "bottom";
          const dim = horizontal ? card.width : card.height;
          const across = horizontal ? h : w, along = horizontal ? w : h;
          const origin = horizontal ? card.x : card.y;
          const boundary = side === "bottom" ? card.y+card.height : side === "top" ? card.y :
            side === "right" ? card.x+card.width : card.x;
          const sign = side === "bottom" || side === "right" ? 1 : -1;
          const half = Math.min(dim/2-8,along/2+14+extra/5);
          if (!(half > 0)) continue;
          for (const shift of [0,-24,24,-48,48,-72,72]) {
            const centre = Math.max(half+6,Math.min(dim-half-6,dim/2+shift));
            const rail = boundary+sign*(across/2+8+extra);
            const lo = origin+centre-half, hi = origin+centre+half;
            const candidate = horizontal
              ? {points:[[lo,boundary],[lo,rail],[hi,rail],[hi,boundary]],x:origin+centre,y:rail}
              : {points:[[boundary,lo],[rail,lo],[rail,hi],[boundary,hi]],x:rail,y:origin+centre};
            if (!fallback && fits(candidate)) fallback = candidate;
            if (clear(candidate)) { chosen = candidate; break outer; }
          }
        }
      }
    }
    const geometry = chosen || fallback || translated;
    const path = serialize(geometry.points);
    edge.path.setAttribute("d",path); edge.hitPath.setAttribute("d",path);
    edge.naturalLabelX = geometry.x; edge.naturalLabelY = geometry.y;
    placeLiveLabel(edge,geometry.x,geometry.y);
    placeLiveEdgeConflict(edge,!chosen);
    if (chosen) edge.element.removeAttribute("data-label-conflict");
    else edge.element.dataset.labelConflict = "true";
    reserved.push({edge,points:geometry.points,box:boxFor(geometry)});
  }
  if (!mixed.length) return;
  if (unchanged) {
    for (const edge of mixed) {
      edge.path.setAttribute("d", edge.basePath);
      edge.hitPath.setAttribute("d", edge.basePath);
      resetEdgeLabel(edge);
      placeLiveEdgeConflict(edge, false);
      edge.element.removeAttribute("data-label-conflict");
    }
    return;
  }

  // The server reserves a whole labelled stack before routing its ordinary
  // peers. Use the existing browser smart router with the same live envelope.
  const liveNodes = cards.map(([id,b]) => ({id,type:"node",...b}));
  const nodeById = new Map(liveNodes.map(n => [n.id,n]));
  const stackBoxes = new Map();
  for (const peer of reserved) {
    if (peer.edge?.route !== "process-local-self-loop") continue;
    const card = nodeById.get(peer.edge.from);
    if (!card || !peer.points.length) continue;
    const [x,y] = peer.points[0];
    const sides = [
      ["bottom",Math.abs(y-card.y-card.height)],
      ["top",Math.abs(y-card.y)],
      ["right",Math.abs(x-card.x-card.width)],
      ["left",Math.abs(x-card.x)],
    ].sort((a,b)=>a[1]-b[1]);
    const side = sides[0][0], key = JSON.stringify([card.id,side]);
    const xs = [...peer.points.map(p=>p[0]),peer.box[0],peer.box[2]];
    const ys = [...peer.points.map(p=>p[1]),peer.box[1],peer.box[3]];
    const box = [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
    if (side==="bottom") box[1]=Math.max(box[1],card.y+card.height+.1);
    if (side==="top") box[3]=Math.min(box[3],card.y-.1);
    if (side==="right") box[0]=Math.max(box[0],card.x+card.width+.1);
    if (side==="left") box[2]=Math.min(box[2],card.x-.1);
    const old = stackBoxes.get(key);
    stackBoxes.set(key,old ? [Math.min(old[0],box[0]),Math.min(old[1],box[1]),
      Math.max(old[2],box[2]),Math.max(old[3],box[3])] : box);
  }
  const headers = [...svg.querySelectorAll('[data-source-kind="group"] > rect')].map(r =>
    rect(Number(r.getAttribute("x")),Number(r.getAttribute("y")),
      Number(r.getAttribute("width")),44));
  headers.push([frame.x,frame.y,frame.x+frame.width,headerBottom]);
  const stackObstacles = [...stackBoxes.values()];
  const addObstacle = (box,id) => {
    if (box[2]>box[0] && box[3]>box[1]) liveNodes.push({
      id,type:"node",x:box[0],y:box[1],width:box[2]-box[0],height:box[3]-box[1],
    });
  };
  [...stackObstacles,...headers].forEach((box,i)=>addObstacle(box,"__process_obstacle_"+i));
  for (const peer of reserved) {
    if (peer.edge?.route !== "process-local-self-loop")
      addObstacle(peer.box,"__process_label_"+peer.edge?.id);
  }
  const distanceSq = (points,x,y) => {
    let best=Infinity;
    for (const [a,b] of segments(points)) {
      const dx=b[0]-a[0],dy=b[1]-a[1],d=dx*dx+dy*dy;
      const t=d ? Math.min(1,Math.max(0,((x-a[0])*dx+(y-a[1])*dy)/d)) : 0;
      best=Math.min(best,(x-a[0]-t*dx)**2+(y-a[1]-t*dy)**2);
    }
    return best;
  };
  const prior=[];
  for (const edge of mixed) {
    const source=nodeById.get(edge.from), target=nodeById.get(edge.to);
    if (!source || !target) continue;
    const w=Number(edge.labelRect?.getAttribute("width")||0);
    const h=Number(edge.labelRect?.getAttribute("height")||0);
    const chooseLabel=(path,sample,preferred) => {
      const {points,error}=sample;
      // Use the previous two-unit card inset, enlarged by the approximation
      // error so a curve cannot hide behind its chord.
      const cardHit = error === null ? !knowledgePathAvoidsCards(edge,path) :
        bounds.some(([,b])=>pathHits(points,b,error-2));
      if (points.length < 2 || !points.some((p,i)=>i>0 &&
          (p[0]!==points[0][0] || p[1]!==points[0][1])) || cardHit ||
          points.some(([x,y])=>x<frame.x+8||y<headerBottom||
            x>frame.x+frame.width-8||y>frame.y+frame.height-8) ||
          [...stackObstacles,...headers].some(b=>pathHits(points,b))) return null;
      if (reserved.some(peer=>{
        const cx=(peer.box[0]+peer.box[2])/2,cy=(peer.box[1]+peer.box[3])/2;
        return pathHits(points,peer.box,2)||sharedStroke(points,peer.points)||
          distanceSq(points,cx,cy)<=distanceSq(peer.points,cx,cy);
      })) return null;
      const candidates=[preferred];
      for (const [a,b] of segments(points)) {
        for (const t of [.25,.5,.75]) candidates.push([
          a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])]);
      }
      candidates.sort((a,b)=>
        Math.abs(a[0]-preferred[0])+Math.abs(a[1]-preferred[1])-
        Math.abs(b[0]-preferred[0])-Math.abs(b[1]-preferred[1]));
      for (const [x,y] of candidates) {
        const box=labelBox(x,y,w,h),own=distanceSq(points,x,y);
        if (own>1 || !inside(box) || bounds.some(([,b])=>intersects(box,b)) ||
            headers.some(b=>intersects(box,b)) ||
            reserved.some(peer=>intersects(box,peer.box)||pathHits(peer.points,box,2)||
              distanceSq(peer.points,x,y)<=own)) continue;
        return {path,points,x,y,box};
      }
      return null;
    };
    const fromOffset=nodeOffset(overrides,edge.from,documentOffsetBudget);
    const toOffset=nodeOffset(overrides,edge.to,documentOffsetBudget);
    const anchored=nudgedCertifiedKnowledgePath(edge,fromOffset,toOffset);
    const anchoredLabel=anchored ? nudgedKnowledgeLabel(edge,anchored) : null;
    let plan=anchored && anchoredLabel ? chooseLabel(
      anchored,sampledPath(edge,anchored),[anchoredLabel.x,anchoredLabel.y]) : null;
    if (!plan) {
      const sides=["left","right","top","bottom"];
      const ports=[[null,null],...sides.flatMap(a=>sides.map(b=>[a,b]))];
      for (const [fromSide,toSide] of ports) {
        const candidate=smartEdgeGeometry(source,target,liveNodes,{
          fromSide,toSide,priorRoutes:prior.slice(-12),
        });
        if (!candidate?.collisionFree) continue;
        plan=chooseLabel(candidate.path,sampledPath(edge,candidate.path),
          [candidate.labelX,candidate.labelY]);
        if (plan) break;
      }
    }
    if (plan) {
      edge.path.setAttribute("d",plan.path);
      edge.hitPath.setAttribute("d",plan.path);
      edge.naturalLabelX=plan.x;edge.naturalLabelY=plan.y;
      placeLiveLabel(edge,plan.x,plan.y);
      placeLiveEdgeConflict(edge,false);
      edge.element.removeAttribute("data-label-conflict");
      reserved.push({edge,points:plan.points,box:plan.box});
      addObstacle(plan.box,"__process_mixed_label_"+prior.length);
      prior.push({from:edge.from,to:edge.to,points:plan.points});
    } else {
      // An exhausted local search must not masquerade as a certified route.
      const fallback=liveEdgeGeometry(source,target,{
        selfLoop:edge.from===edge.to,kind:edge.kind,lane:edge.lane,
        canvasWidth:frame.width,canvasHeight:frame.height,
      });
      edge.path.setAttribute("d",fallback.path);
      edge.hitPath.setAttribute("d",fallback.path);
      edge.naturalLabelX=fallback.labelX;edge.naturalLabelY=fallback.labelY;
      placeLiveLabel(edge,fallback.labelX,fallback.labelY);
      placeLiveEdgeConflict(edge,true);
      edge.element.dataset.labelConflict="true";
    }
  }
}

// The adaptive graph uses fixed label waypoints and one shared clip. Never
// silently move labels off their own route or publish a partial replan.
function refreshAdaptiveRoutes() {
  const frame = svg.viewBox.baseVal;
  const headerBottom = Number(svg.dataset.adaptiveHeaderBottom || 112);
  const cards = [...nodes.keys()].map(id => {
    const b = liveBounds(id);
    return b && {id, type: "text", x: b.x, y: b.y, width: b.width, height: b.height};
  });
  if (cards.some(card => !card)) return false;
  const byId = new Map(cards.map(card => [card.id, card]));
  const labels = new Map([...edges].map(([id, edge]) => [id, {
    id: "label:" + id, type: "text",
    x: Number(edge.labelRect.getAttribute("x")),
    y: Number(edge.labelRect.getAttribute("y")),
    width: Number(edge.labelRect.getAttribute("width")),
    height: Number(edge.labelRect.getAttribute("height")),
  }]));
  const headers = [...svg.querySelectorAll('[data-source-kind="group"] > rect')].map((r,i) => ({
    id: "header:" + i, type: "text", x: Number(r.getAttribute("x")),
    y: Number(r.getAttribute("y")), width: Number(r.getAttribute("width")),
    height: Number(r.parentNode.dataset.adaptiveHeaderHeight || 44),
  }));
  if (headerBottom > 112) headers.push({
    id: "header:root", type: "text", x:frame.x, y:frame.y,
    width:frame.width, height:headerBottom,
  });
  const overlap = (a,b,pad=0) => a.x < b.x+b.width+pad && a.x+a.width+pad > b.x &&
    a.y < b.y+b.height+pad && a.y+a.height+pad > b.y;
  const moved = new Set(cards.filter(card => {
    const off = nodeOffset(overrides, card.id, documentOffsetBudget);
    return off.x !== 0 || off.y !== 0;
  }).map(card => card.id));
  const blockers = [...cards, ...labels.values(), ...headers];
  if (moved.size && cards.some(card => moved.has(card.id) &&
      (card.x < frame.x || card.y < frame.y+headerBottom ||
       card.x+card.width > frame.x+frame.width || card.y+card.height > frame.y+frame.height ||
       blockers.some(other => other.id !== card.id && overlap(card,other,12))))) return false;
  const planned = new Map(), prior = [];
  for (const [id, edge] of edges) {
    const source = byId.get(edge.from), target = byId.get(edge.to), label = labels.get(id);
    if (!source || !target || !label) return false;
    const points = edge.baseRoutePoints || [];
    const affected = moved.has(edge.from) || moved.has(edge.to) || (
      moved.size && (!points.length || cards.some(card => moved.has(card.id) &&
        overlap(card, {
          x: Math.min(...points.map(p=>p[0])), y: Math.min(...points.map(p=>p[1])),
          width: Math.max(...points.map(p=>p[0]))-Math.min(...points.map(p=>p[0])),
          height: Math.max(...points.map(p=>p[1]))-Math.min(...points.map(p=>p[1])),
        }, 12))));
    let path = edge.basePath, routePoints = points;
    if (affected) {
      const d = edge.element.dataset;
      const first = smartEdgeGeometry(source,label,blockers,{
        toSide:d.adaptiveEntry, lane:Number(d.adaptiveSourceLane),
        maxLane:Number(d.adaptiveSourceMax), _useRailReservation:false,
        priorRoutes:prior.slice(-12),
      });
      if (!first?.collisionFree) return false;
      const second = smartEdgeGeometry(label,target,blockers,{
        fromSide:d.adaptiveExit, lane:Number(d.adaptiveTargetLane),
        maxLane:Number(d.adaptiveTargetMax), _useRailReservation:false,
        priorRoutes:[...prior.slice(-11),{from:edge.from,to:label.id,points:first.points}],
      });
      if (!second?.collisionFree) return false;
      routePoints = [...first.points,...second.points];
      if (routePoints.some(([x,y])=>x<frame.x||y<frame.y+headerBottom||
          x>frame.x+frame.width||y>frame.y+frame.height)) return false;
      path = first.path + " L " + second.points[0].map(n=>n.toFixed(1)).join(" ") +
        " " + second.path.trim().split(/\s+/).slice(3).join(" ");
    }
    planned.set(id,{path,routePoints});
    prior.push({from:edge.from,to:edge.to,points:routePoints});
  }
  for (const [id, plan] of planned) {
    const edge = edges.get(id);
    edge.path.setAttribute("d",plan.path);
    edge.hitPath.setAttribute("d",plan.path);
    edge.routePoints = plan.routePoints;
    resetEdgeLabel(edge);
    placeLiveEdgeConflict(edge,false);
  }
  refreshSharedLabelCutout();
  return true;
}

function relocateLiveEdgeLabels() {
  // Large explicit-geometry documents keep inexpensive natural label positions.
  // Never run the all-pairs collision solver on the simplified quality tier.
  if (basicCanvasQuality) return;
  // Other native representation kinds keep their existing routing contract.
  if (!documentMode && !knowledgeMapOverview) {
    refreshProcessLocalSelfLoops();
    refreshSharedLabelCutout();
    return;
  }
  // Native representation cards also move while their unrelated relation
  // labels remain at earlier source coordinates. Use the same collision
  // solver as editable documents, with the real transformed SVG card bounds.
  const padding = documentMode ? 8 : 2;
  const frame = !documentMode ? svg.viewBox.baseVal : null;
  const blockers = documentMode
    ? nodeModelsAtLiveCoordinates()
      .filter(node => node.type !== "group")
      .map(node => [node.x, node.y, node.x + node.width, node.y + node.height])
    : [...nodes.keys()]
      .map(sourceId => liveBounds(sourceId))
      .filter(Boolean)
      .map(box => [box.x, box.y, box.x + box.width, box.y + box.height]);
  const reserved = [];
  for (const edgeState of edges.values()) {
    const box = edgeState.labelRect;
    const halfW = Number(box?.getAttribute("width") || 0) / 2;
    const halfH = Number(box?.getAttribute("height") || 0) / 2;
    if (!halfW || !halfH) continue;
    const x0 = edgeState.naturalLabelX ?? edgeState.baseLabelX;
    const y0 = edgeState.naturalLabelY ?? edgeState.baseLabelY;
    const occupied = [...blockers, ...reserved];
    const intersects = (x, y) => (
      // A knowledge-map canvas cannot expand on node drag. Keep the entire
      // relocated label inside its existing viewBox, not merely off a card.
      (frame && (
        x - halfW < frame.x + padding ||
        x + halfW > frame.x + frame.width - padding ||
        y - halfH < frame.y + padding ||
        y + halfH > frame.y + frame.height - padding
      )) ||
      occupied.some(b =>
        x - halfW < b[2] + padding && x + halfW > b[0] - padding &&
        y - halfH < b[3] + padding && y + halfH > b[1] - padding
      )
    );
    let x = x0, y = y0;
    if (intersects(x, y)) {
      const candidates = [];
      for (const [left, top, right, bottom] of occupied) {
        candidates.push([x0, top - padding - halfH], [x0, bottom + padding + halfH],
                        [left - padding - halfW, y0], [right + padding + halfW, y0]);
      }
      for (const step of [16,32,48,64,96,128,192,256,384,512]) {
        candidates.push([x0,y0-step], [x0,y0+step], [x0-step,y0], [x0+step,y0]);
      }
      if (occupied.length) {
        candidates.push(
          [x0, Math.min(...occupied.map(b => b[1])) - padding - halfH],
          [x0, Math.max(...occupied.map(b => b[3])) + padding + halfH],
          [Math.min(...occupied.map(b => b[0])) - padding - halfW, y0],
          [Math.max(...occupied.map(b => b[2])) + padding + halfW, y0]
        );
      }
      candidates.sort((a, b) => {
        const da = (a[0]-x0)**2 + (a[1]-y0)**2;
        const db = (b[0]-x0)**2 + (b[1]-y0)**2;
        return da - db || Number(a[0] !== x0) - Number(b[0] !== x0);
      });
      for (const candidate of candidates) {
        if (!intersects(candidate[0], candidate[1])) {
          x = candidate[0]; y = candidate[1]; break;
        }
      }
    }
    if (intersects(x, y)) edgeState.element.dataset.labelConflict = "true";
    else edgeState.element.removeAttribute("data-label-conflict");
    placeLiveLabel(edgeState, x, y);
    reserved.push([x - halfW, y - halfH, x + halfW, y + halfH]);
  }
  // Every moved representation label changes a cutout hole. Refresh only
  // after the final locations are settled, never before collision resolution.
  if (!documentMode) refreshSharedLabelCutout();
}

function previouslyRoutedEdges(edgeId) {
  const prior = [];
  for (const [id, edge] of edges) {
    if (id === edgeId) break;
    if (edge.route !== "canvas-smart" || !Array.isArray(edge.routePoints)) continue;
    prior.push({ from: edge.from, to: edge.to, points: edge.routePoints });
  }
  // Match the server's bounded routing context for dense documents.
  return prior.slice(edges.size > 64 ? -4 : -12);
}

/**
 * Re-anchor the server's already collision-checked knowledge-map path.
 * A small local layout nudge must not replace its free lanes with the generic
 * Bézier fallback (which can run straight through unrelated node cards).
 */
function nudgedCertifiedKnowledgePath(edge, fromOffset, toOffset) {
  const maxNudge = Math.max(
    Math.abs(fromOffset.x), Math.abs(fromOffset.y),
    Math.abs(toOffset.x), Math.abs(toOffset.y),
  );
  if (maxNudge > 48 || !/^[MLC0-9+.,\s-]+$/.test(edge.basePath)) return null;
  const chunks = [...edge.basePath.matchAll(/([MLC])\s*([^MLC]*)/g)];
  if (chunks.length < 2 || chunks.length > 18 || chunks[0][1] !== "M") return null;
  const segments = chunks.map(match => ({
    command: match[1],
    coordinates: (match[2].match(/-?(?:\d+(?:\.\d*)?|\.\d+)/g) || []).map(Number),
  }));
  if (!segments.every(part =>
    part.coordinates.length === (part.command === "C" ? 6 : 2) &&
    part.coordinates.every(Number.isFinite))) return null;
  const first = segments[0];
  const following = segments[1];
  const last = segments[segments.length - 1];
  first.coordinates[0] += fromOffset.x;
  first.coordinates[1] += fromOffset.y;
  // Keep the short source/target stubs attached to their original ports.
  const originalStart = chunks[0][2].match(/-?(?:\d+(?:\.\d*)?|\.\d+)/g).map(Number);
  if (following.command === "C") {
    following.coordinates[0] += fromOffset.x;
    following.coordinates[1] += fromOffset.y;
  } else if (
    segments.length > 2 && following.command === "L" &&
    Math.hypot(
      following.coordinates[0] - originalStart[0],
      following.coordinates[1] - originalStart[1],
    ) <= 80
  ) {
    following.coordinates[0] += fromOffset.x;
    following.coordinates[1] += fromOffset.y;
  }
  if (last.command === "C") {
    last.coordinates[2] += toOffset.x;
    last.coordinates[3] += toOffset.y;
    last.coordinates[4] += toOffset.x;
    last.coordinates[5] += toOffset.y;
  } else {
    const final = last.coordinates.slice();
    last.coordinates[0] += toOffset.x;
    last.coordinates[1] += toOffset.y;
    const preceding = segments[segments.length - 2];
    if (
      segments.length > 3 && preceding.command === "L" &&
      Math.hypot(
        final[0] - preceding.coordinates[0],
        final[1] - preceding.coordinates[1],
      ) <= 80
    ) {
      preceding.coordinates[0] += toOffset.x;
      preceding.coordinates[1] += toOffset.y;
    }
  }
  return segments.map(part =>
    part.command + " " + part.coordinates.map(value => value.toFixed(1)).join(" ")
  ).join(" ");
}


function nudgedKnowledgeLabel(edge, candidate) {
  if (!edge.basePath.includes("C")) {
    // Follow the actual label-bearing straight segment: it may move as a
    // whole, while the long central gutter of another route stays fixed.
    const points = path => {
      const parts = [...path.matchAll(/([ML])\s*([^MLC]*)/g)];
      if (parts.length < 2 || parts[0][1] !== "M") return null;
      const values = parts.map(part =>
        (part[2].match(/-?(?:\d+(?:\.\d*)?|\.\d+)/g) || []).map(Number)
      );
      return values.every(pair => pair.length === 2 && pair.every(Number.isFinite))
        ? values : null;
    };
    const before = points(edge.basePath);
    const after = points(candidate);
    if (!before || !after || before.length !== after.length) return null;
    let closest = null;
    for (let i = 1; i < before.length; i += 1) {
      const [ax, ay] = before[i - 1];
      const [bx, by] = before[i];
      const dx = bx - ax, dy = by - ay;
      const squared = dx * dx + dy * dy;
      if (!(squared > 0)) continue;
      const fraction = Math.max(0, Math.min(1,
        ((edge.baseLabelX - ax) * dx + (edge.baseLabelY - ay) * dy) / squared
      ));
      const px = ax + fraction * dx, py = ay + fraction * dy;
      const distance = (edge.baseLabelX - px) ** 2 + (edge.baseLabelY - py) ** 2;
      if (closest && distance >= closest.distance) continue;
      const [cx, cy] = after[i - 1];
      const [ex, ey] = after[i];
      closest = {
        distance,
        x: edge.baseLabelX + cx + fraction * (ex - cx) - px,
        y: edge.baseLabelY + cy + fraction * (ey - cy) - py,
      };
    }
    return closest && Number.isFinite(closest.x) && Number.isFinite(closest.y)
      ? { x: closest.x, y: closest.y } : null;
  }
  const original = edge.path.getAttribute("d") || "";
  try {
    edge.path.setAttribute("d", edge.basePath);
    const baseLength = edge.path.getTotalLength();
    if (!(baseLength > 0)) return null;
    const baseMid = edge.path.getPointAtLength(baseLength / 2);
    edge.path.setAttribute("d", candidate);
    const movedLength = edge.path.getTotalLength();
    if (!(movedLength > 0)) return null;
    const movedMid = edge.path.getPointAtLength(movedLength / 2);
    const x = edge.baseLabelX + movedMid.x - baseMid.x;
    const y = edge.baseLabelY + movedMid.y - baseMid.y;
    return Number.isFinite(x) && Number.isFinite(y) ? { x, y } : null;
  } catch (_) {
    return null;
  } finally {
    edge.path.setAttribute("d", original);
  }
}

function knowledgePathAvoidsCards(edge, candidate) {
  // Certify the stroke, not its provisional label center. Every live label
  // is independently moved away from cards in relocateLiveEdgeLabels().

  const source = edge.path.getAttribute("d") || "";
  edge.path.setAttribute("d", candidate);
  try {
    const length = edge.path.getTotalLength();
    if (!Number.isFinite(length) || length <= 0) return false;
    const bounds = edge.path.getBBox();
    const foreign = [];
    for (const [id] of nodes) {
      const card = liveBounds(id);
      if (!card) return false;
      const r = {
        minX: card.x + 2, maxX: card.x + card.width - 2,
        minY: card.y + 2, maxY: card.y + card.height - 2,
      };
      // The first/last exact endpoint may touch its own card boundary.
      // No other part of a route may travel through either endpoint card.
      if (bounds.x < r.maxX && bounds.x + bounds.width > r.minX
        && bounds.y < r.maxY && bounds.y + bounds.height > r.minY) {
        foreign.push(r);
      }
    }
    if (!foreign.length) return true;
    const steps = Math.max(2, Math.min(350, Math.ceil(length / 8)));
    for (let index = 1; index < steps; index += 1) {
      const point = edge.path.getPointAtLength(length * index / steps);
      if (foreign.some(r =>
        point.x > r.minX && point.x < r.maxX &&
        point.y > r.minY && point.y < r.maxY)) return false;
    }
    return true;
  } catch (_) {
    return false;
  } finally {
    edge.path.setAttribute("d", source);
  }
}

function updateEdgeGeometry(edgeId) {
  const edgeState = edges.get(edgeId);
  if (!edgeState) return;
  // The local loop planner owns both its stroke and label after node updates.
  if (!documentMode && ["process-local-self-loop","process-mixed-card-safe"].includes(edgeState.route)) return;
  const fromOffset = nodeOffset(overrides, edgeState.from, documentOffsetBudget);
  const toOffset = nodeOffset(overrides, edgeState.to, documentOffsetBudget);
  if (documentMode && routingMode() === "smart") {
    const allNodes = nodeModelsAtLiveCoordinates();
    const source = allNodes.find(node => node.id === edgeState.from);
    const target = allNodes.find(node => node.id === edgeState.to);
    if (!source || !target) return;
    const pairKey = JSON.stringify([edgeState.from, edgeState.to].sort());
    const result = smartEdgeGeometry(source, target, allNodes, {
      lane: edgeState.lane, fromSide: edgeState.fromSide, toSide: edgeState.toSide,
      maxLane: maxLaneByPair.get(pairKey) || 0,
      priorRoutes: previouslyRoutedEdges(edgeId),
    });
    if (result) {
      edgeState.path.setAttribute("d", result.path);
      edgeState.hitPath.setAttribute("d", result.path);
      edgeState.naturalLabelX = result.labelX;
      edgeState.naturalLabelY = result.labelY;
      const routePoints = result.points;
      edgeState.routePoints = routePoints;
      edgeState.routeBounds = [
        Math.min(...routePoints.map(point => point[0])) - 24,
        Math.min(...routePoints.map(point => point[1])) - 24,
        Math.max(...routePoints.map(point => point[0])) + 24,
        Math.max(...routePoints.map(point => point[1])) + 24,
      ];
      placeLiveEdgeConflict(edgeState, false);
    } else {
      edgeState.routePoints = null;
      const box = svg.viewBox.baseVal;
      const fallback = liveEdgeGeometry(source, target, {
        route: edgeState.from === edgeState.to ? "canvas-self-loop" : "standard",
        selfLoop: edgeState.from === edgeState.to, lane: edgeState.lane,
        fromSide: edgeState.fromSide, toSide: edgeState.toSide,
        canvasWidth: box.width || 1, canvasHeight: box.height || 1,
      });
      edgeState.path.setAttribute("d", fallback.path);
      edgeState.hitPath.setAttribute("d", fallback.path);
      edgeState.naturalLabelX = fallback.labelX;
      edgeState.naturalLabelY = fallback.labelY;
      edgeState.routeBounds = null;
      placeLiveEdgeConflict(edgeState, true);
    }
    return;
  }
  if (
    fromOffset.x === 0 && fromOffset.y === 0 &&
    toOffset.x === 0 && toOffset.y === 0 &&
    // An unrelated node can move onto an otherwise unchanged base route.
    // In a bounded knowledge map, re-certify the path against live cards.
    (!knowledgeMapOverview || edges.size > 40 ||
      knowledgePathAvoidsCards(edgeState, edgeState.basePath))
  ) {
    edgeState.path.setAttribute("d", edgeState.basePath);
    edgeState.hitPath.setAttribute("d", edgeState.basePath);
    resetEdgeLabel(edgeState);
    edgeState.element.dataset.route = edgeState.route;
    if (edgeState.element.dataset.routingPending === "true") {
      placeLiveEdgeConflict(edgeState, false);
    }
    return;
  }
  if (knowledgeMapOverview && edges.size <= 40) {
    const anchored = nudgedCertifiedKnowledgePath(edgeState, fromOffset, toOffset);
    const anchoredLabel = anchored ? nudgedKnowledgeLabel(edgeState, anchored) : null;
    if (
      anchored && anchoredLabel &&
      knowledgePathAvoidsCards(edgeState, anchored)
    ) {
      edgeState.path.setAttribute("d", anchored);
      edgeState.hitPath.setAttribute("d", anchored);
      edgeState.naturalLabelX = anchoredLabel.x;
      edgeState.naturalLabelY = anchoredLabel.y;
      edgeState.routeBounds = null;
      edgeState.routePoints = edgeState.baseRoutePoints;
      if (Math.abs(anchoredLabel.x - edgeState.baseLabelX) > 0.01 ||
          Math.abs(anchoredLabel.y - edgeState.baseLabelY) > 0.01) {
        placeLiveLabel(edgeState, anchoredLabel.x, anchoredLabel.y);
      } else {
        resetEdgeLabel(edgeState);
      }
      placeLiveEdgeConflict(edgeState, false);
      edgeState.element.dataset.route = edgeState.route;
      return;
    }
    // For a large move or a new obstacle use the existing smart router,
    // not an unverified card-piercing cubic.
    const liveNodes = [...nodes.keys()].map(id => {
      const b = liveBounds(id);
      return b ? { id, type: "node", x: b.x, y: b.y,
        width: b.width, height: b.height } : null;
    });
    if (liveNodes.every(Boolean)) {
      const source = liveNodes.find(node => node.id === edgeState.from);
      const target = liveNodes.find(node => node.id === edgeState.to);
      const alternative = source && target
        ? smartEdgeGeometry(source, target, liveNodes, {
            lane: edgeState.lane, fromSide: edgeState.fromSide,
            toSide: edgeState.toSide,
          })
        : null;
      if (alternative?.collisionFree &&
          knowledgePathAvoidsCards(edgeState, alternative.path)) {
        edgeState.path.setAttribute("d", alternative.path);
        edgeState.hitPath.setAttribute("d", alternative.path);
        edgeState.naturalLabelX = alternative.labelX;
        edgeState.naturalLabelY = alternative.labelY;
        edgeState.routeBounds = null;
        edgeState.routePoints = alternative.points;
        placeLiveLabel(edgeState, alternative.labelX, alternative.labelY);
        placeLiveEdgeConflict(edgeState, false);
        edgeState.element.dataset.route = "knowledge-map-live-smart";
        return;
      }
    }
    edgeState.element.dataset.route = "knowledge-map-live-conflict";
  }
  const sourceBounds = liveBounds(edgeState.from);
  const targetBounds = liveBounds(edgeState.to);
  if (!sourceBounds || !targetBounds) return;
  const box = svg.viewBox.baseVal;
  const geometry = liveEdgeGeometry(sourceBounds, targetBounds, {
    route: edgeState.route,
    kind: edgeState.kind,
    lane: edgeState.lane,
    canvasWidth: box.width || svg.width.baseVal.value || 1,
    canvasHeight: box.height || svg.height.baseVal.value || 1,
    selfLoop: edgeState.from === edgeState.to,
    fromSide: edgeState.fromSide,
    toSide: edgeState.toSide,
  });
  edgeState.path.setAttribute("d", geometry.path);
  edgeState.hitPath.setAttribute("d", geometry.path);
  edgeState.naturalLabelX = geometry.labelX;
  edgeState.naturalLabelY = geometry.labelY;
  placeLiveLabel(edgeState, geometry.labelX, geometry.labelY);
  if (edgeState.element.dataset.routingPending === "true") {
    placeLiveEdgeConflict(edgeState, false);
  }
}

function finishPendingStandaloneSmartRoutes() {
  const generation = ++pendingSmartRouteGeneration;
  const pending = [...edges].filter(([_id, edge]) =>
    edge.element.dataset.routingPending === "true").map(([id]) => id);
  if (!pending.length) return;
  let index = 0;
  const rerouteNext = () => {
    if (generation !== pendingSmartRouteGeneration) return;
    if (gesture?.kind === "drag") {
      setTimeout(rerouteNext, 16);
      return;
    }
    // At most one visibility-graph search per task. The browser remains
    // responsive between chunks; failed paths retain explicit conflict state.
    updateEdgeGeometry(pending[index++]);
    if (index < pending.length) {
      setTimeout(rerouteNext, 0);
    } else {
      relocateLiveEdgeLabels();
      expandSmartCanvasToFitRoutes();
      setStatus("Intelligente Kantenführung aktualisiert");
    }
  };
  setStatus("Intelligente Kantenführung wird geprüft");
  setTimeout(rerouteNext, 0);
}
function rollbackSmartDragPreview(drag) {
  if (!drag?.previewOriginals) return false;
  // Restoring cached exact paths is bounded and avoids another visibility
  // search during pointercancel, observation-mode switches and pinch takeover.
  for (const [edgeId, original] of drag.previewOriginals) {
    const edge = edges.get(edgeId);
    if (!edge) continue;
    edge.path.setAttribute("d", original.path);
    edge.hitPath.setAttribute("d", original.hitPath);
    for (const [key, value] of [
      ["stroke", original.stroke], ["stroke-dasharray", original.dash],
    ]) {
      if (value === null) edge.path.removeAttribute(key);
      else edge.path.setAttribute(key, value);
    }
    edge.naturalLabelX = original.labelX;
    edge.naturalLabelY = original.labelY;
    edge.routeBounds = original.routeBounds;
    if (original.conflict) edge.element.dataset.routingConflict = "true";
    else edge.element.removeAttribute("data-routing-conflict");
    edge.element.removeAttribute("data-routing-pending");
  }
  const restored = nodeModelsAtLiveCoordinates()
    .find(node => node.id === drag.sourceId);
  if (restored) lastRouteObstacles.set(drag.sourceId, [
    restored.x - 24, restored.y - 24,
    restored.x + restored.width + 24, restored.y + restored.height + 24,
  ]);
  relocateLiveEdgeLabels();
  return true;
}
function rollbackDragNode(drag) {
  setNodeOffset(drag.sourceId, drag.rollbackOffset.x, drag.rollbackOffset.y);
  if (adaptivePreview) {
    applyAllNodeTransforms();
    return;
  }
  if (!drag.previewOriginals) {
    applyNodeTransform(drag.sourceId);
  } else {
    bulkEdgeUpdate = true;
    try { applyNodeTransform(drag.sourceId); } finally { bulkEdgeUpdate = false; }
    rollbackSmartDragPreview(drag);
  }
  // An uncommitted drag may have expanded the freeform SVG extent. When
  // canceled or taken over by pinch, restore exactly the previous extent so
  // Fit/Reload cannot inherit empty space from a discarded node position.
  if (documentMode && drag.startCanvasExtent) {
    const original = drag.startCanvasExtent;
    const current = svg.viewBox.baseVal;
    if (original.x !== current.x || original.y !== current.y ||
        original.width !== current.width || original.height !== current.height) {
      const dx = original.x - current.x, dy = original.y - current.y;
      svg.setAttribute("viewBox", [
        original.x, original.y, original.width, original.height,
      ].join(" "));
      svg.setAttribute("width", String(original.width));
      svg.setAttribute("height", String(original.height));
      view = { ...view, x: view.x + dx * view.scale, y: view.y + dy * view.scale };
      applyView();
    }
  }
}
function updateIncidentEdges(sourceId) {
  if (adaptivePreview) {
    // Defer the bounded, atomic plan to pointer release. The original
    // routes remain visible as an explicitly pending drag preview.
    if (gesture?.kind === "drag") {
      for (const edge of edges.values()) {
        edge.element.dataset.routingPending = "true";
        edge.path.setAttribute("stroke-dasharray", "4 6");
      }
    } else {
      applyAllNodeTransforms();
    }
    return;
  }
  if (documentMode && routingMode() === "smart") {
    const liveNodes = nodeModelsAtLiveCoordinates();
    const nodeById = new Map(liveNodes.map(node => [node.id, node]));
    const node = nodeById.get(sourceId);
    const next = node ? [
      node.x - 24, node.y - 24,
      node.x + node.width + 24, node.y + node.height + 24,
    ] : null;
    const previous = lastRouteObstacles.get(sourceId);
    if (next) lastRouteObstacles.set(sourceId, next);
    const influence = previous && next ? [
      Math.min(previous[0], next[0]), Math.min(previous[1], next[1]),
      Math.max(previous[2], next[2]), Math.max(previous[3], next[3]),
    ] : null;
    const pendingDrag = gesture?.kind === "drag" && (
      liveNodes.length > MAX_SYNC_SMART_DRAG_NODES ||
      edges.size > MAX_SYNC_SMART_DRAG_EDGES ||
      (incidentEdges.get(sourceId)?.size || 0) > MAX_SYNC_SMART_DRAG_INCIDENT
    );
    // Dense drags never synchronously run 256 expensive visibility searches.
    // They show an explicitly unverified, cheap geometry preview instead.
    // Release publishes the actual document for the certified server render.
    for (const [edgeId, edge] of edges) {
      const rect = edge.routeBounds;
      const affected = edge.from === sourceId || edge.to === sourceId ||
        !rect || !influence || (
          rect[0] < influence[2] && rect[2] > influence[0] &&
          rect[1] < influence[3] && rect[3] > influence[1]
        );
      if (!affected) continue;
      if (!pendingDrag) {
        updateEdgeGeometry(edgeId);
        continue;
      }
      if (!gesture.previewOriginals) gesture.previewOriginals = new Map();
      if (!gesture.previewOriginals.has(edgeId)) gesture.previewOriginals.set(edgeId, {
        path: edge.path.getAttribute("d") || "",
        hitPath: edge.hitPath.getAttribute("d") || "",
        stroke: edge.path.getAttribute("stroke"),
        dash: edge.path.getAttribute("stroke-dasharray"),
        labelX: edge.naturalLabelX,
        labelY: edge.naturalLabelY,
        routeBounds: edge.routeBounds?.slice() || null,
        conflict: edge.element.dataset.routingConflict === "true",
      });
      if (edge.from === sourceId || edge.to === sourceId) {
        const source = nodeById.get(edge.from);
        const target = nodeById.get(edge.to);
        if (source && target) {
          const box = svg.viewBox.baseVal;
          const preview = liveEdgeGeometry(source, target, {
            route: edge.from === edge.to ? "canvas-self-loop" : "standard",
            lane: edge.lane,
            fromSide: edge.fromSide, toSide: edge.toSide,
            selfLoop: edge.from === edge.to,
            canvasWidth: box.width || 1, canvasHeight: box.height || 1,
          });
          edge.path.setAttribute("d", preview.path);
          edge.hitPath.setAttribute("d", preview.path);
          edge.naturalLabelX = preview.labelX;
          edge.naturalLabelY = preview.labelY;
        }
      }
      edge.routeBounds = null;
      edge.element.dataset.routingPending = "true";
      edge.element.removeAttribute("data-routing-conflict");
      edge.path.setAttribute("stroke", edge.originalStroke);
      edge.path.setAttribute("stroke-dasharray", "4 6");
    }
  } else {
    for (const edgeId of incidentEdges.get(sourceId) || []) updateEdgeGeometry(edgeId);
  }
  relocateLiveEdgeLabels();
  if (handleLayer) refreshConnectionHandles();
}

function expandSmartCanvasToFitRoutes({ previewEdges = null } = {}) {
  // Both smart detours and simple Bezier curves can exceed the node extent.
  // During deferred dense drags only measure paths being previewed; all
  // unchanged paths are already contained by the existing viewBox.
  if (!documentMode) return false;
  const old = svg.viewBox.baseVal;
  if (!(old.width > 0) || !(old.height > 0)) return false;
  let minX = old.x, minY = old.y;
  let maxX = old.x + old.width, maxY = old.y + old.height;
  const include = (left, top, right, bottom) => {
    if (![left, top, right, bottom].every(Number.isFinite)) return;
    minX = Math.min(minX, left - 24);
    minY = Math.min(minY, top - 24);
    maxX = Math.max(maxX, right + 24);
    maxY = Math.max(maxY, bottom + 24);
  };
  const smart = routingMode() === "smart";
  for (const [edgeId, edge] of edges) {
    if (previewEdges && !previewEdges.has(edgeId)) continue;
    if (smart && edge.routeBounds) {
      include(...edge.routeBounds);
    } else {
      try {
        const box = edge.path.getBBox();
        include(box.x, box.y, box.x + box.width, box.y + box.height);
      } catch (_) { /* Unknown path geometry leaves the current bounds. */ }
    }
    if (edge.labelRect) {
      try {
        const bounds = nodeBoundsInSvg(edge.labelRect);
        if (bounds) include(bounds.minX, bounds.minY, bounds.maxX, bounds.maxY);
      } catch (_) { /* Unmeasurable labels retain their original box. */ }
    }
  }
  // Grow the SVG extent around moved document nodes as well as its routes and labels.
  // The viewBox represents content, never an editing boundary.
  for (const node of nodes.values()) {
    try {
      const bounds = nodeBoundsInSvg(node);
      if (bounds) include(bounds.minX, bounds.minY, bounds.maxX, bounds.maxY);
    } catch (_) { /* Retain last extent for temporarily unmeasurable nodes. */ }
  }
  const nextX = Math.floor(minX), nextY = Math.floor(minY);
  const newWidth = Math.ceil(maxX) - nextX;
  const newHeight = Math.ceil(maxY) - nextY;
  // Native JSON Canvas accepts node origins from -10m to +10m and up to
  // 1m node dimensions. Its SVG content span can therefore exceed 20m,
  // even though all input coordinates remain valid. Keep a finite bound
  // with enough room for end cards, routed edges and outer labels.
  const maxDocumentSpan = 2 * editingLimits.max_abs_coordinate + 2_000_000;
  if (!(newWidth > 0 && newHeight > 0) ||
      newWidth > maxDocumentSpan || newHeight > maxDocumentSpan) return false;
  if (nextX === old.x && nextY === old.y &&
      newWidth === old.width && newHeight === old.height) return false;
  const dx = nextX - old.x, dy = nextY - old.y;
  svg.setAttribute("viewBox", [nextX, nextY, newWidth, newHeight].join(" "));
  // Preserve one SVG unit per intrinsic pixel and maintain user's pan/zoom.
  svg.setAttribute("width", String(newWidth));
  svg.setAttribute("height", String(newHeight));
  view = {...view, x: view.x + dx * view.scale, y: view.y + dy * view.scale};
  applyView();
  return true;
}

function constrainBoundsOffset(sourceId, bounds, box) {
  let shiftX = 0;
  let shiftY = 0;
  if (bounds.minX < box.x - BOUNDS_EPSILON) shiftX = box.x - bounds.minX;
  else if (bounds.maxX > box.x + box.width + BOUNDS_EPSILON) {
    shiftX = box.x + box.width - bounds.maxX;
  }
  if (bounds.minY < box.y - BOUNDS_EPSILON) shiftY = box.y - bounds.minY;
  else if (bounds.maxY > box.y + box.height + BOUNDS_EPSILON) {
    shiftY = box.y + box.height - bounds.maxY;
  }
  if (Math.abs(shiftX) <= BOUNDS_EPSILON && Math.abs(shiftY) <= BOUNDS_EPSILON) return false;

  const current = nodeOffset(overrides, sourceId, documentOffsetBudget);
  setNodeOffset(sourceId, current.x + shiftX, current.y + shiftY);
  applyNodeTransform(sourceId);
  return true;
}

function constrainNodeToCanvas(sourceId) {
  // Freeform native documents obey model coordinate limits, not SVG extent bounds.
  if (documentMode) return false;
  const node = nodes.get(sourceId);
  if (!node) return false;
  const box = svg.viewBox.baseVal;
  if (!(box.width > 0) || !(box.height > 0)) return false;

  let nodeBounds = nodeBoundsInSvg(node);
  if (!nodeBounds) return false;
  const nodeWidth = nodeBounds.maxX - nodeBounds.minX;
  const nodeHeight = nodeBounds.maxY - nodeBounds.minY;
  if (
    nodeWidth > box.width + BOUNDS_EPSILON ||
    nodeHeight > box.height + BOUNDS_EPSILON
  ) {
    return false;
  }

  let changed = constrainBoundsOffset(sourceId, nodeBounds, box);
  if (adaptivePreview) return changed;
  if (changed) nodeBounds = nodeBoundsInSvg(node) || nodeBounds;

  const incidentBounds = incidentEdgeBoundsInSvg(sourceId);
  const combined = mergeSvgBounds(nodeBounds, incidentBounds);
  if (!combined) return changed;
  const width = combined.maxX - combined.minX;
  const height = combined.maxY - combined.minY;
  if (width > box.width + BOUNDS_EPSILON || height > box.height + BOUNDS_EPSILON) {
    const current = nodeOffset(overrides, sourceId, documentOffsetBudget);
    if (
      Math.abs(current.x) > BOUNDS_EPSILON ||
      Math.abs(current.y) > BOUNDS_EPSILON
    ) {
      setNodeOffset(sourceId, 0, 0);
      applyNodeTransform(sourceId);
      return true;
    }
    return changed;
  }

  return constrainBoundsOffset(sourceId, combined, box) || changed;
}

function constrainAllNodesToCanvas() {
  let changed = false;
  for (const sourceId of nodes.keys()) {
    changed = constrainNodeToCanvas(sourceId) || changed;
  }
  return changed;
}

function setDocumentControlState(
  control,
  enabled,
  enabledTitle,
  disabledTitle,
  visible = enabled,
) {
  if (!(control instanceof HTMLButtonElement)) return;
  control.hidden = !visible;
  control.disabled = !enabled;
  control.title = enabled ? enabledTitle : disabledTitle;
}

function requestedRoutingMode() {
  return sourceModel?.source?.schauwerk?.edgeRouting === "smart" ? "smart" : "simple";
}
function routingMode() {
  return basicCanvasQuality ? "simple" : requestedRoutingMode();
}
function updateRoutingControl() {
  if (!(smartRoutingButton instanceof HTMLButtonElement)) return;
  smartRoutingButton.hidden = !documentEditorHosted;
  const active = requestedRoutingMode() === "smart";
  smartRoutingButton.disabled = observationMode || basicCanvasQuality;
  if (basicCanvasQuality) {
    // This is a quality status, not an effective toggle. Keep the requested
    // mode unchanged until the document returns to the regular tier.
    smartRoutingButton.removeAttribute("aria-pressed");
    smartRoutingButton.textContent = "Kantenführung: vereinfacht";
    smartRoutingButton.title =
      "Großes Dokument · vereinfachte Darstellung; alle Elemente bleiben editierbar. " +
      "Gespeicherte intelligente Kantenführung: " + (active ? "Ein" : "Aus");
    smartRoutingButton.setAttribute("aria-label",
      smartRoutingButton.textContent + ". " + smartRoutingButton.title);
  } else {
    smartRoutingButton.setAttribute("aria-pressed", String(active));
    smartRoutingButton.setAttribute("aria-label",
      active ? "Intelligente Kantenführung ausschalten" : "Intelligente Kantenführung einschalten");
    smartRoutingButton.textContent = "Intelligente Kantenführung: " + (active ? "Ein" : "Aus");
    smartRoutingButton.title = "";
  }
}
function updateDocumentToolbarState() {
  if (!documentEditorHosted) return;
  document.querySelector("#readFocus").hidden = false;
  updateRoutingControl();
  const typography = document.querySelector("#canvasTypography");
  const fontSize = document.querySelector("#canvasFontSize");
  const layoutMode = document.querySelector("#canvasLayoutMode");
  if (typography instanceof HTMLElement) typography.hidden = observationMode;
  if (layoutMode instanceof HTMLSelectElement) {
    layoutMode.disabled = observationMode;
    layoutMode.value = sourceModel?.source?.schauwerk?.layoutMode ?? "auto";
  }
  if (fontSize instanceof HTMLSelectElement) {
    fontSize.disabled = observationMode;
    fontSize.value = String(sourceModel?.source?.schauwerk?.fontSize ?? "auto");
  }
  const hasNode = Boolean(selectedId && nodes.has(selectedId));
  const hasEdge = Boolean(selectedEdgeId && edges.has(selectedEdgeId));
  document.querySelector("#selectionActions").hidden = observationMode || !(hasNode || hasEdge);
  document.querySelector(".viewer-foot").hidden = !(hasNode || hasEdge);
  if (edgePorts instanceof HTMLElement) edgePorts.hidden = !hasEdge || observationMode;
  if (hasEdge) {
    const edgeModel = sourceModel.edges.find(item => String(item.id) === selectedEdgeId);
    if (edgeFromPort instanceof HTMLSelectElement) edgeFromPort.value = edgeModel?.from_side || "";
    if (edgeToPort instanceof HTMLSelectElement) edgeToPort.value = edgeModel?.to_side || "";
    if (edgeFromEnd instanceof HTMLSelectElement) edgeFromEnd.value = edgeModel?.from_end || "none";
    if (edgeToEnd instanceof HTMLSelectElement) edgeToEnd.value = edgeModel?.to_end || "arrow";
    if (edgeKind instanceof HTMLSelectElement) edgeKind.value = edgeModel?.source?.schauwerk?.kind || "flow";
  }
  setDocumentControlState(
    addNodeButton,
    !observationMode,
    "Element hinzufügen",
    "Element hinzufügen",
    !observationMode,
  );
  setDocumentControlState(
    addEdgeButton,
    hasNode,
    "Verbindung vom ausgewählten Element hinzufügen",
    "Zuerst ein Element auswählen",
  );
  setDocumentControlState(
    editTextButton,
    hasNode || hasEdge,
    "Text der Auswahl bearbeiten",
    "Zuerst ein Element oder eine Verbindung auswählen",
  );
  setDocumentControlState(
    reattachSourceButton,
    hasEdge,
    "Anfang der ausgewählten Verbindung ändern",
    "Zuerst eine Verbindung auswählen",
  );
  setDocumentControlState(
    reattachTargetButton,
    hasEdge,
    "Ende der ausgewählten Verbindung ändern",
    "Zuerst eine Verbindung auswählen",
  );
  setDocumentControlState(
    deleteSelectionButton,
    hasNode || hasEdge,
    "Auswahl löschen",
    "Zuerst ein Element oder eine Verbindung auswählen",
  );
  if (observationMode) {
    for (const button of [
      addNodeButton, addEdgeButton, editTextButton,
      reattachSourceButton, reattachTargetButton, deleteSelectionButton,
    ]) {
      if (button instanceof HTMLButtonElement) button.disabled = true;
    }
  }
  refreshConnectionHandles();
}

function updateRelationFocus() {
  if (!documentMode && !adaptivePreview) return;
  const chosenNode = selectedId && nodes.has(selectedId) ? selectedId : null;
  const chosenEdge = selectedEdgeId && edges.has(selectedEdgeId) ? selectedEdgeId : null;
  const active = relationFocusEnabled && Boolean(chosenNode || chosenEdge);
  const highlightedNodes = new Set();
  const highlightedEdges = new Set();
  if (chosenNode) highlightedNodes.add(chosenNode);
  if (chosenEdge) {
    const edge = edges.get(chosenEdge);
    highlightedEdges.add(chosenEdge);
    highlightedNodes.add(edge.from);
    highlightedNodes.add(edge.to);
  }
  if (chosenNode) {
    for (const [edgeId, edge] of edges) {
      if (edge.from === chosenNode || edge.to === chosenNode) {
        highlightedEdges.add(edgeId);
        highlightedNodes.add(edge.from);
        highlightedNodes.add(edge.to);
      }
    }
  }
  svg.classList.toggle("is-relation-focused", active);
  svg.classList.toggle("is-relevance-only", active && relevanceOnlyEnabled);
  // The HTML/SVG preview forbids edge selection. Keep all its labels readable.
  canvas.classList.toggle("is-labels-on-demand", labelsOnDemandEnabled && !hybridPreview?.active);
  for (const [id, node] of nodes) {
    node.classList.toggle("is-muted", active && !highlightedNodes.has(id));
  }
  for (const [id, edge] of edges) {
    edge.element?.classList.toggle("is-muted", active && !highlightedEdges.has(id));
  }
  // The optional HTML/SVG preview renders labels in a separate DOM layer.
  // View-only focus must apply to that layer without changing its source.
  const hybridLayer = canvas.querySelector(".hybrid-layer");
  if (hybridLayer instanceof HTMLElement) {
    hybridLayer.classList.toggle("is-relation-focused", active);
    hybridLayer.classList.toggle("is-relevance-only", active && relevanceOnlyEnabled);
    for (const item of hybridLayer.querySelectorAll(".hybrid-node[data-source-id]")) {
      item.classList.toggle("is-muted", active && !highlightedNodes.has(item.dataset.sourceId));
    }
    for (const item of hybridLayer.querySelectorAll(".hybrid-edge-label[data-source-id]")) {
      item.classList.toggle("is-muted", active && !highlightedEdges.has(item.dataset.sourceId));
    }
  }
  if (focusRelationsButton instanceof HTMLButtonElement) {
    focusRelationsButton.setAttribute("aria-pressed", String(relationFocusEnabled));
    focusRelationsButton.textContent = "Beziehungsfokus: " + (relationFocusEnabled ? "Ein" : "Aus");
  }
  if (onlyRelevantButton instanceof HTMLButtonElement) {
    onlyRelevantButton.setAttribute("aria-pressed", String(relevanceOnlyEnabled));
    onlyRelevantButton.textContent = "Nur relevante Beziehungen: " + (relevanceOnlyEnabled ? "Ein" : "Aus");
  }
  if (labelsOnDemandButton instanceof HTMLButtonElement) {
    labelsOnDemandButton.setAttribute("aria-pressed", String(labelsOnDemandEnabled));
    labelsOnDemandButton.textContent = "Beschriftungen bei Bedarf: " + (labelsOnDemandEnabled ? "Ein" : "Aus");
  }
  if (fitButton instanceof HTMLButtonElement) {
    fitButton.title = active && relevanceOnlyEnabled
      ? "Sichtbare Beziehungen einpassen"
      : "Gesamtes Schaubild einpassen";
  }
}
function navigateToNode(sourceId, { minimumScale = 0.9, reading = false } = {}) {
  const node = nodes.get(sourceId);
  let bounds;
  try { bounds = node && nodeBoundsInSvg(node); }
  catch (_) { return false; }
  if (!bounds) return false;
  syncEmbeddedHostOverlays();
  const padding = embeddedNativeViewer
    ? embeddedViewportFitPadding() : standaloneViewportFitPadding();
  const usableWidth = Math.max(1, viewport.clientWidth - padding.left - padding.right);
  const usableHeight = Math.max(1, viewport.clientHeight - padding.top - padding.bottom);
  const width = Math.max(1, bounds.maxX - bounds.minX);
  const height = Math.max(1, bounds.maxY - bounds.minY);
  const fitted = Math.max(Number.MIN_VALUE, Math.min(
    MAX_SCALE, Math.max(view.scale, minimumScale),
    usableWidth / (width + 24), usableHeight / (height + 24),
  ));
  const fontSizes = reading ? [...node.querySelectorAll("text")]
    .map(t => Number(t.getAttribute("font-size"))).filter(n => Number.isFinite(n) && n > 0) : [];
  const readableScale = fontSizes.length ? 14 / Math.min(...fontSizes) : 0;
  const scale = reading ? Math.min(MAX_SCALE, Math.max(fitted, readableScale)) : fitted;
  // A wide card can exceed the viewport at readable scale. Show its start
  // instead of shrinking below the reading target; pan remains available.
  const centerX = bounds.minX + (reading ? Math.min(width / 2, Math.max(1, usableWidth / 2 - 12) / scale) : width / 2) - svg.viewBox.baseVal.x;
  const centerY = bounds.minY + (reading ? Math.min(height / 2, Math.max(1, usableHeight / 2 - 12) / scale) : height / 2) - svg.viewBox.baseVal.y;
  view = {
    x: padding.left + usableWidth / 2 - centerX * scale,
    y: padding.top + usableHeight / 2 - centerY * scale,
    scale,
  };
  fitScaleFloor = Math.min(fitScaleFloor, scale);
  autoFitActive = false;
  applyView();
  return true;
}

// Only the compact representation overview gets direct detail navigation.
// Fitting a tall column *as a whole* would leave its text tiny: fit its
// width, then reveal the beginning of the region so more cards are reachable
// with the existing pan and pinch gestures. No node or source is relocated.
function navigateToGroup(sourceId) {
  if (!knowledgeMapOverview && !documentEditorHosted) return false;
  const group = [...svg.querySelectorAll('[data-source-kind="group"]')]
    .find(candidate => candidate.dataset.sourceId === sourceId);
  let bounds;
  try { bounds = group && nodeBoundsInSvg(group); }
  catch (_) { return false; }
  if (!bounds || ![bounds.minX, bounds.minY, bounds.maxX, bounds.maxY]
      .every(Number.isFinite)) return false;
  syncEmbeddedHostOverlays();
  const padding = embeddedNativeViewer
    ? embeddedViewportFitPadding() : standaloneViewportFitPadding();
  const usableWidth = Math.max(1, viewport.clientWidth - padding.left - padding.right);
  const usableHeight = Math.max(1, viewport.clientHeight - padding.top - padding.bottom);
  const width = Math.max(1, bounds.maxX - bounds.minX);
  const height = Math.max(1, bounds.maxY - bounds.minY);
  const scale = Math.max(Number.MIN_VALUE, Math.min(
    MAX_SCALE, Math.max(view.scale, Math.min(READABLE_DETAIL_SCALE, usableWidth / (width + 24))),
  ));
  const centerX = (bounds.minX + bounds.maxX) / 2 - svg.viewBox.baseVal.x;
  const centerY = (
    bounds.minY + Math.min(height / 2, Math.max(1, usableHeight / 2 - 12) / scale)
    - svg.viewBox.baseVal.y
  );
  view = {
    x: padding.left + usableWidth / 2 - centerX * scale,
    y: padding.top + usableHeight / 2 - centerY * scale,
    scale,
  };
  fitScaleFloor = Math.min(fitScaleFloor, scale);
  autoFitActive = false;
  applyView();
  return true;
}

function compactOverviewTap(pointerType) {
  return (knowledgeMapOverview || (documentEditorHosted && observationMode)) &&
    (pointerType === "touch" || pointerType === "pen" || pointerType === "mouse") &&
    view.scale < COMPACT_OVERVIEW_SCALE;
}

function focusOverviewTarget({ nodeId = null, groupId = null } = {}) {
  if (!knowledgeMapOverview && !documentEditorHosted) return false;
  const success = nodeId
    ? navigateToNode(nodeId, { minimumScale: READABLE_DETAIL_SCALE, reading: documentEditorHosted })
    : groupId ? navigateToGroup(groupId) : false;
  if (success) setStatus(nodeId ? "Element vergrößert" : "Bereich vergrößert");
  return success;
}
// The view/search dropdown floats above the SVG and is not viewport padding.
// When it covers a selected match, dismiss only the dropdown; never move the
// user's world point or change zoom, selection, source or local draft.
function revealSelectedNodeBehindSearchMenu() {
  if (!(navigationControls instanceof HTMLDetailsElement) ||
      !navigationControls.open || !selectedId) return;
  const node = nodes.get(selectedId);
  const menu = navigationControls.querySelector(".view-mode-menu");
  if (!(node instanceof Element) || !(menu instanceof HTMLElement)) return;
  const target = node.getBoundingClientRect();
  const overlay = menu.getBoundingClientRect();
  if (Math.min(target.right, overlay.right) - Math.max(target.left, overlay.left) > 1 &&
      Math.min(target.bottom, overlay.bottom) - Math.max(target.top, overlay.top) > 1) {
    navigationControls.open = false;
  }
}

function matchingSearchNodes() {
  const query = nodeSearch instanceof HTMLInputElement
    ? nodeSearch.value.trim().toLocaleLowerCase("de") : "";
  if (!query) return [];
  return [...nodes.keys()].filter(sourceId => {
    const node = nodes.get(sourceId);
    const label = node?.querySelector("title")?.textContent || "";
    const model = sourceModel.nodes.find(item => String(item.id) === sourceId);
    return [sourceId, label, model?.label, model?.summary, model?.text, model?.source?.text]
      .some(value => String(value || "").toLocaleLowerCase("de").includes(query));
  });
}
function updateSearchStatus() {
  if (!(nodeSearchStatus instanceof HTMLOutputElement)) return;
  if (!(nodeSearch instanceof HTMLInputElement) || !nodeSearch.value.trim()) {
    nodeSearchStatus.textContent = "Suchbegriff eingeben";
    return;
  }
  const count = matchingSearchNodes().length;
  nodeSearchStatus.textContent = count ? count + " Treffer · Weiter für nächsten" : "Kein Treffer";
}
function findNextNode() {
  const matches = matchingSearchNodes();
  if (!matches.length) {
    updateSearchStatus();
    return;
  }
  const nextId = matches[(matches.indexOf(selectedId) + 1) % matches.length];
  if (!navigateToNode(nextId)) {
    nodeSearchStatus.textContent = "Element momentan nicht erreichbar";
    return;
  }
  selectNode(nextId);
  revealSelectedNodeBehindSearchMenu();
  nodeSearchStatus.textContent = (matches.indexOf(nextId) + 1) + " von " + matches.length + " Treffern";
}
function selectEdge(edgeId) {
  if (selectedEdgeId && edges.has(selectedEdgeId)) {
    edges.get(selectedEdgeId).element?.classList.remove("is-selected");
    edges.get(selectedEdgeId).element?.setAttribute("aria-selected", "false");
  }
  selectedEdgeId = edgeId && edges.has(edgeId) ? edgeId : null;
  if (selectedEdgeId) {
    selectedId = null;
    for (const node of nodes.values()) {
      node.classList.remove("is-selected");
      node.setAttribute("aria-selected", "false");
    }
    const edgeState = edges.get(selectedEdgeId);
    edgeState.element?.classList.add("is-selected");
    edgeState.element?.setAttribute("aria-selected", "true");
    const label = edgeState.element?.querySelector("title")?.textContent?.trim() || selectedEdgeId;
    selectionStatus.textContent = `Verbindung: ${label || selectedEdgeId}`;
  }
  updateRelationFocus();
  updateDocumentToolbarState();
}

function selectNode(sourceId, { focus = false } = {}) {
  if (selectedId && nodes.has(selectedId)) {
    const previous = nodes.get(selectedId);
    previous.classList.remove("is-selected");
    previous.setAttribute("aria-selected", "false");
  }
  if (selectedEdgeId && edges.has(selectedEdgeId)) {
    edges.get(selectedEdgeId).element?.classList.remove("is-selected");
    edges.get(selectedEdgeId).element?.setAttribute("aria-selected", "false");
  }
  selectedEdgeId = null;
  selectedId = sourceId && nodes.has(sourceId) ? sourceId : null;
  if (!selectedId) {
    selectionStatus.textContent = "Keine Auswahl";
    updateRelationFocus();
    updateDocumentToolbarState();
    return;
  }
  const node = nodes.get(selectedId);
  node.classList.add("is-selected");
  node.setAttribute("aria-selected", "true");
  const label = node.querySelector("title")?.textContent?.trim() || selectedId;
  selectionStatus.textContent = `Element: ${label}`;
  updateRelationFocus();
  updateDocumentToolbarState();
  if (focus) node.focus({ preventScroll: true });
}

function edgeFromTarget(target) {
  if (!(target instanceof Element)) return null;
  const candidate = target.closest('[data-source-kind="edge"]');
  return candidate instanceof SVGGElement && svg.contains(candidate) ? candidate : null;
}

function createHandleElement(name, x, y, label) {
  const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
  circle.setAttribute("cx", String(x));
  circle.setAttribute("cy", String(y));
  circle.setAttribute("r", String(Math.max(5, 11 / view.scale)));
  circle.classList.add("native-connection-handle");
  circle.setAttribute("data-connection-handle", name);
  circle.setAttribute("pointer-events", "all");
  circle.setAttribute("role", "button");
  circle.setAttribute("aria-label", label);
  circle.setAttribute("aria-hidden", "true"); // Keyboard alternatives are in Bearbeiten.
  circle.setAttribute("tabindex", "-1");
  return circle;
}
function refreshConnectionHandles() {
  if (!documentEditorHosted) return;
  if (!handleLayer) {
    handleLayer = document.createElementNS("http://www.w3.org/2000/svg", "g");
    handleLayer.setAttribute("data-connection-handles", "true");
    svg.appendChild(handleLayer);
  }
  if (gesture?.kind === "connection") return;
  handleLayer.replaceChildren();
  if (observationMode) return;
  if (selectedEdgeId && edges.has(selectedEdgeId)) {
    const edgeState = edges.get(selectedEdgeId);
    const line = edgeState.path;
    try {
      const total = line.getTotalLength();
      for (const [endpoint, at] of [["from", 0], ["to", total]]) {
        const point = line.getPointAtLength(at);
        const circle = createHandleElement(
          endpoint, point.x, point.y,
          endpoint === "from" ? "Verbindungsanfang ziehen" : "Verbindungsziel ziehen"
        );
        circle.dataset.edgeId = selectedEdgeId;
        handleLayer.appendChild(circle);
      }
    } catch (_) { /* Malformed paths remain selectable through the toolbar. */ }
  } else if (selectedId && nodes.has(selectedId)) {
    const current = nodeModelsAtLiveCoordinates().find(node => node.id === selectedId);
    if (!current) return;
    const circle = createHandleElement(
      "create", current.x + current.width, current.y + current.height / 2,
      "Neue Verbindung von diesem Element ziehen"
    );
    circle.classList.add("native-connection-create");
    circle.dataset.sourceId = selectedId;
    handleLayer.appendChild(circle);
  }
}
function diagramPointAt(clientX, clientY) {
  const matrix = svg.getScreenCTM();
  if (!matrix) return null;
  try {
    const point = svg.createSVGPoint();
    point.x = clientX;
    point.y = clientY;
    return point.matrixTransform(matrix.inverse());
  } catch (_) { return null; }
}
function nodeAtClientPoint(clientX, clientY) {
  for (const item of document.elementsFromPoint(clientX, clientY)) {
    const node = nodeFromTarget(item);
    if (node) return node.dataset.sourceId || null;
  }
  return null;
}
function clearConnectionPreview() {
  connectionPreview?.remove();
  connectionPreview = null;
}
function beginConnectionGesture(handle, event) {
  if (!documentEditorHosted || observationMode) return false;
  const endpoint = handle.dataset.connectionHandle;
  const edgeId = handle.dataset.edgeId || null;
  const sourceId = handle.dataset.sourceId || null;
  if (!(
    (endpoint === "create" && sourceId && nodes.has(sourceId)) ||
    ((endpoint === "from" || endpoint === "to") && edgeId && edges.has(edgeId))
  )) return false;
  const x = Number(handle.getAttribute("cx"));
  const y = Number(handle.getAttribute("cy"));
  if (!Number.isFinite(x) || !Number.isFinite(y)) return false;
  if (edgeId) selectEdge(edgeId);
  gesture = {
    kind: "connection", pointerId: event.pointerId,
    endpoint, edgeId, sourceId, x, y,
    startX: event.clientX, startY: event.clientY, moved: false,
  };
  setStatus(endpoint === "create"
    ? "Neue Verbindung zum Zielknoten ziehen"
    : "Verbindungsende auf einen anderen Knoten ziehen");
  return true;
}
function moveConnectionGesture(event) {
  if (!gesture || gesture.kind !== "connection" || observationMode) return;
  const dx = event.clientX - gesture.startX;
  const dy = event.clientY - gesture.startY;
  if (!gesture.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) return;
  gesture.moved = true;
  const point = diagramPointAt(event.clientX, event.clientY);
  if (!point || !handleLayer) return;
  if (!connectionPreview) {
    connectionPreview = document.createElementNS("http://www.w3.org/2000/svg", "path");
    connectionPreview.classList.add("native-connection-preview");
    handleLayer.insertBefore(connectionPreview, handleLayer.firstChild);
  }
  const midX = (gesture.x + point.x) / 2;
  const midY = (gesture.y + point.y) / 2 - 22 / view.scale;
  connectionPreview.setAttribute("d",
    "M " + gesture.x + " " + gesture.y + " Q " + midX + " " + midY +
    " " + point.x + " " + point.y);
  const hovered = nodeAtClientPoint(event.clientX, event.clientY);
  connectionPreview.setAttribute("stroke", hovered ? "#15803d" : "#635bff");
}
function finishConnectionGesture(ended, event) {
  clearConnectionPreview();
  const destination = (
    event.type === "pointerup" && ended.moved
    ? nodeAtClientPoint(event.clientX, event.clientY) : null
  );
  gesture = null;
  if (!destination || observationMode || !documentEditorHosted) {
    refreshConnectionHandles();
    if (ended.moved) setStatus("Verbindung nicht geändert");
    return;
  }
  const snapshot = documentSnapshot();
  if (!snapshot) { refreshConnectionHandles(); return; }
  if (ended.endpoint === "create") {
    if (!documentMutationWithinProductLimits(snapshot, { addEdges: 1 })) {
      refreshConnectionHandles();
      return;
    }
    const id = uniqueId("edge_", [...snapshot.nodes, ...snapshot.edges]);
    snapshot.edges.push({
      id, from: ended.sourceId, to: destination, label: "",
      from_side: null, to_side: null, from_end: "none", to_end: "arrow",
      source: {},
    });
  } else {
    const edge = snapshot.edges.find(item => String(item.id) === ended.edgeId);
    if (!edge || edge[ended.endpoint] === destination) {
      refreshConnectionHandles();
      return;
    }
    edge[ended.endpoint] = destination;
    edge.source = cloneJson(edge.source || {});
    edge.source[ended.endpoint === "from" ? "fromNode" : "toNode"] = destination;
  }
  pointerMovedNode = true;
  rebuildDocument(snapshot);
}
function localPoint(event) {
  const rect = viewport.getBoundingClientRect();
  return { x: event.clientX - rect.left, y: event.clientY - rect.top };
}

function contentSize() {
  const box = svg.viewBox.baseVal;
  return { width: box.width || svg.width.baseVal.value || 1, height: box.height || svg.height.baseVal.value || 1 };
}

// "Einpassen" respects the *visible* direct neighborhood, not the hidden
// full graph. A focus-toggle itself never pans or zooms the user's view.
function relevantFitBounds() {
  if (!documentMode || !relationFocusEnabled || !relevanceOnlyEnabled ||
      !(selectedId && nodes.has(selectedId)) &&
      !(selectedEdgeId && edges.has(selectedEdgeId))) return null;
  let combined = null;
  const include = element => {
    if (!element) return;
    let bounds;
    try { bounds = nodeBoundsInSvg(element); }
    catch (_) { return; }
    if (!bounds || ![bounds.minX, bounds.minY, bounds.maxX, bounds.maxY]
        .every(Number.isFinite)) return;
    combined = mergeSvgBounds(combined, bounds);
  };
  for (const node of nodes.values()) {
    if (!node.classList.contains("is-muted")) include(node);
  }
  // A visible connection can extend beyond both endpoints (self-loops,
  // smart-routed detours and labels). Fit the actual rendered SVG geometry.
  for (const edge of edges.values()) {
    if (edge.element?.classList.contains("is-muted")) continue;
    include(edge.path);
    include(edge.labelRect);
  }
  if (!combined || !(combined.maxX > combined.minX && combined.maxY > combined.minY))
    return null;
  return {
    x: combined.minX, y: combined.minY,
    width: combined.maxX - combined.minX,
    height: combined.maxY - combined.minY,
  };
}

function fit({ announce = true } = {}) {
  syncEmbeddedHostOverlays();
  const focused = relevantFitBounds();
  // Status text can wrap and grow the overlay bar (notably on CI/mobile).
  // Measure fit insets only after the final status is in layout.
  if (announce) setStatus("Ansicht angepasst");
  const content = focused || contentSize();
  const fitPadding = embeddedNativeViewer
    ? embeddedViewportFitPadding()
    : standaloneViewportFitPadding();
  view = fitView(
    content.width,
    content.height,
    viewport.clientWidth,
    viewport.clientHeight,
    fitPadding,
  );
  if (focused) {
    // fitView assumes a zero-origin rectangle; account for the SVG viewBox
    // offset without editing the nodes, source, routes or saved layout.
    const box = svg.viewBox.baseVal;
    view = {
      ...view,
      x: view.x - (focused.x - box.x) * view.scale,
      y: view.y - (focused.y - box.y) * view.scale,
    };
  }
  fitScaleFloor = Math.min(MIN_SCALE, view.scale);
  autoFitActive = true;
  applyView();
}

function releasePointerAutoFitIfIdle() {
  if (activePointers.size || gesture) return;
  if (pointerAutoFitBefore && !pointerChangedView && !pointerMovedNode) {
    autoFitActive = true;
    if (pointerFitPending) fit({ announce: false });
  }
  pointerAutoFitBefore = null;
  pointerChangedView = false;
  pointerMovedNode = false;
  pointerFitPending = false;
}

function fitAfterLayoutChange() {
  syncEmbeddedHostOverlays();
  const width = viewport.clientWidth;
  const height = viewport.clientHeight;
  const previous = previousViewportSize;
  previousViewportSize = { width, height };
  if (autoFitActive) {
    fit({ announce: false });
  } else if (activePointers.size && pointerAutoFitBefore) {
    pointerFitPending = true;
  } else if (!activePointers.size && !gesture &&
             previous.width > 0 && previous.height > 0 &&
             width > 0 && height > 0 &&
             (width !== previous.width || height !== previous.height)) {
    // The selected node found by "Finden" used to fall outside the right
    // edge when a 810px view became 390px wide. Re-center the SAME world
    // point, without changing zoom, selection, or the native document.
    view = {
      ...view,
      x: view.x + (width - previous.width) / 2,
      y: view.y + (height - previous.height) / 2,
    };
    applyView();
  }
  revealSelectedNodeBehindSearchMenu();
}

function zoomBy(factor, anchor = null) {
  const point = anchor || { x: viewport.clientWidth / 2, y: viewport.clientHeight / 2 };
  const next = zoomAt(view, view.scale * factor, point, fitScaleFloor);
  if (factor < 1 && next.scale >= view.scale) return;
  if (activePointers.size) pointerChangedView = true;
  autoFitActive = false;
  view = next;
  applyView();
}

// Undo/Redo and native edits replace the embedded iframe after a successful
// server render. Carry the user-controlled view or a keyboard relation
// target across that exact replacement, never into a different document.
const MANUAL_VIEW_HANDOFF_KEY = "__schauwerkNativeManualViewHandoffV1";
window.addEventListener("pagehide", () => {
  if (!documentEditorHosted || (autoFitActive && !keyboardRebuildFocusId)) return;
  try {
    const oldFrame = window.frameElement;
    const host = window.parent;
    // A failed edit may also leave an inert frame. Leaving the workspace
    // clears its active marker before removing the frame; do not hand that
    // abandoned view to another document.
    if (!oldFrame?.inert || !host.document.body.classList.contains("workspace-active") ||
        host.document.querySelector("#nativeRetryButton")?.hidden === false ||
        host.document.querySelector("#editorFrame") !== oldFrame) return;
    const manualView = !autoFitActive && [view.x, view.y, view.scale].every(Number.isFinite)
      && view.scale > 0 ? { x: view.x, y: view.y, scale: view.scale } : null;
    if (!manualView && !keyboardRebuildFocusId) return;
    host[MANUAL_VIEW_HANDOFF_KEY] = {
      oldFrame,
      view: manualView,
      focusNodeId: keyboardRebuildFocusId,
      expiresAt: Date.now() + 45000,
    };
  } catch (_) { /* A foreign embed cannot transfer view-only state. */ }
});

function restoreManualViewAfterNativeFrameReplacement() {
  if (!embeddedNativeViewer) return;
  try {
    const host = window.parent;
    const pending = host[MANUAL_VIEW_HANDOFF_KEY];
    if (!pending) return;
    delete host[MANUAL_VIEW_HANDOFF_KEY];
    const frame = window.frameElement;
    if (!documentEditorHosted || !frame ||
        host.document.querySelector("#editorFrame") !== frame ||
        pending.oldFrame === frame || pending.oldFrame?.isConnected ||
        !pending.oldFrame?.inert || Date.now() > pending.expiresAt) return;
    const saved = pending.view;
    if ([saved?.x, saved?.y, saved?.scale].every(Number.isFinite) &&
        saved.scale > 0 && saved.scale <= MAX_SCALE) {
      view = { x: saved.x, y: saved.y, scale: saved.scale };
      autoFitActive = false;
      applyView();
    }
    if (typeof pending.focusNodeId === "string") restoreRebuildFocus(pending.focusNodeId);
  } catch (_) { /* Standalone or cross-origin viewers retain default fit. */ }
}

// A replacement frame starts inert and unfocused, and browsers may ignore
// focus() from an unfocused subframe. If the direct handoff does not take,
// the startup sync asks the host to return focus to this frame; the node is
// focused once the frame receives it. Pointer input or a short timeout drops
// the request so a later click into the frame is never redirected.
const REBUILD_FOCUS_REQUEST_MS = 3000;
function restoreRebuildFocus(nodeId) {
  const node = nodes.get(nodeId);
  if (!node) return;
  node.focus({ preventScroll: true });
  if (document.activeElement === node) return;
  rebuildFocusRequestId = nodeId;
  const drop = () => {
    rebuildFocusRequestId = null;
    window.removeEventListener("focus", complete);
    window.removeEventListener("pointerdown", drop, true);
  };
  const complete = () => {
    const pendingId = rebuildFocusRequestId;
    drop();
    if (pendingId) nodes.get(pendingId)?.focus({ preventScroll: true });
  };
  window.addEventListener("focus", complete);
  window.addEventListener("pointerdown", drop, true);
  setTimeout(drop, REBUILD_FOCUS_REQUEST_MS);
}

// Node activation completes the same pending relation operation regardless
// of whether the user uses a pointer or a keyboard.
function completePendingEdgeTarget(sourceId, finishActivation = () => {}, keyboard = false) {
  if (!documentEditorHosted || observationMode || !nodes.has(sourceId) ||
      (!edgeCreateSource && !edgeReattach)) return false;
  const createSource = edgeCreateSource;
  const reattach = edgeReattach;
  const snapshot = documentSnapshot();
  edgeCreateSource = null;
  edgeReattach = null;
  let changed = false;
  if (snapshot && reattach) {
    const edge = snapshot.edges.find(item => String(item.id) === reattach.edgeId);
    if (edge && edge[reattach.endpoint] !== sourceId) {
      edge[reattach.endpoint] = sourceId;
      edge.source = cloneJson(edge.source || {});
      edge.source[reattach.endpoint === "from" ? "fromNode" : "toNode"] = sourceId;
      changed = true;
    } else {
      setStatus("Verbindung unverändert");
    }
  } else if (snapshot && createSource &&
      documentMutationWithinProductLimits(snapshot, { addEdges: 1 })) {
    const id = uniqueId("edge_", [...snapshot.nodes, ...snapshot.edges]);
    snapshot.edges.push({
      id, from: createSource, to: sourceId, label: "",
      from_side: null, to_side: null, from_end: "none", to_end: "arrow",
      source: {},
    });
    changed = true;
  }
  finishActivation();
  if (changed) rebuildDocument(snapshot, { keyboardFocusId: keyboard ? sourceId : null });
  return true;
}

function nodeFromTarget(target) {
  if (!(target instanceof Element)) return null;
  const candidate = target.closest('[data-source-kind="node"]');
  return candidate instanceof SVGGElement && svg.contains(candidate) ? candidate : null;
}

function startPinchIfPossible() {
  const pointers = [...activePointers.values()];
  if (pointers.length !== 2) return false;
  const [first, second] = pointers;
  const dx = second.x - first.x;
  const dy = second.y - first.y;
  const distance = Math.hypot(dx, dy);
  if (distance < 1) return false;
  if (gesture?.kind === "connection") clearConnectionPreview();
  if (gesture?.kind === "drag") {
    if (gesture.moved) {
      rollbackDragNode(gesture);
      pointerMovedNode = false;
      setStatus("Verschieben abgebrochen");
    }
    nodes.get(gesture.sourceId)?.classList.remove("is-dragging");
  }
  const midpoint = { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 };
  const diagramPoint = { x: (midpoint.x - view.x) / view.scale, y: (midpoint.y - view.y) / view.scale };
  gesture = {
    kind: "pinch",
    startDistance: distance,
    startScale: view.scale,
    startMidpoint: midpoint,
    diagramPoint,
    moved: false,
  };
  viewport.classList.add("is-panning");
  return true;
}

function updatePinch() {
  if (gesture?.kind !== "pinch") return;
  const pointers = [...activePointers.values()];
  if (pointers.length !== 2) return;
  const [first, second] = pointers;
  const distance = Math.hypot(second.x - first.x, second.y - first.y);
  const midpoint = { x: (first.x + second.x) / 2, y: (first.y + second.y) / 2 };
  if (!gesture.moved
      && Math.abs(distance - gesture.startDistance) < DRAG_THRESHOLD_PX
      && Math.hypot(
        midpoint.x - gesture.startMidpoint.x,
        midpoint.y - gesture.startMidpoint.y,
      ) < DRAG_THRESHOLD_PX) return;
  gesture.moved = true;
  const scale = interactionScale(
    gesture.startScale,
    gesture.startScale * (distance / gesture.startDistance),
    fitScaleFloor,
  );
  const nextView = {
    x: midpoint.x - gesture.diagramPoint.x * scale,
    y: midpoint.y - gesture.diagramPoint.y * scale,
    scale,
  };
  if (nextView.x !== view.x || nextView.y !== view.y || nextView.scale !== view.scale) {
    pointerChangedView = true;
  }
  autoFitActive = false;
  view = nextView;
  applyView();
}

for (const node of svg.querySelectorAll('[data-source-kind="node"]')) {
  const sourceId = node.dataset.sourceId;
  if (!sourceId || nodes.has(sourceId)) continue;
  nodes.set(sourceId, node);
  baseTransforms.set(sourceId, node.getAttribute("transform") || "");
  node.setAttribute("tabindex", "0");
  node.setAttribute("role", "button");
  node.setAttribute("aria-selected", "false");
  node.addEventListener("keydown", (event) => {
    if (observationMode) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      if (event.repeat || event.isComposing) return;
      if (completePendingEdgeTarget(sourceId, undefined, true)) return;
      selectNode(sourceId);
      if (knowledgeMapOverview && view.scale < COMPACT_OVERVIEW_SCALE)
        focusOverviewTarget({ nodeId: sourceId });
    }
  });
}
if (knowledgeMapOverview) {
  for (const group of svg.querySelectorAll('[data-source-kind="group"]')) {
    if (!(group instanceof SVGGElement)) continue;
    group.setAttribute("role", "button");
    group.setAttribute("tabindex", "0");
    group.setAttribute("aria-label",
      "Bereich vergrößern: " + (group.querySelector("title")?.textContent || group.dataset.sourceId));
    group.addEventListener("keydown", event => {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      focusOverviewTarget({ groupId: group.dataset.sourceId });
    });
  }
}

const edgeById = new Map(
  sourceModel.edges
    .filter((edge) => edge && typeof edge.id === "string")
    .map((edge) => [edge.id, edge]),
);
const laneStep = svg.dataset.intent === "process" ? 14 : 8;
const laneRank = new Map(
  [...edgeById.keys()].sort().map((edgeId, index) => [edgeId, ((index % 5) - 2) * laneStep]),
);
for (const edgeGroup of svg.querySelectorAll('[data-source-kind="edge"]')) {
  if (!(edgeGroup instanceof SVGGElement)) continue;
  const edgeId = edgeGroup.dataset.sourceId;
  const model = edgeId ? edgeById.get(edgeId) : null;
  const path = [...edgeGroup.children].find((child) => child instanceof SVGPathElement);
  const labelRect = [...edgeGroup.children].find((child) => child instanceof SVGRectElement);
  if (!edgeId || !model || !(path instanceof SVGPathElement) || !(labelRect instanceof SVGRectElement)) continue;
  const baseLabelX = Number(labelRect.getAttribute("x")) + Number(labelRect.getAttribute("width")) / 2;
  const baseLabelY = Number(labelRect.getAttribute("y")) + Number(labelRect.getAttribute("height")) / 2;
  if (!Number.isFinite(baseLabelX) || !Number.isFinite(baseLabelY)) continue;
  const labelElements = [...edgeGroup.children].filter(
    (child) => child instanceof SVGRectElement || child instanceof SVGTextElement,
  );
  const clipRect = edgeGroup.querySelector("clipPath > rect");
  // Viewer-only hit target: SVG/PDF output stays byte-identical.
  // Keep the enlarged target on the actual curve during live node drags.
  const hitPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
  hitPath.classList.add("native-edge-hit");
  hitPath.setAttribute("d", path.getAttribute("d") || "");
  hitPath.setAttribute("fill", "none");
  hitPath.setAttribute("stroke", "transparent");
  hitPath.setAttribute("stroke-width", String(EDGE_HIT_TARGET_SCREEN_PX / view.scale));
  hitPath.setAttribute("pointer-events", "stroke");
  hitPath.setAttribute("aria-hidden", "true");
  edgeGroup.insertBefore(hitPath, labelRect);
  edgeGroup.setAttribute("tabindex", "0");
  edgeGroup.setAttribute("role", "button");
  edgeGroup.setAttribute("aria-label", `Verbindung: ${String(model.label || edgeId)}`);
  edgeGroup.setAttribute("aria-selected", "false");
  edgeGroup.addEventListener("keydown", (event) => {
    if (observationMode) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      selectEdge(edgeId);
    }
  });
  // Seed the exact certified source routes; do not synchronously replan
  // every edge on initial load merely to obtain crossing context.
  const serializedRoutePoints = edgeGroup.dataset.routePoints || "";
  const parsedRoutePoints = serializedRoutePoints &&
    serializedRoutePoints.length < 8192
    ? serializedRoutePoints.split(";").map(pair => pair.split(",").map(Number))
    : [];
  const baseRoutePoints = parsedRoutePoints.length >= 2 &&
    parsedRoutePoints.every(point =>
      point.length === 2 && point.every(Number.isFinite))
    ? parsedRoutePoints : null;
  edges.set(edgeId, {
    baseRoutePoints, routePoints: baseRoutePoints,
    element: edgeGroup,
    from: String(model.from),
    to: String(model.to),
    kind: edgeGroup.dataset.kind || String(model.kind || "flow"),
    route: edgeGroup.dataset.route || "standard",
    lane: Number.isFinite(Number(edgeGroup.dataset.lane))
      ? Number(edgeGroup.dataset.lane)
      : (laneRank.get(edgeId) || 0),
    fromSide: model.from_side || null,
    toSide: model.to_side || null,
    path,
    hitPath,
    basePath: path.getAttribute("d") || "",
    baseLabelX,
    baseLabelY,
    naturalLabelX: baseLabelX,
    naturalLabelY: baseLabelY,
    originalStroke: edgeGroup.dataset.canonicalStroke || path.getAttribute("stroke") || "#64748b",
    originalDash: edgeGroup.dataset.canonicalDash ??
      (path.getAttribute("stroke-dasharray") || ""),
    labelElements,
    labelRect,
    clipRect: clipRect instanceof SVGRectElement ? clipRect : null,
  });
  addIncidentEdge(String(model.from), edgeId);
  addIncidentEdge(String(model.to), edgeId);
}
for (const edge of edges.values()) {
  const key = JSON.stringify([edge.from, edge.to].sort());
  maxLaneByPair.set(key, Math.max(
    maxLaneByPair.get(key) || 0, Math.abs(edge.lane)
  ));
}
applyAllNodeTransforms();

// View-only mode is session-local: it never edits source, layout overrides or drafts.
// Cancel any in-progress edit before allowing an event on the diagram to pan instead.
function setObservationMode(enabled) {
  observationMode = Boolean(enabled);
  clearConnectionPreview();
  if (gesture?.kind === "drag") {
    rollbackDragNode(gesture);
    nodes.get(gesture.sourceId)?.classList.remove("is-dragging");
  }
  for (const pointerId of activePointers.keys()) {
    try { viewport.releasePointerCapture(pointerId); } catch (_) { /* Pointer already released. */ }
  }
  activePointers.clear();
  gesture = null;
  viewport.classList.remove("is-panning");
  viewport.classList.toggle("is-observing", observationMode);
  pointerAutoFitBefore = null;
  pointerChangedView = false;
  pointerMovedNode = false;
  pointerFitPending = false;
  edgeCreateSource = null;
  edgeReattach = null;
  textEditTarget = null;
  if (textDialog instanceof HTMLDialogElement && textDialog.open) textDialog.close();
  selectNode(null);
  if (editControls instanceof HTMLDetailsElement) {
    editControls.open = false;
    editControls.hidden = observationMode || !documentEditorHosted;
  }
  if (resetLayout instanceof HTMLButtonElement) resetLayout.disabled = observationMode;
  if (observationButton instanceof HTMLButtonElement) {
    observationButton.setAttribute("aria-pressed", String(observationMode));
    observationButton.setAttribute(
      "aria-label",
      documentEditorHosted
        ? (observationMode ? "Lesen – zum Bearbeiten wechseln" : "Bearbeiten – zum Lesen wechseln")
        : (observationMode ? "Bearbeitungsmodus einschalten" : "Beobachtungsmodus einschalten"),
    );
    observationButton.textContent = documentEditorHosted
      ? (observationMode ? "Lesen ⇄" : "Bearbeiten ⇄")
      : (observationMode ? "Bearbeiten" : "Beobachten");
    observationButton.title = observationMode
      ? "Bearbeitung und Verschieben wieder erlauben"
      : "Schaubild nur betrachten, ohne Elemente zu verändern";
  }
  if (interactionHint) {
    interactionHint.textContent = observationMode
      ? "Beobachten · Scrollen · Wischen · Zoomen"
      : documentEditorHosted
        ? "Verschieben · Zoomen · Text · Elemente & Verbindungen"
        : "Verschieben · Zoomen · Auswählen";
  }
  updateDocumentToolbarState();
  setStatus(observationMode ? "Beobachtungsmodus · keine Änderungen" : "Bearbeitung wieder aktiv");
  if (documentEditorHosted && window.parent !== window) {
    window.parent.postMessage(
      { event: "native-observation-mode", enabled: observationMode },
      window.location.origin,
    );
  }
}
// Opt-in, read-only HTML/SVG preview. Native SVG stays the default; the preview
// reuses view-only mode as its mutation lock and restores the previous mode.
const hybridPreview = documentMode && hybridPreviewSupported(sourceModel)
  ? createHybridPreview({
    canvas, svg, viewport, nodes, edges,
    getModel: () => sourceModel,
    boundsInSvg: nodeBoundsInSvg,
  })
  : null;
let observationBeforeHybrid = false;
function setHybridPreview(enabled) {
  if (!hybridPreview || hybridPreview.active === Boolean(enabled)) return;
  if (enabled) {
    observationBeforeHybrid = observationMode;
    if (!observationMode) setObservationMode(true);
    if (!hybridPreview.enable()) {
      if (!observationBeforeHybrid) setObservationMode(false);
      return;
    }
  } else {
    hybridPreview.disable();
    if (!observationBeforeHybrid) setObservationMode(false);
  }
  const on = hybridPreview.active;
  updateRelationFocus();
  // The read-only HTML preview has no edge selection; an on-demand filter
  // would hide its labels forever. Preserve the native preference until return.
  if (labelsOnDemandButton instanceof HTMLButtonElement) {
    labelsOnDemandButton.disabled = on;
    labelsOnDemandButton.title = on
      ? "In der HTML-Vorschau sind alle Beschriftungen sichtbar; zurück zu Native wechseln"
      : "Kantenbeschriftungen beim Zeigen, Tastaturfokus oder Auswählen anzeigen";
  }
  if (viewModeControls instanceof HTMLDetailsElement) {
    viewModeControls.open = false;
    const summary = viewModeControls.querySelector("summary");
    if (summary) summary.textContent = on ? "HTML" : "Ansicht";
  }
  if (hybridButton instanceof HTMLButtonElement) {
    hybridButton.setAttribute("aria-pressed", String(on));
    hybridButton.setAttribute("aria-label", on
      ? "Zurück zu Native (HTML-Vorschau beenden)"
      : "HTML-Vorschau einschalten (schreibgeschützt)");
    hybridButton.textContent = on ? "Zurück zu Native" : "HTML-Vorschau";
  }
  if (observationButton instanceof HTMLButtonElement) {
    observationButton.disabled = on;
    if (on) observationButton.title = "In der HTML-Vorschau gesperrt · zuerst zu Native zurückkehren";
  }
  if (interactionHint) {
    interactionHint.textContent = on
      ? "Vorschau · Scrollen · Zoomen · Doppelklick wählt Text"
      : observationMode ? "Beobachten · Scrollen · Wischen · Zoomen"
        : documentEditorHosted ? "Verschieben · Zoomen · Text · Elemente & Verbindungen"
          : "Verschieben · Zoomen · Auswählen";
  }
  if (authorityHint) {
    authorityHint.textContent = on ? "Vorschau · schreibgeschützt · Native bleibt maßgeblich" : "Änderungen bleiben lokal";
  }
  setStatus(on ? "HTML-Vorschau aktiv · schreibgeschützt" : "Zurück zu Native");
}
if (viewModeControls instanceof HTMLDetailsElement) {
  viewModeControls.hidden = !(hybridPreview || documentMode || adaptivePreview);
}
if (navigationMenu instanceof HTMLElement) navigationMenu.hidden = !documentMode && !adaptivePreview;
// Keep every obstacle measurable in the adaptive drag planner. Dimming
// and on-demand labels preserve geometry; strict display:none does not.
if (adaptivePreview && onlyRelevantButton instanceof HTMLButtonElement) {
  onlyRelevantButton.hidden = true;
}
if (documentMode || adaptivePreview) {
  nodeSearch?.addEventListener("input", updateSearchStatus);
  nodeSearchNext?.addEventListener("click", findNextNode);
  nodeSearch?.addEventListener("keydown", event => {
    if (event.key === "Enter") {
      event.preventDefault();
      findNextNode();
    } else if (event.key === "Escape") {
      event.stopPropagation();
      if (nodeSearch.value) {
        nodeSearch.value = "";
        updateSearchStatus();
      } else if (navigationControls instanceof HTMLDetailsElement) {
        navigationControls.open = false;
      }
    }
  });
  viewport.addEventListener("pointerdown", () => {
    if (navigationControls instanceof HTMLDetailsElement) navigationControls.open = false;
  }, { capture: true });
  focusRelationsButton?.addEventListener("click", () => {
    relationFocusEnabled = !relationFocusEnabled;
    if (!relationFocusEnabled) relevanceOnlyEnabled = false;
    updateRelationFocus();
    setStatus(relationFocusEnabled
      ? "Beziehungsfokus aktiv · Element oder Verbindung wählen"
      : "Alle Beziehungen wieder sichtbar");
    revealSelectedNodeBehindSearchMenu();
  });
  labelsOnDemandButton?.addEventListener("click", () => {
    labelsOnDemandEnabled = !labelsOnDemandEnabled;
    updateRelationFocus();
    setStatus(labelsOnDemandEnabled
      ? "Beschriftungen bei Berührung, Tastaturfokus oder Auswahl sichtbar"
      : "Alle Kantenbeschriftungen wieder sichtbar");
  });
  onlyRelevantButton?.addEventListener("click", () => {
    relevanceOnlyEnabled = !relevanceOnlyEnabled;
    if (relevanceOnlyEnabled) relationFocusEnabled = true;
    updateRelationFocus();
    setStatus(relevanceOnlyEnabled
      ? "Nur relevante Beziehungen · Element oder Verbindung wählen"
      : "Alle Elemente sichtbar · Beziehungsfokus bleibt aktiv");
    revealSelectedNodeBehindSearchMenu();
  });
}
if (hybridButton instanceof HTMLButtonElement) {
  hybridButton.hidden = !hybridPreview;
  hybridButton.addEventListener("click", () => setHybridPreview(!hybridPreview?.active));
}
observationButton?.addEventListener("click", () => {
  if (hybridPreview?.active) {
    setStatus("In der HTML-Vorschau gesperrt · zuerst zu Native zurückkehren");
    return;
  }
  setObservationMode(!observationMode);
});
smartRoutingButton?.addEventListener("click", () => {
  if (!documentEditorHosted || observationMode || basicCanvasQuality) return;
  const next = requestedRoutingMode() === "smart" ? "simple" : "smart";
  const snapshot = documentSnapshot();
  if (!snapshot) return;
  snapshot.source.schauwerk = { ...(snapshot.source.schauwerk || {}), edgeRouting: next };
  rebuildDocument(snapshot);
});
document.querySelector("#canvasLayoutMode")?.addEventListener("change", (event) => {
  if (!documentEditorHosted || observationMode) return;
  const value = event.target.value;
  if (!["auto", "manual"].includes(value)) return;
  const snapshot = documentSnapshot();
  if (!snapshot) return;
  snapshot.source.schauwerk = { ...(snapshot.source.schauwerk || {}), layoutMode: value };
  rebuildDocument(snapshot);
});
document.querySelector("#canvasFontSize")?.addEventListener("change", (event) => {
  if (!documentEditorHosted || observationMode) return;
  const raw = event.target.value;
  const value = raw === "auto" ? raw : Number(raw);
  if (value !== "auto" && ![12, 14, 16, 18, 20, 24].includes(value)) return;
  const snapshot = documentSnapshot();
  if (!snapshot) return;
  const extension = { ...(snapshot.source.schauwerk || {}) };
  extension.fontSize = value;
  if (Object.keys(extension).length) snapshot.source.schauwerk = extension;
  else delete snapshot.source.schauwerk;
  rebuildDocument(snapshot);
});
function changeSelectedEdgePort(property, value) {
  if (!documentEditorHosted || observationMode || !selectedEdgeId) return;
  const snapshot = documentSnapshot();
  const edge = snapshot?.edges?.find(item => String(item.id) === selectedEdgeId);
  if (!edge) return;
  if (!["", "left", "right", "top", "bottom"].includes(value)) return;
  edge[property] = value || null;
  rebuildDocument(snapshot);
}
edgeFromPort?.addEventListener("change", () => changeSelectedEdgePort("from_side", edgeFromPort.value));
edgeToPort?.addEventListener("change", () => changeSelectedEdgePort("to_side", edgeToPort.value));
function changeSelectedEdgeEnd(property, value) {
  if (!documentEditorHosted || observationMode || !selectedEdgeId ||
      !["none", "arrow"].includes(value)) return;
  const snapshot = documentSnapshot();
  const edge = snapshot?.edges?.find(item => String(item.id) === selectedEdgeId);
  if (!edge) return;
  edge[property] = value;
  rebuildDocument(snapshot);
}
function changeSelectedEdgeKind(value) {
  if (!documentEditorHosted || observationMode || !selectedEdgeId ||
      !["flow", "association", "feedback"].includes(value)) return;
  const snapshot = documentSnapshot();
  const edge = snapshot?.edges?.find(item => String(item.id) === selectedEdgeId);
  if (!edge) return;
  edge.source = cloneJson(edge.source || {});
  const extension = { ...(edge.source.schauwerk || {}) };
  if (value === "flow") delete extension.kind;
  else extension.kind = value;
  if (Object.keys(extension).length) edge.source.schauwerk = extension;
  else delete edge.source.schauwerk;
  rebuildDocument(snapshot);
}
edgeFromEnd?.addEventListener("change", () => changeSelectedEdgeEnd("from_end", edgeFromEnd.value));
edgeToEnd?.addEventListener("change", () => changeSelectedEdgeEnd("to_end", edgeToEnd.value));
edgeKind?.addEventListener("change", () => changeSelectedEdgeKind(edgeKind.value));
window.addEventListener("keydown", (event) => {
  if (!documentEditorHosted || observationMode || (!event.ctrlKey && !event.metaKey) ||
      event.altKey || event.isComposing || textDialog?.open) return;
  if (event.target instanceof Element &&
      event.target.closest('input,textarea,[contenteditable],[role="textbox"]')) return;
  const key = String(event.key || "").toLowerCase();
  const direction = key === "z"
    ? (event.shiftKey ? "redo" : "undo")
    : (key === "y" && !event.shiftKey ? "redo" : null);
  if (!direction) return;
  event.preventDefault();
  window.parent.postMessage(
    { event: "native-history-command", direction },
    window.location.origin,
  );
});

viewport.addEventListener("pointerdown", (event) => {
  if (event.pointerType === "mouse" && event.button !== 0) return;
  // The first pointer suspends fit; pure taps restore the previously active mode.
  if (activePointers.size === 0) {
    pointerAutoFitBefore = autoFitActive;
    pointerChangedView = false;
    pointerMovedNode = false;
    pointerFitPending = false;
  }
  autoFitActive = false;
  const point = localPoint(event);
  const handle = event.target instanceof Element
    ? event.target.closest("[data-connection-handle]") : null;
  const node = handle ? null : nodeFromTarget(event.target);
  const edge = node || handle ? null : edgeFromTarget(event.target);
  const group = !node && !edge && !handle && event.target instanceof Element
    ? event.target.closest('[data-source-kind="group"]') : null;
  const tapGroupId = group instanceof SVGGElement && svg.contains(group)
    ? group.dataset.sourceId : null;
  activePointers.set(event.pointerId, {
    ...point,
    clientX: event.clientX,
    clientY: event.clientY,
    background: node === null,
  });
  // Capture on the editable group so pointerup and the native dblclick
  // retain the same target. Moves still bubble to the viewport during drags.
  const capture = node && documentEditorHosted && !observationMode
    && event.pointerType === "mouse" ? node : viewport;
  capture.setPointerCapture(event.pointerId);
  event.preventDefault();

  if (activePointers.size === 2 && startPinchIfPossible()) {
    for (const item of nodes.values()) item.classList.remove("is-dragging");
    return;
  }
  if (activePointers.size > 1) return;

  // In observation mode *every* single-pointer gesture is view navigation,
  // even if its origin is a node or edge. Touch pinch above remains enabled.
  if (observationMode) {
    gesture = {
      kind: "pan",
      pointerId: event.pointerId,
      tapNodeId: node?.dataset.sourceId || null,
      tapGroupId,
      startX: event.clientX,
      startY: event.clientY,
      startView: { ...view },
      moved: false,
    };
    viewport.classList.add("is-panning");
    return;
  }

  if (handle instanceof SVGCircleElement && svg.contains(handle)) {
    if (beginConnectionGesture(handle, event)) return;
  }
  if (node) {
    const sourceId = node.dataset.sourceId;
    if (completePendingEdgeTarget(sourceId, () => {
      activePointers.delete(event.pointerId);
      try { viewport.releasePointerCapture(event.pointerId); } catch (_) { /* frame rebuild */ }
      releasePointerAutoFitIfIdle();
    })) return;
    // Deferred standalone routing pauses during a new gesture; a click
    // without movement must not abandon routes still waiting for certification.
    selectNode(sourceId);
    const startOffset = nodeOffset(overrides, sourceId, documentOffsetBudget);
    gesture = {
      kind: "drag",
      pointerId: event.pointerId,
      sourceId,
      fixesLayout: documentEditorHosted && sourceModel?.source?.schauwerk?.layoutMode !== "manual",
      startX: event.clientX,
      startY: event.clientY,
      startOffset,
      rollbackOffset: startOffset,
      startCanvasExtent: documentMode ? (() => {
        const box = svg.viewBox.baseVal;
        return { x: box.x, y: box.y, width: box.width, height: box.height };
      })() : null,
      moved: false,
    };
    node.classList.add("is-dragging");
    return;
  }

  if (edge) {
    selectEdge(edge.dataset.sourceId || null);
    gesture = null;
    if (event.pointerType !== "touch") {
      // Mouse double-click must reach the edge, not a captured viewport.
      activePointers.delete(event.pointerId);
      try { viewport.releasePointerCapture(event.pointerId); } catch (_) { /* selection only */ }
      releasePointerAutoFitIfIdle();
    }
    // Touch keeps its first pointer until pointerup so the second can pinch.
    return;
  }
  selectNode(null);
  gesture = {
    kind: "pan",
    pointerId: event.pointerId,
    tapGroupId,
    startX: event.clientX,
    startY: event.clientY,
    startView: { ...view },
    moved: false,
  };
  viewport.classList.add("is-panning");
});

viewport.addEventListener("pointermove", (event) => {
  if (activePointers.has(event.pointerId)) {
    const point = localPoint(event);
    const prior = activePointers.get(event.pointerId);
    activePointers.set(event.pointerId, {
      ...point,
      clientX: event.clientX,
      clientY: event.clientY,
      background: prior.background,
    });
  }
  if (gesture?.kind === "pinch") {
    updatePinch();
    return;
  }
  if (!gesture || gesture.pointerId !== event.pointerId) return;
  if (gesture.kind === "connection") {
    moveConnectionGesture(event);
    return;
  }
  if (gesture.kind === "pan") {
    const dx = event.clientX - gesture.startX;
    const dy = event.clientY - gesture.startY;
    // Touch jitter during a tap is not manual viewport navigation.
    if (!gesture.moved && Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) return;
    gesture.moved = true;
    pointerChangedView = true;
    autoFitActive = false;
    view = panBy(gesture.startView, dx, dy);
    applyView();
    return;
  }
  if (gesture.kind === "drag") {
    if (observationMode) return;
    const screenDx = event.clientX - gesture.startX;
    const screenDy = event.clientY - gesture.startY;
    if (!gesture.moved && Math.hypot(screenDx, screenDy) < DRAG_THRESHOLD_PX) return;
    gesture.moved = true;
    pointerMovedNode = true;
    const delta = screenDeltaToSvg(view, screenDx, screenDy);
    setNodeOffset(
      gesture.sourceId,
      gesture.startOffset.x + delta.x,
      gesture.startOffset.y + delta.y,
    );
    applyNodeTransform(gesture.sourceId);
    if (constrainNodeToCanvas(gesture.sourceId)) {
      gesture.startX = event.clientX;
      gesture.startY = event.clientY;
      gesture.startOffset = nodeOffset(overrides, gesture.sourceId, documentOffsetBudget);
    }
    // Preview routing may be deferred, but visible nodes and provisional
    // connections must never be clipped while the user is dragging.
    if (documentMode) {
      const previewEdges = gesture.previewOriginals
        ? new Set([
            ...gesture.previewOriginals.keys(),
            ...(incidentEdges.get(gesture.sourceId) || []),
          ])
        : null;
      expandSmartCanvasToFitRoutes({ previewEdges });
    }
    setStatus(adaptivePreview || gesture?.previewOriginals
      ? "Schnelle Kantenvorschau · intelligente Führung folgt nach Loslassen"
      : "Position geändert · Verbindungen angepasst");
  }
});

function finishPointer(event) {
  const endedGesture = gesture;
  activePointers.delete(event.pointerId);
  const owner = event.target?.hasPointerCapture?.(event.pointerId) ? event.target : viewport;
  try { owner.releasePointerCapture(event.pointerId); } catch (_) { /* already released */ }

  if (endedGesture?.kind === "connection" && endedGesture.pointerId === event.pointerId) {
    finishConnectionGesture(endedGesture, event);
  } else if (endedGesture?.kind === "drag" && endedGesture.pointerId === event.pointerId) {
    nodes.get(endedGesture.sourceId)?.classList.remove("is-dragging");
    if (event.type === "pointerup" && !endedGesture.moved &&
        activePointers.size === 0 && compactOverviewTap(event.pointerType) &&
        focusOverviewTarget({ nodeId: endedGesture.sourceId }))
      pointerChangedView = true;
    if (event.type === "pointercancel" && endedGesture.moved) {
      rollbackDragNode(endedGesture);
      pointerMovedNode = false;
      setStatus("Verschieben abgebrochen");
    } else if (endedGesture.moved) {
      if (adaptivePreview) {
        if (refreshAdaptiveRoutes()) {
          if (persistOverrides()) setStatus("Position lokal gespeichert · Kanten neu geroutet");
        } else {
          rollbackDragNode(endedGesture);
          setStatus("Position nicht konfliktfrei · Verschieben zurückgenommen");
        }
      } else if (documentEditorHosted) {
        if (endedGesture.previewOriginals) {
          // native-document-change only saves the draft. An uncertified dense
          // preview requires the hosted renderer to rebuild the saved source.
          rebuildDocument(documentSnapshot());
        } else {
          publishDocumentState();
        }
        setStatus(endedGesture.fixesLayout
          ? "Manuelles Layout · Alle sichtbaren Positionen und Größen übernommen"
          : endedGesture.previewOriginals
            ? "Dokumentposition geändert · Kanten werden intelligent geroutet"
            : "Dokumentposition geändert · Kanten live geroutet");
      } else if (documentMode) {
        if (endedGesture.previewOriginals) {
          finishPendingStandaloneSmartRoutes();
        } else {
          setStatus("Position geändert · Dokument unverändert");
        }
      } else {
        const stored = persistOverrides();
        // A moved node can obstruct an unrelated edge even if local storage
        // is unavailable. Certify the bounded map once on pointer release.
        if (knowledgeMapOverview && edges.size <= 40) {
          for (const edgeId of edges.keys()) updateEdgeGeometry(edgeId);
          relocateLiveEdgeLabels();
        }
        if (stored) setStatus("Position lokal gespeichert");
      }
    }
    gesture = null;
  } else if (endedGesture?.kind === "pan" && endedGesture.pointerId === event.pointerId) {
    if (event.type === "pointerup" && !endedGesture.moved &&
        activePointers.size === 0 && compactOverviewTap(event.pointerType) &&
        focusOverviewTarget({
          nodeId: endedGesture.tapNodeId,
          groupId: endedGesture.tapGroupId,
        }))
      pointerChangedView = true;
    gesture = null;
  } else if (endedGesture?.kind === "pinch" && activePointers.size < 2) {
    const remaining = activePointers.entries().next();
    if (!remaining.done) {
      const [pointerId, pointer] = remaining.value;
      gesture = {
        kind: "pan",
        pointerId,
        startX: pointer.clientX,
        startY: pointer.clientY,
        startView: { ...view },
        moved: false,
      };
      viewport.classList.add("is-panning");
    } else {
      gesture = null;
    }
  }
  if (!gesture) viewport.classList.remove("is-panning");
  releasePointerAutoFitIfIdle();
}
viewport.addEventListener("pointerup", finishPointer);
viewport.addEventListener("pointercancel", finishPointer);

viewport.addEventListener("wheel", (event) => {
  event.preventDefault();
  const modeScale = event.deltaMode === WheelEvent.DOM_DELTA_LINE
    ? 24
    : event.deltaMode === WheelEvent.DOM_DELTA_PAGE
      ? Math.max(1, viewport.clientHeight)
      : 1;
  if (event.ctrlKey || event.metaKey) {
    const factor = Math.exp(-event.deltaY * modeScale * 0.0015);
    zoomBy(factor, localPoint(event));
    return;
  }
  if (activePointers.size && (event.deltaX !== 0 || event.deltaY !== 0)) {
    pointerChangedView = true;
  }
  autoFitActive = false;
  view = panBy(view, -event.deltaX * modeScale, -event.deltaY * modeScale);
  applyView();
}, { passive: false });

function dismissHostMenus() {
  if (documentEditorHosted) window.parent.postMessage(
    { event: "native-editor-interaction" }, window.location.origin,
  );
}

function openTextEditor() {
  if (observationMode || !documentEditorHosted || !(textDialog instanceof HTMLDialogElement) || !(textInput instanceof HTMLTextAreaElement)) return;
  const document = documentSnapshot();
  const item = selectedId
    ? document.nodes.find((node) => String(node.id) === selectedId)
    : document.edges.find((edge) => String(edge.id) === selectedEdgeId);
  if (!item) return;
  textEditTarget = selectedId
    ? { kind: "node", id: selectedId }
    : { kind: "edge", id: selectedEdgeId };
  textInput.value = String(item.label ?? "");
  dismissHostMenus();
  textDialog.showModal();
  textInput.focus();
  textInput.select();
}

function deleteSelection() {
  if (observationMode || !documentEditorHosted) return;
  const document = documentSnapshot();
  if (selectedId) {
    document.nodes = document.nodes.filter((node) => String(node.id) !== selectedId);
    document.edges = document.edges.filter(
      (edge) => String(edge.from) !== selectedId && String(edge.to) !== selectedId,
    );
  } else if (selectedEdgeId) {
    document.edges = document.edges.filter((edge) => String(edge.id) !== selectedEdgeId);
  } else {
    return;
  }
  selectedId = null;
  selectedEdgeId = null;
  rebuildDocument(document);
}

if (documentEditorHosted) {
  if (editControls instanceof HTMLElement) editControls.hidden = false;
  if (interactionHint) interactionHint.textContent = "Verschieben · Zoomen · Text · Elemente & Verbindungen";
  if (authorityHint) authorityHint.textContent = "Dokument wird lokal gesichert";
  updateDocumentToolbarState();
  addNodeButton?.addEventListener("click", () => {
    if (observationMode) return;
    const document = documentSnapshot({ materializeGeometry: true });
    if (!documentMutationWithinProductLimits(document, { addNodes: 1 })) return;
    const id = uniqueId("node_", [...document.nodes, ...document.edges]);
    const box = svg.viewBox.baseVal;
    // Position newly created nodes where the user is currently looking.
    const centerX = box.x + (viewport.clientWidth / 2 - view.x) / view.scale;
    const centerY = box.y + (viewport.clientHeight / 2 - view.y) / view.scale;
    document.nodes.push({
      id,
      type: "text",
      x: Math.round(centerX - 130),
      y: Math.round(centerY - 70),
      width: 260,
      height: 140,
      label: "Neues Element",
      source: { id, type: "text", text: "Neues Element" },
    });
    rebuildDocument(document);
  });
  addEdgeButton?.addEventListener("click", (event) => {
    if (observationMode) return;
    if (!selectedId) {
      setStatus("Für eine neue Verbindung zuerst ein Element auswählen");
      return;
    }
    edgeCreateSource = selectedId;
    edgeReattach = null;
    if (editControls instanceof HTMLDetailsElement) editControls.open = false;
    if (event.detail === 0) nodes.get(selectedId)?.focus({ preventScroll: true });
    setStatus("Ziel für die neue Verbindung auswählen");
  });
  editTextButton?.addEventListener("click", openTextEditor);
  // Hosted documents disallow form submission. Close the dialog directly.
  document.querySelector("#cancelText")?.addEventListener("click", () => {
    textEditTarget = null;
    textDialog?.close("cancel");
  });
  const beginReattach = (endpoint, keyboard) => {
    if (observationMode) return;
    if (!selectedEdgeId) {
      setStatus("Zuerst eine Verbindung auswählen");
      return;
    }
    edgeCreateSource = null;
    edgeReattach = { edgeId: selectedEdgeId, endpoint };
    if (editControls instanceof HTMLDetailsElement) editControls.open = false;
    if (keyboard) {
      const edge = sourceModel.edges.find(item => String(item.id) === selectedEdgeId);
      nodes.get(String(edge?.[endpoint] || ""))?.focus({ preventScroll: true });
    }
    setStatus(
      endpoint === "from"
        ? "Neuen Anfang auswählen"
        : "Neues Ziel auswählen"
    );
  };
  reattachSourceButton?.addEventListener("click", event => beginReattach("from", event.detail === 0));
  reattachTargetButton?.addEventListener("click", event => beginReattach("to", event.detail === 0));
  deleteSelectionButton?.addEventListener("click", deleteSelection);
  saveTextButton?.addEventListener("click", () => {
    if (observationMode) return;
    if (!textEditTarget || !(textInput instanceof HTMLTextAreaElement)) return;
    const document = documentSnapshot();
    const collection = textEditTarget.kind === "node" ? document.nodes : document.edges;
    const item = collection.find((entry) => String(entry.id) === textEditTarget.id);
    if (!item) return;
    if (
      textEditTarget.kind === "node" &&
      ["file", "link"].includes(String(item.type)) &&
      textInput.value === ""
    ) {
      setStatus("Datei- und Linkknoten dürfen nicht leer sein");
      return;
    }
    item.label = textInput.value;
    textEditTarget = null;
    textDialog?.close();
    rebuildDocument(document);
  });
  for (const node of nodes.values()) {
    node.addEventListener("dblclick", (event) => {
      if (observationMode) return;
      event.preventDefault();
      selectNode(node.dataset.sourceId || null);
      openTextEditor();
    });
  }
  for (const edgeState of edges.values()) {
    edgeState.element?.addEventListener("dblclick", (event) => {
      if (observationMode) return;
      event.preventDefault();
      selectEdge(edgeState.element.dataset.sourceId || null);
      openTextEditor();
    });
  }
} else if (documentMode) {
  if (interactionHint) interactionHint.textContent = "Verschieben · Zoomen · Auswählen";
  if (authorityHint) authorityHint.textContent = "Bearbeiten in Schaubild";
}
if (knowledgeMapOverview && interactionHint) {
  interactionHint.textContent = "Antippen: Detail · Ziehen: Verschieben · Übersicht: zurück";
}

if (documentEditorHosted) {
  document.addEventListener("pointerdown", dismissHostMenus, { capture: true });
  // Routing and resetting are document settings, not navigation actions.
  const layoutMenu = editControls?.querySelector(".edit-menu");
  if (layoutMenu) {
    layoutMenu.prepend(smartRoutingButton, resetLayout);
    document.querySelector(".view-controls").append(addNodeButton, editControls);
  }
  observationButton.textContent = observationMode ? "Lesen ⇄" : "Bearbeiten ⇄";
  observationButton.setAttribute("aria-label", observationMode
    ? "Lesen – zum Bearbeiten wechseln" : "Bearbeiten – zum Lesen wechseln");
  observationButton.title = observationMode
    ? "Bearbeiten einschalten" : "Lesen einschalten · keine Änderungen";
  fitButton.textContent = "Übersicht";
  document.querySelector("#readFocus").addEventListener("click", () => {
    const firstCard = [...nodes].find(([, node]) => node.dataset.canvasType === "text")?.[0];
    const nodeId = selectedId && nodes.has(selectedId) ? selectedId : firstCard || nodes.keys().next().value;
    if (nodeId) focusOverviewTarget({ nodeId });
  });
}

zoomIn.addEventListener("click", () => zoomBy(1.2));
zoomOut.addEventListener("click", () => zoomBy(1 / 1.2));
fitButton.addEventListener("click", () => {
  // A second "Einpassen" at 36 % is a no-op for people trying to read text.
  // Let it enter the existing tap-to-focus view; "Übersicht" restores fit.
  if (knowledgeMapOverview && autoFitActive && view.scale < COMPACT_OVERVIEW_SCALE) {
    const firstGroup = svg.querySelector('[data-source-kind="group"]');
    const firstNode = nodes.keys().next().value;
    if (focusOverviewTarget({
      groupId: firstGroup?.dataset.sourceId || null,
      nodeId: firstGroup ? null : firstNode || null,
    })) return;
  }
  fit();
});
window.addEventListener("resize", fitAfterLayoutChange);
// The embedded parent layout can settle after native module initialization.
window.addEventListener("load", fitAfterLayoutChange, { once: true });
// A longer live status can grow this overlay after the previous auto-fit.
// Keep automatic clearance synchronized, without changing manual zoom or pan.
const viewerBar = document.querySelector(".viewer-bar");
if (viewerBar && typeof ResizeObserver === "function") {
  new ResizeObserver(fitAfterLayoutChange).observe(viewerBar);
}
// The absolutely positioned host retry row cannot resize the native toolbar.
// Its visibility changes must remeasure host clearance while auto-fit owns view.
if (embeddedNativeViewer && typeof MutationObserver === "function") {
  try {
    const retry = window.parent.document.querySelector("#nativeRetryButton");
    if (retry) {
      new MutationObserver(fitAfterLayoutChange).observe(
        retry, { attributes: true, attributeFilter: ["hidden"] },
      );
    }
  } catch (_) { /* cross-origin host is not observable */ }
}
resetLayout.addEventListener("click", () => {
  if (observationMode) return;
  overrides = {};
  if (!documentMode) {
    try { localStorage.removeItem(STORAGE_KEY); } catch (_) { /* no persistence */ }
  }
  applyAllNodeTransforms();
  if (documentEditorHosted) {
    publishDocumentState();
    setStatus("Positionen zurückgesetzt");
  } else if (documentMode) {
    setStatus("Positionen zurückgesetzt");
  } else {
    setStatus("Positionen zurückgesetzt");
  }
});
window.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  const pendingEdgeOperation = Boolean(edgeCreateSource || edgeReattach ||
    gesture?.kind === "connection");
  const cancelFocus = edgeCreateSource
    ? nodes.get(edgeCreateSource)
    : edges.get(edgeReattach?.edgeId)?.element;
  if (gesture?.kind === "connection") {
    clearConnectionPreview();
    gesture = null;
    for (const pointerId of activePointers.keys()) {
      try { viewport.releasePointerCapture(pointerId); } catch (_) { /* released */ }
    }
    activePointers.clear();
    releasePointerAutoFitIfIdle();
  }
  edgeCreateSource = null;
  edgeReattach = null;
  selectNode(null);
  if (pendingEdgeOperation) {
    cancelFocus?.focus({ preventScroll: true });
    setStatus("Verbindungsaktion abgebrochen");
  }
});

const startupStatus = status.textContent;
let startupComplete = false;
function initializeViewer() {
  if (startupComplete) return;
  startupComplete = true;
  const repaired = constrainAllNodesToCanvas();
  const repairPersisted = !repaired || persistOverrides();
  fit({ announce: repairPersisted && status.textContent === startupStatus });
  restoreManualViewAfterNativeFrameReplacement();
  // A freshly rendered frame confirms its initial state; it is not a user edit.
  if (documentEditorHosted) publishDocumentState("native-document-change", documentSnapshot(), { startup: true });
}
const startupFallback = setTimeout(initializeViewer, 50);
requestAnimationFrame(() => {
  clearTimeout(startupFallback);
  initializeViewer();
});
"""

ASSETS = {
    "app.js": APP_JS,
    "interaction.js": INTERACTION_JS,
    "hybrid-preview.js": HYBRID_PREVIEW_JS,
    "smart-router.js": SMART_ROUTER_JS,
    "styles.css": STYLES_CSS + HYBRID_PREVIEW_CSS,
}
