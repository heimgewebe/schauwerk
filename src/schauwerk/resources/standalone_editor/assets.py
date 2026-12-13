"""Source assets for the no-build standalone diagram editor spike."""
# ruff: noqa: E501

from __future__ import annotations

INDEX_HTML = r"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <title>Schaubild</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <main class="app-shell">
    <header class="topline">
      <a class="brand" href="#" id="homeLink" aria-label="Zur Startseite">
        <span class="brand-mark" aria-hidden="true">S</span>
        <span class="brand-copy"><strong>Schaubild</strong><small>von Schauwerk</small></span>
      </a>
      <div class="topline-meta">
        <span class="product-badge">Visueller Arbeitsraum</span>
        <strong class="workspace-document-title" id="workspaceDocumentTitle" hidden></strong>
        <span class="status" id="status" role="status" aria-live="polite">Bereit</span>
      </div>
    </header>

    <section class="start-card" id="startView">
      <div class="start-layout">
        <div class="intro">
          <p class="eyebrow">Schaubild</p>
          <h1>Schaubild öffnen oder erstellen</h1>
          <p class="lede">Entwurf fortsetzen, eine Datei öffnen oder eine Struktur einfügen.</p>
          <div class="format-strip" role="group" aria-label="Unterstützte Eingaben">
            <span>Mermaid</span>
            <span>JSON Canvas</span>
            <span>draw.io</span>
          </div>
          <button class="restore-button" id="restoreButton" type="button" hidden>
            <span class="restore-icon" aria-hidden="true">↺</span>
            <span>Letzten Entwurf fortsetzen<small id="restoreDraftName"></small></span>
          </button>
        </div>

        <div class="import-panel">
          <div class="panel-heading">
            <div>
              <p class="panel-kicker">Neues Schaubild</p>
              <h2>Struktur einfügen</h2>
            </div>
            <span class="shortcut-hint">⌘ / Ctrl + Enter</span>
          </div>

          <label class="paste-box" for="sourceInput">
            <span class="visually-hidden">Schaubild-Quelle oder KI-Ergebnis hier einfügen</span>
            <textarea id="sourceInput" spellcheck="false" placeholder="Mermaid, JSON Canvas, draw.io oder Schauwerk-Daten hier einfügen …"></textarea>
          </label>

          <div class="primary-actions">
            <button class="button primary" id="openPasteButton" type="button">Schaubild öffnen</button>
            <button class="button" id="fileButton" type="button">Datei wählen</button>
            <button class="button ghost" id="blankButton" type="button">Leeres Schaubild</button>
            <button class="button ghost" id="legacyFallbackButton" type="button" hidden>Im Kompatibilitätsmodus öffnen</button>
            <input id="fileInput" type="file" hidden>
          </div>

          <p class="error" id="error" role="alert" hidden></p>

          <details class="advanced-settings">
            <summary>Import &amp; Kompatibilität</summary>
            <div class="advanced-settings-body">
              <label class="font-default-control" for="fontDefaultInput">
                <span>Schriftgröße für neue Kompatibilitäts-Elemente</span>
                <span class="numeric-control">
                  <input id="fontDefaultInput" type="number" min="8" max="72" step="1" inputmode="numeric" aria-describedby="fontDefaultHint">
                  <span>px</span>
                </span>
              </label>
              <p class="field-hint" id="fontDefaultHint">Gilt nur für neu erzeugte Elemente im Kompatibilitätseditor. Bestehende Formatierungen bleiben unverändert.</p>
              <div class="advanced-utility-actions">
                <button class="button compact ghost" id="legacyBlankButton" type="button">Leeres draw.io-Projekt (Kompatibilität)</button>
                <!-- SCHAUWERK_AI_HANDOFF_ACTION -->
              </div>
              <aside class="boundary-note">
                <strong>Technischer Kompatibilitätsmodus:</strong> Kanonische Schauwerk-Repräsentationen, <code>.canvas</code>/JSON Canvas
                und der semantisch importierbare draw.io-Graphpfad laufen nativ über
                <code>schauwerk-native-diagram-v1</code>. Formate, die nicht verlustarm nativ bearbeitet werden können,
                bleiben über den ausdrücklich gewählten Kompatibilitätseditor erreichbar.
              </aside>
            </div>
          </details>
        </div>
      </div>
    </section>

    <section class="workspace" id="workspace" hidden>
      <nav class="workspace-bar" aria-label="Dokumentaktionen">
        <div class="native-history-controls" id="nativeHistoryControls" role="group" aria-label="Änderungsverlauf" hidden>
          <button class="button compact" id="nativeUndoButton" type="button" disabled title="Letzte Änderung rückgängig machen (Strg/⌘+Z)" aria-label="Rückgängig">↶</button>
          <button class="button compact" id="nativeRedoButton" type="button" disabled title="Änderung wiederholen (Strg/⌘+Umschalt+Z)" aria-label="Wiederholen">↷</button>
        </div>
        <details class="workspace-menu workspace-tools-menu" name="workspace-menu">
          <summary class="button compact" aria-label="Werkzeuge" title="Werkzeuge"><span class="workspace-menu-label">Werkzeuge</span></summary>
          <div class="workspace-popover workspace-tools-popover">
            <div class="font-controls" role="group" aria-label="Schriftgröße">
              <button class="button compact tool-button" id="fontDecreaseButton" type="button" aria-label="Schriftgröße der Auswahl verkleinern" title="Ausgewählte Beschriftungen verkleinern">A−</button>
              <button class="button compact tool-button" id="fontPanelButton" type="button" title="Textformatierung für die Auswahl öffnen">Text</button>
              <button class="button compact tool-button" id="fontIncreaseButton" type="button" aria-label="Schriftgröße der Auswahl vergrößern" title="Ausgewählte Beschriftungen vergrößern">A+</button>
              <button class="button compact tool-button" id="fontAllButton" type="button" title="Gesamtes Schaubild auswählen und Textformatierung öffnen">Alles</button>
            </div>
            <div class="workspace-tools">
              <button class="button compact" id="layoutButton" type="button">Ordnen</button>
              <button class="button compact" id="contentEditButton" type="button" hidden>Inhalt</button>
              <button class="button compact ghost" id="legacyEditButton" type="button" hidden>Kompatibilität</button>
              <button class="button compact ghost" id="d2PreviewButton" type="button" hidden aria-haspopup="dialog" aria-controls="d2PreviewDialog">D2 / TALA ansehen</button>

            </div>
          </div>
        </details>

        <button class="button compact primary workspace-retry" id="nativeRetryButton" type="button" hidden>Neu rendern</button>

        <details class="workspace-menu workspace-export-menu" name="workspace-menu">
          <summary class="button compact"><span class="workspace-menu-label">Export</span></summary>
          <div class="workspace-popover workspace-output">
            <section class="export-purpose" aria-label="Drucken und PDF">
              <strong>Drucken / PDF</strong>
              <div class="export-fields">
            <label class="export-setting">Papierformat
              <select id="pdfPaperSize"><option value="A4" selected>A4</option><option value="A3">A3</option></select>
            </label>
            <label class="export-setting">Ausrichtung
              <select id="pdfOrientation"><option value="auto" selected>Automatisch</option><option value="portrait">Hochformat</option><option value="landscape">Querformat</option></select>
            </label>
            <label class="export-setting">Seitenrand
              <select id="pdfMargin"><option value="5" selected>5 mm (Druck)</option><option value="0">0 mm (digital)</option></select>
            </label>
            <div id="semanticPrintControls" hidden>
              <label class="export-setting">Schriftgröße im Drucklayout
                <select id="semanticPrintFont"><option value="auto" selected>Automatisch (Fläche nutzen)</option><option>12</option><option>14</option><option>16</option><option>18</option><option>20</option><option>24</option></select>
              </label>
              <p id="semanticPrintState" role="status" aria-live="polite">Standardlayout aktiv</p>
              <button class="button compact" id="semanticPrintButton" type="button" title="Diagramm mit neuer Text- und Seitengeometrie berechnen">Drucklayout (Vorschau)</button>
              <button class="button compact ghost" id="semanticStandardButton" type="button">Standardlayout</button>
            </div>
            <label class="export-setting">Zielschrift im Vektordruck
              <select id="pdfTargetFont"><option value="8">8 pt</option><option value="9" selected>9 pt</option><option value="10">10 pt</option><option value="12">12 pt</option><option value="14">14 pt</option></select>
            </label>
              </div>
              <output id="pdfPreviewSummary" class="export-preview" aria-live="polite"></output>
              <div class="export-actions">
            <button class="button compact output-button" data-export="pdf-vector" type="button" title="Vektorgrafik im Druckdialog als PDF speichern">PDF (Vektor)</button>
            <button class="button compact output-button" data-export="pdf" type="button" title="PDF als hochaufgelöstes Bild herunterladen">PDF (Bild)</button>
              </div>
            </section>
            <section class="export-purpose" aria-label="Weiterbearbeiten">
              <strong>Weiterbearbeiten</strong>
              <div class="export-actions">
            <button class="button compact" id="projectButton" type="button">Projekt</button>
              </div>
            </section>
            <section class="export-purpose" aria-label="Grafik und Offline-Ansicht">
              <strong>Grafik / Offline ansehen</strong>
              <div class="export-actions">
            <button class="button compact output-button" data-export="svg" type="button">SVG</button>
            <button class="button compact output-button" data-export="png" type="button">PNG</button>
            <button class="button compact output-button" id="offlineHtmlButton" data-export="html-offline" type="button" hidden title="Einzelne HTML-Datei zum Ansehen ohne Netzwerk: Verschieben, Zoomen, Suchen (nur für JSON-Canvas-Dokumente)">HTML (offline)</button>
              </div>
            </section>
          </div>
        </details>

        <a class="button compact primary download-link" id="downloadLink" hidden><span class="download-caption">Datei speichern</span><span class="download-short-caption" aria-hidden="true">Speichern</span></a>
        <button class="button compact workspace-close" id="workspaceCloseButton" type="button" aria-label="Zurück zum Start" title="Zurück zum Start">Zurück</button>
      </nav>

      <div class="editor-stage">
        <div class="editor-wrap">
          <iframe
            id="editorFrame"
            title="Schaubild bearbeiten"
            sandbox="allow-scripts allow-same-origin allow-downloads allow-modals allow-popups"
            allow="clipboard-read; clipboard-write"
            referrerpolicy="no-referrer"
          ></iframe>
        </div>
      </div>
    </section>

    <dialog class="content-dialog" id="contentDialog" aria-labelledby="contentDialogTitle">
      <form id="contentForm">
        <div class="content-dialog-heading">
          <div>
            <p class="panel-kicker">Inhalt bearbeiten</p>
            <h2 id="contentDialogTitle">Texte im Schaubild</h2>
          </div>
          <button class="button compact ghost" id="contentCloseButton" value="cancel" type="button">Schließen</button>
        </div>
        <p class="content-dialog-copy">Titel, Zweck, Gruppen, Elemente und Verbindungen bearbeiten. Struktur, Typen und Zuordnungen bleiben unverändert.</p>
        <p class="content-dialog-feedback" id="contentDialogFeedback" role="alert" hidden></p>
        <div class="content-fields" id="contentFields"></div>
        <div class="content-dialog-actions">
          <button class="button ghost" id="contentCancelButton" value="cancel" type="button">Abbrechen</button>
          <button class="button primary" id="contentSaveButton" type="submit">Übernehmen</button>
        </div>
      </form>
    </dialog>

    <dialog class="d2-preview-dialog" id="d2PreviewDialog" aria-labelledby="d2PreviewTitle">
      <div class="d2-preview-header">
        <div>
          <p class="panel-kicker">Alternative Darstellung · nur lesen</p>
          <h2 id="d2PreviewTitle">D2 / TALA</h2>
        </div>
        <button class="button compact" id="d2PreviewCloseButton" type="button">Zurück zur Bearbeitung</button>
      </div>
      <p class="d2-preview-explanation">Diese Vorschau ändert weder die Quelle noch den Bearbeitungsverlauf. Das native Schaubild bleibt unverändert.</p>
      <div class="d2-preview-stage">
        <img id="d2PreviewImage" alt="Alternative D2/TALA-Darstellung des Schaubilds">
      </div>
      <div class="d2-preview-actions">
        <a class="button compact" id="d2PreviewDownload" download>Diese Ansicht als SVG speichern</a>
      </div>
    </dialog>
  </main>
  <script type="module" src="app.js"></script>
</body>
</html>
"""

STYLES_CSS = r""":root {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  color-scheme: light;
  font-synthesis: none;
  --bg: #f3f4f8;
  --surface: #ffffff;
  --surface-raised: rgba(255, 255, 255, 0.88);
  --surface-soft: #f7f7fb;
  --ink: #161827;
  --muted: #5b5f6c;
  --line: #e3e4ec;
  --line-strong: #d4d6e1;
  --accent: #5048e5;
  --accent-strong: #5048e5;
  --accent-soft: #efeeff;
  --danger: #a12b2b;
  --danger-soft: #fff0f0;
  --shadow-lg: 0 30px 90px rgba(35, 37, 60, 0.14);
  --shadow-md: 0 12px 38px rgba(35, 37, 60, 0.10);
}

* { box-sizing: border-box; }
[hidden] { display: none !important; }
html, body { margin: 0; min-height: 100%; }
body {
  min-height: 100vh;
  min-height: 100dvh;
  color: var(--ink);
  background:
    radial-gradient(circle at 18% 4%, rgba(99, 91, 255, 0.11), transparent 34rem),
    radial-gradient(circle at 86% 18%, rgba(64, 190, 178, 0.08), transparent 30rem),
    var(--bg);
}
button, textarea, input { font: inherit; }
button { touch-action: manipulation; }
button, a, summary { -webkit-tap-highlight-color: transparent; }

.app-shell { min-height: 100vh; min-height: 100dvh; display: flex; flex-direction: column; }
.topline {
  position: relative;
  z-index: 10;
  min-height: 64px;
  padding: 10px clamp(16px, 3vw, 36px);
  display: flex;
  align-items: center;
  gap: 20px;
  border-bottom: 1px solid rgba(212, 214, 225, 0.78);
  background: rgba(247, 248, 251, 0.78);
  backdrop-filter: blur(22px) saturate(150%);
}
.brand { display: inline-flex; align-items: center; gap: 11px; color: var(--ink); text-decoration: none; }
.brand-mark {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  color: #fff;
  background: linear-gradient(145deg, #6058ed, #5147e7 62%, #4039c8);
  box-shadow: 0 9px 22px rgba(99, 91, 255, 0.26);
  font-weight: 800;
  letter-spacing: -0.04em;
}
.brand-copy { display: grid; line-height: 1.05; }
.brand-copy strong { font-size: 0.98rem; letter-spacing: -0.025em; }
.brand-copy small { margin-top: 4px; color: var(--muted); font-size: 0.68rem; font-weight: 650; letter-spacing: 0.02em; }
.topline-meta { margin-left: auto; display: flex; align-items: center; gap: 10px; min-width: 0; }
.product-badge,
.status {
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 6px 10px;
  color: var(--muted);
  background: rgba(255, 255, 255, 0.72);
  font-size: 0.78rem;
  font-weight: 680;
  white-space: nowrap;
}
.status { max-width: min(42vw, 520px); overflow: hidden; text-overflow: ellipsis; }

.start-card {
  flex: 1;
  width: min(1320px, 100%);
  margin: 0 auto;
  padding: clamp(28px, 6vw, 78px) clamp(18px, 5vw, 64px);
  display: grid;
  align-items: center;
}
.start-layout {
  display: grid;
  grid-template-columns: minmax(0, 0.86fr) minmax(440px, 1.14fr);
  gap: clamp(36px, 7vw, 96px);
  align-items: center;
}
.intro { min-width: 0; padding: 10px 0; }
.eyebrow,
.panel-kicker,
.document-kicker {
  margin: 0;
  color: var(--accent);
  font-size: 0.74rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.105em;
}
h1 {
  max-width: 720px;
  margin: 12px 0 0;
  font-size: clamp(1.75rem, 3.2vw, 3rem);
  line-height: 1.12;
  letter-spacing: -0.035em;
  text-wrap: balance;
}
.lede {
  max-width: 650px;
  margin: 12px 0 0;
  color: var(--muted);
  font-size: clamp(1.02rem, 1.7vw, 1.28rem);
  line-height: 1.55;
}
.format-strip { margin-top: 28px; display: flex; flex-wrap: wrap; gap: 8px; }
.format-strip span {
  padding: 7px 10px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: #555968;
  background: rgba(255, 255, 255, 0.55);
  font-size: 0.76rem;
  font-weight: 700;
}

.import-panel {
  min-width: 0;
  padding: clamp(20px, 3vw, 32px);
  border: 1px solid rgba(212, 214, 225, 0.88);
  border-radius: 28px;
  background: var(--surface-raised);
  box-shadow: var(--shadow-lg);
  backdrop-filter: blur(28px) saturate(135%);
}
.panel-heading { display: flex; align-items: flex-start; gap: 20px; justify-content: space-between; }
.panel-heading h2 {
  margin: 7px 0 0;
  font-size: clamp(1.35rem, 2.3vw, 1.92rem);
  line-height: 1.14;
  letter-spacing: -0.035em;
}
.shortcut-hint {
  flex: 0 0 auto;
  padding: 6px 9px;
  border: 1px solid var(--line);
  border-radius: 8px;
  color: var(--muted);
  background: var(--surface-soft);
  font-size: 0.7rem;
  font-weight: 700;
}
.paste-box { display: block; margin-top: 20px; }
.paste-box textarea {
  width: 100%;
  min-height: 180px;
  max-height: 48vh;
  resize: vertical;
  border: 1px solid var(--line-strong);
  border-radius: 18px;
  padding: 18px;
  color: var(--ink);
  background: rgba(248, 248, 252, 0.82);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8);
  font: 0.9rem/1.58 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  outline: none;
  transition: border-color 140ms ease, box-shadow 140ms ease, background 140ms ease;
}
.paste-box textarea::placeholder { color: var(--muted); }
.paste-box textarea:focus {
  border-color: rgba(99, 91, 255, 0.72);
  background: var(--surface);
  box-shadow: 0 0 0 4px rgba(99, 91, 255, 0.12);
}
.visually-hidden {
  position: absolute !important;
  width: 1px !important;
  height: 1px !important;
  padding: 0 !important;
  margin: -1px !important;
  overflow: hidden !important;
  clip: rect(0, 0, 0, 0) !important;
  white-space: nowrap !important;
  border: 0 !important;
}
.primary-actions { margin-top: 14px; display: flex; flex-wrap: wrap; align-items: center; gap: 9px; }

.button {
  min-height: 42px;
  border: 1px solid var(--line-strong);
  border-radius: 11px;
  padding: 9px 14px;
  color: #303342;
  background: rgba(255, 255, 255, 0.9);
  cursor: pointer;
  font-weight: 710;
  letter-spacing: -0.01em;
  transition: transform 120ms ease, border-color 120ms ease, background 120ms ease, box-shadow 120ms ease;
}
.button:hover { border-color: #c4c6d3; background: #f9f9fc; transform: translateY(-1px); }
.button:active { transform: translateY(0); }
.button:disabled {
  border-color: transparent;
  color: #9b9daa;
  background: rgba(244, 245, 249, 0.72);
  cursor: default;
  transform: none;
  box-shadow: none;
  opacity: 0.72;
}
.button:focus-visible,
.restore-button:focus-visible,
.advanced-settings summary:focus-visible {
  outline: 3px solid rgba(99, 91, 255, 0.28);
  outline-offset: 2px;
}
.button.primary {
  border-color: var(--accent);
  color: #fff;
  background: linear-gradient(180deg, #5c54e9, #5048e5);
  box-shadow: 0 8px 20px rgba(99, 91, 255, 0.22);
}
.button.primary:hover { border-color: #4b43d8; background: linear-gradient(180deg, #5a51e3, #4941da); }
.button.ghost { border-color: transparent; color: var(--muted); background: transparent; }
.button.ghost:hover { border-color: var(--line); color: var(--ink); background: rgba(255, 255, 255, 0.64); }
.button.compact { min-height: 36px; padding: 7px 10px; border-radius: 9px; font-size: 0.82rem; }

.restore-button {
  margin-top: 30px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border: 0;
  padding: 8px 0;
  color: var(--accent-strong);
  background: transparent;
  cursor: pointer;
  font-weight: 750;
}
.restore-icon {
  width: 27px;
  height: 27px;
  display: grid;
  place-items: center;
  border-radius: 9px;
  background: var(--accent-soft);
}
.error {
  margin: 14px 0 0;
  padding: 12px 14px;
  border: 1px solid #f0cccc;
  border-radius: 12px;
  color: var(--danger);
  background: var(--danger-soft);
  font-size: 0.88rem;
  line-height: 1.45;
}
.advanced-settings { margin-top: 18px; border-top: 1px solid var(--line); }
.advanced-settings summary {
  padding: 15px 2px 4px;
  color: var(--muted);
  cursor: pointer;
  font-size: 0.8rem;
  font-weight: 750;
  list-style-position: inside;
}
.advanced-settings[open] summary { color: var(--ink); }
.advanced-settings-body { padding: 12px 2px 2px; }
.advanced-utility-actions { margin-top: 10px; display: flex; flex-wrap: wrap; gap: 8px; }
.font-default-control {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  font-size: 0.82rem;
  font-weight: 700;
}
.numeric-control { display: inline-flex; align-items: center; gap: 7px; color: var(--muted); }
.font-default-control input {
  width: 68px;
  min-height: 36px;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  padding: 6px 8px;
  color: var(--ink);
  background: var(--surface);
}
.field-hint { margin: 7px 0 0; color: var(--muted); font-size: 0.75rem; line-height: 1.45; }
.boundary-note {
  margin-top: 14px;
  padding: 12px 13px;
  border-radius: 11px;
  color: var(--muted);
  background: var(--surface-soft);
  font-size: 0.76rem;
  line-height: 1.5;
}
.boundary-note code { font-size: 0.72rem; }

.workspace {
  flex: 1;
  min-height: 0;
  height: 100vh;
  height: 100dvh;
  position: relative;
  display: flex;
  flex-direction: column;
}
.workspace-bar {
  position: absolute;
  z-index: 20;
  right: max(8px, env(safe-area-inset-right));
  bottom: var(--workspace-bar-bottom, max(8px, env(safe-area-inset-bottom)));
  min-height: 44px;
  max-width: calc(100vw - 16px);
  padding: 4px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: nowrap;
  gap: 4px;
  border: 1px solid rgba(133, 150, 180, 0.45);
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.94);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.18);
  backdrop-filter: blur(14px) saturate(145%);
}
.workspace-retry {
  position: absolute;
  z-index: 21;
  right: 0;
  bottom: calc(100% + 8px);
  white-space: nowrap;
}
.workspace-retry[hidden] { display: none; }
.workspace-menu { position: relative; min-width: 0; }
.workspace-menu > summary {
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  list-style: none;
  cursor: pointer;
  user-select: none;
}
.workspace-menu-label {
  display: block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.workspace-menu > summary::-webkit-details-marker { display: none; }
.workspace-menu[open] > summary {
  border-color: var(--line-strong);
  background: var(--surface-soft);
}
.workspace-popover {
  position: absolute;
  z-index: 22;
  right: 0;
  bottom: calc(100% + 7px);
  width: max-content;
  max-width: min(560px, calc(100vw - 16px));
  padding: 6px;
  border: 1px solid rgba(133, 150, 180, 0.45);
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.96);
  box-shadow: 0 8px 28px rgba(0, 0, 0, 0.2);
  backdrop-filter: blur(14px) saturate(145%);
}
.font-controls {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: var(--surface-soft);
}
.font-controls .button { min-width: 38px; border-color: transparent; background: transparent; }
.font-controls .button:hover { border-color: var(--line); background: var(--surface); }
.workspace-tools,
.workspace-output {
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: 5px;
}
.workspace-tools-popover { display: grid; gap: 6px; }
.native-history-controls { display: flex; gap: 3px; flex: 0 0 auto; }
.native-history-controls .button { min-width: 40px; padding-inline: 8px; font-size: 1.05rem; }
.workspace-bar { flex-wrap: wrap; }
.workspace-document-title {
  max-width: min(42vw, 520px);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 0.8rem;
  color: var(--ink);
  padding: 5px 8px;
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 9px;
}
body.workspace-active .topline-meta { flex-wrap: wrap; gap: 4px; max-width: 88vw; }
#restoreDraftName { display: block; font-size: .75rem; font-weight: 500; color: var(--muted); overflow-wrap: anywhere; }
.restore-button { min-height: 44px; }
.workspace-popover.workspace-output {
  display: grid;
  width: min(420px, calc(100vw - 20px));
  justify-content: stretch;
  align-items: stretch;
  max-height: min(68dvh, 550px);
  overflow-y: auto;
  padding: 12px;
  gap: 10px;
}
.export-purpose { display: grid; gap: 7px; min-width: 0; }
.export-purpose + .export-purpose { border-top: 1px solid var(--line); padding-top: 9px; }
.export-purpose > strong { color: var(--ink); font-size: .84rem; }
.export-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(126px, 100%), 1fr)); gap: 6px; }
.export-fields .export-setting { min-width: 0; width: 100%; }
.export-fields select { width: 100%; max-width: 100%; min-width: 0; }
.export-fields #semanticPrintControls { grid-column: 1 / -1; }
.export-actions { display: flex; flex-wrap: wrap; gap: 5px; }
.export-actions [data-export="pdf-vector"] { color: var(--ink); border-color: var(--accent); }
.export-preview { color: var(--muted); font-size: .77rem; line-height: 1.45; }
@media (pointer: coarse) {
  .native-history-controls .button { min-width: 44px; min-height: 44px; }
  .workspace-bar .button.compact, .workspace-menu > summary, .workspace-bar .download-link { min-height: 44px; }
  .export-fields select, .primary-actions .button { min-height: 44px; }
}
.workspace-bar .button.compact,
.workspace-bar .download-link,
.workspace-menu > summary { min-height: 40px; }
.output-button { min-width: 46px; color: var(--muted); }
/* Explicit hidden state works independently of :has() (older Safari). */
.workspace-tools-menu[hidden] { display: none; }
.workspace-close {
  min-width: 58px;
  color: var(--muted);
  background: transparent;
}
.workspace-close:hover {
  color: var(--ink);
  border-color: var(--line-strong);
  background: var(--surface-soft);
}
.download-link {
  max-width: min(180px, 34vw);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-decoration: none;
}
.download-link > .download-caption,
.download-link > .download-short-caption {
  display: block;
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.download-link > .download-short-caption { display: none; }
.download-link[hidden] { display: none; }

.content-dialog {
  width: min(760px, calc(100vw - 28px));
  max-height: min(86vh, 860px);
  border: 1px solid var(--line-strong);
  border-radius: 20px;
  padding: 0;
  color: var(--ink);
  background: var(--surface);
  box-shadow: 0 28px 90px rgba(28, 31, 48, 0.25);
}
.content-dialog::backdrop {
  background: rgba(15, 18, 30, 0.48);
  backdrop-filter: blur(4px);
}
.content-dialog form {
  max-height: min(86vh, 860px);
  display: grid;
  grid-template-rows: auto auto auto minmax(0, 1fr) auto;
}
.content-dialog-heading,
.content-dialog-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 18px 20px;
}
.content-dialog-heading {
  border-bottom: 1px solid var(--line);
}
.content-dialog-heading h2 {
  margin: 5px 0 0;
  font-size: 1.35rem;
  letter-spacing: -0.03em;
}
.content-dialog-copy {
  margin: 0;
  padding: 14px 20px 0;
  color: var(--muted);
  font-size: 0.82rem;
  line-height: 1.5;
}
.content-dialog-feedback {
  margin: 12px 20px 0;
  padding: 10px 12px;
  border-radius: 10px;
  color: var(--danger);
  background: var(--danger-soft);
  font-size: 0.8rem;
  line-height: 1.45;
}
.content-fields {
  min-height: 0;
  overflow: auto;
  padding: 16px 20px 20px;
  display: grid;
  gap: 12px;
}
.content-entry {
  min-width: 0;
  margin: 0;
  border: 1px solid var(--line);
  border-radius: 13px;
  padding: 12px;
  display: grid;
  gap: 10px;
  background: var(--surface-soft);
}
.content-entry legend {
  max-width: 100%;
  padding: 0 5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--muted);
  font-size: 0.72rem;
  font-weight: 760;
}
.content-field {
  display: grid;
  gap: 6px;
  color: var(--muted);
  font-size: 0.74rem;
  font-weight: 720;
}
.content-field input,
.content-field textarea {
  width: 100%;
  border: 1px solid var(--line-strong);
  border-radius: 9px;
  padding: 9px 10px;
  color: var(--ink);
  background: var(--surface);
  outline: none;
  font: 0.88rem/1.45 Inter, ui-sans-serif, system-ui, sans-serif;
}
.content-field textarea {
  min-height: 86px;
  resize: vertical;
}
.content-field input:focus,
.content-field textarea:focus {
  border-color: rgba(99, 91, 255, 0.72);
  box-shadow: 0 0 0 3px rgba(99, 91, 255, 0.12);
}
.content-dialog-actions {
  justify-content: flex-end;
  border-top: 1px solid var(--line);
}

.editor-stage {
  flex: 1;
  min-height: 0;
  padding: 0;
  display: flex;
  background: linear-gradient(rgba(99, 91, 255, 0.018), rgba(99, 91, 255, 0)), #eceef4;
}
.editor-wrap {
  flex: 1;
  min-width: 0;
  min-height: 0;
  height: 100%;
  overflow: hidden;
  border: 0;
  border-radius: 0;
  background: #fff;
  box-shadow: none;
}
.editor-wrap iframe { width: 100%; height: 100%; min-height: 0; display: block; border: 0; background: #fff; }

body.workspace-active {
  overflow: hidden;
  --workspace-bar-bottom: max(8px, env(safe-area-inset-bottom));
  --workspace-bar-height: 44px;
  --workspace-overlay-gap: 8px;
}
body.workspace-active.engine-legacy {
  --workspace-bar-bottom: max(48px, calc(env(safe-area-inset-bottom) + 40px));
}
body.workspace-active .app-shell { height: 100vh; height: 100dvh; min-height: 0; }
body.workspace-active .topline {
  position: fixed;
  z-index: 20;
  left: max(8px, env(safe-area-inset-left));
  right: auto;
  top: auto;
  bottom: calc(
    var(--workspace-bar-bottom)
    + var(--workspace-bar-height)
    + var(--workspace-overlay-gap)
  );
  width: auto;
  min-height: 0;
  padding: 0;
  border: 0;
  background: transparent;
  backdrop-filter: none;
  pointer-events: none;
}
body.workspace-active .brand,
body.workspace-active .product-badge { display: none; }
body.workspace-active .topline-meta { margin-left: 0; }
@media (min-width: 760px) {
  body.workspace-active .topline { bottom: var(--workspace-bar-bottom); max-width: 44vw; }
  body.workspace-active .topline-meta { max-width: 44vw; }
  body.workspace-active .workspace-document-title { max-width: 18vw; }
  body.workspace-active .status { max-width: 29vw; }
}
body:not(.workspace-active) .workspace-document-title { display: none; }
body.workspace-active .status {
  max-width: min(42vw, 520px);
  box-shadow: 0 5px 18px rgba(0, 0, 0, 0.14);
  backdrop-filter: blur(12px);
}

@media (max-width: 1180px) {
  .start-layout { grid-template-columns: minmax(0, 0.78fr) minmax(400px, 1.22fr); gap: 42px; }
  h1 { font-size: clamp(1.75rem, 3.2vw, 3rem); }
}

@media (max-width: 1024px) {
  .product-badge { display: none; }
}

@media (max-width: 900px) {
  .start-card { align-items: start; padding-top: 22px; padding-bottom: 24px; }
  .start-layout { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  h1 { max-width: 760px; font-size: clamp(1.75rem, 4vw, 2.5rem); }
  .lede { max-width: 720px; }
  .format-strip { margin-top: 20px; }
  .restore-button { margin-top: 20px; }
  .import-panel { width: 100%; }
}

@media (max-width: 760px) {
  .topline { min-height: 58px; padding: 8px 12px; }
  .brand-mark { width: 34px; height: 34px; border-radius: 11px; }
  .brand-copy small { display: none; }
  .status { max-width: 42vw; border: 0; padding-inline: 0; background: transparent; font-size: 0.72rem; }
  body.workspace-active .topline-meta {
    max-width: calc(
      100vw - max(8px, env(safe-area-inset-left))
      - max(8px, env(safe-area-inset-right))
    );
  }
  body.workspace-active .workspace-document-title { max-width: 100%; }
  body.workspace-active .status {
    /* Two host notches reduce the usable status width as well as the toolbar. */
    max-width: min(
      72vw,
      520px,
      calc(100vw - max(8px, env(safe-area-inset-left))
        - max(8px, env(safe-area-inset-right)))
    );
    border: 1px solid var(--line);
    padding: 6px 9px;
    background: rgba(255, 255, 255, 0.9);
  }
  .start-card { padding: 14px 12px 18px; }
  .start-layout { gap: 14px; }
  h1 { margin-top: 9px; font-size: clamp(1.5rem, 6vw, 2rem); line-height: 1.12; }
  .lede { margin-top: 14px; font-size: 0.96rem; }
  .format-strip { margin-top: 14px; gap: 6px; }
  .format-strip span { padding: 6px 8px; font-size: 0.7rem; }
  .import-panel { padding: 17px; border-radius: 21px; }
  .panel-heading { gap: 10px; }
  .shortcut-hint { display: none; }
  .paste-box textarea { min-height: 120px; max-height: 36vh; padding: 14px; border-radius: 14px; }
  .primary-actions { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); }
  .primary-actions .button { width: 100%; }
  .primary-actions .button.primary { grid-column: 1 / -1; }
  .font-default-control { align-items: flex-start; flex-direction: column; gap: 8px; }

  body.workspace-active { --workspace-bar-height: 52px; }
  .workspace-bar {
    left: auto;
    right: max(6px, env(safe-area-inset-right));
    bottom: var(--workspace-bar-bottom);
    /* Both side insets reduce the actual usable width on notched screens. */
    max-width: calc(
      100vw - max(6px, env(safe-area-inset-left))
      - max(6px, env(safe-area-inset-right))
    );
    gap: 3px;
    /* Preserve viewport anchoring for the fixed mobile menu popovers. */
    backdrop-filter: none;
  }
  .workspace-menu > summary,
  .workspace-bar .button.compact,
  .workspace-bar .download-link { min-height: 42px; padding-inline: 9px; }
  /* The Back label must not shrink behind other controls on notched screens. */
  .workspace-bar .workspace-close { flex-shrink: 0; }
  /* Retry has its own row above the single-line host status pill. */
  .workspace-bar .workspace-retry {
    bottom: calc(100% + var(--workspace-overlay-gap) + 48px);
  }
  .workspace-bar .workspace-menu > summary {
    width: 100%;
    min-width: 0;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .workspace-popover {
    position: fixed;
    right: max(6px, env(safe-area-inset-right));
    bottom: calc(var(--workspace-bar-bottom) + var(--workspace-bar-height) + 7px);
    max-width: calc(
      100vw - max(6px, env(safe-area-inset-left))
      - max(6px, env(safe-area-inset-right))
    );
    padding: 5px;
  }
  .font-controls { max-width: 100%; flex-wrap: nowrap; }
  .font-controls .button { min-width: 38px; min-height: 42px; padding-inline: 7px; }
  .workspace-tools,
  .workspace-output { gap: 4px; }
  .download-link { max-width: min(150px, 38vw); }


}

@media (max-width: 520px) {
  /* Host status must not sit behind an open mobile menu; restore on close. */
  body.workspace-active.workspace-menu-open .topline {
    visibility: hidden;
  }
  /* Keep the immediate CSS path on engines supporting :has(). */
  body.workspace-active:has(.workspace-menu[open]) .topline {
    visibility: hidden;
  }
}

@media (max-width: 420px) {
  /* Keep the four labeled compatibility actions in a 270px safe width.
     Preserve the download caption reserve and let genuinely narrow bars wrap. */
  .workspace-bar { gap: 2px; }
  .workspace-bar .workspace-menu > summary.button.compact {
    min-width: 42px;
    padding-inline: 0;
    font-size: max(12px, 0.75rem);
  }
  .workspace-bar .workspace-close.button.compact {
    min-width: 44px;
    font-size: max(12px, 0.75rem);
    padding-inline: 2px;
  }
  .primary-actions { grid-template-columns: minmax(0, 1fr); }
  .primary-actions .button.primary { grid-column: auto; }
  .workspace-output { gap: 3px; }
  /* Use an unambiguous short caption when the full label cannot fit. */
  .workspace-bar .download-link.button.compact {
    /* CI's wider system font needs 64px for Speichern plus padding/border. */
    flex: 0 0 76px;
    max-width: 76px;
    min-width: 0;
    padding-inline: 4px;
    overflow: hidden;
    white-space: nowrap;
  }
  /* Remove the full label from layout, not just its font size. */
  .workspace-bar .download-link > .download-caption { display: none; }
  .workspace-bar .download-link > .download-short-caption {
    display: block;
    font-size: 0.72rem;
  }
}

@media (max-width: 360px) {
  /* A dual notch can leave 176px: keep all actions inside the safe region. */
  .workspace-bar { flex-wrap: wrap; }
  .workspace-bar .workspace-menu { flex-shrink: 1; }
  .workspace-tools-popover .font-controls { flex-wrap: wrap; }
}

@media (pointer: coarse) {
  body.workspace-active .workspace-bar .button.compact,
  body.workspace-active .workspace-menu > summary,
  body.workspace-active .workspace-bar .download-link,
  .export-actions .button { min-height: 44px; }
  .export-fields select { min-height: 44px; font-size: 16px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition: none !important; }
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --bg: #0f1118;
    --surface: #171922;
    --surface-raised: rgba(24, 26, 36, 0.92);
    --surface-soft: #20232e;
    --ink: #f0f1f7;
    --muted: #a2a6b5;
    --line: #2c2f3b;
    --line-strong: #3a3e4b;
    --accent: #8a83ff;
    --accent-strong: #746cf4;
    --accent-soft: #282549;
    --danger: #ffb4b4;
    --danger-soft: #3f2327;
    --shadow-lg: 0 30px 90px rgba(0, 0, 0, 0.34);
    --shadow-md: 0 12px 38px rgba(0, 0, 0, 0.28);
  }
  body {
    background:
      radial-gradient(circle at 18% 4%, rgba(125, 116, 255, 0.14), transparent 34rem),
      radial-gradient(circle at 86% 18%, rgba(64, 190, 178, 0.07), transparent 30rem),
      var(--bg);
  }
  .topline,
  .workspace-bar,
  .workspace-popover { background: rgba(16, 18, 25, 0.88); }
  .product-badge,
  .status,
  .format-strip span { background: rgba(31, 34, 45, 0.72); color: var(--muted); }
  body.workspace-active .status {
    color: var(--ink);
    background: var(--surface-raised);
    border-color: var(--line-strong);
  }
  .paste-box textarea { color: var(--ink); background: rgba(18, 20, 28, 0.82); box-shadow: none; }
  .paste-box textarea:focus { background: #161821; }
  .button { color: #e9eaf1; background: #20232e; }
  .button:hover { border-color: #4b4f5e; background: #282b37; }
  .button.ghost { color: var(--muted); background: transparent; }
  .button.ghost:hover { color: var(--ink); background: #20232e; }
  .font-controls { background: #1b1e27; }
  .font-controls .button:hover { background: #292c37; }
  .editor-stage { background: #11131a; }
  .editor-wrap { border-color: #2b2e39; background: #fff; }
}

.d2-preview-dialog {
  width: min(96vw, 1440px);
  max-width: none;
  height: min(94dvh, 980px);
  max-height: 94dvh;
  border: 1px solid var(--line-strong);
  border-radius: 16px;
  padding: clamp(12px, 2vw, 20px);
  background: var(--surface);
  color: var(--ink);
  box-shadow: var(--shadow-lg);
  flex-direction: column;
  gap: 12px;
}
.d2-preview-dialog[open] { display: flex; }
.d2-preview-dialog::backdrop { background: rgba(10, 12, 25, 0.68); }
.d2-preview-header { display: flex; justify-content: space-between; align-items: center; gap: 16px; }
.d2-preview-header h2 { margin: 3px 0 0; font-size: 1.1rem; }
.d2-preview-explanation { margin: 0; color: var(--muted); font-size: 0.85rem; }
.d2-preview-stage {
  flex: 1;
  min-height: 0;
  overflow: auto;
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 10px;
  text-align: center;
}
.d2-preview-stage img { display: block; width: 100%; height: auto; }
.d2-preview-actions { display: flex; flex-wrap: wrap; gap: 8px; }
@media (max-width: 520px) {
  .d2-preview-dialog { width: 100vw; height: 100dvh; max-height: 100dvh; border-radius: 0; }
  .d2-preview-header { align-items: flex-start; flex-wrap: wrap; }
}

/* A standalone native SVG print tab reuses the same-origin stylesheet.
   SVG stays vector data; the editor UI and existing raster PDF are untouched. */
body.schaubild-vector-print {
  display: block;
  min-height: 0;
  margin: 0;
  padding: 12px;
  color: #172033;
  background: #fff;
}
body.schaubild-vector-print > svg {
  display: block;
  width: 100%;
  height: auto;
  max-width: 100%;
}
/* Native relation-focus CSS is not loaded into the separate print tab. */
body.schaubild-vector-print svg.is-relation-focused
  [data-source-kind].is-muted {
  opacity: 0.17;
}
/* The active strict filter must survive SVG cloning into print and A3 tiles. */
body.schaubild-vector-print svg.is-relevance-only
  [data-source-kind].is-muted {
  display: none;
}
body.schaubild-vector-print > .print-instruction {
  margin: 0 0 10px;
  color: #334155;
  font: 14px/1.4 system-ui, sans-serif;
}
body.schaubild-vector-print > .print-button {
  margin: 0 0 12px;
  padding: 9px 14px;
  border: 1px solid #94a3b8;
  border-radius: 8px;
  background: #fff;
  color: #172033;
  font: 14px/1.4 system-ui, sans-serif;
  cursor: pointer;
}
body.schaubild-vector-print > .print-text-appendix {
  margin: 24px auto 0;
  max-width: 1000px;
  font: 16px/1.5 system-ui, sans-serif;
  overflow-wrap: anywhere;
}
body.schaubild-vector-print .print-text-appendix article {
  margin: 0 0 16px;
  break-inside: avoid;
}
body.schaubild-vector-print .print-text-appendix h3 {
  font-size: 1.05em;
  margin: 0 0 4px;
}
body.schaubild-vector-print .print-text-appendix p { margin: 0 0 6px; white-space: pre-wrap; }
body.schaubild-vector-print .print-tile-pages { display: none; }
body.schaubild-vector-print-tiled > svg { display: none; }
body.schaubild-vector-print-tiled .print-tile-pages { display: block; }
.export-setting { display: flex; flex-direction: column; gap: 3px; font-size: .75rem; }
.export-setting select { min-height: 36px; width: 100%; font: inherit; }
body.schaubild-vector-print-tiled .print-tile-page {
  width: min(100%, 1050px);
  aspect-ratio: var(--print-aspect, 297 / 210);
  margin: 0 auto 14px;
  overflow: hidden;
  border: 1px solid #cbd5e1;
}
body.schaubild-vector-print-tiled .print-tile-page {
  display: flex;
  flex-direction: column;
}
body.schaubild-vector-print-tiled .print-tile-caption {
  flex: 0 0 6mm;
  box-sizing: border-box;
  padding: 0 2mm;
  color: #172033;
  background: #fff;
  font: 9pt/6mm system-ui, sans-serif;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  border-bottom: 1px solid #cbd5e1;
}
body.schaubild-vector-print-tiled .print-tile-page > svg {
  display: block;
  width: 100%;
  flex: 1 1 0;
  min-height: 0;
}
body.schaubild-vector-print:not(.schaubild-vector-print-tiled) > .print-tile-appendix {
  display: none;
}
/* The readable mode is a derived viewBox of the same SVG, not a changed model. */
@page schauwerk-a4-portrait-0 { size: A4 portrait; margin: 0mm; }
body.schauwerk-a4-portrait-0 { page: schauwerk-a4-portrait-0; --print-content-height: 297mm; --print-aspect: 210 / 297; }
@page schauwerk-a4-portrait-5 { size: A4 portrait; margin: 5mm; }
body.schauwerk-a4-portrait-5 { page: schauwerk-a4-portrait-5; --print-content-height: 287mm; --print-aspect: 200 / 287; }
@page schauwerk-a4-landscape-0 { size: A4 landscape; margin: 0mm; }
body.schauwerk-a4-landscape-0 { page: schauwerk-a4-landscape-0; --print-content-height: 210mm; --print-aspect: 297 / 210; }
@page schauwerk-a4-landscape-5 { size: A4 landscape; margin: 5mm; }
body.schauwerk-a4-landscape-5 { page: schauwerk-a4-landscape-5; --print-content-height: 200mm; --print-aspect: 287 / 200; }
@page schauwerk-a3-portrait-0 { size: A3 portrait; margin: 0mm; }
body.schauwerk-a3-portrait-0 { page: schauwerk-a3-portrait-0; --print-content-height: 420mm; --print-aspect: 297 / 420; }
@page schauwerk-a3-portrait-5 { size: A3 portrait; margin: 5mm; }
body.schauwerk-a3-portrait-5 { page: schauwerk-a3-portrait-5; --print-content-height: 410mm; --print-aspect: 287 / 410; }
@page schauwerk-a3-landscape-0 { size: A3 landscape; margin: 0mm; }
body.schauwerk-a3-landscape-0 { page: schauwerk-a3-landscape-0; --print-content-height: 297mm; --print-aspect: 420 / 297; }
@page schauwerk-a3-landscape-5 { size: A3 landscape; margin: 5mm; }
body.schauwerk-a3-landscape-5 { page: schauwerk-a3-landscape-5; --print-content-height: 287mm; --print-aspect: 410 / 287; }
@media print {
  body.schaubild-vector-print {
    padding: 0 !important;
    background: #fff !important;
  }
  body.schaubild-vector-print > .print-instruction,
  body.schaubild-vector-print > .print-button { display: none !important; }
  body.schaubild-vector-print > svg {
    break-inside: avoid;
    height: calc(var(--print-content-height) - .5mm);
  }
  body.schaubild-vector-print > .print-text-appendix {
    break-before: page;
    margin: 0;
    max-width: none;
    font-size: 12pt;
  }
  body.schaubild-vector-print-tiled .print-tile-page {
    margin: 0;
    border: 0;
    aspect-ratio: auto;
    width: 100%;
    height: calc(var(--print-content-height) - .5mm);
    overflow: hidden;
    break-inside: avoid;
    break-after: page;
  }
  body.schaubild-vector-print-tiled .print-tile-page:last-child {
    break-after: auto;
  }
  body.schaubild-vector-print-tiled .print-tile-page > svg {
    height: calc(var(--print-content-height) - 6.5mm);
    flex: none;
  }
}

"""

CANVAS_IMPORT_JS = r"""const DRAWIO_ROOT = /^(?:<\?xml\s+version\s*=\s*(?:"1\.[01]"|'1\.[01]')(?:\s+encoding\s*=\s*(?:"[A-Za-z][A-Za-z0-9._-]*"|'[A-Za-z][A-Za-z0-9._-]*'))?(?:\s+standalone\s*=\s*(?:"(?:yes|no)"|'(?:yes|no)'))?\s*\?>\s*)?<(?:mxfile|mxGraphModel)(?=[\s/>])/;
const MERMAID_HEADER = /^(?:---[\s\S]*?---\s*)?(?:(?:%%[^\r\n]*)(?:\r?\n|$)\s*)*(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|erDiagram|gantt|mindmap|timeline|journey|pie|quadrantChart|requirementDiagram|gitGraph|C4(?:Context|Container|Component)|architecture-beta|radar-beta|packet-beta|venn-beta|treemap-beta|treeView-beta|ishikawa-beta|kanban|zenuml|wardley-beta|eventmodeling)\b/i;

export const READABLE_NODE_FONT_SIZE = 18;
export const READABLE_EDGE_FONT_SIZE = 16;
export const MIN_CONFIGURABLE_FONT_SIZE = 8;
export const MAX_CONFIGURABLE_FONT_SIZE = 72;
export const MIN_READABLE_SCALE = 0.65;
export const READABILITY_ZOOM_FACTOR = 1.2;
export const MAX_READABILITY_ZOOM_STEPS = 8;

export const COLLISION_SAFE_LAYOUT_CONFIG = Object.freeze({
  "elk.direction": "DOWN",
  "elk.spacing.nodeNode": "48",
  "elk.spacing.edgeNode": "28",
  "elk.spacing.edgeEdge": "18",
  "elk.spacing.edgeLabel": "10",
  "elk.layered.spacing.nodeNodeBetweenLayers": "84",
  "elk.layered.spacing.edgeNodeBetweenLayers": "32",
  "elk.layered.spacing.edgeEdgeBetweenLayers": "24",
  "elk.layered.edgeLabels.centerLabelPlacementStrategy": "SPACE_EFFICIENT_LAYER",
});

export function readabilityZoomStepCount(scale) {
  const current = Number(scale);
  if (!Number.isFinite(current) || current <= 0 || current >= MIN_READABLE_SCALE) return 0;
  return Math.min(
    MAX_READABILITY_ZOOM_STEPS,
    Math.ceil(Math.log(MIN_READABLE_SCALE / current) / Math.log(READABILITY_ZOOM_FACTOR)),
  );
}

const FULL_INPUT_FENCE = /^```(mermaid|mmd|json|jsoncanvas|json-canvas|\.?canvas|xml|drawio)?[^\S\r\n]*\r?\n([\s\S]*?)\r?\n```$/i;
const INLINE_INPUT_FENCE = /```(mermaid|mmd|json|jsoncanvas|json-canvas|\.?canvas|xml|drawio)[^\S\r\n]*\r?\n([\s\S]*?)\r?\n```/gi;

function explicitCanvasFence(label) {
  return /^(?:jsoncanvas|json-canvas|\.?canvas)$/i.test(String(label || ""));
}

function jsonCanvasNumbersRemainSafe(value) {
  const pending = [value];
  const seen = new WeakSet();
  while (pending.length > 0) {
    const item = pending.pop();
    if (typeof item === "number") {
      if (!Number.isFinite(item)) return false;
      if (Number.isInteger(item) && !Number.isSafeInteger(item)) return false;
      continue;
    }
    if (!item || typeof item !== "object") continue;
    if (seen.has(item)) continue;
    seen.add(item);
    if (Array.isArray(item)) {
      for (const child of item) pending.push(child);
      continue;
    }
    for (const child of Object.values(item)) pending.push(child);
  }
  return true;
}

function canonicalJsonNumberToken(token) {
  const match = String(token).match(
    /^(-?)(0|[1-9]\d*)(?:\.(\d+))?(?:[eE]([+-]?\d+))?$/,
  );
  if (!match) return null;
  const fraction = match[3] || "";
  const rawExponent = match[4] || "0";
  const exponentSign = rawExponent.startsWith("-") ? -1 : 1;
  const exponentDigits = rawExponent.replace(/^[+-]?0*/, "") || "0";
  if (exponentDigits.length > 6) return null;
  let exponent = exponentSign * Number(exponentDigits) - fraction.length;
  let digits = `${match[2]}${fraction}`.replace(/^0+/, "");
  const sign = match[1] === "-" ? "-" : "+";
  if (!digits) return `${sign}0`;
  const trimmedDigits = digits.replace(/0+$/, "");
  exponent += digits.length - trimmedDigits.length;
  digits = trimmedDigits;
  return `${sign}${digits}e${exponent}`;
}

function jsonCanvasNumberTokensRoundtripSafely(text) {
  let inString = false;
  let escaped = false;
  let index = 0;
  while (index < text.length) {
    const character = text[index];
    if (inString) {
      if (escaped) escaped = false;
      else if (character === "\\") escaped = true;
      else if (character === '"') inString = false;
      index += 1;
      continue;
    }
    if (character === '"') {
      inString = true;
      index += 1;
      continue;
    }
    if (character === "-" || (character >= "0" && character <= "9")) {
      const match = text.slice(index).match(
        /^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/,
      );
      if (!match) {
        index += 1;
        continue;
      }
      const token = match[0];
      const parsed = Number(token);
      if (!Number.isFinite(parsed)) return false;
      const serialized = JSON.stringify(parsed);
      if (
        canonicalJsonNumberToken(token) === null ||
        canonicalJsonNumberToken(serialized) !== canonicalJsonNumberToken(token)
      ) {
        return false;
      }
      index += token.length;
      continue;
    }
    index += 1;
  }
  return true;
}

function jsonObjectMembersAreUnique(text) {
  let index = 0;

  const skipWhitespace = () => {
    while (index < text.length && /[\t\n\r ]/.test(text[index])) index += 1;
  };

  const parseString = () => {
    if (text[index] !== '"') return null;
    const start = index;
    index += 1;
    while (index < text.length) {
      const character = text[index];
      if (character === "\\") {
        index += 2;
        continue;
      }
      if (character === '"') {
        index += 1;
        try {
          const value = JSON.parse(text.slice(start, index));
          return typeof value === "string" ? value : null;
        } catch (_) {
          return null;
        }
      }
      if (character.charCodeAt(0) < 0x20) return null;
      index += 1;
    }
    return null;
  };

  const parseNumber = () => {
    const match = text.slice(index).match(
      /^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/,
    );
    if (!match) return false;
    index += match[0].length;
    return true;
  };

  const parseLiteral = (literal) => {
    if (!text.startsWith(literal, index)) return false;
    index += literal.length;
    return true;
  };

  const parseValue = () => {
    skipWhitespace();
    const character = text[index];
    if (character === "{") return parseObject();
    if (character === "[") return parseArray();
    if (character === '"') return parseString() !== null;
    if (character === "t") return parseLiteral("true");
    if (character === "f") return parseLiteral("false");
    if (character === "n") return parseLiteral("null");
    return parseNumber();
  };

  const parseObject = () => {
    if (text[index] !== "{") return false;
    index += 1;
    skipWhitespace();
    const names = new Set();
    if (text[index] === "}") {
      index += 1;
      return true;
    }
    while (index < text.length) {
      skipWhitespace();
      const name = parseString();
      if (name === null || names.has(name)) return false;
      names.add(name);
      skipWhitespace();
      if (text[index] !== ":") return false;
      index += 1;
      if (!parseValue()) return false;
      skipWhitespace();
      if (text[index] === "}") {
        index += 1;
        return true;
      }
      if (text[index] !== ",") return false;
      index += 1;
    }
    return false;
  };

  const parseArray = () => {
    if (text[index] !== "[") return false;
    index += 1;
    skipWhitespace();
    if (text[index] === "]") {
      index += 1;
      return true;
    }
    while (index < text.length) {
      if (!parseValue()) return false;
      skipWhitespace();
      if (text[index] === "]") {
        index += 1;
        return true;
      }
      if (text[index] !== ",") return false;
      index += 1;
    }
    return false;
  };

  skipWhitespace();
  const valid = parseValue();
  skipWhitespace();
  return valid && index === text.length;
}

function detectNormalizedInput(text, options = {}) {
  if (!text) return { kind: "empty", text };
  if (DRAWIO_ROOT.test(text)) return { kind: "drawio", text };
  if (MERMAID_HEADER.test(text)) return { kind: "mermaid", text };
  if (text.startsWith("{")) {
    try {
      const uniqueMembers = jsonObjectMembersAreUnique(text);
      const value = JSON.parse(text);
      if (isSchauwerkRepresentation(value)) {
        return uniqueMembers ? { kind: "representation", text, value } : { kind: "unknown", text };
      }
      if (
        hasSupportedJsonCanvasShape(value, {
          allowExtensionOnly: Boolean(options.allowExtensionOnlyCanvas),
        })
      ) {
        if (!uniqueMembers) {
          return {
            kind: "json-canvas-rejected",
            text,
            reason: "JSON Canvas kann nicht verlustfrei geöffnet werden: doppelte Objektschlüssel sind nicht zulässig.",
          };
        }
        if (!jsonCanvasNumbersRemainSafe(value)) {
          return {
            kind: "json-canvas-rejected",
            text,
            reason: "JSON Canvas kann nicht verlustfrei geöffnet werden: Zahlen müssen im sicheren JavaScript-Zahlenbereich liegen.",
          };
        }
        if (!jsonCanvasNumberTokensRoundtripSafely(text)) {
          return {
            kind: "json-canvas-rejected",
            text,
            reason: "JSON Canvas kann nicht verlustfrei geöffnet werden: ein Zahlenliteral würde sich beim JavaScript-Roundtrip verändern.",
          };
        }
        return { kind: "json-canvas", text, value };
      }
    } catch (_) {
      return { kind: "unknown", text };
    }
  }
  return { kind: "unknown", text };
}

function normalizeInputContext(raw) {
  const text = String(raw ?? "").replace(/^\uFEFF/, "").trim();
  const fenced = text.match(FULL_INPUT_FENCE);
  if (fenced) {
    return {
      text: fenced[2].trim(),
      allowExtensionOnlyCanvas: explicitCanvasFence(fenced[1]),
    };
  }

  const recognizedFences = [...text.matchAll(INLINE_INPUT_FENCE)]
    .map((match) => {
      const candidate = match[2].trim();
      const allowExtensionOnlyCanvas = explicitCanvasFence(match[1]);
      const detected = detectNormalizedInput(candidate, { allowExtensionOnlyCanvas });
      return detected.kind === "unknown"
        ? null
        : { text: candidate, allowExtensionOnlyCanvas };
    })
    .filter(Boolean);
  if (recognizedFences.length === 1) return recognizedFences[0];
  return { text, allowExtensionOnlyCanvas: false };
}

export function normalizeInput(raw) {
  return normalizeInputContext(raw).text;
}

export function detectInput(raw, options = {}) {
  const normalized = normalizeInputContext(raw);
  return detectNormalizedInput(normalized.text, {
    allowExtensionOnlyCanvas: Boolean(
      options.allowExtensionOnlyCanvas || normalized.allowExtensionOnlyCanvas
    ),
  });
}

export function isSchauwerkRepresentation(value) {
  return Boolean(
    value &&
    typeof value === "object" &&
    !Array.isArray(value) &&
    value.schema_version === "schauwerk-representation-input.v1" &&
    typeof value.title === "string" &&
    typeof value.intent === "string" &&
    Array.isArray(value.nodes) &&
    Array.isArray(value.edges) &&
    Array.isArray(value.groups)
  );
}
function isCanvasNode(node) {
  if (
    !node ||
    typeof node !== "object" ||
    Array.isArray(node) ||
    typeof node.id !== "string" ||
    !node.id ||
    !["text", "file", "link", "group"].includes(node.type) ||
    !Number.isInteger(node.x) ||
    !Number.isInteger(node.y) ||
    !Number.isInteger(node.width) ||
    !Number.isInteger(node.height)
  ) return false;
  if (node.type === "text") return typeof node.text === "string";
  if (node.type === "file") return typeof node.file === "string" && Boolean(node.file);
  if (node.type === "link") return typeof node.url === "string" && Boolean(node.url);
  return true;
}

function isCanvasEdge(edge) {
  return Boolean(
    edge &&
    typeof edge === "object" &&
    !Array.isArray(edge) &&
    typeof edge.id === "string" &&
    edge.id &&
    typeof edge.fromNode === "string" &&
    edge.fromNode &&
    typeof edge.toNode === "string" &&
    edge.toNode
  );
}

function hasSupportedJsonCanvasShape(value, options = {}) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const hasNodes = Object.prototype.hasOwnProperty.call(value, "nodes");
  const hasEdges = Object.prototype.hasOwnProperty.call(value, "edges");
  if (!hasNodes && !hasEdges) return Object.keys(value).length === 0 || Boolean(options.allowExtensionOnly);
  if (hasNodes && (!Array.isArray(value.nodes) || !value.nodes.every(isCanvasNode))) return false;
  if (hasEdges && (!Array.isArray(value.edges) || !value.edges.every(isCanvasEdge))) return false;
  return true;
}

export function isJsonCanvas(value, options = {}) {
  return hasSupportedJsonCanvasShape(value, options) && jsonCanvasNumbersRemainSafe(value);
}

export const MAX_INPUT_BYTES = 5 * 1024 * 1024;
const MAX_EXPORT_DATA_URI_CHARS = 32 * 1024 * 1024;
const MAX_PROJECT_XML_CHARS = 10 * 1024 * 1024;
const EXPORT_PREFIXES = {
  png: "data:image/png;base64,",
  svg: "data:image/svg+xml;base64,",
};

export function validateInputText(value) {
  const text = String(value ?? "");
  if (new TextEncoder().encode(text).byteLength > MAX_INPUT_BYTES) {
    throw new Error("Die Eingabe ist zu groß (maximal 5 MB).");
  }
  return text;
}

export function validateExportDataUri(value, format) {
  if (typeof value !== "string" || value.length > MAX_EXPORT_DATA_URI_CHARS) {
    throw new Error("Exportdaten sind ungültig oder zu groß.");
  }
  const prefix = EXPORT_PREFIXES[format];
  if (!prefix || !value.startsWith(prefix)) {
    throw new Error("Exportformat stimmt nicht mit der angeforderten Datei überein.");
  }
  const payload = value.slice(prefix.length);
  if (!payload || !/^[A-Za-z0-9+/]+={0,2}$/.test(payload) || payload.length % 4 !== 0) {
    throw new Error("Exportdaten sind nicht gültig base64-kodiert.");
  }
  return value;
}

export function exportDataUriToBlob(value, format) {
  const validated = validateExportDataUri(value, format);
  const prefix = EXPORT_PREFIXES[format];
  const mimeType = format === "png" ? "image/png" : format === "svg" ? "image/svg+xml" : null;
  if (!prefix || !mimeType) throw new Error("Exportformat kann nicht als Datei vorbereitet werden.");

  const binary = atob(validated.slice(prefix.length));
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return new Blob([bytes], { type: mimeType });
}


/** Shared physical page geometry for the raster and vector PDF paths. */
export function pdfPageGeometry(imageWidth, imageHeight, options = {}) {
  const size = options.size === "A3" ? "A3" : "A4";
  const marginMm = options.marginMm === 0 ? 0 : 5;
  const [short, long] = size === "A3" ? [297, 420] : [210, 297];
  const landscape = options.orientation === "landscape" ||
    (options.orientation !== "portrait" && imageWidth >= imageHeight);
  const [widthMm, heightMm] = landscape ? [long, short] : [short, long];
  const points = (mm) => Math.round(mm * 72 / 25.4 * 100) / 100;
  const pageWidth = points(widthMm);
  const pageHeight = points(heightMm);
  const margin = points(marginMm);
  return {
    size, marginMm, pageWidth, pageHeight, margin,
    contentWidth: pageWidth - 2 * margin,
    contentHeight: pageHeight - 2 * margin,
    pageClass: "schauwerk-" + size.toLowerCase() + "-" + (landscape ? "landscape" : "portrait") + "-" + marginMm,
  };
}

/** Wrap a browser-encoded JPEG in a single-page printable PDF. */
export function jpegToPdfBlob(imageBytes, imageWidth, imageHeight, options = {}) {
  if (!(imageBytes instanceof Uint8Array)
      || imageBytes.byteLength < 4 || imageBytes.byteLength > 32 * 1024 * 1024
      || imageBytes[0] !== 0xff || imageBytes[1] !== 0xd8
      || imageBytes[imageBytes.length - 2] !== 0xff
      || imageBytes[imageBytes.length - 1] !== 0xd9) {
    throw new Error("PDF-Export benötigt ein gültiges JPEG-Bild.");
  }
  if (!Number.isInteger(imageWidth) || !Number.isInteger(imageHeight)
      || imageWidth < 1 || imageHeight < 1 || imageWidth > 8192 || imageHeight > 8192) {
    throw new Error("PDF-Export hat ungültige Bildabmessungen.");
  }
  const { pageWidth, pageHeight, contentWidth, contentHeight } = pdfPageGeometry(imageWidth, imageHeight, options);
  const fit = Math.min(contentWidth / imageWidth, contentHeight / imageHeight);
  const width = (imageWidth * fit).toFixed(3);
  const height = (imageHeight * fit).toFixed(3);
  const left = ((pageWidth - imageWidth * fit) / 2).toFixed(3);
  const bottom = ((pageHeight - imageHeight * fit) / 2).toFixed(3);
  const content = "q\n" + width + " 0 0 " + height + " " + left + " " + bottom
    + " cm\n/Im1 Do\nQ\n";
  const encoder = new TextEncoder();
  const chunks = [];
  const offsets = [0];
  let byteCount = 0;
  function append(value) {
    const bytes = typeof value === "string" ? encoder.encode(value) : value;
    chunks.push(bytes);
    byteCount += bytes.byteLength;
  }
  function pdfObject(number, values) {
    offsets[number] = byteCount;
    append(number + " 0 obj\n");
    for (const value of values) append(value);
    append("\nendobj\n");
  }
  append("%PDF-1.4\n%\u00e2\u00e3\u00cf\u00d3\n");
  pdfObject(1, ["<< /Type /Catalog /Pages 2 0 R >>"]);
  pdfObject(2, ["<< /Type /Pages /Kids [3 0 R] /Count 1 >>"]);
  pdfObject(3, ["<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " + pageWidth + " "
    + pageHeight + "] /Resources << /XObject << /Im1 4 0 R >> >> /Contents 5 0 R >>"]);
  pdfObject(4, ["<< /Type /XObject /Subtype /Image /Width " + imageWidth
    + " /Height " + imageHeight + " /ColorSpace /DeviceRGB /BitsPerComponent 8"
    + " /Filter /DCTDecode /Length " + imageBytes.byteLength + " >>\nstream\n",
    imageBytes, "\nendstream"]);
  pdfObject(5, ["<< /Length " + encoder.encode(content).byteLength + " >>\nstream\n",
    content, "endstream"]);
  const xref = byteCount;
  append("xref\n0 6\n0000000000 65535 f \n");
  for (let number = 1; number <= 5; number += 1) {
    append(String(offsets[number]).padStart(10, "0") + " 00000 n \n");
  }
  append("trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n" + xref + "\n%%EOF\n");
  return new Blob(chunks, { type: "application/pdf" });
}

export function validateDiagramXml(value) {
  if (typeof value !== "string" || !value || value.length > MAX_PROJECT_XML_CHARS) {
    throw new Error("Projekt-XML ist ungültig oder zu groß.");
  }
  const normalized = value.trimStart();
  if (!DRAWIO_ROOT.test(normalized)) {
    throw new Error("Projekt-XML besitzt keinen unterstützten draw.io-Wurzelknoten.");
  }
  if (/<!DOCTYPE\b/i.test(normalized)) {
    throw new Error("Projekt-XML darf keine Dokumenttyp-Deklaration enthalten.");
  }
  if (typeof DOMParser !== "function") {
    throw new Error("Projekt-XML kann in dieser Umgebung nicht sicher geprüft werden.");
  }
  const document = new DOMParser().parseFromString(normalized, "application/xml");
  if (document.getElementsByTagName("parsererror").length > 0 || document.doctype) {
    throw new Error("Projekt-XML ist nicht wohlgeformt.");
  }
  const root = document.documentElement;
  if (!root || !["mxfile", "mxGraphModel"].includes(root.localName) || root.namespaceURI) {
    throw new Error("Projekt-XML besitzt keinen unterstützten draw.io-Wurzelknoten.");
  }
  return value;
}

function xmlSafeText(value) {
  let output = "";
  for (const character of String(value ?? "")) {
    const codePoint = character.codePointAt(0);
    const allowed =
      codePoint === 0x9 ||
      codePoint === 0xa ||
      codePoint === 0xd ||
      (codePoint >= 0x20 && codePoint <= 0xd7ff) ||
      (codePoint >= 0xe000 && codePoint <= 0xfffd) ||
      (codePoint >= 0x10000 && codePoint <= 0x10ffff);
    output += allowed ? character : "\uFFFD";
  }
  return output;
}

function xmlAttr(value) {
  return xmlSafeText(value)
    .replaceAll("&", "&amp;")
    .replaceAll('"', "&quot;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll("\t", "&#x9;")
    .replaceAll("\r", "&#xd;")
    .replaceAll("\n", "&#xa;");
}

function utf16CodeUnitHex(value) {
  const text = String(value);
  let encoded = "";
  for (let index = 0; index < text.length; index += 1) {
    encoded += text.charCodeAt(index).toString(16).padStart(4, "0");
  }
  return encoded;
}

function nodeId(value) { return `jc_${utf16CodeUnitHex(value)}`; }
function edgeId(value) { return `jce_${utf16CodeUnitHex(value)}`; }

function numberOr(value, fallback) {
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

function stripMarkdown(value) {
  return String(value ?? "")
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\[([^\]]+)\]\([^\)]+\)/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/__([^_]+)__/g, "$1")
    .replace(/`([^`]+)`/g, "$1")
    .trim();
}

function palette(color) {
  const presets = {
    "1": ["#f8cecc", "#b85450"],
    "2": ["#ffe6cc", "#d79b00"],
    "3": ["#fff2cc", "#d6b656"],
    "4": ["#d5e8d4", "#82b366"],
    "5": ["#d0e8f2", "#4b8f9f"],
    "6": ["#e1d5e7", "#9673a6"],
  };
  if (typeof color === "string" && /^#[0-9a-f]{6}$/i.test(color)) return [color, color];
  return presets[String(color)] ?? ["#ffffff", "#7f8aa3"];
}

function nodeLabel(node) {
  if (node.type === "group") return String(node.label ?? "Gruppe");
  if (node.type === "link") return String(node.label ?? node.url ?? "Link");
  if (node.type === "file") return String(node.label ?? node.file ?? "Datei");
  return stripMarkdown(node.text ?? node.label ?? "Text");
}

function configuredFontSize(value, fallback) {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed >= MIN_CONFIGURABLE_FONT_SIZE && parsed <= MAX_CONFIGURABLE_FONT_SIZE
    ? parsed
    : fallback;
}

function nodeStyle(node, fontSize) {
  if (node.type === "group") {
    return `swimlane;html=0;rounded=1;startSize=28;fillColor=#f5f5f5;strokeColor=#b8c1d1;fontSize=${fontSize};fontStyle=1;align=left;container=0;collapsible=0;`;
  }
  const [fill, stroke] = palette(node.color);
  const common = `whiteSpace=wrap;html=0;fillColor=${fill};strokeColor=${stroke};fontColor=#172033;fontSize=${fontSize};align=left;spacing=12;`;
  if (node.type === "file") return `shape=note;${common}`;
  if (node.type === "link") return `rounded=1;arcSize=12;${common}fontColor=#2455b5;`;
  return `rounded=1;arcSize=12;verticalAlign=top;${common}`;
}

function sidePoint(side, prefix) {
  const points = {
    left: [0, 0.5],
    right: [1, 0.5],
    top: [0.5, 0],
    bottom: [0.5, 1],
  };
  const point = points[String(side)] ?? null;
  if (!point) return "";
  return `${prefix}X=${point[0]};${prefix}Y=${point[1]};${prefix}Dx=0;${prefix}Dy=0;`;
}

function edgeStyle(edge, fontSize) {
  const endArrow = edge.toEnd === "none" ? "none" : "classic";
  const startArrow = edge.fromEnd === "arrow" ? "classic" : "none";
  return [
    `edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=0;fontSize=${fontSize};sourcePerimeterSpacing=12;targetPerimeterSpacing=12;spacing=6;labelBackgroundColor=#ffffff;`,
    `endArrow=${endArrow};endFill=1;startArrow=${startArrow};startFill=1;`,
    sidePoint(edge.fromSide, "exit"),
    sidePoint(edge.toSide, "entry"),
  ].join("");
}

function validateJsonCanvas(value) {
  if (!isJsonCanvas(value)) throw new Error("Keine gültige JSON-Canvas-Struktur.");
  const nodes = value.nodes ?? [];
  const edges = value.edges ?? [];
  const ids = new Set();
  for (const [index, node] of nodes.entries()) {
    if (!node || typeof node !== "object") throw new Error(`Knoten ${index + 1} ist ungültig.`);
    if (typeof node.id !== "string" || !node.id) throw new Error(`Knoten ${index + 1} hat keine ID.`);
    if (ids.has(node.id)) throw new Error(`Doppelte Knoten-ID: ${node.id}`);
    ids.add(node.id);
  }
  const edgeIds = new Set();
  for (const [index, edge] of edges.entries()) {
    if (!edge || typeof edge !== "object") throw new Error(`Kante ${index + 1} ist ungültig.`);
    if (!ids.has(edge.fromNode) || !ids.has(edge.toNode)) {
      throw new Error(`Kante ${index + 1} verweist auf einen unbekannten Knoten.`);
    }
    const rawId = typeof edge.id === "string" && edge.id ? edge.id : `edge_${index + 1}`;
    if (edgeIds.has(rawId)) throw new Error(`Doppelte Kanten-ID: ${rawId}`);
    edgeIds.add(rawId);
  }
  return { nodes, edges };
}

export function emptyDrawioXml() {
  return '<mxGraphModel grid="0" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel>';
}

export function jsonCanvasToDrawioXml(source, options = {}) {
  const value = typeof source === "string" ? JSON.parse(normalizeInput(source)) : source;
  const { nodes, edges } = validateJsonCanvas(value);
  const nodeFontSize = configuredFontSize(options.nodeFontSize, READABLE_NODE_FONT_SIZE);
  const edgeFontSize = configuredFontSize(options.edgeFontSize, READABLE_EDGE_FONT_SIZE);

  const geometryNodes = nodes.filter((node) => node && typeof node === "object");
  const minX = geometryNodes.reduce((minimum, node) => Math.min(minimum, numberOr(node.x, 0)), 0);
  const minY = geometryNodes.reduce((minimum, node) => Math.min(minimum, numberOr(node.y, 0)), 0);
  const offsetX = 40 - minX;
  const offsetY = 40 - minY;
  const groups = geometryNodes.filter((node) => node.type === "group");
  const regular = geometryNodes.filter((node) => node.type !== "group");
  const cells = [];

  for (const node of [...groups, ...regular]) {
    const sourceX = numberOr(node.x, 0);
    const sourceY = numberOr(node.y, 0);
    const sourceWidth = numberOr(node.width, node.type === "group" ? 440 : 320);
    const sourceHeight = numberOr(node.height, node.type === "group" ? 300 : 140);
    const sourceRight = sourceX + sourceWidth;
    const sourceBottom = sourceY + sourceHeight;
    if (![sourceX, sourceY, sourceWidth, sourceHeight, sourceRight, sourceBottom].every(Number.isFinite)) {
      throw new Error(`Knoten ${node.id} erzeugt ungültige Geometrie.`);
    }
    const x = sourceX + offsetX;
    const y = sourceY + offsetY;
    const width = Math.max(40, sourceWidth);
    const height = Math.max(30, sourceHeight);
    const right = x + width;
    const bottom = y + height;
    if (![x, y, width, height, right, bottom].every(Number.isFinite)) {
      throw new Error(`Knoten ${node.id} erzeugt ungültige Geometrie.`);
    }
    const id = nodeId(node.id);
    const metadata = [
      `id="${xmlAttr(id)}"`,
      `label="${xmlAttr(nodeLabel(node))}"`,
      `jsonCanvasId="${xmlAttr(node.id)}"`,
      `jsonCanvasType="${xmlAttr(node.type ?? "text")}"`,
    ];
    if (node.type === "link" && typeof node.url === "string") metadata.push(`link="${xmlAttr(node.url)}"`);
    if (node.type === "file" && typeof node.file === "string") metadata.push(`jsonCanvasFile="${xmlAttr(node.file)}"`);
    cells.push(
      `<object ${metadata.join(" ")}><mxCell style="${xmlAttr(nodeStyle(node, nodeFontSize))}" vertex="1" parent="1">` +
      `<mxGeometry x="${x}" y="${y}" width="${width}" height="${height}" as="geometry"/>` +
      `</mxCell></object>`
    );
  }

  for (const [index, edge] of edges.entries()) {
    const source = nodeId(edge.fromNode);
    const target = nodeId(edge.toNode);
    const rawId = typeof edge.id === "string" && edge.id ? edge.id : `edge_${index + 1}`;
    cells.push(
      `<mxCell id="${xmlAttr(edgeId(rawId))}" value="${xmlAttr(edge.label ?? "")}" ` +
      `style="${xmlAttr(edgeStyle(edge, edgeFontSize))}" edge="1" parent="1" source="${xmlAttr(source)}" target="${xmlAttr(target)}">` +
      '<mxGeometry relative="1" as="geometry"/></mxCell>'
    );
  }

  const xml = `<mxGraphModel grid="0" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>${cells.join("")}</root></mxGraphModel>`;
  if (xml.length > MAX_PROJECT_XML_CHARS) throw new Error("Konvertiertes Projekt-XML ist zu groß.");
  return xml;
}
"""

APP_JS = r"""import { COLLISION_SAFE_LAYOUT_CONFIG, MAX_CONFIGURABLE_FONT_SIZE, MAX_INPUT_BYTES, MIN_CONFIGURABLE_FONT_SIZE, READABILITY_ZOOM_FACTOR, READABLE_EDGE_FONT_SIZE, READABLE_NODE_FONT_SIZE, detectInput, emptyDrawioXml, exportDataUriToBlob, jpegToPdfBlob, pdfPageGeometry, jsonCanvasToDrawioXml, readabilityZoomStepCount, validateDiagramXml, validateExportDataUri, validateInputText } from "./canvas-import.js";

const EDITOR_ORIGIN = "__SCHAUWERK_EDITOR_ORIGIN__";
const EDITOR_URL = "__SCHAUWERK_EDITOR_URL__";
const PUBLIC_BASE_PATH = "__SCHAUWERK_PUBLIC_BASE_PATH__";
const NATIVE_API_PATH = `${PUBLIC_BASE_PATH}/api/native-viewer`;
const D2_CAPABILITIES_PATH = PUBLIC_BASE_PATH + "/api/renderer-capabilities";
const D2_PREVIEW_API_PATH = PUBLIC_BASE_PATH + "/api/d2-preview";
const OFFLINE_HTML_API_PATH = PUBLIC_BASE_PATH + "/api/native-offline-html";
const OFFLINE_HTML_SCHEMA = "schauwerk-native-offline-html.v1";
const OFFLINE_HTML_MAX_REQUEST_BYTES = 14 * 1024 * 1024;
const OFFLINE_HTML_MAX_BYTES = 12 * 1024 * 1024;
const NATIVE_IMPORT_SCHEMA = "schauwerk-native-import-request.v1";
const DRAFT_KEY = "schauwerk.standalone-editor.draft.v1";
const NATIVE_DRAFT_KEY = "schauwerk.native-schaubild.draft.v1";
const FONT_PREFERENCE_KEY = "schauwerk.standalone-editor.font-size.v1";
const PRODUCT_DEFAULT_NODE_FONT_SIZE = 24;
const PRODUCT_DEFAULT_EDGE_FONT_SIZE = 22;

const elements = {
  startView: document.querySelector("#startView"),
  workspace: document.querySelector("#workspace"),
  sourceInput: document.querySelector("#sourceInput"),
  openPasteButton: document.querySelector("#openPasteButton"),
  fileButton: document.querySelector("#fileButton"),
  fileInput: document.querySelector("#fileInput"),
  blankButton: document.querySelector("#blankButton"),
  legacyFallbackButton: document.querySelector("#legacyFallbackButton"),
  legacyBlankButton: document.querySelector("#legacyBlankButton"),
  restoreButton: document.querySelector("#restoreButton"),
  error: document.querySelector("#error"),
  frame: document.querySelector("#editorFrame"),
  status: document.querySelector("#status"),
  homeLink: document.querySelector("#homeLink"),
  layoutButton: document.querySelector("#layoutButton"),
  contentEditButton: document.querySelector("#contentEditButton"),
  contentDialog: document.querySelector("#contentDialog"),
  contentForm: document.querySelector("#contentForm"),
  contentFields: document.querySelector("#contentFields"),
  contentDialogFeedback: document.querySelector("#contentDialogFeedback"),
  contentCloseButton: document.querySelector("#contentCloseButton"),
  contentCancelButton: document.querySelector("#contentCancelButton"),
  contentSaveButton: document.querySelector("#contentSaveButton"),
  legacyEditButton: document.querySelector("#legacyEditButton"),
  nativeHistoryControls: document.querySelector("#nativeHistoryControls"),
  nativeUndoButton: document.querySelector("#nativeUndoButton"),
  nativeRedoButton: document.querySelector("#nativeRedoButton"),
  nativeRetryButton: document.querySelector("#nativeRetryButton"),
  d2PreviewButton: document.querySelector("#d2PreviewButton"),
  offlineHtmlButton: document.querySelector("#offlineHtmlButton"),
  d2PreviewDialog: document.querySelector("#d2PreviewDialog"),
  d2PreviewImage: document.querySelector("#d2PreviewImage"),
  d2PreviewDownload: document.querySelector("#d2PreviewDownload"),
  d2PreviewCloseButton: document.querySelector("#d2PreviewCloseButton"),
  projectButton: document.querySelector("#projectButton"),
  downloadLink: document.querySelector("#downloadLink"),
  downloadCaption: document.querySelector("#downloadLink .download-caption"),
  workspaceCloseButton: document.querySelector("#workspaceCloseButton"),
  fontDefaultInput: document.querySelector("#fontDefaultInput"),
  fontDecreaseButton: document.querySelector("#fontDecreaseButton"),
  fontPanelButton: document.querySelector("#fontPanelButton"),
  fontIncreaseButton: document.querySelector("#fontIncreaseButton"),
  fontAllButton: document.querySelector("#fontAllButton"),
};

let pendingLoad = null;
let currentXml = null;
let currentRepresentation = null;
let currentNativeDocument = null;
let currentNativeCanvas = null;
let currentLegacyXml = null;
let pendingLegacyFallback = null;
let currentNativeUrl = null;
let activeSemanticPrintProfile = null;
let activeEngine = "legacy";
let d2PreviewAvailable = false;
let d2PreviewUrl = null;
let d2PreviewController = null;
let currentTitle = "Schaubild";
let pendingExport = null;
let exportRequestVersion = 0;
let preparedDownloadUrl = null;
let editorReady = false;
let nativeFrameReady = false;
let pendingNativeReadyStatus = null;
let loadIntentGeneration = 0;
let nativeLaunchTail = Promise.resolve();
let nativeSupersedeToken = "";
let nativeCanvasRenderStale = false;
let renderedNativeCanvasSnapshot = null;
let renderedRepresentation = null;
let currentNativeInputDigest = "";
let pendingInitialCollisionSafeLayout = false;
let pendingCreationDefaults = false;
let preferredNodeFontSize = PRODUCT_DEFAULT_NODE_FONT_SIZE;
const NATIVE_HISTORY_MAX_STATES = 24;
const NATIVE_HISTORY_MAX_ENTRY_CHARS = 2 * 1024 * 1024;
const NATIVE_HISTORY_MAX_TOTAL_CHARS = 8 * 1024 * 1024;
let nativeUndoStack = [];
let nativeRedoStack = [];
let nativeHistoryBusy = false;
let nativeHistoryObservationMode = false;
// Preimage for a native edit that must survive a transient render failure.
let pendingNativeRebuildHistory = null;

function invalidateLoadIntents() {
  loadIntentGeneration += 1;
  if (typeof d2PreviewController !== "undefined") d2PreviewController?.abort();
  if (typeof elements !== "undefined" && elements.d2PreviewDialog?.open) {
    elements.d2PreviewDialog.close();
  }
  // A new document invalidates an in-flight asynchronous PDF rasterization.
  if (typeof exportRequestVersion === "number") exportRequestVersion += 1;
  return loadIntentGeneration;
}

function syncWorkspaceTitle() {
  const title = document.querySelector("#workspaceDocumentTitle");
  title.textContent = currentTitle || "Schaubild";
  title.title = title.textContent;
  title.hidden = !document.body.classList.contains("workspace-active");
}
function setStatus(message) {
  elements.status.textContent = message;
  syncWorkspaceTitle();
  updatePdfPreviewSummary();
}
function setError(message) {
  elements.error.textContent = message || "";
  elements.error.hidden = !message;
}

function nativeHistorySnapshot() {
  if (!currentNativeDocument || !currentNativeCanvas ||
      currentNativeDocument.schema_version !== "schauwerk-native-editing-document.v1") return null;
  try {
    const serialized = JSON.stringify({
      nativeDocument: currentNativeDocument,
      nativeCanvas: currentNativeCanvas,
    });
    return serialized.length <= NATIVE_HISTORY_MAX_ENTRY_CHARS ? serialized : null;
  } catch (_) {
    return null;
  }
}

function pushNativeHistory(stack, snapshot) {
  if (!snapshot) return;
  stack.push(snapshot);
  while (
    stack.length > NATIVE_HISTORY_MAX_STATES ||
    stack.reduce((total, item) => total + item.length, 0) > NATIVE_HISTORY_MAX_TOTAL_CHARS
  ) stack.shift();
}

function syncNativeHistoryControls() {
  const native = activeEngine === "native";
  const nativeCanvas = native && Boolean(currentNativeCanvas);
  elements.nativeHistoryControls.hidden = !nativeCanvas;
  const blocked = nativeHistoryBusy || nativeHistoryObservationMode ||
    !nativeFrameReady || !editorReady || nativeCanvasRenderStale || !nativeCanvas;
  elements.nativeUndoButton.disabled = blocked || nativeUndoStack.length === 0;
  elements.nativeRedoButton.disabled = blocked || nativeRedoStack.length === 0;
  // Offered only for a native JSON Canvas document; every other source type
  // has no validated offline export and therefore no button.
  elements.offlineHtmlButton.hidden = !nativeCanvas;
  elements.offlineHtmlButton.disabled = !nativeCanvas || !editorReady || nativeCanvasRenderStale;
  const toolsMenu = document.querySelector(".workspace-tools-menu");
  if (toolsMenu instanceof HTMLDetailsElement) {
    toolsMenu.hidden = native && !(currentRepresentation || currentLegacyXml);
    if (toolsMenu.hidden) toolsMenu.open = false;
  }
  syncWorkspaceMenuOpenState();
  syncWorkspaceBarHeight();
}

function resetNativeHistory() {
  nativeUndoStack = [];
  nativeRedoStack = [];
  pendingNativeRebuildHistory = null;
  nativeHistoryBusy = false;
  nativeHistoryObservationMode = false;
  syncNativeHistoryControls();
}

async function moveNativeHistory(direction) {
  if (activeEngine !== "native" || !editorReady || !nativeFrameReady || nativeHistoryBusy ||
      nativeHistoryObservationMode || nativeCanvasRenderStale) return;
  const source = direction === "undo" ? nativeUndoStack : nativeRedoStack;
  const destination = direction === "undo" ? nativeRedoStack : nativeUndoStack;
  const previous = nativeHistorySnapshot();
  if (!source.length || !previous) return;
  // A failed render must not leave the target as a saved draft while the
  // visible frame and history stacks still describe the original state.
  const activeDocument = currentNativeDocument;
  const activeCanvas = currentNativeCanvas;
  const activeFrame = elements.frame;
  const activeUrl = currentNativeUrl;
  let target;
  try { target = JSON.parse(source[source.length - 1]); } catch (_) { return; }
  if (!target?.nativeDocument || !target?.nativeCanvas) return;
  nativeHistoryBusy = true;
  syncNativeHistoryControls();
  try {
    const result = await launchNative({
      nativeDocument: target.nativeDocument,
      nativeCanvas: target.nativeCanvas,
      sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
    }, { preserveActiveFrame: true });
    if (result?.ok &&
        nativeCanvasSnapshot(currentNativeCanvas) === nativeCanvasSnapshot(target.nativeCanvas)) {
      source.pop();
      pushNativeHistory(destination, previous);
      const completionStatus = direction === "undo"
        ? "Rückgängig · lokal gesichert"
        : "Wiederholt · lokal gesichert";
      if (nativeFrameReady) setStatus(completionStatus);
      else {
        pendingNativeReadyStatus = completionStatus;
        setStatus("Ansicht wird geladen …");
      }
    } else if (result?.ok === false && nativeCanvasRenderStale &&
               elements.frame === activeFrame && currentNativeUrl === activeUrl) {
      // A transient failure leaves the original frame intact but inert and
      // stages the rejected history target as a retry draft. Roll back that
      // staging atomically to the frame's real source; keep both history stacks.
      currentNativeDocument = activeDocument;
      currentNativeCanvas = activeCanvas;
      nativeCanvasRenderStale = false;
      activeFrame.inert = false;
      elements.nativeRetryButton.hidden = true;
      const draftSaved = saveNativeCanvasDraft(activeDocument, activeCanvas);
      setError(
        (direction === "undo" ? "Rückgängig" : "Wiederholen")
        + " konnte nicht übernommen werden. Der letzte gültige Dokumentzustand bleibt aktiv."
        + (draftSaved ? "" : " Der lokale Entwurf konnte nicht wiederhergestellt werden."),
      );
      setStatus(
        (direction === "undo" ? "Rückgängig" : "Wiederholen")
        + " fehlgeschlagen · ursprünglicher Zustand erhalten",
      );
    }
  } finally {
    nativeHistoryBusy = false;
    syncNativeHistoryControls();
  }
}

function nativeHistoryKeyDirection(event) {
  if ((!event.ctrlKey && !event.metaKey) || event.altKey || event.isComposing) return null;
  const key = String(event.key || "").toLowerCase();
  if (key === "z") return event.shiftKey ? "redo" : "undo";
  if (key === "y" && !event.shiftKey) return "redo";
  return null;
}
window.addEventListener("keydown", (event) => {
  if (activeEngine !== "native" || !currentNativeCanvas || nativeHistoryObservationMode ||
      (elements.contentDialog?.open || elements.d2PreviewDialog?.open)) return;
  if (event.target instanceof Element &&
      event.target.closest('input,textarea,[contenteditable],[role="textbox"]')) return;
  const direction = nativeHistoryKeyDirection(event);
  if (!direction) return;
  event.preventDefault();
  void moveNativeHistory(direction);
});

function syncWorkspaceMenuOpenState(event) {
  // Safari and other older engines may ignore exclusive <details name> groups.
  const opened = event?.target;
  if (opened instanceof HTMLDetailsElement && opened.open && !opened.hidden) {
    for (const menu of document.querySelectorAll(".workspace-menu")) {
      if (menu !== opened && menu.open) menu.open = false;
    }
  }
  const hasOpenMenu = [...document.querySelectorAll(".workspace-menu")]
    .some((menu) => menu.open && !menu.hidden);
  document.body.classList.toggle("workspace-menu-open", hasOpenMenu);
}

function syncD2PreviewAction() {
  const suitable = activeEngine === "native"
    && Boolean(currentRepresentation)
    && ["process", "architecture"].includes(currentRepresentation.intent);
  elements.d2PreviewButton.hidden = !(d2PreviewAvailable && suitable);
}

async function discoverD2Preview() {
  try {
    const response = await fetch(D2_CAPABILITIES_PATH, { cache: "no-store" });
    if (!response.ok) return;
    const payload = await response.json();
    d2PreviewAvailable = payload?.schema_version === "schauwerk-renderer-capabilities.v1"
      && Array.isArray(payload?.renderers)
      && payload.renderers.some((engine) =>
        engine?.id === "d2-tala" && engine.read_only === true
      );
  } catch (_) {
    d2PreviewAvailable = false;
  } finally {
    syncD2PreviewAction();
  }
}

async function openD2Preview() {
  if (
    !d2PreviewAvailable || !currentRepresentation || !editorReady
    || nativeCanvasRenderStale || activeEngine !== "native"
    || elements.d2PreviewDialog.open
  ) return;
  const input = currentRepresentation;
  const generation = loadIntentGeneration;
  d2PreviewController?.abort();
  const controller = new AbortController();
  d2PreviewController = controller;
  elements.d2PreviewButton.disabled = true;
  setStatus("D2/TALA-Darstellung wird vorbereitet …");
  try {
    const response = await fetch(D2_PREVIEW_API_PATH, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      body: JSON.stringify({
        schema_version: "schauwerk-renderer-preview-request.v1",
        renderer: "d2-tala",
        representation: input,
      }),
    });
    if (!response.ok) {
      const rejected = await response.json().catch(() => ({}));
      throw new Error(rejected?.error || "D2/TALA-Vorschau ist nicht verfügbar");
    }
    if (
      response.headers.get("X-Schauwerk-Renderer") !== "d2-tala-v0.9.0"
      || !(response.headers.get("Content-Type") || "").startsWith("image/svg+xml")
    ) throw new Error("D2/TALA-Ausgabeformat ist unerwartet");
    const payload = await response.arrayBuffer();
    if (!payload.byteLength || payload.byteLength > 2 * 1024 * 1024) {
      throw new Error("D2/TALA-Vorschau überschreitet die Ausgabegrenze");
    }
    if (
      controller.signal.aborted || generation !== loadIntentGeneration
      || input !== currentRepresentation || activeEngine !== "native"
    ) return;
    const url = URL.createObjectURL(new Blob([payload], { type: "image/svg+xml" }));
    d2PreviewUrl = url;
    elements.d2PreviewImage.src = url;
    elements.d2PreviewDownload.href = url;
    elements.d2PreviewDownload.download = safeFilename(currentTitle) + "-d2-tala.svg";
    elements.d2PreviewDialog.showModal();
    setStatus("D2/TALA nur zur Ansicht · Original unverändert");
  } catch (error) {
    if (!controller.signal.aborted) {
      setError(error instanceof Error ? error.message : "D2/TALA-Vorschau fehlgeschlagen");
      setStatus("Native Darstellung bleibt unverändert");
    }
  } finally {
    if (d2PreviewController === controller) d2PreviewController = null;
    elements.d2PreviewButton.disabled = false;
  }
}

function supportsSemanticPrint(representation) {
  return ["knowledge_map", "process", "sequence", "state", "timeline", "narrative"].includes(
    representation?.intent
  );
}

function setEngineMode(mode) {
  activeEngine = mode === "native" ? "native" : "legacy";
  const native = activeEngine === "native";
  document.body.classList.toggle("engine-native", native);
  document.body.classList.toggle("engine-legacy", !native);
  elements.legacyEditButton.hidden = !(native && Boolean(currentLegacyXml));
  elements.contentEditButton.hidden = !(native && Boolean(currentRepresentation));
  document.querySelector("#semanticPrintControls").hidden = !(
    native && supportsSemanticPrint(currentRepresentation)
  );
  syncSemanticPrintState();
  if (
    (!native || !currentRepresentation)
    && elements.contentDialog?.open
  ) {
    elements.contentDialog.close();
  }

  const fontControls = elements.fontDecreaseButton.closest(".font-controls");
  if (fontControls instanceof HTMLElement) fontControls.hidden = native;
  for (const control of [
    elements.fontDecreaseButton,
    elements.fontPanelButton,
    elements.fontIncreaseButton,
    elements.fontAllButton,
    elements.layoutButton,
  ]) {
    control.disabled = native;
  }
  elements.layoutButton.hidden = native;
  // The native Canvas Tools menu only appears after an undoable mutation.
  // Empty workspaces retain the compact toolbar; legacy tools remain visible.
  syncNativeHistoryControls();

  if (native) {
    if (currentNativeCanvas) {
      elements.projectButton.textContent = "Canvas";
      elements.projectButton.title = "Aktuelle .canvas-Datei speichern";
    } else if (currentLegacyXml) {
      elements.projectButton.textContent = "Original";
      elements.projectButton.title = "Unverändertes draw.io-Original speichern";
    } else {
      elements.projectButton.textContent = "Quelle";
      elements.projectButton.title = "Kanonische Quelle speichern";
    }
  } else {
    elements.projectButton.textContent = "Projekt";
    elements.projectButton.title = "Bearbeitbares draw.io-Projekt speichern";
  }
  syncD2PreviewAction();
  syncWorkspaceBarHeight();
}

function safeFilename(value) {
  const cleaned = String(value || "Schaubild")
    .trim()
    .replace(/[\\/:*?"<>|]+/g, "-")
    .replace(/\s+/g, " ")
    .slice(0, 80);
  return cleaned || "Schaubild";
}

function postToEditor(payload) {
  if (!elements.frame.contentWindow) return;
  elements.frame.contentWindow.postMessage(JSON.stringify(payload), EDITOR_ORIGIN);
}

function parseMessage(data) {
  if (data && typeof data === "object") return data;
  if (typeof data !== "string") return null;
  try { return JSON.parse(data); } catch (_) { return null; }
}

function cloneJson(value) {
  return JSON.parse(JSON.stringify(value));
}

function nativeLayoutStorageKey(inputDigest) {
  return `schauwerk.native-viewer.layout.v1.${inputDigest}`;
}

function migrateRepresentationLayoutOverrides(previousDigest, nextDigest) {
  if (
    !/^[0-9a-f]{64}$/.test(String(previousDigest || ""))
    || !/^[0-9a-f]{64}$/.test(String(nextDigest || ""))
    || previousDigest === nextDigest
  ) {
    return true;
  }
  try {
    const raw = localStorage.getItem(nativeLayoutStorageKey(previousDigest));
    if (!raw) {
      localStorage.removeItem(nativeLayoutStorageKey(nextDigest));
      return true;
    }
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return false;
    localStorage.setItem(nativeLayoutStorageKey(nextDigest), JSON.stringify(parsed));
    return true;
  } catch (_) {
    return false;
  }
}

function contentEntry(title) {
  const fieldset = document.createElement("fieldset");
  fieldset.className = "content-entry";
  const legend = document.createElement("legend");
  legend.textContent = title;
  fieldset.append(legend);
  elements.contentFields.append(fieldset);
  return fieldset;
}

function appendContentField(
  container,
  {
    label,
    value,
    kind,
    index = null,
    multiline = false,
    maximum = null,
    required = false,
  },
) {
  const wrapper = document.createElement("label");
  wrapper.className = "content-field";
  const caption = document.createElement("span");
  caption.textContent = label;
  const control = document.createElement(multiline ? "textarea" : "input");
  if (!multiline) control.type = "text";
  control.required = Boolean(required);
  control.value = String(value ?? "");
  control.dataset.contentKind = kind;
  if (index !== null) control.dataset.contentIndex = String(index);
  if (Number.isInteger(maximum) && maximum > 0) control.maxLength = maximum;
  wrapper.append(caption, control);
  container.append(wrapper);
  return control;
}

function renderRepresentationContentEditor(representation) {
  elements.contentFields.replaceChildren();
  const overview = contentEntry("Schaubild");
  const first = appendContentField(overview, {
    label: "Titel",
    value: representation.title,
    kind: "title",
    required: true,
    maximum: 160,
  });
  appendContentField(overview, {
    label: "Zweck",
    value: representation.purpose,
    kind: "purpose",
    required: true,
    multiline: true,
    maximum: 500,
  });

  const groups = Array.isArray(representation.groups) ? representation.groups : [];
  groups.forEach((group, index) => {
    const entry = contentEntry("Gruppe · " + String(group.id ?? index + 1));
    appendContentField(entry, {
      label: "Bezeichnung",
      value: group.label,
      kind: "group-label",
      required: true,
      index,
      maximum: 100,
    });
  });

  const nodes = Array.isArray(representation.nodes) ? representation.nodes : [];
  nodes.forEach((node, index) => {
    const entry = contentEntry("Element · " + String(node.id ?? index + 1));
    appendContentField(entry, {
      label: "Titel",
      value: node.label,
      kind: "node-label",
      required: true,
      index,
      maximum: 120,
    });
    appendContentField(entry, {
      label: "Beschreibung",
      value: node.summary,
      kind: "node-summary",
      index,
      multiline: true,
      maximum: 500,
    });
  });

  const edges = Array.isArray(representation.edges) ? representation.edges : [];
  edges.forEach((edge, index) => {
    const entry = contentEntry("Verbindung · " + String(edge.id ?? index + 1));
    appendContentField(entry, {
      label: "Beschriftung",
      value: edge.label,
      kind: "edge-label",
      required: true,
      index,
      maximum: 120,
    });
  });
  return first;
}

function representationFromContentEditor() {
  if (!currentRepresentation || typeof currentRepresentation !== "object") return null;
  const edited = cloneJson(currentRepresentation);
  delete edited.input_digest;
  for (const control of elements.contentFields.querySelectorAll("[data-content-kind]")) {
    if (!control || typeof control.value !== "string") continue;
    const kind = control.dataset.contentKind;
    const index = Number.parseInt(control.dataset.contentIndex || "", 10);
    if (kind === "title") edited.title = control.value;
    else if (kind === "purpose") edited.purpose = control.value;
    else if (kind === "group-label" && Array.isArray(edited.groups) && edited.groups[index]) {
      edited.groups[index].label = control.value;
    } else if (kind === "node-label" && Array.isArray(edited.nodes) && edited.nodes[index]) {
      edited.nodes[index].label = control.value;
    } else if (kind === "node-summary" && Array.isArray(edited.nodes) && edited.nodes[index]) {
      edited.nodes[index].summary = control.value;
    } else if (kind === "edge-label" && Array.isArray(edited.edges) && edited.edges[index]) {
      edited.edges[index].label = control.value;
    }
  }
  return edited;
}

function setContentDialogFeedback(message) {
  const text = String(message || "").trim();
  elements.contentDialogFeedback.textContent = text;
  elements.contentDialogFeedback.hidden = !text;
}

function openRepresentationContentEditor() {
  if (
    activeEngine !== "native"
    || !currentRepresentation
    || typeof elements.contentDialog?.showModal !== "function"
  ) {
    setStatus("Für dieses Schaubild ist keine kanonische Inhaltsquelle verfügbar");
    return;
  }
  setError("");
  setContentDialogFeedback("");
  const first = renderRepresentationContentEditor(currentRepresentation);
  elements.contentDialog.showModal();
  first?.focus({ preventScroll: true });
}

async function saveRepresentationContentEditor() {
  if (!elements.contentSaveButton || elements.contentSaveButton.disabled) return;
  const edited = representationFromContentEditor();
  if (!edited) return;
  elements.contentSaveButton.disabled = true;
  elements.contentCloseButton.disabled = true;
  elements.contentCancelButton.disabled = true;
  elements.contentFields.inert = true;
  setError("");
  setContentDialogFeedback("");
  try {
    const outcome = await launchNative(
      {
        nativeRepresentation: edited,
        sourceMetadata: {
          key: "schauwerkImportFormat",
          value: "schauwerk-representation-input.v1",
        },
      },
      { preserveActiveFrame: true, syncRepresentationTitle: true },
    );
    if (
      outcome?.ok === true
      && outcome?.draftSaved === true
      && currentRepresentation === edited
      && editorReady
      && !nativeCanvasRenderStale
      && typeof elements.contentDialog?.close === "function"
    ) {
      setContentDialogFeedback("");
      elements.contentDialog.close();
    } else {
      setContentDialogFeedback(
        outcome?.errorMessage
        || (
          outcome?.ok === true
            ? "Änderung ist aktiv, konnte aber nicht lokal gespeichert werden."
            : "Änderung konnte nicht gespeichert werden."
        ),
      );
    }
  } finally {
    elements.contentSaveButton.disabled = false;
    elements.contentCloseButton.disabled = false;
    elements.contentCancelButton.disabled = false;
    elements.contentFields.inert = false;
  }
}

function parseFontSize(value) {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed >= MIN_CONFIGURABLE_FONT_SIZE && parsed <= MAX_CONFIGURABLE_FONT_SIZE
    ? parsed
    : null;
}

function edgeFontSizeFor(nodeFontSize) {
  return Math.max(MIN_CONFIGURABLE_FONT_SIZE, nodeFontSize - (PRODUCT_DEFAULT_NODE_FONT_SIZE - PRODUCT_DEFAULT_EDGE_FONT_SIZE));
}

function readFontPreference() {
  try {
    return parseFontSize(localStorage.getItem(FONT_PREFERENCE_KEY)) ?? PRODUCT_DEFAULT_NODE_FONT_SIZE;
  } catch (_) {
    return PRODUCT_DEFAULT_NODE_FONT_SIZE;
  }
}

function storeFontPreference(value) {
  try {
    localStorage.setItem(FONT_PREFERENCE_KEY, String(value));
    return true;
  } catch (_) {
    return false;
  }
}

function applyFontPreferenceInput() {
  const parsed = parseFontSize(elements.fontDefaultInput.value);
  if (parsed === null) {
    elements.fontDefaultInput.value = String(preferredNodeFontSize);
    setStatus(`Schriftstandard: ${MIN_CONFIGURABLE_FONT_SIZE}–${MAX_CONFIGURABLE_FONT_SIZE} px`);
    return;
  }
  preferredNodeFontSize = parsed;
  const stored = storeFontPreference(parsed);
  setStatus(stored ? `Schriftstandard ${parsed} px gespeichert` : `Schriftstandard ${parsed} px · Speichern nicht möglich`);
}

function saveDraft(xml) {
  if (typeof xml !== "string" || !xml) return false;
  currentXml = xml;
  try {
    localStorage.setItem(DRAFT_KEY, JSON.stringify({ title: currentTitle, xml, savedAt: Date.now() }));
    elements.restoreButton.hidden = false;
    return true;
  } catch (_) {
    setStatus("Bearbeitet · lokaler Speicher voll");
    return false;
  }
}

function readDraft() {
  try {
    const raw = localStorage.getItem(DRAFT_KEY);
    if (!raw) return null;
    const value = JSON.parse(raw);
    return value && typeof value.xml === "string" ? value : null;
  } catch (_) {
    return null;
  }
}

function saveNativeDraft(representation, title = currentTitle, recovery = null) {
  if (!representation || typeof representation !== "object") return false;
  currentRepresentation = representation;
  const draft = {
    title: safeFilename(title),
    representation,
    savedAt: Date.now(),
  };
  if (
    recovery?.validRepresentation
    && typeof recovery.validRepresentation === "object"
    && !Array.isArray(recovery.validRepresentation)
  ) {
    draft.validRepresentation = cloneJson(recovery.validRepresentation);
    draft.validTitle = safeFilename(
      recovery.validTitle || recovery.validRepresentation.title || "Schaubild",
    );
    const validInputDigest = String(recovery.validInputDigest || "");
    if (/^[0-9a-f]{64}$/.test(validInputDigest)) {
      draft.validInputDigest = validInputDigest;
    }
  }
  try {
    localStorage.setItem(
      NATIVE_DRAFT_KEY,
      JSON.stringify(draft),
    );
    elements.restoreButton.hidden = false;
    return true;
  } catch (_) {
    setStatus("Quelle geöffnet · lokaler Speicher voll");
    return false;
  }
}

function saveNativeCanvasDraft(nativeDocument, nativeCanvas) {
  if (
    !nativeDocument
    || nativeDocument.schema_version !== "schauwerk-native-editing-document.v1"
    || !nativeCanvas
    || typeof nativeCanvas !== "object"
    || Array.isArray(nativeCanvas)
  ) {
    return false;
  }
  try {
    localStorage.setItem(
      NATIVE_DRAFT_KEY,
      JSON.stringify({
        title: currentTitle,
        nativeDocument,
        nativeCanvas,
        savedAt: Date.now(),
      }),
    );
    elements.restoreButton.hidden = false;
    return true;
  } catch (_) {
    return false;
  }
}

function readNativeDraft() {
  try {
    const raw = localStorage.getItem(NATIVE_DRAFT_KEY);
    if (!raw) return null;
    const value = JSON.parse(raw);
    if (!value || typeof value !== "object") return null;
    if (value.representation && typeof value.representation === "object") return value;
    if (
      value.nativeDocument
      && value.nativeDocument.schema_version === "schauwerk-native-editing-document.v1"
      && value.nativeCanvas
      && typeof value.nativeCanvas === "object"
      && !Array.isArray(value.nativeCanvas)
    ) {
      return value;
    }
    return null;
  } catch (_) {
    return null;
  }
}

function readLatestDraft() {
  const legacy = readDraft();
  const native = readNativeDraft();
  if (!legacy) return native ? { ...native, kind: "native" } : null;
  if (!native) return { ...legacy, kind: "legacy" };
  return Number(native.savedAt || 0) >= Number(legacy.savedAt || 0)
    ? { ...native, kind: "native" }
    : { ...legacy, kind: "legacy" };
}

function syncRestoreButton(draft = readLatestDraft()) {
  elements.restoreButton.hidden = !draft;
  document.querySelector("#restoreDraftName").textContent = draft ? (draft.title || "Schaubild") : "";
}

function clearPreparedDownload() {
  if (preparedDownloadUrl !== null) {
    URL.revokeObjectURL(preparedDownloadUrl);
    preparedDownloadUrl = null;
  }
  elements.downloadLink.hidden = true;
  elements.downloadLink.removeAttribute("href");
  elements.downloadLink.removeAttribute("download");
  elements.downloadLink.removeAttribute("aria-label");
  elements.downloadCaption.textContent = "Datei speichern";
  syncWorkspaceBarHeight();
}

function prepareDownload(blob, filename, label) {
  clearPreparedDownload();
  preparedDownloadUrl = URL.createObjectURL(blob);
  elements.downloadLink.href = preparedDownloadUrl;
  elements.downloadLink.download = filename;
  elements.downloadCaption.textContent = `${label} speichern`;
  elements.downloadLink.setAttribute("aria-label", `Speichern: ${label}`);
  elements.downloadLink.hidden = false;
  syncWorkspaceBarHeight();
}

function setWorkspaceActive(active) {
  document.body.classList.toggle("workspace-active", Boolean(active));
  if (active) syncWorkspaceBarHeight();
}

function syncWorkspaceBarHeight() {
  if (!document.body.classList.contains("workspace-active")) return;
  const bar = document.querySelector(".workspace-bar");
  const actual = Math.ceil(bar?.getBoundingClientRect().height || 0);
  if (actual > 0) {
    const value = actual + "px";
    if (document.body.style.getPropertyValue("--workspace-bar-height") !== value) {
      document.body.style.setProperty("--workspace-bar-height", value);
      // Parent wrapping does not resize the iframe; use the Native viewer's
      // existing guarded resize-fit path, preserving manual pan/pinch.
      try {
        const frameWindow = elements.frame.contentWindow;
        if (elements.frame.contentDocument?.querySelector("#nativeCanvas")) {
          frameWindow.dispatchEvent(new frameWindow.Event("resize"));
        }
      } catch (_) { /* External legacy iframe may be cross-origin. */ }
    }
  }
}

function activeDraftMatches(draft) {
  if (!draft || safeFilename(draft.title || "Schaubild") !== safeFilename(currentTitle)) return false;
  const sameContent = (left, right) => {
    const snapshot = nativeCanvasSnapshot(left);
    return snapshot !== null && snapshot === nativeCanvasSnapshot(right);
  };
  if (currentRepresentation) {
    return draft.kind === "native" && sameContent(currentRepresentation, draft.representation);
  }
  if (currentNativeDocument || currentNativeCanvas) {
    // An imported Canvas receives its derived document at the iframe startup
    // acknowledgement. Before that, an identical saved Canvas with a valid
    // document is already recoverable. JSON key order is not a content edit.
    return draft.kind === "native"
      && draft.nativeDocument?.schema_version === "schauwerk-native-editing-document.v1"
      && sameContent(currentNativeCanvas, draft.nativeCanvas)
      && (!currentNativeDocument || sameContent(currentNativeDocument, draft.nativeDocument));
  }
  return draft.kind === "legacy" && draft.xml === (currentXml || currentLegacyXml);
}

function showStart() {
  const hasDocument = Boolean(currentXml || currentRepresentation || currentNativeDocument
    || currentNativeCanvas || currentLegacyXml);
  const draftSaved = hasDocument && activeDraftMatches(readLatestDraft());
  if (hasDocument && !draftSaved && !window.confirm(
    "Der aktuelle Entwurf ist nicht lokal gesichert. Ohne Sicherung zur Startseite zurückkehren? "
    + "Ein zuvor gesicherter Entwurf bleibt erhalten.",
  )) {
    setStatus("Entwurf nicht lokal gesichert · bitte zuerst exportieren");
    return;
  }
  invalidateLoadIntents();
  resetNativeHistory();
  setWorkspaceActive(false);
  for (const menu of document.querySelectorAll(".workspace-menu[open]")) {
    menu.open = false;
  }
  syncWorkspaceMenuOpenState();
  if (elements.contentDialog?.open) {
    elements.contentDialog.close();
  }
  pendingLoad = null;
  pendingInitialCollisionSafeLayout = false;
  pendingCreationDefaults = false;
  pendingExport = null;
  editorReady = false;
  nativeCanvasRenderStale = false;
  renderedNativeCanvasSnapshot = null;
  currentLegacyXml = null;
  pendingLegacyFallback = null;
  elements.legacyFallbackButton.hidden = true;
  elements.nativeRetryButton.hidden = true;
  replaceEditorFrame();
  clearPreparedDownload();
  elements.workspace.hidden = true;
  elements.startView.hidden = false;
  syncRestoreButton();
  setError("");
  setStatus(draftSaved ? "Entwurf lokal gesichert"
    : hasDocument ? "Ungesicherter Entwurf verlassen · vorheriger Speicherstand unverändert" : "Bereit");
  elements.sourceInput.focus({ preventScroll: true });
}

function showWorkspace() {
  elements.startView.hidden = true;
  elements.workspace.hidden = false;
  setWorkspaceActive(true);
  syncWorkspaceTitle();
}

function prepareInput(raw, title = "Schaubild") {
  // Reject invalid input without touching the active document's history.
  // The successful document-launch boundary owns the actual reset.
  const detected = detectInput(validateInputText(raw), {
    allowExtensionOnlyCanvas: /\.canvas$/i.test(String(title)),
  });
  // Validate all rejecting formats before touching the active document.
  if (detected.kind === "json-canvas-rejected") throw new Error(detected.reason);
  if (detected.kind === "unknown") {
    throw new Error(
      "Format nicht erkannt. Unterstützt werden Schauwerk Representation, Mermaid, .canvas und draw.io/XML.",
    );
  }
  const validatedXml = detected.kind === "drawio"
    ? validateDiagramXml(detected.text) : null;
  currentTitle = safeFilename(title.replace(/\.(canvas|mmd|mermaid|drawio|xml|json)$/i, ""));
  currentXml = null;
  currentRepresentation = null;
  currentNativeDocument = null;
  currentNativeCanvas = null;
  currentNativeUrl = null;
  nativeCanvasRenderStale = false;
  renderedNativeCanvasSnapshot = null;
  pendingExport = null;

  if (detected.kind === "representation") {
    return {
      nativeRepresentation: detected.value,
      sourceMetadata: { key: "schauwerkImportFormat", value: "schauwerk-representation-input.v1" },
    };
  }
  if (detected.kind === "mermaid") {
    return {
      descriptor: { format: "mermaid", data: detected.text, wrap: true },
      sourceMetadata: { key: "schauwerkImportFormat", value: "mermaid" },
    };
  }
  if (detected.kind === "json-canvas") {
    return {
      nativeImport: {
        schema_version: NATIVE_IMPORT_SCHEMA,
        format: "json-canvas-1.0",
        source: detected.value,
        title: currentTitle,
      },
      nativeCanvas: detected.value,
      sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
    };
  }
  if (detected.kind === "drawio") {
    const xml = validatedXml;
    return {
      nativeImport: {
        schema_version: NATIVE_IMPORT_SCHEMA,
        format: "drawio-xml",
        source: xml,
        title: currentTitle,
      },
      legacyXml: xml,
      sourceMetadata: { key: "schauwerkImportFormat", value: "drawio-xml" },
    };
  }
  if (detected.kind === "empty") {
    return { xml: emptyDrawioXml() };
  }
  throw new Error(
    "Format nicht erkannt. Unterstützt werden Schauwerk Representation, Mermaid, .canvas und draw.io/XML.",
  );
}

function replaceEditorFrame() {
  const previous = elements.frame;
  const frame = previous.cloneNode(false);
  // A hosted Canvas must receive its initial history preimage before user edits.
  frame.inert = activeEngine === "native" && Boolean(currentNativeCanvas);
  frame.removeAttribute("src");
  previous.replaceWith(frame);
  elements.frame = frame;
  nativeFrameReady = false;
  pendingNativeReadyStatus = null;
  nativeHistoryObservationMode = false;
  return frame;
}

function launch(load) {
  if (load?.nativeRepresentation || load?.nativeDocument || load?.nativeImport) {
    void launchNative(load);
    return;
  }
  launchLegacy(load);
}

function launchLegacy(load) {
  resetNativeHistory();
  invalidateLoadIntents();
  clearPreparedDownload();
  pendingExport = null;
  pendingLoad = load;
  currentRepresentation = null;
  currentNativeDocument = null;
  currentNativeCanvas = null;
  currentLegacyXml = typeof load?.xml === "string" ? load.xml : null;
  pendingLegacyFallback = null;
  elements.legacyFallbackButton.hidden = true;
  elements.nativeRetryButton.hidden = true;
  currentNativeUrl = null;
  currentNativeInputDigest = "";
  renderedRepresentation = null;
  nativeCanvasRenderStale = false;
  renderedNativeCanvasSnapshot = null;
  setEngineMode("legacy");
  pendingInitialCollisionSafeLayout = load?.sourceMetadata?.value === "mermaid";
  const sourceFormat = load?.sourceMetadata?.value;
  pendingCreationDefaults = sourceFormat === "mermaid" || sourceFormat === "json-canvas-1.0" || load?.xml === emptyDrawioXml();
  editorReady = false;
  const frame = replaceEditorFrame();
  showWorkspace();
  setStatus("Kompatibilitätseditor wird geladen …");
  requestAnimationFrame(() => {
    if (elements.frame !== frame) return;
    frame.src = EDITOR_URL;
  });
}

function nativeTokenFromUrl(value) {
  const nativeUrl = String(value || "");
  const prefix = `${PUBLIC_BASE_PATH}/native/`;
  const suffix = "/index.html";
  if (!nativeUrl.startsWith(prefix) || !nativeUrl.endsWith(suffix)) return "";
  const token = nativeUrl.slice(prefix.length, -suffix.length);
  return /^[0-9a-f]{32}$/.test(token) ? token : "";
}

async function launchNative(load, options = {}) {
  const loadIntent = invalidateLoadIntents();
  const preserveActiveFrame = Boolean(
    options.preserveActiveFrame && editorReady && currentNativeUrl,
  );
  // Only a new document resets history; native edits/undo use the
  // existing active frame as the transactional preimage.
  if (!preserveActiveFrame) resetNativeHistory();
  const activeFrame = elements.frame;
  const activeNativeUrl = currentNativeUrl;
  const activeRepresentation = currentRepresentation;
  const activeNativeDocument = currentNativeDocument;
  const activeNativeCanvas = currentNativeCanvas;
  const activeLegacyXml = currentLegacyXml;
  const activeRenderedRepresentation = renderedRepresentation;
  const activeNativeInputDigest = currentNativeInputDigest;
  const requestValue = load.nativeRepresentation || load.nativeDocument || load.nativeImport;
  clearPreparedDownload();
  pendingExport = null;
  pendingLoad = null;
  pendingInitialCollisionSafeLayout = false;
  pendingCreationDefaults = false;
  currentXml = null;
  currentRepresentation = load.nativeRepresentation || null;
  currentNativeDocument = load.nativeDocument || null;
  currentNativeCanvas = load.nativeCanvas || null;
  currentLegacyXml = typeof load.legacyXml === "string" ? load.legacyXml : null;
  pendingLegacyFallback = null;
  elements.legacyFallbackButton.hidden = true;
  elements.nativeRetryButton.hidden = true;
  if (!preserveActiveFrame) {
    activeSemanticPrintProfile = null;
    currentNativeUrl = null;
    currentNativeInputDigest = "";
    renderedRepresentation = null;
    nativeCanvasRenderStale = false;
  } else {
    nativeCanvasRenderStale = true;
  }
  setEngineMode("native");
  if (!preserveActiveFrame) editorReady = false;
  let frame = elements.frame;
  if (preserveActiveFrame) {
    frame.inert = true;
    frame.blur();
    setError("");
  } else {
    frame = replaceEditorFrame();
    showWorkspace();
  }
  setStatus(
    preserveActiveFrame
      ? "Änderung wird übernommen …"
      : "Schaubild wird geöffnet …",
  );

  const previousLaunch = nativeLaunchTail;
  let releaseLaunchTurn = () => {};
  let permanentRecovery = null;
  let permanentRecoveryOptions = null;
  let permanentRejectionMessage = "";
  let representationLayoutMigrationFailed = false;
  let launchOutcome = null;
  nativeLaunchTail = new Promise((resolve) => {
    releaseLaunchTurn = resolve;
  });

  try {
    await previousLaunch;
    if (loadIntent !== loadIntentGeneration) return;

    const headers = { "Content-Type": "application/json" };
    if (options.printProfile) headers["X-Schauwerk-Print-Profile"] = options.printProfile;
    if (nativeSupersedeToken) {
      headers["X-Schauwerk-Native-Supersede"] = nativeSupersedeToken;
    }
    const response = await fetch(NATIVE_API_PATH, {
      method: "POST",
      headers,
      body: JSON.stringify(requestValue),
    });
    let result;
    try {
      result = await response.json();
    } catch (_) {
      const renderError = new Error(
        "Nativer Renderer lieferte keine lesbare JSON-Antwort (HTTP "
        + response.status + ").",
      );
      renderError.nativeStatus = response.status;
      throw renderError;
    }
    const nativeUrl = String(result?.url || "");
    const nativeToken = nativeTokenFromUrl(nativeUrl);
    if (response.ok && nativeToken) {
      nativeSupersedeToken = nativeToken;
    }
    if (loadIntent !== loadIntentGeneration) return;
    if (!response.ok) {
      const renderError = new Error(
        typeof result?.error === "string" && result.error.trim()
          ? result.error
          : "Nativer Renderer hat die Eingabe abgelehnt (HTTP " + response.status + ").",
      );
      renderError.nativeStatus = response.status;
      throw renderError;
    }
    const inputDigest = String(result?.input_digest || "");
    if (
      !result ||
      result.renderer !== "schauwerk-native-diagram-v1" ||
      (result.print_profile || null) !== (options.printProfile || null) ||
      !/^[0-9a-f]{64}$/.test(inputDigest) ||
      !/^[0-9a-f]{32}$/.test(nativeToken)
    ) {
      throw new Error("Native Renderantwort verletzt den Schaubild-Vertrag.");
    }
    const representationLayoutSourceDigest = preserveActiveFrame
      ? activeNativeInputDigest
      : String(options.recoveryLayoutInputDigest || "");
    if (
      currentRepresentation
      && /^[0-9a-f]{64}$/.test(representationLayoutSourceDigest)
    ) {
      representationLayoutMigrationFailed = !migrateRepresentationLayoutOverrides(
        representationLayoutSourceDigest,
        inputDigest,
      );
    }
    currentNativeUrl = nativeUrl;
    activeSemanticPrintProfile = result.print_profile || null;
    currentNativeInputDigest = inputDigest;
    nativeCanvasRenderStale = false;
    renderedNativeCanvasSnapshot = nativeCanvasSnapshot(currentNativeCanvas);
    renderedRepresentation = currentRepresentation ? cloneJson(currentRepresentation) : null;
    if (options.syncRepresentationTitle && currentRepresentation?.title) {
      currentTitle = safeFilename(currentRepresentation.title);
    }
    let nativeDraftSaved = null;
    if (currentRepresentation) {
      nativeDraftSaved = saveNativeDraft(currentRepresentation);
      if (!nativeDraftSaved) {
        setStatus("Bereit · Quelle nicht lokal speicherbar");
      }
    } else if (currentNativeDocument && currentNativeCanvas) {
      if (!saveNativeCanvasDraft(currentNativeDocument, currentNativeCanvas)) {
        setStatus("Bereit · Dokument nicht lokal speicherbar");
      }
    } else if (currentLegacyXml && !saveDraft(currentLegacyXml)) {
      setStatus("Bereit · Original nicht lokal speicherbar");
    }
    editorReady = true;
    if (preserveActiveFrame) {
      frame = replaceEditorFrame();
      showWorkspace();
    }
    if (activeSemanticPrintProfile?.endsWith(",auto")) {
      frame.addEventListener("load", () => {
        if (frame === elements.frame) syncSemanticPrintState();
      }, { once: true });
    }
    frame.src = currentNativeUrl;
    setEngineMode("native");
    const readyStatus = (
      currentNativeCanvas
        ? "Bereit · Änderungen werden lokal gesichert"
        : (
            currentLegacyXml
              ? "Bereit · Original bleibt erhalten"
              : "Bereit · Inhalt und Ansicht bearbeitbar"
          )
    );
    if (nativeDraftSaved === false) {
      setStatus("Bereit · Quelle nicht lokal speicherbar");
    } else if (currentNativeCanvas && !nativeFrameReady) {
      pendingNativeReadyStatus = representationLayoutMigrationFailed
        ? readyStatus + " · gespeicherte Positionen konnten nicht übernommen werden"
        : readyStatus;
      setStatus("Ansicht wird geladen …");
    } else {
      setStatus(
        representationLayoutMigrationFailed
          ? readyStatus + " · gespeicherte Positionen konnten nicht übernommen werden"
          : readyStatus,
      );
    }
    launchOutcome = {
      ok: true,
      draftSaved: currentRepresentation ? nativeDraftSaved === true : null,
      errorMessage: (
        nativeDraftSaved === false
          ? "Änderung ist aktiv, konnte aber nicht lokal gespeichert werden. Vor dem Neuladen erneut versuchen."
          : ""
      ),
    };
    return launchOutcome;
  } catch (error) {
    if (loadIntent !== loadIntentGeneration) return;
    const nativeStatus = Number(error?.nativeStatus || 0);
    const launchErrorMessage = (
      error instanceof Error ? error.message : "Native Änderung konnte nicht gespeichert werden."
    );
    launchOutcome = {
      ok: false,
      draftSaved: null,
      errorMessage: launchErrorMessage,
    };
    if (options.layoutOnly && preserveActiveFrame) {
      // The request changed presentation only. Never mark the unchanged
      // semantic source as a failed edit or overwrite the user's draft.
      currentRepresentation = activeRepresentation;
      renderedRepresentation = activeRenderedRepresentation;
      currentNativeDocument = activeNativeDocument;
      currentNativeCanvas = activeNativeCanvas;
      currentLegacyXml = activeLegacyXml;
      currentNativeUrl = activeNativeUrl;
      currentNativeInputDigest = activeNativeInputDigest;
      nativeCanvasRenderStale = false;
      editorReady = true;
      if (elements.frame === activeFrame) activeFrame.inert = false;
      restoreSemanticPrintSelectors();
      setEngineMode("native");
      setError(launchErrorMessage + " Bisherige Ansicht bleibt aktiv.");
      setStatus("Layout nicht geändert");
      return launchOutcome;
    }
    const permanentCandidateRejection = (
      preserveActiveFrame
      && !options.recoveryAttempt
      && (nativeStatus === 413 || nativeStatus === 422)
    );
    const recoveryFallbackRepresentation = (
      options.recoveryFallbackRepresentation
      && typeof options.recoveryFallbackRepresentation === "object"
      && !Array.isArray(options.recoveryFallbackRepresentation)
    )
      ? options.recoveryFallbackRepresentation
      : null;
    const permanentRestoreRejection = Boolean(
      !preserveActiveFrame
      && !options.recoveryAttempt
      && recoveryFallbackRepresentation
      && (nativeStatus === 413 || nativeStatus === 422)
    );
    if (permanentCandidateRejection) {
      currentRepresentation = activeRenderedRepresentation
        ? cloneJson(activeRenderedRepresentation)
        : activeRepresentation;
      renderedRepresentation = activeRenderedRepresentation
        ? cloneJson(activeRenderedRepresentation)
        : null;
      currentNativeDocument = activeNativeDocument;
      currentNativeCanvas = activeNativeCanvas;
      currentLegacyXml = activeLegacyXml;
      currentNativeUrl = activeNativeUrl;
      currentNativeInputDigest = activeNativeInputDigest;
      nativeCanvasRenderStale = true;
      editorReady = true;
      elements.nativeRetryButton.hidden = true;
      if (elements.frame === activeFrame) activeFrame.inert = true;
      permanentRejectionMessage = (
        error instanceof Error ? error.message : "Native Änderung wurde abgelehnt."
      );
      if (activeNativeDocument && activeNativeCanvas && activeNativeUrl) {
        permanentRecovery = {
          nativeDocument: activeNativeDocument,
          nativeCanvas: activeNativeCanvas,
          sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
        };
        setEngineMode("native");
        setError(
          permanentRejectionMessage
          + " Die abgelehnte Änderung wurde verworfen; der letzte gültige Dokumentzustand wird neu gerendert.",
        );
        setStatus(
          "Native Änderung abgelehnt · letzter gültiger Dokumentzustand wird wiederhergestellt",
        );
      } else {
        nativeCanvasRenderStale = false;
        const restoredDraftSaved = currentRepresentation
          ? saveNativeDraft(currentRepresentation, currentTitle)
          : null;
        if (elements.frame === activeFrame) {
          frame = replaceEditorFrame();
          showWorkspace();
          frame.src = activeNativeUrl;
        }
        setEngineMode("native");
        setError(
          permanentRejectionMessage
          + " Die abgelehnte Änderung wurde verworfen; der letzte gültige Dokumentzustand ist wieder aktiv."
          + (
              restoredDraftSaved === false
                ? " Der lokale Entwurf konnte nicht auf diesen Zustand zurückgesetzt werden."
                : ""
            ),
        );
        setStatus(
          "Native Änderung abgelehnt · letzter gültiger Dokumentzustand wiederhergestellt"
          + (restoredDraftSaved === false ? " · lokaler Entwurf nicht aktualisiert" : ""),
        );
        return launchOutcome;
      }
    } else if (permanentRestoreRejection) {
      permanentRecovery = {
        nativeRepresentation: cloneJson(recoveryFallbackRepresentation),
        sourceMetadata: {
          key: "schauwerkImportFormat",
          value: "schauwerk-representation-input.v1",
        },
      };
      permanentRecoveryOptions = {
        syncRepresentationTitle: true,
        recoveryAttempt: true,
        recoveryFallbackTitle: options.recoveryFallbackTitle,
      };
      permanentRejectionMessage = (
        error instanceof Error ? error.message : "Gesicherter Inhaltsentwurf wurde abgelehnt."
      );
      setEngineMode("native");
      setError(
        permanentRejectionMessage
        + " Der gesicherte Kandidat ist ungültig; der letzte validierte Dokumentzustand wird wiederhergestellt.",
      );
      setStatus(
        "Gesicherter Inhaltsentwurf abgelehnt · letzter gültiger Dokumentzustand wird wiederhergestellt",
      );
    } else if (preserveActiveFrame) {
      currentNativeUrl = activeNativeUrl;
      nativeCanvasRenderStale = true;
      editorReady = true;
      if (elements.frame === activeFrame) activeFrame.inert = true;
      elements.nativeRetryButton.hidden = false;
      let nativeDraftSaved = null;
      let recoveryExport = "";
      if (currentNativeDocument && currentNativeCanvas) {
        nativeDraftSaved = saveNativeCanvasDraft(
          currentNativeDocument,
          currentNativeCanvas,
        );
        recoveryExport = ".canvas-Export enthält den aktuellen Dokumentzustand";
      } else if (currentRepresentation) {
        const recoveryTitle = (
          typeof currentRepresentation.title === "string"
          && currentRepresentation.title.trim()
        )
          ? currentRepresentation.title
          : currentTitle;
        nativeDraftSaved = saveNativeDraft(
          currentRepresentation,
          recoveryTitle,
          activeRenderedRepresentation
            ? {
                validRepresentation: activeRenderedRepresentation,
                validTitle: activeRenderedRepresentation.title || currentTitle,
                validInputDigest: activeNativeInputDigest,
              }
            : null,
        );
        recoveryExport = "Quellenexport enthält den aktuellen Inhaltsstand";
      }
      const draftErrorSuffix = (
        nativeDraftSaved === true
          ? " Der aktuelle Stand wurde zusätzlich lokal als Entwurf gesichert."
          : (
              nativeDraftSaved === false
                ? " Der aktuelle Stand konnte nicht lokal als Entwurf gespeichert werden."
                : ""
            )
      );
      const draftStatusSuffix = (
        nativeDraftSaved === true
          ? " · Entwurf lokal gesichert"
          : (nativeDraftSaved === false ? " · Entwurf lokal nicht speicherbar" : "")
      );
      if (nativeDraftSaved !== null) {
        launchOutcome.draftSaved = nativeDraftSaved;
      }
      if (nativeDraftSaved === false) {
        launchOutcome.errorMessage = (
          launchErrorMessage
          + " Der aktuelle Stand konnte nicht lokal gespeichert werden."
        );
      }
      setError(
        (error instanceof Error ? error.message : "Native Änderung konnte nicht gerendert werden.")
        + " Bestehende Ansicht bleibt sichtbar und gesperrt; "
        + recoveryExport
        + "."
        + draftErrorSuffix
        + " Mit „Neu rendern“ erneut versuchen.",
      );
      setStatus(
        "Native Änderung nicht neu gerendert · „Neu rendern“ zum Wiederholen"
        + draftStatusSuffix,
      );
      return launchOutcome;
    } else {
      editorReady = false;
      currentNativeUrl = null;
      let fallbackXml = currentLegacyXml;
      if (!fallbackXml && currentNativeCanvas) {
        try {
          fallbackXml = jsonCanvasToDrawioXml(currentNativeCanvas, {
            nodeFontSize: preferredNodeFontSize,
            edgeFontSize: edgeFontSizeFor(preferredNodeFontSize),
          });
        } catch (_) {
          fallbackXml = null;
        }
      }
      currentLegacyXml = null;
      setWorkspaceActive(false);
      elements.workspace.hidden = true;
      elements.startView.hidden = false;
      if (fallbackXml) {
        pendingLegacyFallback = fallbackXml;
        elements.legacyFallbackButton.hidden = false;
        setError(
          (error instanceof Error ? error.message : "Nativer Import wurde abgelehnt.")
          + " Das Original wurde nicht verändert. Legacy-Bearbeitung kann ausdrücklich geöffnet werden."
        );
        setStatus("Nativer Import abgelehnt · Legacy verfügbar");
      } else {
        setError(error instanceof Error ? error.message : "Native Darstellung konnte nicht geladen werden.");
        setStatus("Native Darstellung abgelehnt");
      }
    }
  } finally {
    releaseLaunchTurn();
  }

  if (permanentRecovery) {
    if (permanentRecoveryOptions?.recoveryFallbackTitle) {
      currentTitle = safeFilename(permanentRecoveryOptions.recoveryFallbackTitle);
    }
    await launchNative(
      permanentRecovery,
      permanentRecoveryOptions || { preserveActiveFrame: true, recoveryAttempt: true },
    );
    if (!nativeCanvasRenderStale && editorReady) {
      setError(
        permanentRejectionMessage
        + " Die abgelehnte Änderung wurde verworfen; der letzte gültige Dokumentzustand ist wieder aktiv.",
      );
      setStatus(
        "Native Änderung abgelehnt · letzter gültiger Dokumentzustand wiederhergestellt",
      );
    }
  }
  return launchOutcome;
}

async function retryNativeRender() {
  if (!nativeCanvasRenderStale || !editorReady || !currentNativeUrl) {
    elements.nativeRetryButton.hidden = true;
    setStatus("Keine fehlgeschlagene native Änderung zum erneuten Rendern");
    return;
  }
  let retryLoad = null;
  if (currentNativeDocument && currentNativeCanvas) {
    retryLoad = {
      nativeDocument: currentNativeDocument,
      nativeCanvas: currentNativeCanvas,
      sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
    };
  } else if (currentRepresentation) {
    retryLoad = {
      nativeRepresentation: currentRepresentation,
      sourceMetadata: {
        key: "schauwerkImportFormat",
        value: "schauwerk-representation-input.v1",
      },
    };
  }
  if (!retryLoad) {
    elements.nativeRetryButton.hidden = true;
    setStatus("Keine fehlgeschlagene native Änderung zum erneuten Rendern");
    return;
  }
  const syncRepresentationTitle = Boolean(
    retryLoad.nativeRepresentation && !retryLoad.nativeDocument
  );
  elements.nativeRetryButton.hidden = true;
  const pendingRebuild = pendingNativeRebuildHistory;
  const result = await launchNative(
    retryLoad,
    { preserveActiveFrame: true, syncRepresentationTitle },
  );
  if (pendingRebuild && pendingNativeRebuildHistory === pendingRebuild) {
    if (result?.ok) {
      if (nativeCanvasSnapshot(currentNativeCanvas) === pendingRebuild.incoming) {
        pushNativeHistory(nativeUndoStack, pendingRebuild.previous);
        nativeRedoStack = [];
      }
      pendingNativeRebuildHistory = null;
    } else if (!nativeCanvasRenderStale) {
      // A permanently rejected candidate was already restored by launchNative.
      pendingNativeRebuildHistory = null;
    }
    syncNativeHistoryControls();
  }
}

function loadPendingIntoEditor() {
  const base = {
    action: "load",
    autosave: 1,
    exportProtocol: true,
    title: currentTitle,
    libs: "general;flowchart",
    fit: 1,
    maxFitScale: 1,
    modified: "unsavedChanges",
    noExitBtn: 1,
  };
  postToEditor({ ...base, ...(pendingLoad || { xml: emptyDrawioXml() }) });
  pendingLoad = null;
}

function enforceReadableInitialScale(scale) {
  const steps = readabilityZoomStepCount(scale);
  for (let step = 0; step < steps; step += 1) {
    postToEditor({ action: "invokeAction", actionName: "zoomIn" });
  }
}

function requestCollisionSafeLayout() {
  postToEditor({
    action: "layout",
    layouts: [{ layout: "elkLayered", config: COLLISION_SAFE_LAYOUT_CONFIG }],
  });
}

function openPasted() {
  setError("");
  try {
    launch(prepareInput(elements.sourceInput.value, "Schaubild"));
  } catch (error) {
    setError(error instanceof Error ? error.message : "Eingabe konnte nicht geöffnet werden.");
  }
}

async function openFile(file) {
  setError("");
  if (!file) return;
  const loadIntent = invalidateLoadIntents();
  if (file.size > MAX_INPUT_BYTES) {
    setError("Die Datei ist zu groß (maximal 5 MB).\n");
    return;
  }
  try {
    const text = await file.text();
    if (loadIntent !== loadIntentGeneration) return;
    launch(prepareInput(text, file.name));
  } catch (error) {
    if (loadIntent !== loadIntentGeneration) return;
    setError(error instanceof Error ? error.message : "Datei konnte nicht geöffnet werden.");
  }
}

function nativeCanvasSnapshot(canvas) {
  if (!canvas || typeof canvas !== "object" || Array.isArray(canvas)) return null;
  try {
    return JSON.stringify(canvas, (_key, value) => {
      if (value === null || typeof value !== "object" || Array.isArray(value)) return value;
      return Object.fromEntries(
        Object.keys(value).sort().map((key) => [key, value[key]]),
      );
    });
  } catch (_) {
    return null;
  }
}

function nativeCanvasDiffersFromRendered(canvas) {
  if (!canvas) return false;
  const snapshot = nativeCanvasSnapshot(canvas);
  return (
    renderedNativeCanvasSnapshot === null
    || snapshot === null
    || snapshot !== renderedNativeCanvasSnapshot
  );
}

/** Bound an export copy to the painted native diagram, not the editor's pan reserve.
 * Keep the original bounds when live geometry cannot be measured reliably.
 */
function compactNativeExportViewBox(svg, clone) {
  try {
    if (svg.getAttribute("data-renderer") !== "schauwerk-native-diagram-v1") return;
    const original = svg.viewBox.baseVal;
    const { x, y, width, height } = original;
    if (![x, y, width, height].every(Number.isFinite) || width <= 0 || height <= 0) return;
    // The viewer updates all three attributes together. A partially updated
    // extent is not an authoritative basis for cropping.
    if (Number(svg.getAttribute("width")) !== width
        || Number(svg.getAttribute("height")) !== height) return;
    const rootMatrix = svg.getCTM();
    if (!rootMatrix) return;
    const inverse = rootMatrix.inverse();
    const strict = clone.classList.contains("is-relevance-only");
    const ignored = new Set(["title", "desc", "defs", "clipPath", "metadata"]);
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const element of svg.children) {
      if (ignored.has(element.localName)
          || element.hasAttribute("data-connection-handles")
          || (strict && element.matches("[data-source-kind].is-muted"))) continue;
      // The canonical semantic renderer has a page-filling backdrop.
      // It is retained in the copy, but must not define content bounds.
      if (element.localName === "rect" && !element.hasAttribute("data-source-kind")
          && !element.hasAttribute("stroke") && !element.hasAttribute("transform")
          && !element.hasAttribute("filter") && element.getAttribute("fill") === "#f8fafc"
          && Number(element.getAttribute("x") || 0) === 0
          && Number(element.getAttribute("y") || 0) === 0
          && Number(element.getAttribute("width")) === width
          && Number(element.getAttribute("height")) === height && x === 0 && y === 0) continue;
      if (typeof element.getBBox !== "function" || element.querySelector("[filter], [mask]")
          || element.hasAttribute("filter") || element.hasAttribute("mask")) return;
      const matrix = element.getCTM();
      if (!matrix) return;
      const local = inverse.multiply(matrix);
      const box = element.getBBox();
      if (![box.x, box.y, box.width, box.height].every(Number.isFinite)) return;
      if (box.width === 0 && box.height === 0) continue;
      for (const px of [box.x, box.x + box.width]) {
        for (const py of [box.y, box.y + box.height]) {
          const tx = local.a * px + local.c * py + local.e;
          const ty = local.b * px + local.d * py + local.f;
          if (!Number.isFinite(tx) || !Number.isFinite(ty)) return;
          minX = Math.min(minX, tx); minY = Math.min(minY, ty);
          maxX = Math.max(maxX, tx); maxY = Math.max(maxY, ty);
        }
      }
    }
    if (![minX, minY, maxX, maxY].every(Number.isFinite)) return;
    // SVG getBBox does not reliably include marker/stroke extents in Safari.
    // 24 user units retain the renderer's bounded arrowheads and strokes.
    const inset = 24;
    const stable = value => Math.abs(value - Math.round(value)) < 1e-7 ? Math.round(value) : value;
    const left = Math.max(x, Math.floor(stable(minX) - inset));
    const top = Math.max(y, Math.floor(stable(minY) - inset));
    const right = Math.min(x + width, Math.ceil(stable(maxX) + inset));
    const bottom = Math.min(y + height, Math.ceil(stable(maxY) + inset));
    if (!(right > left && bottom > top)) return;
    const w = right - left, h = bottom - top;
    if (w >= width && h >= height) return;
    clone.setAttribute("viewBox", [left, top, w, h].join(" "));
    clone.setAttribute("width", String(w));
    clone.setAttribute("height", String(h));
  } catch (_) {
    // Unknown or detached geometry: keep the complete original export.
  }
}

function serializeNativeFrameSvg({ stripInputDigest = false, preserveRelationView = false, compact = false } = {}) {
  try {
    const svg = elements.frame.contentDocument?.querySelector("#nativeDiagram");
    if (
      !svg ||
      svg.namespaceURI !== "http://www.w3.org/2000/svg" ||
      svg.localName !== "svg"
    ) {
      return null;
    }
    const clone = svg.cloneNode(true);
    // Editor-only pointer hit targets and connection handles are not content.
    for (const overlay of clone.querySelectorAll?.(
      '[data-connection-handles], path.native-edge-hit'
    ) || []) overlay.remove();
    // SVG and raster downloads cannot depend on the viewer's external CSS.
    // Offline HTML intentionally keeps the complete graph for later interaction.
    if (preserveRelationView) {
      const strict = clone.classList?.contains("is-relevance-only");
      const focused = clone.classList?.contains("is-relation-focused");
      if (strict || focused) {
        for (const muted of clone.querySelectorAll?.("[data-source-kind].is-muted") || []) {
          if (strict) muted.remove();
          else muted.setAttribute("opacity", "0.17");
        }
        stripInputDigest = true;
      }
    }
    if (compact) compactNativeExportViewBox(svg, clone);
    clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
    if (stripInputDigest) clone.removeAttribute("data-input-digest");
    return '<?xml version="1.0" encoding="UTF-8"?>\n'
      + new XMLSerializer().serializeToString(clone)
      + "\n";
  } catch (_) {
    return null;
  }
}


/** Rasterize once for native PDF and PNG; cap size for Safari/mobile memory. */
async function renderedImageToRasterCanvas(imageBlob) {
  if (!(imageBlob instanceof Blob) || imageBlob.size > 24 * 1024 * 1024) {
    throw new Error("Bildquelle ist ungültig oder zu groß.");
  }
  const imageUrl = URL.createObjectURL(imageBlob);
  try {
    const image = new Image();
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = () => reject(new Error("Diagramm konnte nicht als Bild geladen werden."));
      image.src = imageUrl;
    });
    const sourceWidth = image.naturalWidth;
    const sourceHeight = image.naturalHeight;
    if (!(sourceWidth > 0 && sourceHeight > 0)) {
      throw new Error("Diagramm hat keine gültige Größe.");
    }
    const baseScale = imageBlob.type.startsWith("image/svg+xml") ? 3 : 1;
    const scale = Math.min(baseScale, 5200 / Math.max(sourceWidth, sourceHeight),
      Math.sqrt(16000000 / (sourceWidth * sourceHeight)));
    const width = Math.max(1, Math.round(sourceWidth * scale));
    const height = Math.max(1, Math.round(sourceHeight * scale));
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d", { alpha: false });
    if (!context) throw new Error("Bildfläche konnte nicht angelegt werden.");
    context.fillStyle = "#ffffff";
    context.fillRect(0, 0, width, height);
    context.drawImage(image, 0, 0, width, height);
    return canvas;
  } finally {
    URL.revokeObjectURL(imageUrl);
  }
}

/** Export a rendered diagram to local PDF without an external service. */
function readPdfOptions() {
  const size = document.querySelector("#pdfPaperSize")?.value === "A3" ? "A3" : "A4";
  const marginMm = document.querySelector("#pdfMargin")?.value === "0" ? 0 : 5;
  const requestedFont = Number(document.querySelector("#pdfTargetFont")?.value);
  const requestedOrientation = document.querySelector("#pdfOrientation")?.value;
  const orientation = ["portrait", "landscape"].includes(requestedOrientation) ? requestedOrientation : "auto";
  return { size, marginMm, orientation, targetFont: [8, 9, 10, 12, 14].includes(requestedFont) ? requestedFont : 9 };
}

function selectedSemanticPrintProfile() {
  const options = readPdfOptions();
  const font = document.querySelector("#semanticPrintFont").value;
  return ["auto", "12", "14", "16", "18", "20", "24"].includes(font)
    ? [options.size, options.orientation, options.marginMm, font].join(",")
    : null;
}

function syncSemanticPrintState() {
  const state = document.querySelector("#semanticPrintState");
  if (!activeSemanticPrintProfile || activeEngine !== "native" || !currentNativeUrl) {
    state.textContent = "Standardlayout aktiv · Drucklayout bei Bedarf berechnen.";
    return;
  }
  const [size, orientation, margin, font] = activeSemanticPrintProfile.split(",");
  const direction = {auto: "Automatisch", portrait: "Hochformat", landscape: "Querformat"};
  const pending = activeSemanticPrintProfile !== selectedSemanticPrintProfile();
  let fontLabel = font === "auto" ? "automatisch" : font;
  if (font === "auto") {
    try {
      const rendered = elements.frame.contentDocument?.querySelector('svg[data-print-font-mode="auto"]');
      const data = rendered?.dataset;
      if (data?.inputDigest === currentNativeInputDigest && data.printPaper === size
          && data.printOrientation === orientation && data.printMarginMm === margin) {
        fontLabel += " (" + data.printFontSize + ")";
        if (data.printFontSearchComplete === "false") fontLabel += " · Suche zeitlich begrenzt";
      }
    } catch (_) { /* The replacement frame may still be loading. */ }
  }
  state.textContent = "Aktiv: " + size + " · " + direction[orientation] + " · "
    + margin + " mm · Schrift " + fontLabel
    + (pending ? " · Änderungen noch nicht angewendet." : "");
}

function restoreSemanticPrintSelectors() {
  if (!activeSemanticPrintProfile) return;
  const [size, orientation, margin, font] = activeSemanticPrintProfile.split(",");
  document.querySelector("#pdfPaperSize").value = size;
  document.querySelector("#pdfOrientation").value = orientation;
  document.querySelector("#pdfMargin").value = margin;
  document.querySelector("#semanticPrintFont").value = font;
}

async function rebuildSemanticPrintLayout(useProfile) {
  if (
    activeEngine !== "native" || !editorReady || nativeCanvasRenderStale
    || !supportsSemanticPrint(currentRepresentation)
  ) {
    setStatus("Diagramm noch nicht bereit");
    return;
  }
  const profile = useProfile ? selectedSemanticPrintProfile() : null;
  const load = {
    nativeRepresentation: currentRepresentation,
    sourceMetadata: { key: "schauwerkImportFormat", value: "schauwerk-representation-input.v1" },
  };
  document.querySelector("#semanticPrintButton").closest("details")?.removeAttribute("open");
  const result = await launchNative(load, {
    preserveActiveFrame: true, layoutOnly: true, printProfile: profile,
  });
  if (result?.ok) {
    setStatus(profile ? "Drucklayout berechnet · Quelle unverändert" : "Standardlayout aktiv");
  }
}

async function renderedImageToPdfBlob(imageBlob, measure = null) {
  const options = readPdfOptions();
  const canvas = await renderedImageToRasterCanvas(imageBlob);
  const prefix = "data:image/jpeg;base64,";
  const jpeg = canvas.toDataURL("image/jpeg", 0.94);
  if (!jpeg.startsWith(prefix) || jpeg.length > 44 * 1024 * 1024) {
    throw new Error("PDF-Rasterbild konnte nicht erzeugt werden.");
  }
  const bytes = Uint8Array.from(atob(jpeg.slice(prefix.length)), (char) => char.charCodeAt(0));
  if (measure) measure(canvas, options);
  return jpegToPdfBlob(bytes, canvas.width, canvas.height, options);
}

/** Export a high-resolution native PNG using the same bounded raster path. */
async function renderedImageToPngBlob(imageBlob) {
  const canvas = await renderedImageToRasterCanvas(imageBlob);
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (!blob || blob.type !== "image/png" || blob.size === 0 ||
          blob.size > 64 * 1024 * 1024) {
        reject(new Error("PNG-Rasterbild konnte nicht erzeugt werden."));
      } else {
        resolve(blob);
      }
    }, "image/png");
  });
}

/** Build one offline HTML file from the current Canvas model and its live SVG. */
async function exportOfflineHtml() {
  if (activeEngine !== "native" || !currentNativeCanvas) {
    setStatus("HTML (offline) ist nur für JSON-Canvas-Dokumente verfügbar");
    return;
  }
  if (nativeCanvasRenderStale) {
    setStatus("Aktuelle Darstellung ist nach Renderfehler nicht synchron · HTML (offline) nicht möglich · .canvas bleibt verfügbar");
    return;
  }
  const requestedVersion = exportRequestVersion;
  const liveSvg = serializeNativeFrameSvg({ stripInputDigest: true });
  if (liveSvg === null) {
    setStatus("Aktuelle SVG-Ausgabe konnte nicht gelesen werden");
    return;
  }
  const body = JSON.stringify({
    schema_version: "schauwerk-native-offline-html-request.v1",
    title: currentTitle,
    canvas: currentNativeCanvas,
    svg: liveSvg,
  });
  if (new Blob([body]).size > OFFLINE_HTML_MAX_REQUEST_BYTES) {
    setStatus("HTML (offline) abgelehnt: Dokument überschreitet die Exportgrenze");
    return;
  }
  setStatus("HTML (offline) wird vorbereitet …");
  try {
    const response = await fetch(OFFLINE_HTML_API_PATH, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
    if (!response.ok) {
      const rejected = await response.json().catch(() => ({}));
      throw new Error(rejected?.error || "HTML (offline) konnte nicht erzeugt werden");
    }
    if (response.headers.get("X-Schauwerk-Offline-Html-Schema") !== OFFLINE_HTML_SCHEMA) {
      throw new Error("Ausgabeformat ist unerwartet");
    }
    const bytes = await response.arrayBuffer();
    if (!bytes.byteLength || bytes.byteLength > OFFLINE_HTML_MAX_BYTES) {
      throw new Error("Ausgabe überschreitet die Exportgrenze");
    }
    if (requestedVersion !== exportRequestVersion) return;
    prepareDownload(
      new Blob([bytes], { type: "text/html;charset=utf-8" }),
      safeFilename(currentTitle) + ".html",
      "HTML (offline)",
    );
    setStatus("HTML (offline) aus aktuellem Canvas-Dokument bereit");
  } catch (error) {
    if (requestedVersion === exportRequestVersion) {
      setStatus("HTML (offline) abgelehnt: " + (error?.message || "unbekannter Fehler"));
    }
  }
}

async function exportNative(format) {
  const rasterExport = format === "pdf" || format === "png";
  const requestedVersion = exportRequestVersion;
  const requestedTitle = safeFilename(currentTitle);
  if (!editorReady || (!currentRepresentation && !currentNativeDocument && !currentNativeCanvas && !currentLegacyXml) || !currentNativeUrl) {
    setStatus("Schaubild ist noch nicht bereit");
    return;
  }
  clearPreparedDownload();
  if (format === "drawio") {
    if (currentNativeCanvas) {
      const source = JSON.stringify(currentNativeCanvas, null, 2) + "\n";
      prepareDownload(
        new Blob([source], { type: "application/json;charset=utf-8" }),
        safeFilename(currentTitle) + ".canvas",
        "JSON Canvas",
      );
      setStatus("Bearbeitete .canvas-Datei bereit");
      return;
    }
    if (currentLegacyXml) {
      prepareDownload(
        new Blob([currentLegacyXml], { type: "application/xml;charset=utf-8" }),
        safeFilename(currentTitle) + ".drawio",
        "Originalprojekt",
      );
      setStatus("Unverändertes draw.io-Original bereit");
      return;
    }
    const source = JSON.stringify(currentRepresentation, null, 2) + "\n";
    prepareDownload(
      new Blob([source], { type: "application/json;charset=utf-8" }),
      safeFilename(currentTitle) + ".schauwerk.json",
      "Quelle",
    );
    setStatus("Kanonische Quelle bereit");
    return;
  }
  if (format === "html-offline") {
    await exportOfflineHtml();
    return;
  }
  if (format !== "svg" && !rasterExport) {
    setStatus("Exportformat wird nicht unterstützt");
    return;
  }
  if ((currentNativeCanvas || currentRepresentation) && nativeCanvasRenderStale) {
    setStatus(
      currentNativeCanvas
        ? "Aktuelle SVG-Ausgabe ist nach Renderfehler nicht synchron · .canvas bleibt verfügbar"
        : "Aktuelle SVG-Ausgabe ist nach Renderfehler nicht synchron · Quelle bleibt verfügbar",
    );
    return;
  }
  const liveSvg = serializeNativeFrameSvg({
    stripInputDigest: currentNativeCanvas
      ? nativeCanvasDiffersFromRendered(currentNativeCanvas)
      : true,
    preserveRelationView: true,
    compact: true,
  });
  if (liveSvg !== null) {
    try {
      const svgBlob = new Blob([liveSvg], { type: "image/svg+xml;charset=utf-8" });
      let paperSize = "";
      const measure = (canvas, options) => {
        const svg = new DOMParser().parseFromString(liveSvg, "image/svg+xml").documentElement;
        const minimum = printOverviewMetrics(svg, options, canvas)?.minimumPt;
        if (minimum) paperSize = " · Kleinste Schrift ca. " + minimum.toFixed(1).replace(".", ",") + " pt";
      };
      const result = format === "pdf" ? await renderedImageToPdfBlob(svgBlob, measure)
        : format === "png" ? await renderedImageToPngBlob(svgBlob) : svgBlob;
      if (requestedVersion !== exportRequestVersion) return;
      prepareDownload(result, requestedTitle + "." + format, format.toUpperCase());
      setStatus(format === "pdf"
        ? "PDF aus aktueller nativer Darstellung bereit" + paperSize
        : format === "png" ? "PNG aus aktueller nativer Darstellung bereit"
        : currentNativeCanvas
          ? "SVG aus aktuellem Canvas-Dokument bereit"
          : "SVG aus aktueller nativer Darstellung bereit");
    } catch (_) {
      if (requestedVersion === exportRequestVersion) {
        setStatus(format.toUpperCase() + " konnte nicht vorbereitet werden");
      }
    }
    return;
  }
  if (currentNativeCanvas) {
    setStatus("Aktuelle SVG-Ausgabe konnte nicht gelesen werden");
    return;
  }
  const assetUrl = currentNativeUrl.replace(/index\.html$/, "diagram.svg");
  try {
    const response = await fetch(assetUrl, { cache: "no-store" });
    if (!response.ok) throw new Error("SVG konnte nicht gelesen werden.");
    const svg = await response.text();
    const svgBlob = new Blob([svg], { type: "image/svg+xml;charset=utf-8" });
    const result = format === "pdf" ? await renderedImageToPdfBlob(svgBlob)
      : format === "png" ? await renderedImageToPngBlob(svgBlob) : svgBlob;
    if (requestedVersion !== exportRequestVersion) return;
    prepareDownload(result, requestedTitle + "." + format, format.toUpperCase());
    setStatus(format.toUpperCase() + " aus vollständiger Serveransicht bereit");
  } catch (_) {
    if (requestedVersion === exportRequestVersion) {
      setStatus(format === "pdf" ? "PDF konnte nicht vorbereitet werden"
        : format === "png" ? "PNG konnte nicht vorbereitet werden" : "SVG konnte nicht vorbereitet werden");
    }
  }
}

/** Measure protected elements in source user coordinates, including transforms. */
function printProtectedBoxes(svg) {
  if (!svg) return [];
  try {
    const inverse = svg.getScreenCTM()?.inverse();
    if (!inverse) return [];
    const strict = svg.classList.contains("is-relevance-only");
    const result = [];
    for (const group of [svg, ...svg.querySelectorAll("g[data-source-kind][data-source-id]")]) {
      if (strict && group.classList.contains("is-muted")) continue;
      const kind = group === svg ? "document" : group.dataset.sourceKind;
      // A Canvas group is a spanning background. Protect its caption, not
      // the entire envelope, so it need not occupy a redundant appendix page.
      const items = kind === "node" && group.dataset.canvasType !== "group" ? [group]
        : [...group.children].filter(element => element.localName === "text");
      for (const [index, element] of items.entries()) {
        const matrix = element.getScreenCTM();
        const b = element.getBBox();
        if (!matrix || ![b.x, b.y, b.width, b.height].every(Number.isFinite)
            || b.width <= 0 || b.height <= 0) continue;
        const m = inverse.multiply(matrix);
        const points = [b.x, b.x + b.width].flatMap(x => [b.y, b.y + b.height]
          .map(y => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]));
        const x = points.map(p => p[0]), y = points.map(p => p[1]);
        if (![...x, ...y].every(Number.isFinite)) continue;
        result.push({ kind, id: group.dataset.sourceId || "", index,
          left: Math.min(...x), right: Math.max(...x),
          top: Math.min(...y), bottom: Math.max(...y) });
      }
    }
    return result;
  } catch (_) {
    return [];
  }
}

/** Estimate nominal text size on the one-page vector overview.
 * Use the same physical page box as the print stylesheet (.5mm tolerance). */
function printOverviewMetrics(svg, options, raster = null) {
  const bounds = (svg.getAttribute("viewBox") || "").trim()
    .split(/[\s,]+/).map(Number);
  if (bounds.length !== 4 || !bounds.every(Number.isFinite)
      || bounds[2] <= 0 || bounds[3] <= 0) return null;
  const page = pdfPageGeometry(raster?.width || bounds[2], raster?.height || bounds[3], options);
  const strict = svg.classList.contains("is-relevance-only");
  let sourceFont = Infinity;
  for (const element of svg.querySelectorAll("text")) {
    if (strict && element.closest(".is-muted")) continue;
    const size = Number(element.getAttribute("font-size"));
    if (Number.isFinite(size) && size > 0) sourceFont = Math.min(sourceFont, size);
  }
  // The compact export viewBox is the source coordinate system. The JPEG
  // is placed at its rounded pixel aspect ratio, without the CSS print inset.
  const fit = raster
    ? Math.min(page.contentWidth / raster.width, page.contentHeight / raster.height)
      * Math.min(raster.width / bounds[2], raster.height / bounds[3])
    : Math.min(page.contentWidth / bounds[2], (page.contentHeight - .5 * 72 / 25.4) / bounds[3]);
  return { bounds, page, sourceFont: Number.isFinite(sourceFont) ? sourceFont : null,
    minimumPt: Number.isFinite(sourceFont) ? sourceFont * fit : null };
}

/** Plan readable detail tiles from immutable bounds and physical page profile. */
function planReadableTiles(svg, options) {
  const overview = printOverviewMetrics(svg, options);
  if (!overview) return null;
  const { bounds, page, minimumPt } = overview;
  // A readable overview needs no tile captions or seam overlap. Otherwise
  // reserving the caption could create a wholly unnecessary extra page.
  if (minimumPt !== null && minimumPt >= options.targetFont) return null;
  const preferred = readablePagePlan(overview, options);
  if (options.orientation !== "auto") return preferred;
  const alternate = pdfPageGeometry(bounds[2], bounds[3], {
    ...options, orientation: page.pageWidth > page.pageHeight ? "portrait" : "landscape",
  });
  const other = readablePagePlan({ ...overview, page: alternate }, options);
  if (!other || other.tooDense) return preferred;
  if (!preferred || preferred.tooDense) return other;
  // Never save paper by moving complete cards or captions into an appendix.
  if (other.uncovered.length !== preferred.uncovered.length) {
    return other.uncovered.length < preferred.uncovered.length ? other : preferred;
  }
  return other.columns * other.rows < preferred.columns * preferred.rows ? other : preferred;
}

function readablePagePlan({ bounds, page, sourceFont }, options) {
  const protectedBoxes = options.protectedBoxes || [];
  const scale = options.targetFont / (sourceFont ?? 14);
  // 6mm page caption plus 0.5mm print tolerance are physical space, not
  // an extra scale reduction after computing the target font.
  const maxWidth = page.contentWidth / scale;
  const maxHeight = (page.contentHeight - 6.5 * 72 / 25.4) / scale;
  const [left, top, width, height] = bounds;
  const x = printAxisTiles(left, width, maxWidth, 320, .22,
    protectedBoxes.map(b => [b.left, b.right]));
  const y = printAxisTiles(top, height, maxHeight, 120, .14,
    protectedBoxes.map(b => [b.top, b.bottom]));
  if (!x || !y || x.length * y.length > 16) return { tooDense: true };
  if (x.length * y.length <= 1) return null;
  const uncovered = protectedBoxes.filter(b =>
    !x.some(([a, z]) => a <= b.left && z >= b.right)
    || !y.some(([a, z]) => a <= b.top && z >= b.bottom));
  return { x, y, columns: x.length, rows: y.length, uncovered, protectedBoxes, pageClass: page.pageClass };
}

/** Cover the entire extent with bounded overlapping intervals. Prefer seams
 * which leave each protected box fully on at least one of the adjacent pages.
 * The uniform grid remains the deterministic fallback. */
function printAxisTiles(start, length, maximum, overlapLimit, ratio, boxes) {
  const end = start + length;
  if (length <= maximum) return [[start, end]];
  for (let count = 2; count <= 16; count += 1) {
    const step = length / count;
    const overlap = Math.min(overlapLimit, step * ratio, maximum - step);
    if (overlap < 0 || step + (count > 2 ? overlap : overlap / 2) > maximum) continue;
    const half = overlap / 2;
    const crossings = boxes.filter(([a, b]) => b - a > overlap);
    const starts = crossings.map(([a]) => a + half).sort((a, b) => a - b);
    const ends = crossings.map(([, b]) => b - half).sort((a, b) => a - b);
    const rank = (values, value, inclusive) => {
      let lo = 0, hi = values.length;
      while (lo < hi) {
        const mid = (lo + hi) >>> 1;
        if (values[mid] < value || (inclusive && values[mid] === value)) lo = mid + 1;
        else hi = mid;
      }
      return lo;
    };
    const cuts = [start];
    for (let i = 1; i < count; i += 1) {
      const ideal = start + i * step;
      const previous = cuts[i - 1];
      // Retain enough room for every remaining page, including seam overlap.
      const lower = Math.max(previous + step * .35,
        end - (count - i) * (maximum - overlap) - half);
      const upper = Math.min(end - (count - i) * step * .35,
        previous + maximum - (i === 1 ? half : overlap));
      if (lower > upper) break;
      const candidates = [ideal, lower, upper, ...starts, ...ends];
      let best = Math.max(lower, Math.min(upper, ideal));
      let bestCost = Infinity;
      for (const raw of candidates) {
        const cut = Math.max(lower, Math.min(upper, raw));
        const crossing = rank(starts, cut, false) - rank(ends, cut, true);
        const cost = crossing * 100 + Math.abs(cut - ideal) / step;
        if (cost < bestCost) { best = cut; bestCost = cost; }
      }
      cuts.push(best);
    }
    cuts.push(end);
    if (cuts.length !== count + 1) continue;
    const tiles = cuts.slice(0, -1).map((cut, i) => [
      cut - (i ? half : 0), cuts[i + 1] + (i + 1 < count ? half : 0),
    ]);
    if (tiles.every(([a, b]) => b > a && b - a <= maximum + 1e-6)) {
      // Expand shorter edge tiles rather than changing the physical scale.
      // Every tile retains its entire originally planned interval.
      // Allow for stroke width and rounding on either side of the seam.
      const span = Math.min(maximum, Math.max(...tiles.map(([a, b]) => b - a)) + 8);
      return tiles.map(([a, b]) => {
        const left = Math.max(start, Math.min(end - span, (a + b - span) / 2));
        return [left, left + span];
      });
    }
  }
  return null;
}

/** Only the print copy is tiled; the source SVG and document stay unchanged. */
function buildReadableTiles(printDocument, vector, plan) {
  const host = printDocument.createElement("div");
  host.className = "print-tile-pages";
  const edgeBoxes = new Map();
  const cardBoxes = new Map();
  for (const b of plan.protectedBoxes) {
    if (b.kind === "node") cardBoxes.set(b.id, b);
    if (b.kind !== "edge") continue;
    const list = edgeBoxes.get(b.id) || [];
    list.push(b);
    edgeBoxes.set(b.id, list);
  }
  const uncovered = new Set(plan.uncovered);
  for (let row = 0; row < plan.rows; row += 1) {
    for (let column = 0; column < plan.columns; column += 1) {
      const tile = printDocument.createElement("section");
      tile.className = "print-tile-page";
      const index = row * plan.columns + column + 1;
      const total = plan.rows * plan.columns;
      const caption = printDocument.createElement("header");
      caption.className = "print-tile-caption";
      const neighbors = [
        column > 0 ? "← " + (index - 1) : "",
        column + 1 < plan.columns ? "→ " + (index + 1) : "",
        row > 0 ? "↑ " + (index - plan.columns) : "",
        row + 1 < plan.rows ? "↓ " + (index + plan.columns) : "",
      ].filter(Boolean);
      caption.textContent = "Seite " + index + "/" + total + " · Zeile "
        + (row + 1) + "/" + plan.rows + " · Spalte " + (column + 1)
        + "/" + plan.columns + " · Anschluss: " + neighbors.join("  ");
      tile.appendChild(caption);
      const svg = printDocument.importNode(vector, true);
      const [minX, maxX] = plan.x[column];
      const [minY, maxY] = plan.y[row];
      svg.setAttribute("viewBox", [minX, minY, maxX - minX, maxY - minY].join(" "));
      svg.setAttribute("width", "100%");
      svg.setAttribute("height", "100%");
      // Omit clipped repetitions only if the entire card is on another
      // sheet. Keep spanning groups, routes and uncovered originals intact.
      for (const card of svg.querySelectorAll('g[data-canvas-type="text"]')) {
        const b = cardBoxes.get(card.dataset.sourceId);
        if (!b || uncovered.has(b)) continue;
        // Outside the seam the original passive SVG stays intact, including
        // off-screen nodes in sparse regions of a large canvas.
        if (b.right <= minX || b.left >= maxX || b.bottom <= minY || b.top >= maxY) continue;
        if (minX > b.left || maxX < b.right || minY > b.top || maxY < b.bottom) card.remove();
      }
      // An edge label must be visible as a whole, not as clipped letters on
      // multiple pages. Keep the route and remove only its off-page text.
      // If no tile contains a semantic label, the text appendix carries it.
      for (const group of svg.querySelectorAll('g[data-source-kind="edge"]')) {
        const boxes = edgeBoxes.get(group.dataset.sourceId);
        if (!boxes) continue;
        const labels = [...group.children].filter(element => element.localName === "text");
        for (const b of boxes) {
          if (minX <= b.left && maxX >= b.right && minY <= b.top && maxY >= b.bottom) continue;
          // Never remove a label from every page unless the already bound
          // appendix actually contains its complete canonical text.
          if (uncovered.has(b) && !plan.fallbackIds?.has("edge:" + b.id)) continue;
          labels[b.index]?.remove();
        }
      }
      tile.appendChild(svg);
      host.appendChild(tile);
    }
  }
  return host;
}

/** Complement only incomplete visible text, without changing the live graph. */
function buildPrintTextAppendix(printDocument, vector, representation) {
  return buildPrintTextAppendixWithCoverage(printDocument, vector, representation, []);
}

function buildPrintTextAppendixWithCoverage(printDocument, vector, representation, uncovered) {
  const canvas = representation?.canvas;
  if (!canvas && (!Array.isArray(representation?.nodes)
      || !Array.isArray(representation?.edges))) return null;
  const comparable = (value) => String(value ?? "").replace(/\s/gu, "");
  const complete = (value, element) => comparable(value) === comparable(element?.textContent);
  // Standard cards emit a 700-weight kind badge before the actual title;
  // adaptive cards reserve weight 700 for the title. Select the last matching text.
  const textAt = (group, weight = null) => [...group.children].filter(
    (element) => element.localName === "text"
      && (weight === null || element.getAttribute("font-weight") === weight),
  ).pop();
  const strict = vector.classList.contains("is-relevance-only");
  const groups = new Map([...vector.querySelectorAll("g[data-source-kind][data-source-id]")]
    .filter((group) => !strict || !group.classList.contains("is-muted"))
    .map((group) => [group.dataset.sourceKind + ":" + group.dataset.sourceId, group]));
  const section = printDocument.createElement("section");
  section.className = "print-text-appendix";
  const title = printDocument.createElement("h2");
  title.textContent = "Vollständige Texte";
  section.appendChild(title);
  const add = (kind, id, heading, detail) => {
    const article = printDocument.createElement("article");
    article.dataset.sourceKind = kind;
    article.dataset.sourceId = id;
    const label = printDocument.createElement("h3");
    label.textContent = heading;
    article.appendChild(label);
    if (detail) {
      const paragraph = printDocument.createElement("p");
      paragraph.textContent = detail;
      article.appendChild(paragraph);
    }
    section.appendChild(article);
  };
  const split = new Set(uncovered.map(b => b.kind + ":" + b.id));
  if (canvas) {
    // Match the exact rendered kind and ID. Never recover a hidden caption
    // from the source in relevance-only mode. Markdown is literal text here.
    const supplement = (kind, item, value, name) => {
      const key = kind + ":" + item.id;
      const group = groups.get(key);
      if (value && group && (split.has(key) || group.dataset.textTruncated === "true")) {
        add(kind, item.id, name + " · " + item.id, value);
      }
    };
    for (const item of canvas.nodes || []) {
      const value = item.type === "file" ? item.file : item.type === "link" ? item.url
        : item.type === "group" ? item.label : item.text;
      supplement("node", item, value, item.type === "group" ? "Gruppe" : "Karte");
    }
    for (const item of canvas.edges || []) supplement("edge", item, item.label, "Verbindung");
    return section.children.length > 1 ? section : null;
  }
  if (split.has("document:") || !complete(representation.title, textAt(vector, "750"))
      || !complete(representation.purpose, textAt(vector, "400"))) {
    add("document", representation.id, representation.title, representation.purpose);
  }
  for (const item of representation.groups || []) {
    const group = groups.get("group:" + item.id);
    // Both renderers emit a single direct caption; their font weights differ.
    if (group && (split.has("group:" + item.id) || !complete(item.label, textAt(group)))) {
      add("group", item.id, "Gruppe: " + item.label, "");
    }
  }
  const visibleLabels = new Map();
  for (const item of representation.nodes) {
    const group = groups.get("node:" + item.id);
    if (!group) continue;
    visibleLabels.set(item.id, item.label);
    if (split.has("node:" + item.id) || group.hasAttribute("data-text-overflow")
        || !complete(item.label, textAt(group, "700"))
        || !complete(item.summary, textAt(group, "400"))) {
      add("node", item.id, item.label, item.summary);
    }
  }
  for (const item of representation.edges) {
    const group = groups.get("edge:" + item.id);
    if (!group || (!split.has("edge:" + item.id) && !group.hasAttribute("data-text-overflow")
        && complete(item.label, textAt(group)))) continue;
    add("edge", item.id,
      (visibleLabels.get(item.from) || item.from) + " → "
        + (visibleLabels.get(item.to) || item.to), item.label);
  }
  return section.children.length > 1 ? section : null;
}

function updatePdfPreviewSummary() {
  const menu = document.querySelector(".workspace-export-menu");
  const output = document.querySelector("#pdfPreviewSummary");
  if (!menu?.open || !output) return;
  output.textContent = "";
  if (activeEngine !== "native" || !editorReady || nativeCanvasRenderStale) {
    output.textContent = activeEngine === "native"
      ? "Druckvorschau verfügbar, sobald die aktuelle Darstellung bereit ist."
      : "Bild-PDF für den Kompatibilitätseditor.";
    return;
  }
  try {
    const source = serializeNativeFrameSvg({
      stripInputDigest: currentNativeCanvas
        ? nativeCanvasDiffersFromRendered(currentNativeCanvas)
        : true,
      compact: true,
    });
    if (!source) return;
    const vector = new DOMParser().parseFromString(source, "image/svg+xml").documentElement;
    if (vector.localName !== "svg") return;
    const options = readPdfOptions();
    const overview = printOverviewMetrics(vector, options);
    if (!overview) {
      output.textContent = "Druckvorschau: Grafikgröße noch nicht verfügbar.";
      return;
    }
    const orientation = overview.page.pageClass.includes("-portrait-") ? "Hochformat" : "Querformat";
    const font = overview.minimumPt === null
      ? "keine messbare Schriftgröße"
      : "ca. " + overview.minimumPt.toFixed(1).replace(".", ",") + " pt";
    output.textContent = "Gesamtübersicht: 1 Grafikseite · " + orientation + " · " + font + ".";
    const plan = planReadableTiles(vector, {
      ...options,
      protectedBoxes: printProtectedBoxes(elements.frame.contentDocument?.querySelector("#nativeDiagram")),
    });
    if (plan?.tooDense) output.textContent += " Lesefassung: Zielschrift benötigt mehr als 16 Seiten.";
    else if (plan) {
      const direction = plan.pageClass.includes("-portrait-") ? "Hochformat" : "Querformat";
      output.textContent += " Lesefassung: " + (plan.rows * plan.columns) + " Grafikseiten · " + direction + " · Ziel " + options.targetFont + " pt.";
      if (plan.uncovered.length) output.textContent += " Volltextanhang an Seitengrenzen möglich.";
    }
    if (vector.querySelector("[data-text-truncated=true]")) output.textContent += " Gekürzte Texte können zusätzliche Anhangseiten benötigen.";
  } catch (_) {
    output.textContent += (output.textContent ? " " : "")
      + "Details zur Schriftgröße und Seitenzahl in der Druckvorschau.";
  }
}

/** Print the live native SVG as vectors; no JPEG embedding or server dependency. */
function printNativeVectorPdf() {
  if (activeEngine !== "native") {
    setStatus("Vektor-PDF derzeit nur im nativen Renderer · PDF (Bild) bleibt verfügbar");
    return;
  }
  if (!editorReady || !currentNativeUrl || nativeCanvasRenderStale) {
    setStatus("Vektor-PDF benötigt eine aktuell gerenderte native Ansicht");
    return;
  }
  const liveSvg = serializeNativeFrameSvg({
    stripInputDigest: currentNativeCanvas
      ? nativeCanvasDiffersFromRendered(currentNativeCanvas)
      : true,
    compact: true,
  });
  if (!liveSvg) {
    setStatus("Aktuelle native SVG-Ausgabe ist noch nicht bereit");
    return;
  }
  let vector;
  try {
    const parsed = new DOMParser().parseFromString(liveSvg, "image/svg+xml");
    vector = parsed.documentElement;
    if (vector?.localName !== "svg"
        || vector.namespaceURI !== "http://www.w3.org/2000/svg"
        || parsed.querySelector("parsererror, script, foreignObject, image, iframe, object, embed, a")) {
      throw new Error("non-passive SVG");
    }
    // An event attribute on the root <svg> is active content, too.
    for (const element of [vector, ...vector.querySelectorAll("*")]) {
      for (const attribute of element.attributes) {
        if (/^on/i.test(attribute.name)
            || (/(?:^|:)href$/i.test(attribute.name) && !attribute.value.startsWith("#"))
            || /url\s*\(\s*['"]?\s*(?!#)/i.test(attribute.value)) {
          throw new Error("external or active SVG reference");
        }
      }
    }
  } catch (_) {
    setStatus("Vektor-PDF kann nur sichere native SVG-Ausgaben drucken");
    return;
  }

  // Open synchronously in the click gesture, so Safari can open a real tab.
  const printWindow = window.open("", "_blank");
  if (!printWindow) {
    setStatus("Druckfenster blockiert · Pop-ups für diese Seite erlauben");
    return;
  }
  printWindow.opener = null;
  const printDocument = printWindow.document;
  printDocument.title = "Vektor-PDF · " + currentTitle;
  const options = readPdfOptions();
  const viewBox = (vector.getAttribute("viewBox") || "").trim().split(/[\s,]+/).map(Number);
  const page = pdfPageGeometry(viewBox[2] || 1, viewBox[3] || 1, options);
  printDocument.body.className = "schaubild-vector-print " + page.pageClass;
  const instruction = printDocument.createElement("p");
  instruction.className = "print-instruction";
  instruction.textContent = "Im Druckdialog „Als PDF speichern“ wählen. Die Grafik bleibt vektorbasiert.";
  printDocument.body.appendChild(instruction);
  const manualPrint = printDocument.createElement("button");
  manualPrint.className = "print-button";
  manualPrint.type = "button";
  manualPrint.textContent = "Drucken / Als PDF speichern";
  // Safari may reject print() after the asynchronous stylesheet load. A
  // direct tap in the opened tab must still work without reopening the editor.
  manualPrint.addEventListener("click", () => {
    printDocument.body.classList.remove("schaubild-vector-print-tiled");
    if (readablePlan?.pageClass) printDocument.body.classList.replace(readablePlan.pageClass, page.pageClass);
    try {
      printWindow.focus();
      printWindow.print();
    } catch (_) {
      // Browser's own Print menu remains usable in this self-contained tab.
    }
  });
  printDocument.body.appendChild(manualPrint);
  const svg = printDocument.importNode(vector, true);
  svg.setAttribute("width", "100%");
  svg.removeAttribute("height");
  printDocument.body.appendChild(svg);
  // Resolve both appendices now, before another edit can replace the source.
  const representation = currentNativeCanvas ? { canvas: currentNativeCanvas } : renderedRepresentation;
  const appendix = buildPrintTextAppendix(printDocument, svg, representation);
  if (appendix) printDocument.body.appendChild(appendix);
  const readablePlan = planReadableTiles(svg, {
    ...options,
    protectedBoxes: printProtectedBoxes(elements.frame.contentDocument?.querySelector("#nativeDiagram")),
  });
  if (readablePlan?.tooDense) {
    instruction.textContent = "Die Zielschrift benötigt mehr als 16 Seiten. A3 oder eine kleinere Zielschrift wählen, oder die Gesamtübersicht drucken.";
  } else if (readablePlan) {
    const pageCount = readablePlan.rows * readablePlan.columns;
    // Build the seam appendix now, from the exact representation that was
    // rendered. The user may edit or reopen a different graph before pressing
    // the detail-print button in this independent tab.
    let continuation = readablePlan.uncovered.length
      ? buildPrintTextAppendixWithCoverage(printDocument, svg, representation, readablePlan.uncovered)
      : null;
    const existing = new Set([...(appendix?.querySelectorAll("article") || [])]
      .map(a => a.dataset.sourceKind + ":" + a.dataset.sourceId));
    readablePlan.fallbackIds = new Set(existing);
    if (continuation) {
      for (const article of continuation.querySelectorAll("article")) {
        const id = article.dataset.sourceKind + ":" + article.dataset.sourceId;
        if (existing.has(id)) article.remove();
        else readablePlan.fallbackIds.add(id);
      }
      if (!continuation.querySelector("article")) continuation = null;
      else {
        continuation.classList.add("print-tile-appendix");
        continuation.querySelector("h2").textContent = "Vollständige Texte an Seitengrenzen";
      }
    }
    instruction.textContent = "Bei dichter Grafik: " + options.size + "-Lesefassung auf " + pageCount
      + " Grafikseiten oder Gesamtübersicht drucken. Das Original bleibt unverändert."
      + (readablePlan.uncovered.length
        ? continuation || readablePlan.fallbackIds.size
          ? " Nicht vollständig auf einer Grafikseite liegende Texte werden im Anhang ergänzt."
          : " Einige Karten oder Beschriftungen liegen über Seitengrenzen; Nachbarseiten beachten."
        : "");
    manualPrint.textContent = "Gesamtübersicht drucken / Als PDF speichern";
    const readablePrint = printDocument.createElement("button");
    readablePrint.className = "print-button";
    readablePrint.type = "button";
    const orientation = readablePlan.pageClass.includes("-portrait-") ? "Hochformat" : "Querformat";
    readablePrint.textContent = options.size + "-Lesefassung (" + pageCount + " Seiten) · " + orientation;
    readablePrint.addEventListener("click", () => {
      if (!printDocument.body.querySelector(".print-tile-pages")) {
        printDocument.body.insertBefore(
          buildReadableTiles(printDocument, svg, readablePlan), appendix,
        );
        if (continuation) printDocument.body.appendChild(continuation);
      }
      printDocument.body.classList.replace(page.pageClass, readablePlan.pageClass);
      printDocument.body.classList.add("schaubild-vector-print-tiled");
      try {
        printWindow.focus();
        printWindow.print();
      } catch (_) {
        // The opened tab remains usable from Safari's Print menu.
      }
    });
    printDocument.body.insertBefore(readablePrint, svg);
  }
  const overview = printOverviewMetrics(svg, options);
  if (overview && overview.minimumPt !== null) {
    const minimum = overview.minimumPt.toFixed(1).replace(".", ",");
    const belowTarget = overview.minimumPt < options.targetFont;
    instruction.textContent = "Gesamtübersicht: kleinste Schrift rechnerisch ca. "
      + minimum + " pt (Ziel " + options.targetFont + " pt). "
      + (belowTarget ? "Unter Zielschrift. " : "") + instruction.textContent;
  }
  if (appendix) {
    instruction.textContent += " Abgekürzte Inhalte stehen vollständig im Textanhang.";
    if (representation.canvas) {
      const ids = [...appendix.querySelectorAll("article")].map(article => article.dataset.sourceId);
      instruction.textContent += " Betroffen: " + ids.slice(0, 8).join(", ")
        + (ids.length > 8 ? " und " + (ids.length - 8) + " weitere." : ".");
    }
  }
  const stylesheet = printDocument.createElement("link");
  stylesheet.rel = "stylesheet";
  stylesheet.href = new URL("styles.css", window.location.href).href;
  const print = () => {
    if (printWindow.closed || readablePlan || (representation?.canvas && appendix)) return;
    try {
      printWindow.focus();
      printWindow.print();
    } catch (_) {
      // The tab remains usable for a manual Print / Save as PDF.
    }
  };
  stylesheet.addEventListener("load", print, { once: true });
  stylesheet.addEventListener("error", print, { once: true });
  printDocument.head.appendChild(stylesheet);
  setStatus("Vektor-PDF: Im Druckdialog „Als PDF speichern“ wählen");
}

function exportDiagram(format) {
  if (
    activeEngine === "native" && activeSemanticPrintProfile
    && ["pdf", "pdf-vector"].includes(format)
    && activeSemanticPrintProfile !== selectedSemanticPrintProfile()
  ) {
    setStatus("Druckoptionen geändert · Drucklayout neu berechnen oder Standardlayout wählen");
    document.querySelector("#semanticPrintButton").closest("details")?.setAttribute("open", "");
    return;
  }
  if (format === "pdf" && activeEngine === "native" && currentNativeCanvas
      && editorReady && !nativeCanvasRenderStale) {
    const svg = elements.frame.contentDocument?.querySelector("#nativeDiagram");
    const strict = svg?.classList.contains("is-relevance-only");
    const shortened = [...(svg?.querySelectorAll('g[data-text-truncated="true"]') || [])]
      .filter(group => !strict || !group.classList.contains("is-muted"));
    if (shortened.length) {
      exportRequestVersion += 1;
      clearPreparedDownload();
      const names = shortened.slice(0, 8).map(group => group.dataset.sourceId).join(", ");
      setStatus("PDF (Bild) würde Texte kürzen · PDF (Vektor) mit Volltextanhang verwenden");
      if (!window.confirm("PDF (Bild) würde Texte kürzen (" + shortened.length + "): " + names
          + (shortened.length > 8 ? " …" : "") + ". Stattdessen PDF (Vektor) mit Volltextanhang öffnen?")) return;
      format = "pdf-vector";
    }
  }
  if (format === "pdf-vector") {
    printNativeVectorPdf();
    return;
  }
  exportRequestVersion += 1;
  if (format === "html-offline" && activeEngine !== "native") {
    setStatus("HTML (offline) ist nur für JSON-Canvas-Dokumente verfügbar");
    return;
  }
  if (activeEngine === "native") {
    void exportNative(format);
    return;
  }
  if (!editorReady) {
    setStatus("Editor ist noch nicht bereit");
    return;
  }
  if (pendingExport !== null) {
    setStatus("Export läuft bereits …");
    return;
  }
  clearPreparedDownload();
  pendingExport = format;
  if (format === "drawio") {
    // The embed protocol has no XML export format. A supported SVG export
    // returns the current diagram XML alongside the image data.
    postToEditor({ action: "export", format: "svg", embedImages: false, border: 0 });
    return;
  }
  if (format === "png" || format === "pdf") {
    postToEditor({ action: "export", format: "png", scale: 3, border: 24, background: "#ffffff", size: "diagram" });
    return;
  }
  postToEditor({ action: "export", format: "svg", border: 24, background: "#ffffff", size: "diagram", embedImages: true });
}

window.addEventListener("message", (event) => {
  if (event.source !== elements.frame.contentWindow) return;
  const message = parseMessage(event.data);
  if (!message) return;

  if (event.origin === window.location.origin) {
    if (message.event === "native-editor-interaction") {
      for (const menu of document.querySelectorAll(".workspace-menu[open]")) menu.open = false;
      syncWorkspaceMenuOpenState();
      return;
    }
    if (message.event === "native-document-change") {
      if (
        message.document &&
        message.document.schema_version === "schauwerk-native-editing-document.v1" &&
        message.canvas &&
        typeof message.canvas === "object"
      ) {
        // A newly loaded viewer reports its state, not an edit. In-flight
        // history transactions already own their exact source snapshot.
        const startupSync = message.startup === true;
        let readyStatus = null;
        if (startupSync && activeEngine === "native" && !nativeCanvasRenderStale) {
          nativeFrameReady = true;
          elements.frame.inert = false;
          // A replacement frame cannot take keyboard focus by itself; return
          // it only if nothing else in the shell received focus meanwhile.
          if (message.restoreFocus === true &&
              (!document.activeElement || document.activeElement === document.body)) {
            elements.frame.focus({ preventScroll: true });
          }
          readyStatus = pendingNativeReadyStatus;
          pendingNativeReadyStatus = null;
          syncNativeHistoryControls();
        }
        if (nativeHistoryBusy ||
            (pendingNativeRebuildHistory && nativeCanvasRenderStale)) {
          if (readyStatus) setStatus(readyStatus);
          return;
        }
        const previousCanvas = nativeCanvasSnapshot(currentNativeCanvas);
        const incomingCanvas = nativeCanvasSnapshot(message.canvas);
        if (!startupSync &&
            (previousCanvas === null || incomingCanvas === null || previousCanvas !== incomingCanvas)) {
          exportRequestVersion += 1;
          clearPreparedDownload();
          if (!nativeHistoryBusy && previousCanvas !== null && incomingCanvas !== null) {
            pushNativeHistory(nativeUndoStack, nativeHistorySnapshot());
            nativeRedoStack = [];
          }
        }
        const fixedLayout = !startupSync && currentNativeCanvas?.schauwerk?.layoutMode !== "manual"
          && message.canvas.schauwerk?.layoutMode === "manual";
        currentNativeDocument = message.document;
        currentNativeCanvas = message.canvas;
        const draftSaved = saveNativeCanvasDraft(message.document, message.canvas);
        setEngineMode("native");
        setStatus(
          draftSaved
            ? (startupSync ? (readyStatus || "Bereit · Änderungen werden lokal gesichert")
              : fixedLayout ? "Manuelles Layout · Positionen und Größen aller Elemente gesichert" : "Gesichert")
            : "Änderung aktiv · lokales Speichern nicht möglich",
        );
      }
      return;
    }
    if (message.event === "native-document-rebuild") {
      if (
        message.document &&
        message.document.schema_version === "schauwerk-native-editing-document.v1" &&
        message.canvas &&
        typeof message.canvas === "object" &&
        !nativeHistoryBusy && !nativeCanvasRenderStale
      ) {
        const previous = nativeHistorySnapshot();
        const incoming = nativeCanvasSnapshot(message.canvas);
        if (incoming === nativeCanvasSnapshot(currentNativeCanvas)) return;
        const pendingRebuild = { previous, incoming };
        pendingNativeRebuildHistory = pendingRebuild;
        nativeHistoryBusy = true;
        syncNativeHistoryControls();
        void launchNative({
          nativeDocument: message.document,
          nativeCanvas: message.canvas,
          sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
        }, { preserveActiveFrame: true }).then((result) => {
          if (pendingNativeRebuildHistory !== pendingRebuild) return;
          if (result?.ok &&
              nativeCanvasSnapshot(currentNativeCanvas) === incoming) {
            pushNativeHistory(nativeUndoStack, previous);
            nativeRedoStack = [];
            pendingNativeRebuildHistory = null;
          } else if (!nativeCanvasRenderStale) {
            // Permanent rejection or completed recovery: no pending edit remains.
            pendingNativeRebuildHistory = null;
          }
          // Transient failure keeps the original history preimage for retry.
        }).finally(() => {
          nativeHistoryBusy = false;
          syncNativeHistoryControls();
        });
      }
      return;
    }
    if (message.event === "native-observation-mode") {
      nativeHistoryObservationMode = message.enabled === true;
      syncNativeHistoryControls();
      return;
    }
    if (message.event === "native-history-command") {
      if (message.direction === "undo" || message.direction === "redo") {
        void moveNativeHistory(message.direction);
      }
      return;
    }
    return;
  }

  if (event.origin !== EDITOR_ORIGIN) return;

  if (message.event === "configure") {
    const config = {
      defaultFonts: ["Helvetica", "Arial", "Verdana"],
      zoomFactor: READABILITY_ZOOM_FACTOR,
      enabledLibraries: ["general", "flowchart"],
    };
    if (pendingCreationDefaults) {
      Object.assign(config, {
        defaultVertexStyle: { fontSize: String(preferredNodeFontSize) },
        defaultEdgeStyle: {
          fontSize: String(edgeFontSizeFor(preferredNodeFontSize)),
          edgeStyle: "orthogonalEdgeStyle",
          rounded: "1",
          orthogonalLoop: "1",
          jettySize: "auto",
          sourcePerimeterSpacing: "12",
          targetPerimeterSpacing: "12",
          spacing: "6",
          labelBackgroundColor: "#ffffff",
        },
      });
      config.defaultVertexStyle.align = "left";
    }
    postToEditor({ action: "configure", config });
    return;
  }
  if (message.event === "init") {
    editorReady = true;
    loadPendingIntoEditor();
    return;
  }
  if (message.event === "load") {
    const shouldAutoLayout = pendingInitialCollisionSafeLayout;
    pendingInitialCollisionSafeLayout = false;
    enforceReadableInitialScale(message.scale);
    if (shouldAutoLayout) {
      requestCollisionSafeLayout();
      setStatus("Bereit · Layout wird optimiert");
    } else {
      setStatus("Bereit · Änderungen werden lokal gesichert");
    }
    return;
  }
  if (message.event === "autosave" || message.event === "save") {
    try {
      if (saveDraft(validateDiagramXml(message.xml))) {
        setStatus("Lokal gesichert");
      }
    } catch (_) {
      setStatus("Ungültigen Autosave verworfen");
    }
    return;
  }
  if (message.event === "export") {
    const wanted = pendingExport;
    if (wanted === null) return;
    pendingExport = null;

    let validatedData = null;
    let validatedXml = null;
    let filename;
    let label;
    try {
      if (wanted === "drawio") {
        if (message.format !== "svg") throw new Error("Unerwartete Exportantwort.");
        validatedXml = validateDiagramXml(message.xml);
        saveDraft(validatedXml);
        filename = `${safeFilename(currentTitle)}.drawio`;
        label = "Projekt";
      } else if (wanted === "png" || wanted === "svg" || wanted === "pdf") {
        const responseFormat = wanted === "pdf" ? "png" : wanted;
        if (message.format !== responseFormat) throw new Error("Unerwartete Exportantwort.");
        validatedData = wanted === "pdf"
          ? validateExportDataUri(message.data, "png")
          : validateExportDataUri(message.data, wanted);
        if (typeof message.xml === "string") saveDraft(validateDiagramXml(message.xml));
        filename = `${safeFilename(currentTitle)}.${wanted}`;
        label = wanted.toUpperCase();
      } else {
        throw new Error("Exportantwort ohne passende Anforderung.");
      }
    } catch (_) {
      setStatus("Unsichere oder ungültige Exportantwort verworfen");
      return;
    }

    try {
      if (wanted === "pdf") {
        const requestedVersion = exportRequestVersion;
        const pngBlob = exportDataUriToBlob(validatedData, "png");
        void renderedImageToPdfBlob(pngBlob).then((pdfBlob) => {
          if (requestedVersion !== exportRequestVersion) return;
          prepareDownload(pdfBlob, filename, label);
          setStatus("Export bereit · „" + label + " speichern“ tippen");
        }).catch(() => {
          if (requestedVersion === exportRequestVersion) {
            setStatus("PDF konnte nicht zum Speichern vorbereitet werden");
          }
        });
        return;
      }
      const blob = wanted === "drawio"
        ? new Blob([validatedXml], { type: "application/xml;charset=utf-8" })
        : exportDataUriToBlob(validatedData, wanted);
      prepareDownload(blob, filename, label);
    } catch (_) {
      setStatus("Export konnte nicht zum Speichern vorbereitet werden");
      return;
    }
    setStatus(`Export bereit · „${label} speichern“ tippen`);
    return;
  }
  if (message.event === "openLink") {
    setStatus("Externe Links sind hier deaktiviert");
    return;
  }
  if (message.error) setStatus("Editor meldet einen Fehler");
});

elements.openPasteButton.addEventListener("click", openPasted);
elements.fileButton.addEventListener("click", () => elements.fileInput.click());
elements.fileInput.addEventListener("change", () => {
  const file = elements.fileInput.files?.[0] ?? null;
  elements.fileInput.value = "";
  if (file) openFile(file);
});
elements.nativeUndoButton.addEventListener("click", () => { void moveNativeHistory("undo"); });
elements.nativeRedoButton.addEventListener("click", () => { void moveNativeHistory("redo"); });
elements.blankButton.addEventListener("click", () => {
  currentTitle = "Schaubild";
  const canvas = { nodes: [], edges: [], schauwerk: { edgeRouting: "smart" } };
  launch({
    nativeImport: {
      schema_version: NATIVE_IMPORT_SCHEMA,
      format: "json-canvas-1.0",
      source: canvas,
      title: currentTitle,
    },
    nativeCanvas: canvas,
    sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
  });
});
elements.legacyBlankButton.addEventListener("click", () => {
  currentTitle = "Schaubild";
  launch({ xml: emptyDrawioXml() });
});
elements.restoreButton.addEventListener("click", () => {
  const draft = readLatestDraft();
  if (!draft) return;
  if (draft.kind === "native") {
    currentTitle = safeFilename(draft.title || "Schaubild");
    if (draft.nativeDocument && draft.nativeCanvas) {
      launch({
        nativeDocument: draft.nativeDocument,
        nativeCanvas: draft.nativeCanvas,
        sourceMetadata: { key: "schauwerkImportFormat", value: "json-canvas-1.0" },
      });
      return;
    }
    void launchNative(
      {
        nativeRepresentation: draft.representation,
        sourceMetadata: { key: "schauwerkImportFormat", value: "schauwerk-representation-input.v1" },
      },
      {
        syncRepresentationTitle: true,
        recoveryFallbackRepresentation: draft.validRepresentation,
        recoveryFallbackTitle: draft.validTitle,
        recoveryLayoutInputDigest: draft.validInputDigest,
      },
    );
    return;
  }
  try {
    launch(prepareInput(draft.xml, draft.title || "Schaubild"));
  } catch (error) {
    setError(error instanceof Error ? error.message : "Lokaler Entwurf konnte nicht geöffnet werden.");
  }
});
elements.legacyEditButton.addEventListener("click", () => {
  if (!currentLegacyXml) return;
  launchLegacy({ xml: currentLegacyXml });
});
elements.legacyFallbackButton.addEventListener("click", () => {
  if (!pendingLegacyFallback) return;
  const xml = pendingLegacyFallback;
  pendingLegacyFallback = null;
  elements.legacyFallbackButton.hidden = true;
  launchLegacy({ xml });
});
elements.contentEditButton.addEventListener("click", openRepresentationContentEditor);
elements.contentForm.addEventListener("submit", (event) => {
  event.preventDefault();
  void saveRepresentationContentEditor();
});
elements.contentDialog.addEventListener("cancel", (event) => {
  if (!elements.contentSaveButton.disabled) return;
  event.preventDefault();
  setContentDialogFeedback("Änderung wird noch gespeichert.");
});
for (const control of [elements.contentCloseButton, elements.contentCancelButton]) {
  control.addEventListener("click", () => elements.contentDialog.close("cancel"));
}
document.querySelectorAll(".workspace-menu").forEach((menu) => {
  menu.addEventListener("toggle", syncWorkspaceMenuOpenState);
  if (menu.classList.contains("workspace-export-menu")) menu.addEventListener("toggle", updatePdfPreviewSummary);
});
// Existing UI-state paths keep action-bar overlay clearance synchronized.
window.addEventListener("resize", syncWorkspaceBarHeight);
elements.nativeRetryButton.addEventListener("click", () => { void retryNativeRender(); });
elements.d2PreviewButton.addEventListener("click", () => {
  elements.d2PreviewButton.closest("details")?.removeAttribute("open");
  void openD2Preview();
});
elements.d2PreviewCloseButton.addEventListener("click", () => {
  elements.d2PreviewDialog.close();
});
elements.d2PreviewDialog.addEventListener("close", () => {
  elements.d2PreviewImage.removeAttribute("src");
  elements.d2PreviewDownload.removeAttribute("href");
  if (d2PreviewUrl !== null) URL.revokeObjectURL(d2PreviewUrl);
  d2PreviewUrl = null;
});
elements.projectButton.addEventListener("click", () => {
  const menu = elements.projectButton.closest("details");
  if (menu) menu.open = false;
  exportDiagram("drawio");
});
for (const id of ["pdfPaperSize", "pdfOrientation", "pdfMargin", "semanticPrintFont"]) {
  document.getElementById(id).addEventListener("change", syncSemanticPrintState);
}
for (const id of ["pdfPaperSize", "pdfOrientation", "pdfMargin", "pdfTargetFont"]) {
  document.getElementById(id).addEventListener("change", updatePdfPreviewSummary);
}
document.querySelector("#semanticPrintButton").addEventListener("click", () => { void rebuildSemanticPrintLayout(true); });
document.querySelector("#semanticStandardButton").addEventListener("click", () => { void rebuildSemanticPrintLayout(false); });
elements.fontDefaultInput.addEventListener("change", applyFontPreferenceInput);
elements.fontDecreaseButton.addEventListener("click", () => {
  if (!editorReady) return setStatus("Editor ist noch nicht bereit");
  postToEditor({ action: "invokeAction", actionName: "decreaseFontSize" });
  setStatus("Schriftgröße der Auswahl wird verkleinert");
});
elements.fontIncreaseButton.addEventListener("click", () => {
  if (!editorReady) return setStatus("Editor ist noch nicht bereit");
  postToEditor({ action: "invokeAction", actionName: "increaseFontSize" });
  setStatus("Schriftgröße der Auswahl wird vergrößert");
});
elements.fontPanelButton.addEventListener("click", () => {
  if (!editorReady) return setStatus("Editor ist noch nicht bereit");
  postToEditor({ action: "invokeAction", actionName: "format" });
  setStatus("Textformatierung für die Auswahl geöffnet");
});
elements.fontAllButton.addEventListener("click", () => {
  if (!editorReady) return setStatus("Editor ist noch nicht bereit");
  postToEditor({ action: "invokeAction", actionName: "selectAll" });
  postToEditor({ action: "invokeAction", actionName: "format" });
  setStatus("Gesamtes Schaubild ausgewählt · Schrift im Text-Panel einstellen");
});
elements.downloadLink.addEventListener("click", () => {
  if (preparedDownloadUrl !== null) setStatus("Speichern gestartet");
});
elements.workspaceCloseButton.addEventListener("click", showStart);

elements.layoutButton.addEventListener("click", () => {
  if (!editorReady) return;
  requestCollisionSafeLayout();
  setStatus("Layout wird berechnet …");
});
document.querySelectorAll("[data-export]").forEach((button) => {
  button.addEventListener("click", () => {
    const menu = button.closest("details");
    if (menu) menu.open = false;
    exportDiagram(button.dataset.export);
  });
});
elements.homeLink.addEventListener("click", (event) => { event.preventDefault(); showStart(); });

elements.startView.addEventListener("dragover", (event) => { event.preventDefault(); });
elements.startView.addEventListener("drop", (event) => {
  event.preventDefault();
  const file = event.dataTransfer?.files?.[0];
  if (file) openFile(file);
});

elements.sourceInput.addEventListener("keydown", (event) => {
  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") openPasted();
});

preferredNodeFontSize = readFontPreference();
elements.fontDefaultInput.value = String(preferredNodeFontSize);

const initialQuery = new URLSearchParams(window.location.search);
if (initialQuery.get("new") === "1") {
  currentTitle = "Schaubild";
  launch({ xml: emptyDrawioXml() });
}

void discoverD2Preview();
syncRestoreButton();
"""

ASSETS = {
    "index.html": INDEX_HTML,
    "styles.css": STYLES_CSS,
    "canvas-import.js": CANVAS_IMPORT_JS,
    "app.js": APP_JS,
}
