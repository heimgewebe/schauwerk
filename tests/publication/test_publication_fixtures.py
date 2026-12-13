from __future__ import annotations

import hashlib
import json
import stat
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker

from schauwerk.publication.model import (
    compile_preview,
    digest_mapping,
    load_declaration,
)
from schauwerk.publication.store import (
    publication_status,
    release_publication,
    withdraw_publication,
)

ROOT = Path(__file__).resolve().parents[2]

# Historical acceptance binds immutable old bytes, not the current KI guide.
# Its current behavior and schema contract are checked by the dedicated visual test.
_CURRENT_AI_HANDOFF_SOURCES = {
    "src/schauwerk/visual/standalone_editor.py",
    "tests/visual/test_standalone_editor_ai_handoff.py",
}


# The source successors below describe historical candidates, not the active
# renderer. These two immutable source digests were independently read from
# Git revision 490b3cc4d1b7207dd9929831ad7ce40b6d71f783 (the last pre-audit
# main). Retain the receipt and predecessor checks without requiring today's
# renderer/test bytes to reproduce an old revision. Current behavior is tested
# by the live-source visual/editor suites; current visual acceptance is separate.
# Only the explicitly listed historical source paths are resolved to old bytes.
# Receipt hashes and all other file checks continue to read the actual files.
_HISTORICAL_SOURCE_SHA256 = {
    # UI/UX consolidation: exact pre-change Main Git blobs at
    # de25f1f157e9c2a632045e0d61431aed50d0fe79. Historical proofs are not current UI acceptance.
    "tests/visual/test_native_viewer.py": (
        "cf39438a85055e73c747d8e99df4316c034d5206adc360ce87e5ac806d915101"
    ),
    "tests/visual/test_standalone_editor_font_controls.py": (
        "31487ee63e38549b206700c25e69aa268bc3dc55174df92324ed16f58a23042b"
    ),
    "tests/visual/test_native_viewer_product_ui.py": (
        "c2276f272b278de41e276ca40dd75608546e391cf7afeb8bbf62cad5398d48db"
    ),
    "tests/visual/test_standalone_editor_product_ui.py": (
        "8207c2ec4d4c0dfe2e56316f1602a7126649e6116144d484136b034c0a32cbec"
    ),
    # Vektor-PDF long-text appendix: exact pre-change Main Git blob at
    # 967292f0538502c5d7af8619235c8db9cde65184. Historical focus/print receipts are unchanged;
    # current PDF output is exercised by the real Chromium print regression.
    "tests/visual/test_standalone_editor_vector_pdf.py": (
        "0a2089f424709eb388fd8e83d284f9cffb077f290a2e0b4eee22f6feb199213f"
    ),
    "tests/visual/test_native_history_contract.py": (
        "179edf89a443a2b97833ac33d8790a8787ca9e6e0c2f69e7405f07fcd87a7027"
    ),
    # Large Canvas resource/quality separation: exact pre-change Main Git blobs
    # at 60c72e6ce4eb0201e2d016e084b21d4b706b5392. Prior technical proofs remain
    # historical; current editor and renderer tests cover the changed behavior.
    "src/schauwerk/visual/native_document.py": (
        "adcf0f07bcaf1224470b332bff0d28ee97143c7beec44ffe11f15deacafbb45b"
    ),
    "src/schauwerk/visual/native_offline_html.py": (
        "b0534f1827df0723c41cb9dead2ce6b28f96f12c87c3ce78ae572351793fd924"
    ),
    "tests/visual/test_native_canvas_editor.py": (
        "3ac6909c772e98ea4ab41fea2891f639b5e785dc30c383831a9191c6717b07f8"
    ),
    "tests/visual/test_native_offline_html.py": (
        "99bca919997c43a0783a67566b61bb49a1998f253bd75479d87ac94e4d3e8b1f"
    ),
    "tests/visual/test_native_viewer_browser.py": (
        "87eb9abb0edf9b12184d280f0631820db280798362e1bc80da433621a4ab14f7"
    ),
    # Historical hybrid viewer: exact pre-adaptive Main Git blob at
    # e59c7a1e4691de25cf42c5536ec4c2b0c9ce254f.
    # Adaptive source has its own regressions; no prior acceptance is inherited.
    "src/schauwerk/visual/native_viewer.py": (
        "1c64a8bd465aa295791e7e84e4cb259a6bc4b41a1ce4402fed7d7b285a0301f8"
    ),
    "src/schauwerk/resources/standalone_editor/assets.py": (
        "eab1f43064366364e5c2d01f5d1de02f27aeb8ce53a2cfbb572a764d4f7435a8"
    ),
    "tests/visual/test_standalone_editor.py": (
        "7abbef4607a2e00a9066699c9be603fa97168b38fefc81fed7cc913d96ab3a89"
    ),
    # Geometry audit: exact previous Main Git blobs (88cb97cdbf3c8bf317b7d44df409b2c5fc8b91f5).
    "src/schauwerk/resources/native_viewer/assets.py": (
        "1809f40fba877ee807c314810fc7c3db309889ab077a31578df1b43c418ecd4b"
    ),
    "src/schauwerk/resources/native_viewer/smart_router.py": (
        "0aa03f56e210549bbe7affe5a00cc95147e17028cce9e1e3611e105baaa86d1c"
    ),
    "src/schauwerk/visual/native_canvas_smart_router.py": (
        "c9157513904b77c67b71665128627596335e4804ea5aff53151da789e1b63e3e"
    ),
    "src/schauwerk/visual/native_diagram.py": (
        "4aec5b51aa0675faa7736d3a8533e7120c3f6f74ea2041a86d5c7a4933c570f1"
    ),
    "tests/visual/test_native_canvas_smart_integration.py": (
        "037aeee3d3c465ec9e7066638a5a5fe19ddeb841133d75ce47248a0c7044c2b2"
    ),
    "tests/visual/test_native_canvas_smart_router.py": (
        "3337ed70d1c1d00f77f8d6e34889631d3dc599a7e0608a54e84f0acddb05e19e"
    ),
    # Workspace CDP harness: exact pre-audit Git blob at c7184999fa68344926310bb62cbbd0acadfc13e0.
    # The free-canvas proof remains historical; the current workspace probes run separately.
    "tests/visual/test_standalone_editor_single_workspace.py": (
        "a1548242f0b9809c7f5bbc7361dc53c13d6f9f5c16201c4fccbe9afa6f8ee261"
    ),
    # Follow-up input and process-loop changes: immutable pre-audit Main blobs.
    "src/schauwerk/visual/representation.py": (
        "6e53f09f0c68e25c721203c2a879092a55d6af5920e058015749434dd62716fb"
    ),
    "src/schauwerk/visual/drawio_import.py": (
        "cad4db096e45dbf572801b3086980ad0c1d066be51640df32f32cde480da1b2c"
    ),
    "tests/visual/test_drawio_import.py": (
        "e67055af75d07dc6a64252fae78027cd40ff9c3afd55d1e87f4add65e2d4c4f0"
    ),
    "tests/visual/test_native_diagram.py": (
        "adf8fbb48d2304905301913199b414e4ad39d2e81ac2d6d7978fb9e63eb42c09"
    ),
    "tests/visual/test_representation_router.py": (
        "61ee0014fc1fe9a7ad6e9a32c5e5d6e15c1a52b2de6c4900ae11e36256c396f6"
    ),
}


def _historical_source_sha256(path: str) -> str:
    if path in _HISTORICAL_SOURCE_SHA256:
        return _HISTORICAL_SOURCE_SHA256[path]
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def _drag_label_collision_source_successor_proof() -> dict:
    """A newer technical candidate supersedes only source bytes, not old acceptance."""
    path = (
        ROOT / "docs/operators/evidence/"
        "schaubild-drag-label-collision-source-successor-20261122/"
        "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-drag-label-collision-source-successor.v1"
    )
    assert proof["source_pr"] == 270
    assert proof["base_revision"] == "7cc2f0bf1dbbd94bdf07779983c322547dd229a6"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    prior = proof["predecessor_technical_proof"]
    raw = (ROOT / prior["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == prior["sha256"]
    predecessor = json.loads(raw)
    assert predecessor["evidence_digest"] == prior["evidence_digest"]
    assert predecessor["evidence_digest"] == digest_mapping(
        predecessor, "evidence_digest"
    )
    assert proof["base_source_bindings"] == {
        **{
            name: predecessor["source_bindings"][name]
            for name in proof["source_bindings"]
            if name in predecessor["source_bindings"]
        },
        "tests/visual/test_native_viewer.py":
            "eba5d42c3fee4793f788e4aa099b9d2365e5761ba1711873900fb7a05a187a3d",
    }
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == digest, name
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _after_drag_label_collision_source(path: str, historical_sha: str) -> str:
    """Only the exact current source successor overrides an older binding."""
    proof = _drag_label_collision_source_successor_proof()
    if path not in proof["source_bindings"]:
        return historical_sha
    assert historical_sha in {
        proof["base_source_bindings"][path],
        proof["source_bindings"][path],
    }, path
    return proof["source_bindings"][path]


def _drag_gutter_source_successor_proof() -> dict:
    """Current candidate binds exact new bytes without rewriting old visual proofs."""
    proof = json.loads(
        (
            ROOT / "docs/operators/evidence/schaubild-drag-gutter-source-successor-20261121"
            / "technical-proof.json"
        ).read_text(encoding="utf-8")
    )
    assert proof["schema_version"] == "schauwerk-schaubild-drag-gutter-source-successor.v1"
    assert proof["base_revision"] == "fc8cdc4b04162ec1e3e4c77df2c23c5108eb59e6"
    assert proof["source_pr"] == 266
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    assert proof["base_source_bindings"] == {
        "src/schauwerk/resources/native_viewer/assets.py":
            "f9d1705edc241e92b46e5f31878f70db45c16b814e7ff65b076f8c20b2698034",
        "tests/visual/test_native_viewer_browser.py":
            "8e89cce10d26f3bb8466da610840338a53701921a8510587eb78d38467e62dcf",
        "tests/visual/test_native_canvas_smart_integration.py":
            "cb249f17745ef8e8af05a8b03138cc1b2dce614bde011c9f53cd9ae4b20158c8",
    }
    assert set(proof["source_bindings"]) == set(proof["base_source_bindings"])
    for path, expected in proof["source_bindings"].items():
        assert expected != proof["base_source_bindings"][path]
        successor = _drag_label_collision_source_successor_proof()["source_bindings"]
        assert _historical_source_sha256(path) == (
            successor.get(path, expected)
        ), path
    assert proof["validation"]["node_count"] == 19
    assert proof["validation"]["edge_count"] == 26
    assert "production_deployed" in proof["does_not_establish"]
    return proof


def _newest_proven_viewer_sha(path: str, historical_sha: str) -> str:
    """Only the explicitly pinned source successor may override old digest expectations."""
    proof = _drag_gutter_source_successor_proof()
    successor = _drag_label_collision_source_successor_proof()["source_bindings"]
    return successor.get(path, proof["source_bindings"].get(path, historical_sha))


def _tablet_reading_source_successor_proof() -> dict:
    """Validate the current viewer-only revision, not inherited visual acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-label-visibility-20261116"
        / "technical-proof-tablet-reading-20261120.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-tablet-reading-source-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 264
    assert proof["base_revision"] == "97a45e6781f72a1601c98824b56863eecd7f850f"
    assert proof["status"] == "technical_candidate_only"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-label-visibility-20261116/"
        "technical-proof-moved-label-clip-20261119.json"
    )
    raw = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == predecessor["sha256"]
    previous = json.loads(raw)
    assert previous["evidence_digest"] == predecessor["evidence_digest"]
    assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
    asset = "src/schauwerk/resources/native_viewer/assets.py"
    touch = "tests/visual/test_native_viewer_touch_focus_browser.py"
    assert proof["base_source_bindings"] == {
        asset: previous["source_bindings"][asset],
        touch: "f3051ceeb518979e55fee9b30260551ec2b34de9424d8e44787638e5a363fb16",
    }
    assert set(proof["source_bindings"]) == {asset, touch}
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _newest_proven_viewer_sha(name, digest)
        ), name
    assert proof["validation"]["chrome_touch_focus_compact_and_19_node_crowded"] == "passed"
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert proof["validation"]["physical_ipad_safari"] == "not_tested"
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _reading_latest_source_sha(name: str, previous_sha: str) -> str:
    latest_accepted_source = _tablet_reading_source_successor_proof()[
        "source_bindings"
    ].get(name, previous_sha)
    return _newest_proven_viewer_sha(name, latest_accepted_source)


def test_schaubild_tablet_reading_source_is_not_inherited_acceptance() -> None:
    proof = _tablet_reading_source_successor_proof()
    assert proof["validation"]["chrome_820x1180_overview_to_reading"] == "passed"
    assert "production_deployed" in proof["does_not_establish"]


def _moved_label_clip_source_successor_proof() -> dict:
    """Bind a newly verified code revision without altering immutable earlier evidence."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-label-visibility-20261116"
        / "technical-proof-moved-label-clip-20261119.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-moved-label-clip-source-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 261
    assert proof["base_revision"] == "256c1e7b47296a48f05ea96ed5d0a7246229c583"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    old = {}
    for predecessor in proof["predecessor_technical_proofs"]:
        data = (ROOT / predecessor["path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == predecessor["sha256"]
        previous = json.loads(data)
        assert previous["evidence_digest"] == predecessor["evidence_digest"]
        assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
        old[previous["schema_version"]] = previous
    tablet = old["schauwerk-schaubild-tablet-focus-source-successor.v1"]
    dynamic = old["schauwerk-schaubild-dynamic-label-clip-source-successor.v1"]
    paths = (
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    )
    assert set(proof["base_source_bindings"]) == set(paths)
    assert set(proof["source_bindings"]) == set(paths)
    assert proof["base_source_bindings"] == {
        paths[0]: tablet["source_bindings"][paths[0]],
        paths[1]: dynamic["source_bindings"][paths[1]],
    }
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _reading_latest_source_sha(name, digest)
        ), name
    assert proof["validation"]["existing_chrome_drag_regression_red_before"] == "reproduced"
    assert proof["validation"]["existing_chrome_drag_regression_green_after"] == "passed"
    assert proof["validation"]["real_chrome_820x1180_temporary_dom_counterprobe"] == "passed"
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    assert "production_deployed" in proof["does_not_establish"]
    return proof


def test_schaubild_moved_label_clip_successor_is_revision_bound() -> None:
    proof = _moved_label_clip_source_successor_proof()
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert proof["validation"]["physical_ipad_safari"] == "not_tested"


def _tablet_focus_source_successor_proof() -> dict:
    """Bind the new viewer-only tap navigation without editing prior receipts."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-label-visibility-20261116"
        / "technical-proof-tablet-focus-20261118.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-tablet-focus-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "bf69508f9f660efcc4c8f436277cd00b25b46018"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")

    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-label-visibility-20261116/"
        "technical-proof-dynamic-clip-20261117.json"
    )
    predecessor_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(predecessor_bytes).hexdigest() == predecessor["sha256"]
    previous = json.loads(predecessor_bytes)
    assert previous["evidence_digest"] == predecessor["evidence_digest"]
    assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
    assert proof["base_source_bindings"] == {
        "src/schauwerk/resources/native_viewer/assets.py":
            previous["source_bindings"]["src/schauwerk/resources/native_viewer/assets.py"],
    }
    assert set(proof["source_bindings"]) == {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_touch_focus_browser.py",
    }
    for name, digest in proof["source_bindings"].items():
        if name in proof["base_source_bindings"]:
            assert digest != proof["base_source_bindings"][name]
        latest = _moved_label_clip_source_successor_proof()["source_bindings"].get(
            name, digest
        )
        assert _historical_source_sha256(name) == (
            _reading_latest_source_sha(name, latest)
        ), name
    assert proof["validation"]["chrome_touch_focus_red_before"] == "reproduced"
    assert proof["validation"]["chrome_touch_focus_green_after"] == "passed"
    assert proof["validation"]["prior_native_viewer_browser_tests"] == "passed"
    assert proof["validation"]["native_offline_html_tests"] == "passed"
    assert proof["validation"]["production_webkit"] == "not_tested"
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]
    return proof


def test_schaubild_tablet_focus_is_a_new_revision_not_inherited_acceptance() -> None:
    proof = _tablet_focus_source_successor_proof()
    assert proof["validation"]["sinn_knowledge_map_tests"] == "passed"
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert "production_deployed" in proof["does_not_establish"]


def _dynamic_label_clip_source_successor_proof() -> dict:
    """Bind the exact live-drag revision without changing historical acceptance."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-label-visibility-20261116"
        / "technical-proof-dynamic-clip-20261117.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-dynamic-label-clip-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 259
    assert proof["base_revision"] == "791c2cf27c4c75139227fce282143a337cc3003f"
    assert proof["status"] == "technical_candidate_only"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    assert set(proof["base_source_bindings"]) == {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    } == set(proof["source_bindings"])
    assert proof["base_source_bindings"] == {
        "src/schauwerk/resources/native_viewer/assets.py":
            "7b0121d4859f92e6d1d5b235466b568781437eec4835c0dfa48305d1a96d5542",
        "tests/visual/test_native_viewer_browser.py":
            "b82afb1b879f5f487e5ac0d21eb2ff199b802a9b85c7d7f3baae44e5246a523e",
    }
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        tablet = _tablet_focus_source_successor_proof()["source_bindings"].get(
            name, digest
        )
        expected = _moved_label_clip_source_successor_proof()["source_bindings"].get(
            name, tablet
        )
        assert _historical_source_sha256(name) == (
            _reading_latest_source_sha(name, expected)
        ), name
    assert proof["validation"]["chrome_drag_stale_clip_red_before"] == "reproduced"
    assert proof["validation"]["chrome_drag_live_clip_and_pinch_rollback_after"] == "passed"
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _current_live_viewer_sha(name: str, previous_sha256: str) -> str:
    """Map only immutable, explicitly chained source revisions to live bytes."""
    previous_sha256 = _dynamic_label_clip_source_successor_proof()[
        "source_bindings"
    ].get(name, previous_sha256)
    tablet = _tablet_focus_source_successor_proof()["source_bindings"].get(
        name, previous_sha256
    )
    return _reading_latest_source_sha(
        name, _moved_label_clip_source_successor_proof()["source_bindings"].get(
            name, tablet
        ),
    )


def test_schaubild_dynamic_label_clip_revision_preserves_older_proofs() -> None:
    proof = _dynamic_label_clip_source_successor_proof()
    assert proof["validation"]["sinn_and_native_diagram_goldens"] == "passed"
    assert "production_deployed" in proof["does_not_establish"]


@pytest.fixture(autouse=True)
def _memoize_immutable_proofs_during_one_test(monkeypatch) -> None:
    """Avoid repeatedly revalidating the same verified read-only proof graph.

    Each test receives fresh proof loaders; all explicit current-source SHA-256
    comparisons in the test functions remain uncached and authoritative.
    """
    from functools import lru_cache

    for loader in (
        "_crossing_source_successor_proof",
        "_edge_budget_source_successor_proof",
        "_router_bbox_performance_successor_proof",
        "_a3_readable_print_source_successor_proof",
        "_freeform_smooth_successor_proof",
        "_find_focus_source_successor_proof",
        "_responsive_manual_center_source_successor_proof",
        "_mobile_search_overlay_source_successor_proof",
        "_vector_pdf_focus_source_successor_proof",
        "_relevance_filter_source_successor_proof",
        "_focus_fit_source_successor_proof",
        "_focus_fit_edge_source_successor_proof",
        "_edge_label_visibility_successor_proof",
        "_dynamic_label_clip_source_successor_proof",
        "_tablet_focus_source_successor_proof",
        "_moved_label_clip_source_successor_proof",
        "_tablet_reading_source_successor_proof",
        "_drag_gutter_source_successor_proof",
    ):
        monkeypatch.setitem(globals(), loader, lru_cache(maxsize=4)(globals()[loader]))


def _focus_fit_edge_source_successor_proof(*, check_source_bytes: bool = True) -> dict:
    """Validate digest-bound proof; current-byte checks remain in direct source tests."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-find-focus-20261113"
        / "technical-proof-focus-fit-edge-geometry-20261115.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-focus-fit-edge-geometry-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 253
    assert proof["base_revision"] == "22c9268a466e489786a91fa3a0b8f3ac06223d0e"
    assert proof["source_change_commit"] == "877c304f79bcdb20b42858555906c87c3e1a1a0e"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-find-focus-20261113/"
        "technical-proof-focus-fit-20261115.json"
    )
    prior_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(prior_bytes).hexdigest() == predecessor["sha256"]
    prior = json.loads(prior_bytes)
    assert prior["evidence_digest"] == predecessor["evidence_digest"]
    assert prior["evidence_digest"] == digest_mapping(prior, "evidence_digest")
    assert proof["base_source_bindings"] == prior["source_bindings"]
    assert set(proof["source_bindings"]) == set(proof["base_source_bindings"])
    for name, digest in proof["source_bindings"].items():
        assert proof["base_source_bindings"][name] != digest
        if check_source_bytes:
            expected = _edge_label_visibility_successor_proof()["source_bindings"].get(name, digest)
            assert _historical_source_sha256(name) == (
                _current_live_viewer_sha(name, expected)
            ), name
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _edge_label_visibility_successor_proof() -> dict:
    """Bind the current viewer label-visibility revision, never mutate old proofs."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-label-visibility-20261116"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-edge-label-visibility-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "3fdf1ba9e41259788fca8c58b02987cad4362905"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-find-focus-20261113/"
        "technical-proof-focus-fit-edge-geometry-20261115.json"
    )
    original = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(original).hexdigest() == predecessor["sha256"]
    prior = json.loads(original)
    assert prior["evidence_digest"] == predecessor["evidence_digest"]
    assert prior["evidence_digest"] == digest_mapping(prior, "evidence_digest")
    changed_path = "src/schauwerk/resources/native_viewer/assets.py"
    assert proof["base_source_bindings"] == {
        changed_path: prior["source_bindings"][changed_path]
    }
    assert set(proof["source_bindings"]) == {changed_path}
    assert proof["source_bindings"][changed_path] != proof["base_source_bindings"][changed_path]
    assert _historical_source_sha256(changed_path) == (
        _current_live_viewer_sha(changed_path, proof["source_bindings"][changed_path])
    )
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def test_schaubild_edge_label_visibility_successor_binds_exact_bytes() -> None:
    proof = _edge_label_visibility_successor_proof()
    assert proof["validation"]["real_chrome_390_view_label_toggle"] == "passed"
    assert "production_deployed" in proof["does_not_establish"]


def _source_after_focus_fit_edges(name: str, previous_sha256: str) -> str:
    if name not in {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }:
        return previous_sha256
    # The outer historical proof checks the live bytes of the requested path.
    # Rehashing both current source files on every nested lookup made CI hang.
    proof = _focus_fit_edge_source_successor_proof(check_source_bytes=False)
    assert proof["base_source_bindings"][name] == previous_sha256, name
    return _current_live_viewer_sha(
        name,
        _edge_label_visibility_successor_proof()["source_bindings"].get(
            name, proof["source_bindings"][name]
        ),
    )


def test_schaubild_focus_fit_edge_geometry_successor_is_exact() -> None:
    proof = _focus_fit_edge_source_successor_proof()
    assert proof["validation"]["real_chrome_self_loop_label_red_green"] == "passed"
    assert proof["validation"]["real_chrome_safearea_320_390_810"] == "4 passed"


def _focus_fit_source_successor_proof() -> dict:
    """The new view-only fit is SHA-bound after PR252, not inherited acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-find-focus-20261113"
        / "technical-proof-focus-fit-20261115.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-focus-fit-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["base_revision"] == "715ec5572ef7e0dc91a7fbe0cd8589e6f0b6f483"
    assert proof["source_change_commit"] == "40f9135f748eda9146c6e7143a50863fc74f5482"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-find-focus-20261113/"
        "technical-proof-relevance-only-20261115.json"
    )
    raw_predecessor = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(raw_predecessor).hexdigest() == predecessor["sha256"]
    prior = json.loads(raw_predecessor)
    assert prior["evidence_digest"] == predecessor["evidence_digest"]
    assert prior["evidence_digest"] == digest_mapping(prior, "evidence_digest")
    changed = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    assert proof["base_source_bindings"] == {
        name: prior["source_bindings"][name] for name in changed
    }
    assert set(proof["source_bindings"]) == changed
    for name, digest in proof["source_bindings"].items():
        assert proof["base_source_bindings"][name] != digest, name
        assert _historical_source_sha256(name) == (
            _source_after_focus_fit_edges(name, digest)
        ), name
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _source_after_focus_fit(name: str, previous_sha256: str) -> str:
    """Follow only the two changed bytes; all PR252 predecessor proofs remain."""
    if name not in {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }:
        return previous_sha256
    proof = _focus_fit_source_successor_proof()
    assert proof["base_source_bindings"][name] == previous_sha256, name
    return _source_after_focus_fit_edges(name, proof["source_bindings"][name])


def test_schaubild_focus_fit_source_successor_is_exact() -> None:
    proof = _focus_fit_source_successor_proof()
    assert proof["validation"]["local_chrome_focus_fit_320_390_810"] == "4 passed"
    assert proof["validation"]["native_viewer_browser_hybrid_router_vector_pdf"] == "89 passed"
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]


def _relevance_filter_source_successor_proof() -> dict:
    """PR252 is a separate exact source revision, never inherited acceptance."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-find-focus-20261113"
        / "technical-proof-relevance-only-20261115.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-relevance-only-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 252
    assert proof["source_mode"] == "source-code-successor"
    assert proof["base_revision"] == "19965e64ac059b85b919407377bb93262425ae16"
    assert proof["source_change_commit"] == "68e16b570b0f5db6947a32aee4f9df9226155fa4"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    mobile = json.loads((
        ROOT / "docs/operators/evidence/schaubild-resize-center-20261113"
        / "technical-proof-mobile-search-overlay-20261114.json"
    ).read_text(encoding="utf-8"))
    print_focus = json.loads((
        ROOT / "docs/operators/evidence/schaubild-a3-readable-print-20261112"
        / "technical-proof-focus-20261115.json"
    ).read_text(encoding="utf-8"))
    prior = {
        **mobile["source_bindings"],
        **print_focus["source_bindings"],
    }
    assert proof["base_source_bindings"] == prior
    assert set(proof["source_bindings"]) == set(prior)
    for name, digest in proof["source_bindings"].items():
        assert digest != prior[name]
        assert _historical_source_sha256(name) == (
            _source_after_focus_fit(name, digest)
        ), name
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _source_after_relevance_filter(name: str, previous_sha256: str) -> str:
    """One verified successor edge; prior proof bytes stay immutable."""
    if name not in {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_vector_pdf.py",
    }:
        return previous_sha256
    proof = _relevance_filter_source_successor_proof()
    assert proof["base_source_bindings"][name] == previous_sha256, name
    return _source_after_focus_fit(name, proof["source_bindings"][name])


def test_schaubild_relevance_filter_source_successor_is_exact() -> None:
    proof = _relevance_filter_source_successor_proof()
    assert proof["validation"]["native_viewer_hybrid_router_print"] == "89 passed"
    assert proof["validation"]["chrome_search_while_filtered"] == "4 passed"
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]



def _mobile_search_overlay_source_successor_proof() -> dict:
    """Verify PR250 bytes without transferring acceptance from predecessor revisions."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-resize-center-20261113"
        / "technical-proof-mobile-search-overlay-20261114.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-mobile-search-overlay-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 250
    assert proof["source_mode"] == "source-code-successor"
    assert proof["base_revision"] == "aa11993d5889234be60a2b8ad35ed651327f6cb7"
    assert proof["source_change_commit"] == "d17b487bc399daee92b44e0c23a4f233a258b308"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-resize-center-20261113/technical-proof.json"
    )
    previous_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(previous_bytes).hexdigest() == predecessor["sha256"]
    previous = json.loads(previous_bytes)
    assert previous["evidence_digest"] == predecessor["evidence_digest"]
    assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
    changed = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    assert set(proof["base_source_bindings"]) == changed
    assert set(proof["source_bindings"]) == changed
    for name in changed:
        assert proof["base_source_bindings"][name] == previous["source_bindings"][name]
        assert proof["source_bindings"][name] != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _source_after_relevance_filter(name, proof["source_bindings"][name])
        ), name
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _source_after_mobile_overlay(name: str, previous_sha256: str) -> str:
    """Follow the exact two-source edge to the new revision, leaving old proofs intact."""
    if name not in {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }:
        return previous_sha256
    proof = _mobile_search_overlay_source_successor_proof()
    assert proof["base_source_bindings"][name] == previous_sha256, name
    return _source_after_relevance_filter(name, proof["source_bindings"][name])


def test_mobile_search_overlay_successor_is_exact_and_not_inherited() -> None:
    proof = _mobile_search_overlay_source_successor_proof()
    assert proof["validation"]["local_chrome_search_focus_safearea"].startswith("4 passed")
    assert proof["validation"]["native_viewer_hybrid_router_unit_tests"] == "65 passed"
    assert proof["validation"]["github_ci"] == "pending_exact_head"
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]



def _responsive_manual_center_source_successor_proof() -> dict:
    """Exact viewport-rotation fix; prior Find/Focus acceptance is immutable."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-resize-center-20261113"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-responsive-manual-center-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "f86a8059d214a97aed6fd4eae2e0087f3bcdc7e2"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    prev_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(prev_bytes).hexdigest() == predecessor["sha256"]
    prev = json.loads(prev_bytes)
    assert prev["evidence_digest"] == predecessor["evidence_digest"]
    assert prev["evidence_digest"] == digest_mapping(prev, "evidence_digest")
    expected = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_native_viewer_tap_autofit_browser.py",
    }
    assert set(proof["base_source_bindings"]) == expected
    assert set(proof["source_bindings"]) == expected
    pinch = json.loads((
        ROOT / "docs/operators/evidence/schaubild-touch-pinch-20261109"
        / "technical-proof.json"
    ).read_text(encoding="utf-8"))
    assert pinch["evidence_digest"] == digest_mapping(pinch, "evidence_digest")
    for name in expected:
        if name in prev["source_bindings"]:
            assert proof["base_source_bindings"][name] == prev["source_bindings"][name]
        else:
            assert name == "tests/visual/test_native_viewer_tap_autofit_browser.py"
            assert proof["base_source_bindings"][name] == pinch["source_bindings"][name]
        assert proof["source_bindings"][name] != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _source_after_mobile_overlay(name, proof["source_bindings"][name])
        ), name
    case = proof["production_counterexample"]
    assert case["public_build"] == "dc25db502da0b9736271892cca5b43233faef29c"
    assert case["selected_node_visible_fraction"] < 0.5
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]
    return proof


def test_schaubild_responsive_manual_center_successor_is_digest_bound() -> None:
    proof = _responsive_manual_center_source_successor_proof()
    assert proof["validation"]["chrome_810_to_390_to_810_resize_and_search"] == (
        "4 passed local CDP"
    )
    assert proof["validation"]["manual_zoom_world_center_readonly_browser"] == (
        "passed"
    )
    assert proof["validation"]["full_ci"] == "pending_exact_head"


def _find_focus_source_successor_proof() -> dict:
    """Exact later viewer-only revision without transferring visual acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-find-focus-20261113"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-find-focus-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "2ab4a73e850b0ba4c51d7cd2ea638fc37d3678d6"
    assert proof["status"] == "technical_candidate_only"
    assert proof["source_mode"] == "source-code-successor"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessors = proof["predecessor_technical_proof"]
    previous_path = ROOT / predecessors["path"]
    previous_bytes = previous_path.read_bytes()
    assert hashlib.sha256(previous_bytes).hexdigest() == predecessors["sha256"]
    previous = json.loads(previous_bytes)
    assert previous["evidence_digest"] == predecessors["evidence_digest"]
    assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
    expected = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    assert set(proof["base_source_bindings"]) == expected
    assert set(proof["source_bindings"]) == expected
    for name in expected:
        assert proof["base_source_bindings"][name] == previous["source_bindings"][name]
        assert proof["base_source_bindings"][name] != proof["source_bindings"][name]
        latest = _responsive_manual_center_source_successor_proof()[
            "source_bindings"
        ].get(name, proof["source_bindings"][name])
        assert _historical_source_sha256(name) == (
            _source_after_mobile_overlay(name, latest)
        ), name
    return proof


def test_schaubild_find_focus_source_successor_is_digest_bound() -> None:
    proof = _find_focus_source_successor_proof()
    for width in (320, 390, 810):
        assert proof["validation"][f"actual_chrome_navigation_{width}px"] == (
            "passed_real_cdp_css_width"
        )
    assert proof["validation"]["mobile_navigation_popover_no_horizontal_overflow"] == (
        "passed_320_390_810"
    )
    assert proof["validation"]["search_never_changes_document_or_undo_history"] == (
        "passed_actual_chrome"
    )
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]



def _readable_router_source_proof() -> dict:
    """Bind new router bytes, without rewriting earlier candidate evidence."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-readable-routing-20261117"
        / "technical-proof.json"
    )
    receipt = json.loads(path.read_text(encoding="utf-8"))
    assert receipt["schema_version"] == (
        "schauwerk-schaubild-readable-router-source-successor.v1"
    )
    assert receipt["source_repository"] == "heimgewebe/schauwerk"
    assert receipt["source_pr"] == 258
    assert receipt["base_revision"] == "6f88d8d1888049db4eaed733b6a0b85f39348d0d"
    assert receipt["status"] == "technical_candidate_only"
    assert receipt["visual_acceptance"] == "not_inherited"
    assert receipt["consumer_runtime"] == "not_integrated"
    assert receipt["evidence_digest"] == digest_mapping(receipt, "evidence_digest")
    assert set(receipt["source_bindings"]) == {
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "src/schauwerk/resources/native_viewer/smart_router.py",
        "tests/visual/test_native_canvas_smart_integration.py",
    }
    assert set(receipt["base_source_bindings"]) == set(receipt["source_bindings"])
    for name, digest in receipt["source_bindings"].items():
        assert receipt["base_source_bindings"][name] != digest
        assert _historical_source_sha256(name) == (
            _newest_proven_viewer_sha(name, digest)
        )
    return receipt


def _source_after_readable_router(name: str, predecessor_sha256: str) -> str:
    """Follow the accepted router revisions, then only our exact viewer change."""
    proof = _readable_router_source_proof()
    if name not in proof["source_bindings"]:
        return _current_live_viewer_sha(name, predecessor_sha256)
    assert proof["base_source_bindings"][name] == predecessor_sha256, name
    return _current_live_viewer_sha(name, proof["source_bindings"][name])


def test_schaubild_readable_router_successor_preserves_prior_evidence() -> None:
    proof = _readable_router_source_proof()
    assert proof["validation"]["local_canvas_tests_passed"] == 62
    assert proof["validation"]["sinn_approximate_fixture_length_after"] < 550
    assert "previous_visual_acceptance_inherited" in proof["does_not_establish"]


def _freeform_smooth_successor_proof() -> dict:
    """Current source revisions are bound without changing historic acceptance."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-free-canvas-smooth-smart-20261113"
        / "technical-proof.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-free-canvas-smooth-smart-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "d932aae62e5dedf85f15e2821d85567990647ac3"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["consumer_runtime"] == "not_integrated"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    expected = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/native_viewer/smart_router.py",
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "tests/visual/test_native_canvas_smart_integration.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    assert set(proof["source_bindings"]) == expected
    assert set(proof["base_source_bindings"]) == expected
    for name in expected:
        assert proof["base_source_bindings"][name] != proof["source_bindings"][name]
        assert len(proof["base_source_bindings"][name]) == 64
        latest = _find_focus_source_successor_proof()["source_bindings"].get(
            name, proof["source_bindings"][name]
        )
        latest = _responsive_manual_center_source_successor_proof()[
            "source_bindings"
        ].get(name, latest)
        assert _historical_source_sha256(name) == (
            _source_after_readable_router(
                name, _source_after_mobile_overlay(name, latest)
            )
        ), name
    predecessors = proof["historical_predecessors"]
    assert len(predecessors) == 3
    for name, binding in predecessors.items():
        assert name.startswith("docs/operators/evidence/schaubild-")
        previous_bytes = (ROOT / name).read_bytes()
        assert hashlib.sha256(previous_bytes).hexdigest() == binding["sha256"]
        previous = json.loads(previous_bytes)
        assert previous["evidence_digest"] == binding["evidence_digest"]
        assert previous["evidence_digest"] == digest_mapping(previous, "evidence_digest")
    print_binding = proof["historical_publication_test_binding"]
    assert print_binding["path"] == "tests/publication/test_publication_fixtures.py"
    assert len(print_binding["sha256"]) == 64
    assert "production_rollout" in proof["does_not_establish"]
    return proof


def test_schaubild_free_canvas_smooth_source_successor_is_bound() -> None:
    proof = _freeform_smooth_successor_proof()
    assert proof["validation"]["real_chrome_freeform_drag"] == "passed"
    assert proof["validation"]["source_python_js_parity"] == "passed"
    assert proof["validation"]["full_ci"] == "pending_exact_head"

def _router_bbox_performance_successor_proof() -> dict:
    """Bind the current faster router to exact bytes, not old visual acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-smart-router-bounds-20261112"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-smart-router-bbox-perf-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 245
    assert proof["base_revision"] == "b5689773108fbadc5ad43c9487840d7d1ddd60cc"
    assert proof["source_change_commit"] == "a3f19b09c1def0a79871041361d39084b80e9059"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    references = proof["historical_predecessors"]
    assert set(references) == {"source", "tests"}
    expected = {
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "tests/visual/test_native_canvas_smart_router.py",
    }
    assert set(proof["base_source_bindings"]) == expected
    assert set(proof["source_bindings"]) == expected
    for kind, name in (
        ("source", "src/schauwerk/visual/native_canvas_smart_router.py"),
        ("tests", "tests/visual/test_native_canvas_smart_router.py"),
    ):
        reference = references[kind]
        raw = (ROOT / reference["path"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == reference["sha256"]
        predecessor = json.loads(raw)
        assert predecessor["evidence_digest"] == reference["evidence_digest"]
        assert predecessor["evidence_digest"] == digest_mapping(
            predecessor, "evidence_digest"
        )
        assert proof["base_source_bindings"][name] == predecessor["source_bindings"][name]
        assert proof["base_source_bindings"][name] != proof["source_bindings"][name]
        expected_sha = _freeform_smooth_successor_proof()["source_bindings"].get(
            name, proof["source_bindings"][name]
        )
        assert _historical_source_sha256(name) == (
            _source_after_readable_router(name, expected_sha)
        ), name
    assert proof["validation"]["source_48_nodes_256_edges_svg_byte_identical"] is True
    assert proof["validation"]["source_48_nodes_256_edges_route_count"] == 256
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def test_schaubild_router_bbox_performance_successor_binds_exact_source() -> None:
    proof = _router_bbox_performance_successor_proof()
    assert proof["validation"]["bbox_crossing_and_clearance_oracles"] == "passed"
    assert proof["validation"]["source_48_nodes_256_edges_candidate_sec"] < (
        proof["validation"]["source_48_nodes_256_edges_baseline_sec"]
    )
    assert proof["validation"]["full_ci"] == "pending_exact_head"


def _crossing_source_successor_proof() -> dict:
    """Historical exact six-source successor; acceptance stays immutable."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-crossing-aware-20261110"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-crossing-aware-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "5d5b9631a63f3cc67626ed984621c15f3b2cf41a"
    assert proof["source_pr"] == 243
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    previous = proof["historical_predecessor"]
    assert previous["path"] == (
        "docs/operators/evidence/schaubild-smart-reciprocal-rails-20261109/"
        "technical-proof.json"
    )
    predecessor_bytes = (ROOT / previous["path"]).read_bytes()
    assert hashlib.sha256(predecessor_bytes).hexdigest() == previous["sha256"]
    predecessor = json.loads(predecessor_bytes)
    assert predecessor["evidence_digest"] == previous["evidence_digest"]
    assert predecessor["evidence_digest"] == digest_mapping(
        predecessor, "evidence_digest"
    )
    expected = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/native_viewer/smart_router.py",
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_canvas_smart_integration.py",
        "tests/visual/test_native_offline_html.py",
    }
    assert set(proof["source_bindings"]) == expected
    assert set(proof["base_source_bindings"]) == expected
    # The 2026-11-10 proof binds historical candidate bytes, not a permanent
    # restriction on later renderer revisions. Keep its digest and predecessor
    # relationships immutable; current source behavior has separate regression
    # tests and does not inherit this historical visual acceptance.
    for name in expected:
        assert proof["base_source_bindings"][name] != proof["source_bindings"][name]
        if name == "src/schauwerk/visual/native_canvas_smart_router.py":
            successor = _router_bbox_performance_successor_proof()
            assert successor["base_source_bindings"][name] == (
                proof["source_bindings"][name]
            )
        if name in predecessor["source_bindings"]:
            assert proof["base_source_bindings"][name] == (
                predecessor["source_bindings"][name]
            )
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _edge_budget_source_successor_proof() -> dict:
    """Bind the 256-edge budget revision to exact changed bytes, not old acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-native-256-edge-budget-20261111"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-native-edge-budget-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 244
    assert proof["base_revision"] == "72790f4a837ef8e1536ff0072e8160d9957a6f08"
    assert proof["source_change_commit"] == "f7ac6132331e4511fd3f05792141eb76c00db291"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["historical_predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-crossing-aware-20261110/technical-proof.json"
    )
    predecessor_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(predecessor_bytes).hexdigest() == predecessor["sha256"]
    prior = json.loads(predecessor_bytes)
    assert prior["evidence_digest"] == predecessor["evidence_digest"]
    assert prior["evidence_digest"] == digest_mapping(prior, "evidence_digest")
    expected = {
        "src/schauwerk/visual/native_document.py",
        "tests/visual/test_native_canvas_editor.py",
        "tests/visual/test_standalone_editor.py",
    }
    assert set(proof["base_source_bindings"]) == expected
    assert set(proof["source_bindings"]) == expected
    for name in expected:
        assert proof["base_source_bindings"][name] != proof["source_bindings"][name]
        assert _historical_source_sha256(name) == (
            proof["source_bindings"][name]
        ), name
    assert proof["validation"]["native_max_edges"] == 256
    assert proof["validation"]["native_max_routing_pairs"] == 65_536
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _vector_pdf_focus_source_successor_proof() -> dict:
    """Bind only PR251's changed print CSS and browser regression, not past acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-a3-readable-print-20261112"
        / "technical-proof-focus-20261115.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-vector-pdf-focus-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 251
    assert proof["base_revision"] == "9f1f2cc78404dc1450a8b7fe65262acf9e1b04df"
    assert proof["status"] == "technical_candidate_only"
    assert proof["production_status"] == "not_published_or_integrated"
    assert proof["visual_acceptance"]["historical_acceptance_inherited"] is False
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    predecessor = proof["predecessor_technical_proof"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-a3-readable-print-20261112/"
        "technical-proof.json"
    )
    previous_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(previous_bytes).hexdigest() == predecessor["sha256"]
    previous = json.loads(previous_bytes)
    assert previous["evidence_digest"] == predecessor["evidence_digest"]
    assert proof["base_source_bindings"] == previous["source_bindings"]
    assert set(proof["source_bindings"]) == set(previous["source_bindings"])
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _source_after_relevance_filter(name, digest)
        ), name
    browser = proof["browser_proof"]
    assert browser["raster_pdf_image_objects"] == 0
    assert browser["print_images_distinct"] is True
    assert browser["overview_png_sha256"] != browser["focused_png_sha256"]
    return proof


def _a3_readable_print_source_successor_proof() -> dict:
    """Bind only the new print UI and regression bytes; old proofs stay immutable."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-a3-readable-print-20261112"
        / "technical-proof.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-schaubild-a3-readable-print-successor.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["source_pr"] == 246
    assert proof["base_revision"] == "77009393de351ae1baf7eafcdbcbb16321d48008"
    assert proof["status"] == "technical_candidate_only"
    assert proof["production_status"] == "not_published_or_integrated"
    assert proof["visual_acceptance"]["historical_acceptance_inherited"] is False
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    editor = "src/schauwerk/resources/standalone_editor/assets.py"
    browser_test = "tests/visual/test_standalone_editor_vector_pdf.py"
    assert proof["base_source_bindings"] == {
        editor: "8c4cabcb1258a1364ae72b844ecd21b2f8d128e7b69b328537072692452207d8",
        browser_test: "acaa8846fc1085667540d54dd99fc46af47c2cd19fcd2909ad400103396e8fd6",
    }
    assert set(proof["source_bindings"]) == {editor, browser_test}
    for name, digest in proof["source_bindings"].items():
        assert digest != proof["base_source_bindings"][name]
        successor = _vector_pdf_focus_source_successor_proof()
        assert successor["base_source_bindings"][name] == digest, name
        assert _historical_source_sha256(name) == (
            _source_after_relevance_filter(name, successor["source_bindings"][name])
        ), name
    # Publication fixture itself evolved after the A3 proof; its original
    # digest remains valid historical evidence, not the new test file's hash.
    assert proof["publication_test_binding"] == (
        _freeform_smooth_successor_proof()["historical_publication_test_binding"]
    )
    assert proof["tests"]["browser_print"]["a3_detail_pages"] == 6
    assert proof["tests"]["text_integrity"]["missing_edges"] == 0
    return proof


def test_schaubild_a3_print_source_successor_is_digest_bound() -> None:
    proof = _a3_readable_print_source_successor_proof()
    assert proof["tests"]["browser_print"]["pdf_image_objects"] == 0
    assert proof["tests"]["browser_print"]["overview_pages"] == 1
    assert "physical_ipad_safari_acceptance" in proof["does_not_establish"]


def test_schaubild_vector_pdf_focus_source_successor_is_digest_bound() -> None:
    proof = _vector_pdf_focus_source_successor_proof()
    assert proof["visual_acceptance"]["paper_print"] == "not_tested"
    assert proof["visual_acceptance"]["physical_ipad_safari"] == "not_tested"


def _after_browser_readiness_source(path: str, historical_sha: str) -> str:
    """Bind the two revised test harnesses, not a new visual acceptance."""
    revisions = {
        "tests/visual/test_native_offline_html.py": (
            "6103566cfc00b797ed32b31b9e154f1ed05c098b5bd491dd6fb4034c8707f248",
            "99bca919997c43a0783a67566b61bb49a1998f253bd75479d87ac94e4d3e8b1f",
        ),
        "tests/visual/test_representation_editor_model.py": (
            "b378f510de719b215302e557ea6748eeaadcaccafaadf5eeae37fa7b308cc9f6",
            "dbdb8d4377a5992f0e6b22259def069eeadd7e39cf0616ed99b84517970d9377",
        ),
    }
    if path not in revisions:
        return historical_sha
    previous, current = revisions[path]
    assert historical_sha == previous, path
    return current


def _current_source_digest(path: str, previous_sha256: str) -> str:
    """Follow only digest-verified successors; earlier proof bytes are immutable."""
    crossing = _crossing_source_successor_proof()
    if path in crossing["source_bindings"]:
        assert crossing["base_source_bindings"][path] == previous_sha256, path
        previous_sha256 = crossing["source_bindings"][path]
    budget = _edge_budget_source_successor_proof()
    if path in budget["source_bindings"]:
        assert budget["base_source_bindings"][path] == previous_sha256, path
        previous_sha256 = budget["source_bindings"][path]
    perf = _router_bbox_performance_successor_proof()
    if path in perf["source_bindings"]:
        assert perf["base_source_bindings"][path] == previous_sha256, path
        previous_sha256 = perf["source_bindings"][path]
    a3 = _a3_readable_print_source_successor_proof()
    if path in a3["source_bindings"]:
        assert a3["base_source_bindings"][path] == previous_sha256, path
        previous_sha256 = a3["source_bindings"][path]
    current = _freeform_smooth_successor_proof()
    if path in current["source_bindings"]:
        previous_sha256 = current["source_bindings"][path]
    previous_sha256 = _find_focus_source_successor_proof()["source_bindings"].get(
        path, previous_sha256
    )
    latest = _responsive_manual_center_source_successor_proof()[
        "source_bindings"
    ].get(path, previous_sha256)
    latest = _source_after_mobile_overlay(path, latest)
    successor = _vector_pdf_focus_source_successor_proof()
    if path in successor["source_bindings"]:
        assert successor["base_source_bindings"][path] == latest, path
        latest = _source_after_relevance_filter(path, successor["source_bindings"][path])
    else:
        latest = _source_after_readable_router(path, latest)
    latest = _after_drag_label_collision_source(path, latest)
    return _after_browser_readiness_source(path, latest)


def test_native_edge_budget_source_successor_binds_exact_current_bytes() -> None:
    proof = _edge_budget_source_successor_proof()
    assert proof["validation"]["native_json_canvas_256_ingress"] == "passed"
    assert proof["validation"]["native_json_canvas_257_negative"] == "passed"
    assert proof["validation"]["historical_lower_pair_budget_negative"] == "passed"
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert proof["validation"]["production_browser_256"] == "pending_new_oci"


def test_crossing_aware_source_successor_preserves_historical_bindings() -> None:
    proof = _crossing_source_successor_proof()
    assert proof["validation"]["python_javascript_geometry_parity"] == "passed"
    measurements = proof["validation"]["measured_20_nodes_40_edges"]
    assert measurements["candidate_crossings"] < measurements["baseline_crossings"]
    assert measurements["candidate_path_length"] < (
        measurements["baseline_path_length"] * 1.05
    )


def _smart_edge_source_proof() -> dict:
    """Current candidate supersedes changed bytes, never historical proofs."""
    path = (
        ROOT / "docs/operators/evidence"
        / "schaubild-smart-edge-routing-20261107/technical-proof-simple-label-viewbox-20261108.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-smart-edge-simple-label-viewbox-technical-proof.v1"
    )
    assert proof["scope"] == "technical-candidate-only"
    assert proof["status"] == "technical_candidate_only"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    return proof


def _edge_first_pinch_source_successor_proof() -> dict:
    """Current edge-gesture revision supersedes exact bytes, never old acceptance."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-touch-pinch-20261109"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-edge-first-pinch-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "1e4546c09159db9a05a1347e8106944da9a79603"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    expected_paths = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_tap_autofit_browser.py",
    }
    assert set(proof["base_source_bindings"]) == expected_paths
    assert set(proof["source_bindings"]) == expected_paths
    predecessor = proof["historical_predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-single-workspace-pinch-save-20261009/"
        "acceptance-receipt.json"
    )
    previous_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(previous_bytes).hexdigest() == predecessor["sha256"]
    previous = json.loads(previous_bytes)
    assert previous["evidence_digest"] == predecessor["evidence_digest"]
    test_path = "tests/visual/test_native_viewer_tap_autofit_browser.py"
    assert proof["base_source_bindings"][test_path] == (
        previous["source_bindings"][test_path]
    )
    for name, expected in proof["source_bindings"].items():
        assert _historical_source_sha256(name) == (
            _current_source_digest(name, expected)
        ), name
    readiness = proof["ci_readiness_successor"]
    assert readiness["path"] == "tests/visual/test_native_offline_html.py"
    assert readiness["predecessor_sha256"] == (
        _offline_html_mobile_help_proof()["source_bindings"][readiness["path"]]
    )
    assert _historical_source_sha256(readiness["path"]) == (
        _current_source_digest(readiness["path"], readiness["source_sha256"])
    )
    assert readiness["validation"]["python_compile"] == "passed"
    assert readiness["historical_visual_acceptance_inherited"] is False
    checks = proof["validation"]
    assert checks["chromium_red_original"]["pinch_changed_transform"] is False
    assert checks["chromium_green_changed"]["pinch_changed_transform"] is True
    assert checks["chromium_green_edge_tap_autofit"]["single_tap_selected_edge"] is True
    assert checks["chromium_green_edge_tap_autofit"]["resize_restored_auto_fit"] is True
    assert checks["chromium_real_mouse_double_click_red"]["edge_dblclick_events"] == 0
    assert checks["chromium_real_mouse_double_click_green"]["edge_dblclick_events"] == 1
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof



def _reciprocal_rails_source_successor_proof() -> dict:
    """Source successor for reachable reciprocal hit paths; no inherited acceptance."""
    proof_path = (
        ROOT / "docs/operators/evidence/schaubild-smart-reciprocal-rails-20261109"
        / "technical-proof.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-schaubild-reciprocal-edge-rails-source-successor.v1"
    )
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "ef84bddaa2d79784968a1a4e1b9db5377460243c"
    assert proof["source_pr"] == 241
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "not_inherited"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    expected_paths = {
        "src/schauwerk/resources/native_viewer/smart_router.py",
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "tests/visual/test_native_canvas_smart_browser.py",
        "tests/visual/test_native_canvas_smart_integration.py",
        "tests/visual/test_native_canvas_smart_router.py",
    }
    assert set(proof["base_source_bindings"]) == expected_paths
    assert set(proof["source_bindings"]) == expected_paths
    assert all(
        proof["base_source_bindings"][path] != proof["source_bindings"][path]
        for path in expected_paths
    )
    prior = proof["historical_predecessor"]
    assert prior["path"] == (
        "docs/operators/evidence/schaubild-touch-pinch-20261109/technical-proof.json"
    )
    original = (ROOT / prior["path"]).read_bytes()
    assert hashlib.sha256(original).hexdigest() == prior["sha256"]
    predecessor = json.loads(original)
    assert predecessor["evidence_digest"] == prior["evidence_digest"]
    assert predecessor["evidence_digest"] == digest_mapping(
        predecessor, "evidence_digest"
    )
    for path, digest in proof["source_bindings"].items():
        assert _historical_source_sha256(path) == (
            _current_source_digest(path, digest)
        ), path
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    return proof


def _schaubild_label_readability_proof() -> dict:
    """Bind only changed successor bytes; never rewrite old technical receipts."""
    proof_path = (
        ROOT / "docs/operators/evidence"
        / "schaubild-native-label-readability-20261108/technical-proof.json"
    )
    proof = json.loads(proof_path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-native-canvas-label-readability-proof.v1"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "9fd2363c262bb122597f273ebc21ce341455cd4a"
    assert proof["status"] == "technical_candidate_only"
    assert proof["visual_acceptance"] == "pending_productive_readback"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    assert set(proof["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    prior = proof["historical_predecessor"]
    prior_path = ROOT / prior["path"]
    assert hashlib.sha256(prior_path.read_bytes()).hexdigest() == prior["sha256"]
    assert (
        json.loads(prior_path.read_text(encoding="utf-8"))["evidence_digest"]
        == prior["evidence_digest"]
    )
    return proof


def _hybrid_preview_proof() -> dict:
    """HTML/SVG hybrid candidate supersedes bytes it changed on top of the smart-edge proof."""
    path = ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108/technical-proof.json"
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-html-svg-hybrid-preview-technical-proof.v1"
    assert proof["scope"] == "technical-candidate-only"
    assert proof["status"] == "technical_candidate_only"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    return proof



def _hybrid_preview_followup_proof() -> dict:
    """New source revisions must retain and extend, not rewrite, original proof."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108"
        / "technical-proof-mode-switch-followup.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-html-svg-hybrid-followup-technical-proof.v1"
    assert proof["status"] == "technical_candidate_only"
    predecessor = proof["predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-html-svg-hybrid-20261108/"
        "technical-proof.json"
    )
    assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
        predecessor["sha256"]
    )
    assert set(proof["source_bindings"]) == {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_hybrid_preview.py",
    }
    successor_path = (
        ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108"
        / "technical-proof-ui-regression-followup.json"
    )
    successor = json.loads(successor_path.read_text(encoding="utf-8"))
    assert successor["schema_version"] == (
        "schauwerk-html-svg-hybrid-ui-regression-followup-technical-proof.v1"
    )
    assert successor["status"] == "technical_candidate_only"
    assert successor["predecessor"]["path"] == str(path.relative_to(ROOT))
    assert hashlib.sha256(path.read_bytes()).hexdigest() == successor["predecessor"]["sha256"]
    assert set(successor["source_bindings"]) == set(proof["source_bindings"])
    latest_path = (
        ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108"
        / "technical-proof-narrow-safearea-followup.json"
    )
    latest = json.loads(latest_path.read_text(encoding="utf-8"))
    assert latest["schema_version"] == (
        "schauwerk-html-svg-hybrid-safearea-followup-technical-proof.v1"
    )
    assert latest["status"] == "technical_candidate_only"
    assert latest["predecessor"]["path"] == str(successor_path.relative_to(ROOT))
    assert hashlib.sha256(successor_path.read_bytes()).hexdigest() == (
        latest["predecessor"]["sha256"]
    )
    assert set(successor["source_bindings"]) <= set(latest["source_bindings"])
    assert set(latest["source_bindings"]) == {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_hybrid_preview.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_product_ui.py",
    }
    final_path = (
        ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108"
        / "technical-proof-preserve-baseline-followup.json"
    )
    final = json.loads(final_path.read_text(encoding="utf-8"))
    assert final["schema_version"] == (
        "schauwerk-html-svg-hybrid-preserve-baseline-followup-technical-proof.v1"
    )
    assert final["status"] == "technical_candidate_only"
    assert final["predecessor"]["path"] == str(latest_path.relative_to(ROOT))
    assert hashlib.sha256(latest_path.read_bytes()).hexdigest() == (
        final["predecessor"]["sha256"]
    )
    assert set(final["source_bindings"]) == set(latest["source_bindings"])
    accepted_path = (
        ROOT / "docs/operators/evidence/schaubild-html-svg-hybrid-20261108"
        / "technical-proof-final-ui-followup.json"
    )
    accepted = json.loads(accepted_path.read_text(encoding="utf-8"))
    assert accepted["schema_version"] == (
        "schauwerk-html-svg-hybrid-final-ui-followup-technical-proof.v1"
    )
    assert accepted["status"] == "technical_candidate_only"
    assert accepted["predecessor"]["path"] == str(final_path.relative_to(ROOT))
    assert hashlib.sha256(final_path.read_bytes()).hexdigest() == (
        accepted["predecessor"]["sha256"]
    )
    assert set(accepted["source_bindings"]) == set(final["source_bindings"])
    visual = accepted["validation"]["screenshot"]
    assert hashlib.sha256((ROOT / visual["path"]).read_bytes()).hexdigest() == (
        visual["sha256"]
    )
    return accepted



def _offline_html_proof() -> dict:
    """Offline HTML candidate binds exact changed sources, not old acceptance."""
    path = ROOT / "docs/operators/evidence/schaubild-offline-html-20261108/technical-proof.json"
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-native-offline-html-export-technical-proof.v1"
    assert proof["status"] == "technical_candidate_only"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    return proof




def _offline_html_followup_proof() -> dict:
    """Follow-up revisions remain bound to the unchanged original source proof."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-offline-html-20261108"
        / "technical-proof-text-parity-followup.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-native-offline-html-followup-technical-proof.v1"
    assert proof["status"] == "technical_candidate_only"
    predecessor = proof["predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-offline-html-20261108/"
        "technical-proof.json"
    )
    assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
        predecessor["sha256"]
    )
    assert set(proof["source_bindings"]) == {
        "src/schauwerk/visual/native_offline_html.py",
        "tests/visual/test_native_offline_html.py",
    }
    return proof


def _hybrid_offline_integration_proof() -> dict:
    """Only two source files need a new digest after combining both branches."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-html-offline-integration-20261108"
        / "technical-proof.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-html-svg-and-offline-integration-technical-proof.v1"
    )
    assert proof["status"] == "technical_candidate_only"
    assert set(proof["predecessors"]) == {"hybrid", "offline"}
    assert set(proof["source_bindings"]) == {
        "Dockerfile", "src/schauwerk/visual/standalone_editor.py",
    }
    for predecessor in proof["predecessors"].values():
        assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
            predecessor["sha256"]
        )
    for name, expected in proof["source_bindings"].items():
        if name == "Dockerfile":
            assert expected == _d2_oci_reuse_proof()["predecessor"]["dockerfile_sha256"]
        elif name not in _CURRENT_AI_HANDOFF_SOURCES:
            assert _historical_source_sha256(name) == expected, name
    return proof

def _offline_html_mobile_help_proof() -> dict:
    """Bind the genuine mobile source correction without changing predecessor proofs."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-html-offline-integration-20261108"
        / "technical-proof-mobile-help-followup.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == (
        "schauwerk-html-offline-mobile-help-followup-technical-proof.v1"
    )
    assert proof["status"] == "technical_candidate_only"
    predecessor = proof["predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-html-offline-integration-20261108/"
        "technical-proof.json"
    )
    assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
        predecessor["sha256"]
    )
    assert set(proof["source_bindings"]) == {
        "src/schauwerk/resources/native_offline_html/assets.py",
        "tests/visual/test_native_offline_html.py",
    }
    for name, expected in proof["source_bindings"].items():
        if name == "tests/visual/test_native_offline_html.py":
            # Retain historical mobile acceptance; only the newly proven
            # CDP readiness test source is superseded on this PR.
            successor = json.loads(
                (ROOT / "docs/operators/evidence/schaubild-touch-pinch-20261109"
                 / "technical-proof.json").read_text(encoding="utf-8")
            )
            assert successor["evidence_digest"] == digest_mapping(
                successor, "evidence_digest"
            )
            readiness = successor["ci_readiness_successor"]
            assert readiness["path"] == name
            assert readiness["predecessor_sha256"] == expected
            expected = readiness["source_sha256"]
        assert _historical_source_sha256(name) == (
            _current_source_digest(name, expected)
        ), name
    visual = proof["visual_readback"]
    assert visual["status"] == "accepted_for_mobile_help_overflow_in_captured_chrome_corpus_only"
    assert hashlib.sha256((ROOT / visual["path"]).read_bytes()).hexdigest() == (
        visual["sha256"]
    )
    return proof


def _d2_oci_reuse_proof() -> dict:
    """Pin this Dockerfile to D2 binaries of a previously accepted OCI release."""
    path = (
        ROOT / "docs/operators/evidence/schaubild-d2-oci-20261105"
        / "technical-proof-oci-source-successor-20261109.json"
    )
    proof = json.loads(path.read_text(encoding="utf-8"))
    assert proof["schema_version"] == "schauwerk-oci-d2-verified-source-successor.v1"
    assert proof["status"] == "technical_candidate_only"
    predecessor = proof["predecessor"]
    assert predecessor["path"] == (
        "docs/operators/evidence/schaubild-html-offline-integration-20261108/"
        "technical-proof.json"
    )
    predecessor_path = ROOT / predecessor["path"]
    assert hashlib.sha256(predecessor_path.read_bytes()).hexdigest() == (
        predecessor["sha256"]
    )
    prior = json.loads(predecessor_path.read_text(encoding="utf-8"))
    assert predecessor["dockerfile_sha256"] == prior["source_bindings"]["Dockerfile"]
    assert set(proof["source_bindings"]) == {"Dockerfile"}
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert hashlib.sha256(dockerfile.encode()).hexdigest() == (
        proof["source_bindings"]["Dockerfile"]
    )
    supplier = proof["immutable_supplier"]
    assert supplier["source_commit"] == "dc53e56e02753f700d12234f19044dad7efe228a"
    assert supplier["workflow_dispatch_run_id"] == 42517511702
    assert supplier["workflow_result"] == "completed_success"
    assert supplier["verified_oci_labels"] == {
        "org.opencontainers.image.revision": supplier["source_commit"],
        "org.opencontainers.image.source": "https://github.com/heimgewebe/schauwerk",
    }
    assert supplier["image_ref"] == (
        "ghcr.io/heimgewebe/schauwerk-schaubild@sha256:"
        "a0f29a13e86244654afdeafb7b900357b8af29bd802b6fae374ca1f7f0b94597"
    )
    assert ("COPY --from=" + supplier["image_ref"]) in dockerfile
    assert "ADD --checksum" not in dockerfile
    assert "d2 --version | grep -qx 'v0.9.0'" in dockerfile
    for path in supplier["carried_files"]:
        assert path in dockerfile
    assert proof["vendor"]["upstream_archive_sha256"] == (
        "5669ddc46b99e942cc96078f4a4e36d5e62103348f4c05179ede27802fdd87a9"
    )
    return proof



EVIDENCE = ROOT / "docs/operators/evidence/sw013-schaufenster-20260711"
HARDENING_EVIDENCE = ROOT / "docs/operators/evidence/infrastructure-hardening-20260904"
CODEQL_TRIAGE_EVIDENCE = ROOT / "docs/operators/evidence/codeql-residual-triage-20260904"
MIRO_OAUTH_EVIDENCE = ROOT / "docs/operators/evidence/miro-oauth-refresh-hardening-20260905"
SCHAUBILD_CUTOVER_EVIDENCE = ROOT / "docs/operators/evidence/schaubild-native-cutover-20260918"
SCHAUBILD_RUNTIME_EVIDENCE = ROOT / "docs/operators/evidence/schaubild-native-runtime-20260918"
SCHAUBILD_DRAWIO_NATIVE_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-drawio-native-first-20260920"
)
SCHAUBILD_NATIVE_EDITOR_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-native-editor-20260922"
)
SCHAUBILD_NATIVE_DRAFT_RESTORE_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-native-draft-restore-20260929"
)
SCHAUBILD_PRODUCT_UI_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-product-ui-20260929"
)
SCHAUBILD_PRODUCT_UI_REVIEW_FIX_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-product-ui-review-fixes-20260930"
)
SCHAUBILD_PRODUCT_UI_FINAL_FIX_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-product-ui-final-fixes-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-json-canvas-text-fit-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-json-canvas-text-fit-final-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_ZERO_ADVANCE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-zero-advance-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_COMBINING_SPACE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-combining-space-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_FALLBACK_CARRY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-fallback-carry-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDEPENDENT_REVIEW_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-independent-review-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_WIDE_LETTERS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-wide-letters-20260930"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_REMEDIATION_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-review-remediation-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_UNICODE_REMEDIATION_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-unicode-remediation-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_CLAIM_INTEGRITY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-claim-integrity-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_HARDENING_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-review-hardening-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_ASCII_FALLBACK_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-ascii-fallback-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_NUMERIC_FALLBACK_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-numeric-fallback-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_SVG_WHITESPACE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-svg-whitespace-20261001"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_GEOMETRY_CAP_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-geometry-cap-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_ELLIPSIS_WIDTH_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-ellipsis-width-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDIC_ZWJ_FLOOR_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-indic-zwj-floor-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_INVARIANTS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-final-invariants-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_EMOJI_PRESENTATION_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-emoji-presentation-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_MARKDOWN_LINEAR_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-markdown-linear-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_VERTICAL_MARKER_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-json-canvas-text-fit-vertical-marker-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_SUPPLEMENTARY_SYMBOLS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-json-canvas-text-fit-supplementary-symbols-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-json-canvas-text-fit-viewer-startup-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_STATUS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-json-canvas-text-fit-viewer-startup-status-20261002"
)
SCHAUBILD_JSON_CANVAS_TEXT_FIT_PRIVATE_USE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-json-canvas-text-fit-private-use-20261002"
)
SCHAUBILD_UI_CONTROLS_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-ui-controls-20261002"
)
SCHAUBILD_UI_CONTROLS_RESIZE_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-ui-controls-resize-20261002"
)
SCHAUBILD_NATIVE_SMOKE_PIPEFAIL_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-native-smoke-pipefail-20261003"
)
SCHAUBILD_EDGE_LABEL_WIDTH_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-edge-label-width-20261003"
)
SCHAUBILD_CONTENT_EDITING_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-content-editing-20261003"
)
SCHAUBILD_CONTENT_EDITING_RECOVERY_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-content-editing-recovery-20261003"
)
SCHAUBILD_CONTENT_EDITING_FORM_SUBMIT_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-content-editing-form-submit-20261003"
)
SCHAUBILD_CONTENT_EDITING_VALID_DRAFT_RECOVERY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-content-editing-valid-draft-recovery-20261003"
)
SCHAUBILD_CONTENT_EDITING_RECOVERY_LAYOUT_RELOAD_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-content-editing-recovery-layout-reload-20261004"
)
SCHAUBILD_CONTENT_EDITING_SAVE_FEEDBACK_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-content-editing-save-feedback-20261004"
)
SCHAUBILD_CONTENT_EDITING_RECOVERY_SAVE_HARDENING_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-content-editing-recovery-save-hardening-20261004"
)
SCHAUBILD_FOCUS_DEFAULT_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-focus-default-20261004"
)
SCHAUBILD_FOCUS_DEFAULT_REVIEW_FIX_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-focus-default-review-fixes-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_EXPORTS_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-exports-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_REVIEW_FIX_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-review-fixes-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_MOBILE_STATUS_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-mobile-status-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_WRAPPED_DOCK_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-wrapped-dock-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_DARK_STATUS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-dark-status-20261004"
)
SCHAUBILD_SINGLE_WORKSPACE_MAX_CANVAS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-max-canvas-20261005"
)
SCHAUBILD_SINGLE_WORKSPACE_FIT_CLEARANCE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-fit-clearance-20261005"
)
SCHAUBILD_SINGLE_WORKSPACE_REVIEW_CLOSURE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-review-closure-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-review-hardening-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_ZOOM_CONTINUITY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-zoom-continuity-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-fit-retry-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_POPOVER_ANCHORING_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-popover-anchoring-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_FINAL_REVIEW_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-final-review-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_FIT_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-safe-area-fit-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_TEST_CONTRACT_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-safe-area-test-contract-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_MOBILE_320_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-mobile-320-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-side-safearea-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_CI_FONT_LEGACY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-ci-font-legacy-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_INDEPENDENT_REMEDIATION_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-independent-remediation-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_LATE_REVIEW_MENUS_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-late-review-menus-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_CI_DOWNLOAD_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-ci-download-20261008"
)
SCHAUBILD_SINGLE_WORKSPACE_CI_CAPTION_SAFEAREA_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-ci-caption-safearea-final-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_MOBILE_PROMPT_WIDTH_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-ci-prompt-width-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_STATUS_AUTOFIT_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-status-autofit-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_STATUS_DRAG_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-status-drag-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_GESTURE_CANCEL_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-gesture-cancel-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_POINTER_OWNER_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-pointer-owner-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_TAP_AUTOFIT_ROLLBACK_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-tap-autofit-rollback-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_EMBEDDED_HOST_SAFEAREA_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-embedded-host-safearea-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_REVIEW_P2_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-review-p2-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_PINCH_SAVE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-pinch-save-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_HOST_RETRY_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-host-retry-20261009"
)
SCHAUBILD_SINGLE_WORKSPACE_CI_SAVE_FONT_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-single-workspace-ci-save-font-20261010"
)
SCHAUBILD_SINGLE_WORKSPACE_DUAL_NOTCH_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-dual-notch-20261010"
)
SCHAUBILD_SINGLE_WORKSPACE_NO_OBSERVER_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-no-observer-20261010"
)
SCHAUBILD_SINGLE_WORKSPACE_LEGACY_TOOLS_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-legacy-tools-20261010"
)
SCHAUBILD_SINGLE_WORKSPACE_STATUS_REFIT_EVIDENCE = (
    ROOT / "docs/operators/evidence/schaubild-single-workspace-status-refit-20261010"
)
SCHAUBILD_PROCESS_FEEDBACK_ROUTING_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-process-feedback-routing-20261005"
)
SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_FIX_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-process-feedback-routing-review-fix-20261006"
)
SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_COLLISION_FIX_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/"
    "schaubild-process-feedback-routing-review-collision-fix-20261006"
)
SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_CLOSURE_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-process-feedback-routing-review-closure-20261010"
)
SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE = (
    ROOT
    / "docs/operators/evidence/schaubild-process-feedback-routing-outer-path-20261010"
)
SOURCE = ROOT / "docs/operators/evidence/sw012-buehne-20260711/technical/public"


def _json(name: str) -> dict:
    return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))


def _tree_fingerprint(root: Path) -> dict[str, tuple[int, int, str]]:
    return {
        str(path.relative_to(root)): (
            path.stat(follow_symlinks=False).st_mode,
            path.stat(follow_symlinks=False).st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.rglob("*"))
        if path.is_file() and not path.is_symlink()
    }


def _make_store_removable(root: Path) -> None:
    if not root.exists():
        return
    for path in sorted(root.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        if path.is_symlink():
            continue
        mode = 0o700 if path.is_dir() else 0o600
        path.chmod(mode)
    root.chmod(0o700)


def test_sw013_evidence_is_schema_valid_and_reproducible(tmp_path: Path) -> None:
    schema = json.loads(
        (ROOT / "schemas/publication-boundary.v1.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())

    declaration = load_declaration(EVIDENCE / "declaration.json")
    preview, _ = compile_preview(declaration, SOURCE)
    assert preview == _json("preview.json")
    for name in (
        "declaration.json",
        "preview.json",
        "object-manifest.json",
        "active-link.json",
        "withdrawn-link.json",
    ):
        validator.validate(_json(name))

    acceptance = _json("acceptance-receipt.json")
    assert acceptance["acceptance_digest"] == digest_mapping(acceptance, "acceptance_digest")
    for name, record in acceptance["artifacts"].items():
        payload = (EVIDENCE / name).read_bytes()
        assert len(payload) == record["bytes"]
        assert hashlib.sha256(payload).hexdigest() == record["sha256"]
    for name, expected in acceptance["source_file_sha256"].items():
        assert hashlib.sha256((SOURCE / name).read_bytes()).hexdigest() == expected
    expected_implementation_files = {
        "README.md",
        "docs/architecture/schauwerk.md",
        "docs/index.md",
        "docs/operators/evidence/sw013-schaufenster-20260711/README.md",
        "docs/publications/schaufenster-v1.md",
        "docs/roadmap.md",
        "registry/publications.yaml",
        "schemas/publication-boundary.v1.schema.json",
        "src/schauwerk/cli_handlers.py",
        "src/schauwerk/cli_parser.py",
        "src/schauwerk/publication/__init__.py",
        "src/schauwerk/publication/model.py",
        "src/schauwerk/publication/server.py",
        "src/schauwerk/publication/store.py",
        "src/schauwerk/runner.py",
        "tests/publication/test_publication_boundary.py",
        "tests/publication/test_publication_cli.py",
        "tests/publication/test_publication_fixtures.py",
    }
    assert set(acceptance["implementation_file_sha256"]) == expected_implementation_files
    extension_points = {
        "README.md",
        "docs/architecture/schauwerk.md",
        "docs/index.md",
        "docs/roadmap.md",
        "src/schauwerk/cli_handlers.py",
        "src/schauwerk/cli_parser.py",
        "src/schauwerk/runner.py",
        "src/schauwerk/publication/server.py",
        "src/schauwerk/publication/store.py",
        "tests/publication/test_publication_boundary.py",
        "tests/publication/test_publication_fixtures.py",
    }
    for name, expected in acceptance["implementation_file_sha256"].items():
        assert len(expected) == 64
        assert (ROOT / name).is_file()
        if name not in extension_points:
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    assert all(
        value is True
        for key, value in acceptance["checks"].items()
        if key not in {"provider_mutation_attempted", "productive_publication_attempted"}
    )
    assert acceptance["checks"]["provider_mutation_attempted"] is False
    assert acceptance["checks"]["productive_publication_attempted"] is False

    store = tmp_path / "store"
    try:
        release = release_publication(
            declaration=declaration,
            preview=preview,
            source_dir=SOURCE,
            store_root=store,
        )
        assert release == _json("release-receipt.json")
        assert _json("object-manifest.json") == json.loads(
            (store / "objects/grabowski-operational-brief/1.0.0/publication.json").read_text(
                encoding="utf-8"
            )
        )
        assert _json("active-link.json") == json.loads(
            (store / "links/grabowski-brief.json").read_text(encoding="utf-8")
        )

        before_status = _tree_fingerprint(store)
        assert publication_status(store, "grabowski-brief", now="2026-07-12T00:00:00Z") == _json(
            "active-status.json"
        )
        assert publication_status(store, "grabowski-brief", now="2026-08-01T00:00:00Z") == _json(
            "expired-status.json"
        )
        assert _tree_fingerprint(store) == before_status

        withdrawal = withdraw_publication(
            store,
            "grabowski-brief",
            expected_link_digest=release["link_digest"],
            reason="Acceptance lifecycle withdrawal",
            withdrawn_at="2026-07-13T00:00:00Z",
        )
        assert withdrawal == _json("withdrawal-receipt.json")
        assert _json("withdrawn-link.json") == json.loads(
            (store / "links/grabowski-brief.json").read_text(encoding="utf-8")
        )
        before_withdrawn_status = _tree_fingerprint(store)
        assert publication_status(store, "grabowski-brief", now="2026-07-14T00:00:00Z") == _json(
            "withdrawn-status.json"
        )
        assert _tree_fingerprint(store) == before_withdrawn_status
    finally:
        _make_store_removable(store)


def test_registry_keeps_sw013_acceptance_publication_in_draft() -> None:
    registry = yaml.safe_load((ROOT / "registry/publications.yaml").read_text(encoding="utf-8"))
    publication = next(
        item
        for item in registry["publications"]
        if item["id"] == "grabowski.operator-overview.preview"
    )
    assert publication == {
        "id": "grabowski.operator-overview.preview",
        "view_id": "grabowski.operator-overview",
        "status": "draft",
        "audience": "operator",
        "artifact_path": ("docs/operators/evidence/sw013-schaufenster-20260711/declaration.json"),
        "source_revision": "2026-07-10-fixture",
        "expires_at": "2026-08-01T00:00:00Z",
    }


def test_immutable_fixture_modes_are_read_only_after_release(tmp_path: Path) -> None:
    declaration = load_declaration(EVIDENCE / "declaration.json")
    preview = _json("preview.json")
    store = tmp_path / "store"
    try:
        release_publication(
            declaration=declaration,
            preview=preview,
            source_dir=SOURCE,
            store_root=store,
        )
        object_root = store / "objects/grabowski-operational-brief/1.0.0"
        assert stat.S_IMODE(object_root.stat().st_mode) == 0o555
        assert stat.S_IMODE((object_root / "bundle").stat().st_mode) == 0o555
        for path in object_root.rglob("*"):
            if path.is_file():
                assert stat.S_IMODE(path.stat().st_mode) == 0o444
    finally:
        _make_store_removable(store)


def test_infrastructure_hardening_acceptance_and_successor_bind_security_revisions() -> None:
    receipt = json.loads(
        (HARDENING_EVIDENCE / "acceptance-receipt.json").read_text(encoding="utf-8")
    )
    assert receipt["schema_version"] == "schauwerk-infrastructure-hardening-acceptance.v1"
    assert receipt["acceptance_digest"] == digest_mapping(receipt, "acceptance_digest")
    assert receipt["parent_evidence"] == {
        "acceptance_digest": "88628daaff65b9b7956d03204ca106dd8e2b41990cc47eab8e9923825141ba75",
        "path": "docs/operators/evidence/sw013-schaufenster-20260711/acceptance-receipt.json",
    }
    expected_files = {
        ".github/workflows/validate.yml",
        "src/schauwerk/operator/receipts.py",
        "src/schauwerk/publication/server.py",
        "src/schauwerk/publication/store.py",
        "src/schauwerk/runner.py",
        "src/schauwerk/surfaces/miro/credentials.py",
        "tests/miro/test_credentials.py",
        "tests/operator/test_regions.py",
        "tests/publication/test_publication_boundary.py",
        "tests/test_runner_output_security.py",
        "tests/test_validate_workflow_security.py",
        "tests/visual/test_standalone_editor.py",
    }
    assert set(receipt["implementation_file_sha256"]) == expected_files

    successor = json.loads((CODEQL_TRIAGE_EVIDENCE / "triage.json").read_text(encoding="utf-8"))
    assert successor["schema_version"] == "schauwerk-codeql-residual-triage.v1"
    assert successor["parent_evidence"] == {
        "acceptance_digest": receipt["acceptance_digest"],
        "file_sha256": hashlib.sha256(
            (HARDENING_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/infrastructure-hardening-20260904/acceptance-receipt.json",
    }
    successor_body = dict(successor)
    successor_digest = successor_body.pop("triage_digest")
    assert (
        hashlib.sha256(
            json.dumps(
                successor_body, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")
        ).hexdigest()
        == successor_digest
    )

    schaubild_successor = json.loads(
        (SCHAUBILD_CUTOVER_EVIDENCE / "acceptance-receipt.json").read_text(encoding="utf-8")
    )
    assert schaubild_successor["schema_version"] == "schauwerk-schaubild-native-cutover.v1"
    assert schaubild_successor["parent_evidence"] == {
        "acceptance_digest": receipt["acceptance_digest"],
        "file_sha256": hashlib.sha256(
            (HARDENING_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/infrastructure-hardening-20260904/acceptance-receipt.json",
        "schema_version": receipt["schema_version"],
    }
    assert schaubild_successor["evidence_digest"] == digest_mapping(
        schaubild_successor, "evidence_digest"
    )
    runtime_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "src/schauwerk/visual/standalone_editor.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_ai_handoff.py",
    }
    smoke_pipefail_superseded_files = {
        "scripts/ci/smoke-native-schaubild-runtime.sh",
        "tests/visual/test_standalone_editor.py",
    }
    native_image_readback_superseded_files = {
        ".github/workflows/native-schaubild-image.yml",
    }
    for name, expected in schaubild_successor["source_bindings"].items():
        if name not in runtime_superseded_files:
            assert _historical_source_sha256(name) == expected

    runtime_successor = json.loads(
        (SCHAUBILD_RUNTIME_EVIDENCE / "acceptance-receipt.json").read_text(encoding="utf-8")
    )
    assert runtime_successor["schema_version"] == "schauwerk-schaubild-native-runtime.v1"
    assert runtime_successor["parent_evidence"] == {
        "evidence_digest": schaubild_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_CUTOVER_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/schaubild-native-cutover-20260918/acceptance-receipt.json",
        "schema_version": schaubild_successor["schema_version"],
    }
    assert runtime_successor["evidence_digest"] == digest_mapping(
        runtime_successor, "evidence_digest"
    )
    editor_superseded_files = {
        "Dockerfile",
        "Makefile",
        "scripts/run_browser_smoke.py",
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "src/schauwerk/visual/native_diagram.py",
        "src/schauwerk/visual/drawio_import.py",
        "src/schauwerk/visual/json_fidelity.py",
        "src/schauwerk/visual/native_document.py",
        "src/schauwerk/visual/native_viewer.py",
        "src/schauwerk/visual/standalone_editor.py",
        "tests/visual/test_native_canvas_editor.py",
        "tests/visual/test_native_document.py",
        "tests/visual/test_drawio_import.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor.py",
    }
    drawio_native_superseded_files = {
        "Dockerfile",
        "docs/plans/standalone-diagram-editor-spike-v1.md",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "src/schauwerk/visual/standalone_editor.py",
        "tests/visual/test_standalone_editor.py",
    } | editor_superseded_files
    for name, expected in runtime_successor["source_bindings"].items():
        if name == "src/schauwerk/visual/representation.py":
            # September's immutable technical evidence still binds its old
            # bytes. The FD-bound staging repair is a new tested revision,
            # not an inherited visual acceptance of that older source.
            assert expected == (
                "a16ee84215022a4843528c8d22b598aba8c4d3300ca117d46ef4f3dc7e772cbc"
            )
            assert _historical_source_sha256(name) == (
                "6e53f09f0c68e25c721203c2a879092a55d6af5920e058015749434dd62716fb"
            )
            continue
        if name not in (
            drawio_native_superseded_files
            | smoke_pipefail_superseded_files
            | native_image_readback_superseded_files
        ):
            assert _historical_source_sha256(name) == expected

    drawio_successor = json.loads(
        (SCHAUBILD_DRAWIO_NATIVE_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert drawio_successor["schema_version"] == "schauwerk-schaubild-drawio-native-first.v1"
    assert drawio_successor["parent_evidence"] == {
        "evidence_digest": runtime_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_RUNTIME_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/schaubild-native-runtime-20260918/acceptance-receipt.json",
        "schema_version": runtime_successor["schema_version"],
    }
    assert drawio_successor["evidence_digest"] == digest_mapping(
        drawio_successor, "evidence_digest"
    )
    for name, expected in drawio_successor["source_bindings"].items():
        if name not in editor_superseded_files:
            assert _historical_source_sha256(name) == expected

    draft_restore_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    product_ui_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "src/schauwerk/visual/standalone_editor.py",
        "tests/visual/test_native_canvas_editor.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_standalone_editor.py",
    }
    product_ui_review_fix_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    final_ui_fix_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_font_controls.py",
    }
    json_canvas_text_fit_superseded_files = {
        "Dockerfile",
        "src/schauwerk/visual/grapheme.py",
        "src/schauwerk/visual/native_diagram.py",
        "src/schauwerk/visual/native_viewer.py",
        "src/schauwerk/visual/standalone_editor.py",
        "tests/visual/test_native_diagram.py",
        "tests/visual/test_native_document.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_standalone_editor.py",
    }
    json_canvas_text_fit_final_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_zero_advance_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_combining_space_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_fallback_carry_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_independent_review_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_wide_letters_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_review_remediation_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_unicode_remediation_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_review_hardening_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_ascii_fallback_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_numeric_fallback_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_svg_whitespace_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_geometry_cap_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_ellipsis_width_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_indic_zwj_floor_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_final_invariants_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_emoji_presentation_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_markdown_linear_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_vertical_marker_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_supplementary_symbols_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    json_canvas_text_fit_viewer_startup_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    json_canvas_text_fit_viewer_startup_status_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
    }
    json_canvas_text_fit_private_use_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    edge_label_width_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_document.py",
    }
    content_editing_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_recovery_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_form_submit_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_valid_draft_recovery_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_recovery_layout_reload_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_save_feedback_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    content_editing_recovery_save_hardening_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
    }
    ui_controls_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    ui_controls_resize_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    focus_default_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
    }
    focus_default_review_fix_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_canvas_editor.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor_font_controls.py",
    }
    single_workspace_exports_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_review_fix_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_mobile_status_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_wrapped_dock_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_dark_status_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_max_canvas_superseded_files = {
        "Makefile",
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_fit_clearance_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_review_closure_superseded_files = {
        "Makefile",
        "scripts/run_browser_smoke.py",
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_browser_smoke_runner.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_review_hardening_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_zoom_continuity_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_fit_retry_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_popover_anchoring_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_final_review_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_safe_area_fit_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_safe_area_test_contract_superseded_files = {
        "tests/visual/test_native_viewer.py",
    }
    single_workspace_mobile_320_superseded_files = {
        "Makefile",
        "scripts/run_browser_smoke.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_side_safearea_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_ci_font_legacy_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_independent_remediation_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
        "tests/visual/test_standalone_editor.py",
    }
    single_workspace_late_review_menus_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_ci_download_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_ci_caption_safearea_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_mobile_prompt_width_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
    }
    single_workspace_status_autofit_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_status_drag_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_gesture_cancel_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_pointer_owner_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_tap_autofit_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_tap_autofit_browser.py",
        "Makefile",
        "scripts/run_browser_smoke.py",
    }
    single_workspace_embedded_host_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
        "tests/visual/test_standalone_editor_font_controls.py",
    }
    # Undo/redo updates an isolated Node harness, not the historical
    # visually accepted source bytes; the original receipt remains immutable.
    native_history_harness_superseded_files = {
        "tests/visual/test_standalone_editor.py",
    }
    # PR #218 enabled PNG in native mode and replaced two former hide-policy
    # test assertions. Older acceptance receipts remain bound to historical
    # source bytes; this exact later test revision supersedes those bindings.
    native_png_export_test_superseded_files = {
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    single_workspace_review_p2_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer_tap_autofit_browser.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_standalone_editor_font_controls.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_pinch_save_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_viewer_tap_autofit_browser.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_host_retry_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_ci_save_font_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    # New observation-mode implementation supersedes only these source files;
    # historical immutable receipts remain verified against their own revisions.
    observation_mode_superseded_files = {
        "src/schauwerk/resources/native_viewer/assets.py",
        "tests/visual/test_native_viewer_browser.py",
    }
    single_workspace_dual_notch_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_no_observer_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
    }
    single_workspace_legacy_tools_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_product_ui.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    single_workspace_status_refit_superseded_files = {
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_standalone_editor_single_workspace.py",
    }
    process_feedback_routing_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    process_feedback_routing_review_fix_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    process_feedback_routing_review_collision_fix_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    process_feedback_routing_review_closure_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    process_feedback_routing_outer_path_superseded_files = {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    process_feedback_routing_parallel_long_superseded_files = (
        process_feedback_routing_outer_path_superseded_files
    )
    process_feedback_routing_anchor_cluster_superseded_files = (
        process_feedback_routing_parallel_long_superseded_files
    )
    process_feedback_routing_feedback_fullpath_superseded_files = (
        process_feedback_routing_anchor_cluster_superseded_files
    )
    process_feedback_routing_long_leg_superseded_files = (
        process_feedback_routing_feedback_fullpath_superseded_files
    )
    process_feedback_routing_cluster_occupancy_superseded_files = (
        process_feedback_routing_long_leg_superseded_files
    )
    process_feedback_routing_feedback_path_clearance_superseded_files = (
        process_feedback_routing_cluster_occupancy_superseded_files
    )
    process_feedback_routing_feedback_route_envelope_superseded_files = (
        process_feedback_routing_feedback_path_clearance_superseded_files
    )
    # A later, immutable successor owns the two changed source-file bindings.
    feedback_five_p2_superseded_files = (
        process_feedback_routing_feedback_route_envelope_superseded_files
    )
    # The next immutable postreview successor owns the current source bytes.
    feedback_postreview_two_p2_superseded_files = (
        feedback_five_p2_superseded_files
    )
    # The eight-P2 successor alone binds the newly corrected source bytes.
    feedback_forward_shared_source_p2_superseded_files = (
        feedback_postreview_two_p2_superseded_files
    )
    # Latest immutable successor binds only the newly corrected source bytes.
    feedback_intermediate_local_branch_p2_superseded_files = (
        feedback_forward_shared_source_p2_superseded_files
    )
    # A tenth immutable successor binds the corrected transactional peer move.
    feedback_transactional_peer_move_p2_superseded_files = (
        feedback_intermediate_local_branch_p2_superseded_files
    )
    # The eleventh/twelfth-P2 create-only receipt binds the current files.
    feedback_safe_sideports_p2_superseded_files = (
        feedback_transactional_peer_move_p2_superseded_files
    )
    editor_successor = json.loads(
        (SCHAUBILD_NATIVE_EDITOR_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert editor_successor["schema_version"] == "schauwerk-schaubild-native-editor.v1"
    assert editor_successor["functional_head"] == "192ab30e80d20cabc18c542bd132d8c318905b38"
    assert editor_successor["parent_evidence"] == {
        "evidence_digest": drawio_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_DRAWIO_NATIVE_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-drawio-native-first-20260920/acceptance-receipt.json"
        ),
        "schema_version": drawio_successor["schema_version"],
    }
    assert editor_successor["evidence_digest"] == digest_mapping(
        editor_successor, "evidence_digest"
    )
    assert set(editor_successor["source_bindings"]) == editor_superseded_files
    for name, expected in editor_successor["source_bindings"].items():
        if name in (
            single_workspace_max_canvas_superseded_files
            | single_workspace_review_closure_superseded_files
        ):
            continue
        if name not in (
            draft_restore_superseded_files
            | product_ui_superseded_files
            | final_ui_fix_superseded_files
            | json_canvas_text_fit_superseded_files
            | set(_smart_edge_source_proof()["source_bindings"])
        ):
            assert _historical_source_sha256(name) == expected
    assert editor_successor["checks"]["browser_smoke_passed_count"] == 7
    assert editor_successor["checks"]["clipped_edge_labels_do_not_block_node_drag"] is True
    assert (
        editor_successor["checks"]["json_canvas_core_geometry_requires_integer_numbers"]
        is True
    )
    assert (
        editor_successor["checks"]["failed_superseding_native_rebuild_preserves_active_bundle"]
        is True
    )
    assert (
        editor_successor["checks"][
            "native_renderer_failure_is_retryable_service_unavailable"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "exclusive_supersede_projects_global_entry_and_byte_capacity"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "shared_supersede_retains_global_entry_and_byte_capacity_charge"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["pre_acceptance_successor_binding_failure_reproduced"]
        is True
    )
    assert (
        editor_successor["checks"][
            "browser_startup_flake_cleared_by_isolated_and_official_smoke"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["empty_canvas_browser_state_republish_deterministic"]
        is True
    )
    assert (
        editor_successor["checks"]["hosted_canvas_browser_readiness_deterministic"]
        is True
    )
    assert (
        editor_successor["checks"][
            "native_svg_export_prefers_loaded_frame_after_bundle_expiry"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "hosted_viewer_waits_for_script_ready_before_state_republish"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "canvas_limit_browser_state_republish_deterministic"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "expired_native_client_lease_drops_stale_consumer_before_reacquire"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["synchronized_svg_preserves_source_digest"]
        is True
    )
    assert (
        editor_successor["checks"]["live_modified_canvas_svg_strips_stale_digest"]
        is True
    )
    assert (
        editor_successor["checks"][
            "supersede_projection_carries_through_prune_capacity"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "prune_revalidates_supersede_projection_after_foreign_repin"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["supersede_projection_reaches_post_build_prune"]
        is True
    )
    assert (
        editor_successor["checks"][
            "successful_supersede_prunes_released_projection_after_delivery"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "canonical_canvas_snapshot_ignores_object_key_order"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "embedded_canvas_source_limits_rejected_before_normalization"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_unsafe_integers_rejected_before_roundtrip"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_numeric_tokens_preserve_javascript_roundtrip_fidelity"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "direct_native_api_rejects_lossy_canvas_numeric_tokens"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "native_canvas_drag_coordinates_stay_within_document_budget"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_duplicate_members_rejected_before_authority"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_duplicate_member_keys_compare_decoded_object_locally"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "native_viewer_cli_rejects_lossy_json_before_document_authority"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "shared_json_fidelity_guards_preserve_standalone_contract"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "docker_runtime_closure_includes_shared_json_fidelity"
        ]
        is True
    )
    assert editor_successor["checks"]["ci_equivalent_validate_passed"] is True
    assert (
        editor_successor["checks"][
            "native_geometry_return_annotations_match_runtime_shapes"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["canvas_hex_colors_require_canonical_rrggbb"]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_native_primary_with_lazy_legacy_rejection_fallback"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "permanent_native_rejection_rerenders_last_live_valid_state"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "native_canvas_document_change_persists_restoreable_native_draft"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "supersede_release_assertion_waits_for_post_delivery_cleanup"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "transient_native_rebuild_candidate_persists_restoreable_draft"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["same_ip_native_consumers_release_independently"]
        is True
    )
    assert (
        editor_successor["checks"][
            "normalized_json_canvas_overflow_rejected_before_renderer_spawn"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_product_counts_rejected_before_expensive_conversion"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_product_counts_include_omitted_optional_arrays"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "terminal_supersede_history_reuses_capacity_without_raising_limit"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "undelivered_cache_hit_releases_consumer_acquisition"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["native_recovery_browser_waits_for_viewer_ready_signal"]
        is True
    )
    assert (
        editor_successor["checks"]["canvas_node_labels_clipped_to_node_bounds"] is True
    )
    assert editor_successor["checks"]["edge_operations_cancel_on_escape"] is True
    assert editor_successor["checks"]["canvas_self_loops_honor_explicit_sides"] is True
    assert (
        editor_successor["checks"]["native_rebuild_preserves_active_frame_until_success"]
        is True
    )
    assert editor_successor["checks"]["stale_canvas_svg_export_fails_closed"] is True
    assert (
        editor_successor["checks"]["document_node_bounds_ignore_clipped_label_bbox"]
        is True
    )
    assert (
        editor_successor["checks"]["failed_native_rebuild_preserves_latest_state_with_explicit_retry"]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_group_backgrounds_rejected_instead_of_silently_dropped"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_markdown_display_normalized_without_roundtrip_loss"
        ]
        is True
    )
    assert editor_successor["checks"]["drawio_xml_entity_expansion_hardened"] is True
    assert editor_successor["checks"]["drawio_xml_namespace_shape_preserved"] is True
    assert (
        editor_successor["checks"]["native_product_limits_block_mutation_before_rebuild"]
        is True
    )
    assert (
        editor_successor["checks"]["permanent_native_rebuild_rejection_restores_last_valid_state"]
        is True
    )
    assert (
        editor_successor["checks"]["extension_only_json_canvas_detected_and_preserved"]
        is True
    )
    assert (
        editor_successor["checks"][
            "extension_only_json_canvas_requires_explicit_canvas_context"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["canvas_ids_reject_xml_attribute_normalized_whitespace"]
        is True
    )
    assert (
        editor_successor["checks"][
            "non_document_live_svg_strips_canonical_input_digest"
        ]
        is True
    )
    assert (
        editor_successor["checks"][
            "json_canvas_fidelity_rejections_preserve_specific_browser_reason"
        ]
        is True
    )
    assert (
        editor_successor["checks"]["native_cutover_boundary_declares_json_canvas"]
        is True
    )

    draft_restore_successor = json.loads(
        (SCHAUBILD_NATIVE_DRAFT_RESTORE_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        draft_restore_successor["schema_version"]
        == "schauwerk-schaubild-native-draft-restore.v1"
    )
    assert (
        draft_restore_successor["functional_head"]
        == "1c2c43086c063a349637f61b580c09a29775543b"
    )
    assert draft_restore_successor["parent_evidence"] == {
        "evidence_digest": editor_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_NATIVE_EDITOR_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-native-editor-20260922/acceptance-receipt.json"
        ),
        "schema_version": editor_successor["schema_version"],
    }
    assert draft_restore_successor["evidence_digest"] == digest_mapping(
        draft_restore_successor, "evidence_digest"
    )
    assert set(draft_restore_successor["source_bindings"]) == draft_restore_superseded_files
    for name, expected in draft_restore_successor["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            product_ui_superseded_files | json_canvas_text_fit_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert draft_restore_successor["checks"] == {
        "focused_restore_tests_passed": True,
        "functional_head_independent_opus_review_passed": True,
        "historical_acceptance_left_immutable": True,
        "native_canvas_document_change_persists_restoreable_native_draft": True,
        "native_canvas_draft_restore_dispatches_document_to_native_editor": True,
        "ruff_passed": True,
        "standalone_editor_full_module_passed": True,
    }
    assert draft_restore_successor["check_evidence"] == {
        "focused_restore_tests_passed": {
            "argv_sha256": (
                "d22d40c9d980ed5ca0a10d49de65dc4f88ba9e3c10d92f9f2314561ba1f67d2f"
            ),
            "execution_kind": "source_bound_python3_pytest",
            "finalization_receipt_sha256": (
                "943a387f64490390017db033732ce56b1a737152ac9fc0a2638daf77da3caa67"
            ),
            "job_unit": "grabowski-job-dd920e2b4b11",
            "result": "succeeded",
            "source_bindings": draft_restore_successor["source_bindings"],
            "validation_head": "684f386eda27fef12ae6a5010aa78823d328f974",
        },
        "standalone_editor_full_module_passed": {
            "argv_sha256": (
                "f5edf0ee1f16c0ae60a81a93801f427fb8a34e84263b55d3ffe62d1c875885f4"
            ),
            "execution_kind": "direct_python3_pytest",
            "finalization_receipt_sha256": (
                "55b2571281463d4a423ce5468389a18a0395289df76d8d010fee984381223a2c"
            ),
            "functional_head": "1c2c43086c063a349637f61b580c09a29775543b",
            "job_unit": "grabowski-job-094eccad77a0",
            "result": "succeeded",
        },
        "ruff_passed": {
            "argv_sha256": (
                "3922639b99666924940ea6bc51c9ffcf32f887816bbb42a43dac528493266d75"
            ),
            "execution_kind": "direct_python3_ruff",
            "finalization_receipt_sha256": (
                "a9ea5c976f475f47963fd8a21edcf7c92b46b001b88d8dc44bff4b75ff25fcf6"
            ),
            "job_unit": "grabowski-job-38a669aca771",
            "result": "succeeded",
            "source_bindings": draft_restore_successor["source_bindings"],
        },
        "functional_head_independent_opus_review_passed": {
            "reviewed_head": "1c2c43086c063a349637f61b580c09a29775543b",
            "reviewed_diff_sha256": (
                "8ec87f60bd2391efd0d70e3b64ab9925201062925dcb179affa8c9c27e78ffcb"
            ),
            "role_receipt_file_sha256": (
                "c4d27dd9b8cc42cbc64b805f8de5c28525c1bc1315a4b6308e1439dff8f60177"
            ),
            "role_receipt_sha256": (
                "96c09fff09f54accaad608962c3db032c16c1b5181cc35afbc8af7a48901a41d"
            ),
            "verdict": "PASS",
        },
    }
    assert (
        "supported local browser-smoke execution; the direct pytest/Ruff jobs "
        "recorded above used the local python3 module path, while the repository "
        "browser-smoke path selected python3.11 without pytest on this host"
        in draft_restore_successor["does_not_establish"]
    )
    assert (
        "independent Opus approval of this successor evidence revision or any "
        "later head; the recorded PASS is bound only to functional_head "
        "1c2c43086c063a349637f61b580c09a29775543b"
        in draft_restore_successor["does_not_establish"]
    )

    product_ui_successor = json.loads(
        (SCHAUBILD_PRODUCT_UI_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        product_ui_successor["schema_version"]
        == "schauwerk-schaubild-product-ui.v1"
    )
    assert (
        product_ui_successor["functional_head"]
        == "f7f0cd956386bc82202fd7f9633bb0b11f68a343"
    )
    assert product_ui_successor["parent_evidence"] == {
        "evidence_digest": draft_restore_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_NATIVE_DRAFT_RESTORE_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-native-draft-restore-20260929/acceptance-receipt.json"
        ),
        "schema_version": draft_restore_successor["schema_version"],
    }
    assert product_ui_successor["evidence_digest"] == digest_mapping(
        product_ui_successor, "evidence_digest"
    )
    expected_product_ui_bindings = product_ui_superseded_files | {
        "tests/visual/test_native_viewer_product_ui.py",
        "tests/visual/test_standalone_editor_product_ui.py",
    }
    assert set(product_ui_successor["source_bindings"]) == expected_product_ui_bindings
    for name, expected in product_ui_successor["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            product_ui_review_fix_superseded_files
            | final_ui_fix_superseded_files
            | json_canvas_text_fit_superseded_files
            | ui_controls_superseded_files
            | focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert product_ui_successor["checks"] == {
        "historical_acceptance_left_immutable": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "desktop_start_visual_readback_passed": True,
        "mobile_start_visual_readback_passed": True,
        "desktop_native_workspace_visual_readback_passed": True,
        "mobile_native_workspace_cold_start_visual_readback_passed": True,
        "critical_diff_self_review_passed": True,
    }
    self_review_evidence = product_ui_successor["check_evidence"][
        "critical_diff_self_review_passed"
    ]
    assert self_review_evidence == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-product-ui-20260929/grabowski-self-review.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PRODUCT_UI_EVIDENCE / "grabowski-self-review.json"
            ).read_bytes()
        ).hexdigest(),
        "review_mode": "critical_diff_review",
        "verdict": "PASS",
        "reviewed_head": "f7f0cd956386bc82202fd7f9633bb0b11f68a343",
        "reviewed_diff_sha256": (
            "1dfc35169c372161cd088ba7862d0ffc14f4a6cff13e8d46d1623f39327ecd0c"
        ),
    }
    assert (
        "independent review of the Product-UI revision"
        in product_ui_successor["does_not_establish"]
    )
    assert (
        "user visual acceptance of the Product-UI revision"
        in product_ui_successor["does_not_establish"]
    )

    product_ui_review_fix = json.loads(
        (SCHAUBILD_PRODUCT_UI_REVIEW_FIX_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        product_ui_review_fix["schema_version"]
        == "schauwerk-schaubild-product-ui-review-fixes.v1"
    )
    assert (
        product_ui_review_fix["functional_head"]
        == "13c1324ba0ed9aab75a0b5a314a620442b961f01"
    )
    assert product_ui_review_fix["parent_evidence"] == {
        "evidence_digest": product_ui_successor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_PRODUCT_UI_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/schaubild-product-ui-20260929/acceptance-receipt.json",
        "schema_version": product_ui_successor["schema_version"],
    }
    assert product_ui_review_fix["evidence_digest"] == digest_mapping(
        product_ui_review_fix, "evidence_digest"
    )
    expected_review_fix_bindings = product_ui_review_fix_superseded_files | {
        "tests/visual/test_standalone_editor_font_controls.py",
    }
    assert set(product_ui_review_fix["source_bindings"]) == expected_review_fix_bindings
    for name, expected in product_ui_review_fix["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            final_ui_fix_superseded_files
            | json_canvas_text_fit_superseded_files
            | ui_controls_superseded_files
            | focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert product_ui_review_fix["checks"] == {
        "historical_product_ui_acceptance_left_immutable": True,
        "unsupported_plain_text_claim_removed": True,
        "focus_mode_exit_visible_and_clickable": True,
        "focused_tests_passed": True,
        "exact_head_browser_readback_passed": True,
        "critical_diff_self_review_passed": True,
    }
    review_fix_self_review = product_ui_review_fix["check_evidence"][
        "critical_diff_self_review_passed"
    ]
    assert review_fix_self_review == {
        "path": (
            "docs/operators/evidence/schaubild-product-ui-review-fixes-20260930/"
            "grabowski-self-review.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PRODUCT_UI_REVIEW_FIX_EVIDENCE / "grabowski-self-review.json"
            ).read_bytes()
        ).hexdigest(),
        "review_mode": "critical_diff_review",
        "verdict": "PASS",
        "reviewed_head": "13c1324ba0ed9aab75a0b5a314a620442b961f01",
        "reviewed_diff_sha256": (
            "7d1e8f7d835a475163e25c9c290e6e849c9d29b6ed3d62e1a88d8c3e2ae0182c"
        ),
    }
    assert (
        "independent review of the review-fix revision"
        in product_ui_review_fix["does_not_establish"]
    )
    assert (
        "Codex settlement on the later final PR head"
        in product_ui_review_fix["does_not_establish"]
    )

    final_ui_fix = json.loads(
        (SCHAUBILD_PRODUCT_UI_FINAL_FIX_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        final_ui_fix["schema_version"]
        == "schauwerk-schaubild-product-ui-final-fixes.v1"
    )
    assert (
        final_ui_fix["functional_head"]
        == "903e68c7ba9ed6885578a291b8abab5634dcd78f"
    )
    assert final_ui_fix["parent_evidence"] == {
        "evidence_digest": product_ui_review_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PRODUCT_UI_REVIEW_FIX_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-product-ui-review-fixes-20260930/acceptance-receipt.json"
        ),
        "schema_version": product_ui_review_fix["schema_version"],
    }
    assert final_ui_fix["evidence_digest"] == digest_mapping(
        final_ui_fix, "evidence_digest"
    )
    assert set(final_ui_fix["source_bindings"]) == final_ui_fix_superseded_files
    for name, expected in final_ui_fix["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            json_canvas_text_fit_viewer_startup_superseded_files
            | ui_controls_superseded_files
            | focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert final_ui_fix["checks"] == {
        "historical_review_fix_acceptance_left_immutable": True,
        "inactive_edit_controls_hidden_outside_hosted_editing": True,
        "hosted_edit_controls_visible_and_usable": True,
        "focus_controls_clear_of_editor_stage": True,
        "focus_mode_exit_visible_and_clickable": True,
        "supported_formats_product_copy_verified": True,
        "focused_tests_passed": True,
        "browser_smoke_passed": True,
        "final_visual_readback_passed": True,
    }
    browser_evidence = final_ui_fix["check_evidence"]["browser_smoke_passed"]
    assert browser_evidence["job_unit"] == "grabowski-job-58a3b2970edb"
    assert browser_evidence["finalization_receipt_sha256"] == (
        "4c87a25a7a9c031cd8f133378c2e28629c038cca2a879a8fb1c3212d3e5f3547"
    )
    assert browser_evidence["passed_count"] == 7
    visual_readback = final_ui_fix["check_evidence"]["final_visual_readback_passed"]
    assert visual_readback["functional_head"] == final_ui_fix["functional_head"]
    assert visual_readback["focus_contract"] == {
        "controls_max_bottom_px": 56,
        "editor_frame_top_px": 60,
        "editor_stage_padding_top_px": 60,
        "exit_returned_to_normal_workspace": True,
        "no_overlap": True,
    }
    assert visual_readback["product_copy"] == {
        "formats": ["Mermaid", "JSON Canvas", "draw.io"],
        "plain_text_advertised": False,
    }
    assert visual_readback["screenshots_sha256"] == {
        "desktop_focus": (
            "c7f7d4d45c8f77a67b62b8489d6c7d3a8cf94f2b7a63f0872a90bda3fecbb2ad"
        ),
        "desktop_start": (
            "c69b980dc49c189b0c503f91e829e51a0cfdfb483076ad3720de9c7edf10cf88"
        ),
        "desktop_workspace": (
            "de24472784cc4c2bc66b24d0191467eaff147f81a31e959c567ad7989c2129a4"
        ),
        "mobile_start": (
            "a92e386faa9e332c5bdaa5886b5b27504134e8f458fd3331f3a149fb8ed5cb2d"
        ),
        "mobile_workspace_cold_start": (
            "0ecd534e0899759bf71e5c70b9b726fb40ddef413e762410b92a5f4ced86576d"
        ),
    }
    assert (
        "user visual acceptance of the final UI-fix revision"
        in final_ui_fix["does_not_establish"]
    )
    assert (
        "Codex settlement on the later final PR head"
        in final_ui_fix["does_not_establish"]
    )

    json_canvas_text_fit = json.loads(
        (SCHAUBILD_JSON_CANVAS_TEXT_FIT_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        json_canvas_text_fit["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit.v1"
    )
    assert (
        json_canvas_text_fit["functional_head"]
        == "0a1eb7e5ca705d378fbdd1a3e86e8caf7095371c"
    )
    assert (
        json_canvas_text_fit["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit["parent_evidence"] == {
        "evidence_digest": final_ui_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PRODUCT_UI_FINAL_FIX_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-product-ui-final-fixes-20260930/acceptance-receipt.json"
        ),
        "schema_version": final_ui_fix["schema_version"],
    }
    assert json_canvas_text_fit["evidence_digest"] == digest_mapping(
        json_canvas_text_fit, "evidence_digest"
    )
    full_editor_technical_superseded_files = {
        "src/schauwerk/visual/standalone_editor.py",
        "Dockerfile",
    }
    assert set(json_canvas_text_fit["source_bindings"]) == (
        json_canvas_text_fit_superseded_files
    )
    for name, expected in json_canvas_text_fit["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            json_canvas_text_fit_final_superseded_files
            | smoke_pipefail_superseded_files
            | focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
            | process_feedback_routing_superseded_files
            | full_editor_technical_superseded_files
            | set(_smart_edge_source_proof()["source_bindings"])
        ):
            assert _historical_source_sha256(name) == expected
    assert hashlib.sha256(
        (SCHAUBILD_NATIVE_EDITOR_EVIDENCE / "acceptance-receipt.json").read_bytes()
    ).hexdigest() == "9cade3ab2edced27be114b8b7e773750dc33cd47d4d9fcad410a518bda832207"
    assert json_canvas_text_fit["checks"] == {
        "current_main_integrated": True,
        "historical_native_editor_receipt_restored_to_main": True,
        "collapsed_whitespace_cluster_cap_fixed": True,
        "explicit_line_breaks_preserved": True,
        "focused_whitespace_regressions_passed": True,
        "native_document_suite_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_case_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    assert json_canvas_text_fit["check_evidence"][
        "focused_whitespace_regressions_passed"
    ]["passed_count"] == 3
    assert json_canvas_text_fit["check_evidence"]["native_document_suite_passed"][
        "passed_count"
    ] == 154
    assert json_canvas_text_fit["check_evidence"]["browser_smoke_passed"][
        "passed_count"
    ] == 7
    case_readback = json_canvas_text_fit["check_evidence"][
        "exact_case_browser_readback_passed"
    ]
    assert case_readback["long_collapsible_whitespace_lines"] == [
        "abc",
        "defxxxxxx…",
    ]
    assert case_readback["single_space_equivalent_lines"] == [
        "abc",
        "defxxxxxx…",
    ]
    assert case_readback["explicit_multiline_lines"] == [
        "Zeile eins mit",
        "Text",
        "Zeile zwei",
        "bleibt sichtbar",
    ]
    assert case_readback["explicit_multiline_truncated"] is False
    assert (
        "user visual acceptance of the JSON Canvas text-fit revision"
        in json_canvas_text_fit["does_not_establish"]
    )
    assert (
        "current-head Codex settlement after the evidence commit"
        in json_canvas_text_fit["does_not_establish"]
    )

    json_canvas_text_fit_final = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_final["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-final.v1"
    )
    assert (
        json_canvas_text_fit_final["functional_head"]
        == "4f26a3a3bb5fd272aa7e20e135385c28d2f6e756"
    )
    assert (
        json_canvas_text_fit_final["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_final["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-20260930/acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit["schema_version"],
    }
    assert json_canvas_text_fit_final["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_final, "evidence_digest"
    )
    assert set(json_canvas_text_fit_final["source_bindings"]) == (
        json_canvas_text_fit_final_superseded_files
    )
    for name, expected in json_canvas_text_fit_final["source_bindings"].items():
        if name not in json_canvas_text_fit_zero_advance_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_final["checks"] == {
        "historical_text_fit_acceptance_left_immutable": True,
        "xml_forbidden_controls_normalized_before_bounded_grapheme_layout": True,
        "single_line_xml_normalization_preserves_work_cap": True,
        "latin_zwj_uses_base_letter_width": True,
        "shaping_script_zwj_width_preserved": True,
        "focused_xml_zwj_and_work_cap_tests_passed": True,
        "native_document_and_diagram_modules_passed": True,
        "ruff_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_case_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    assert json_canvas_text_fit_final["check_evidence"][
        "focused_xml_zwj_and_work_cap_tests_passed"
    ]["passed_count"] == 7
    assert json_canvas_text_fit_final["check_evidence"]["browser_smoke_passed"][
        "passed_count"
    ] == 7
    final_case_readback = json_canvas_text_fit_final["check_evidence"][
        "exact_case_browser_readback_passed"
    ]
    assert final_case_readback["xml_raw"] == {
        "lines": ["�́�́"],
        "truncated": False,
    }
    assert final_case_readback["xml_replacement"] == {
        "lines": ["�́�́"],
        "truncated": False,
    }
    assert final_case_readback["latin_zwj"]["truncated"] is False
    assert final_case_readback["shaping_script_zwj"]["truncated"] is False
    assert final_case_readback["all_text_boxes_within_node_bounds"] is True
    assert (
        "current-head Codex settlement after the later evidence commit"
        in json_canvas_text_fit_final["does_not_establish"]
    )

    json_canvas_text_fit_zero_advance = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_ZERO_ADVANCE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_zero_advance["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-zero-advance.v1"
    )
    assert (
        json_canvas_text_fit_zero_advance["functional_head"]
        == "c70431f7b88bb16246a9c51c7f45085675cdceb0"
    )
    assert (
        json_canvas_text_fit_zero_advance["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_zero_advance["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_final["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-final-20260930/acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_final["schema_version"],
    }
    assert json_canvas_text_fit_zero_advance["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_zero_advance, "evidence_digest"
    )
    assert set(json_canvas_text_fit_zero_advance["source_bindings"]) == (
        json_canvas_text_fit_zero_advance_superseded_files
    )
    for name, expected in json_canvas_text_fit_zero_advance["source_bindings"].items():
        if name not in json_canvas_text_fit_combining_space_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_zero_advance["checks"] == {
        "historical_final_text_fit_acceptance_left_immutable": True,
        "zero_advance_controls_excluded_from_geometry_probe_cap": True,
        "independent_grapheme_work_cap_preserved": True,
        "byte_work_cap_preserved": True,
        "focused_zero_advance_and_work_cap_tests_passed": True,
        "native_document_and_diagram_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_case_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    assert json_canvas_text_fit_zero_advance["check_evidence"][
        "focused_zero_advance_and_work_cap_tests_passed"
    ]["passed_count"] == 7
    assert json_canvas_text_fit_zero_advance["check_evidence"][
        "browser_smoke_passed"
    ]["passed_count"] == 7
    zero_advance_readback = json_canvas_text_fit_zero_advance["check_evidence"][
        "exact_case_browser_readback_passed"
    ]
    assert zero_advance_readback["visible_text"] == "abcdefghij"
    assert zero_advance_readback["zero_advance_control_count"] == 100
    assert zero_advance_readback["truncated"] is False
    assert zero_advance_readback["all_text_boxes_within_node_bounds"] is True
    assert (
        "current-head Codex settlement after the later evidence commit"
        in json_canvas_text_fit_zero_advance["does_not_establish"]
    )

    json_canvas_text_fit_combining_space = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_COMBINING_SPACE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_combining_space["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-combining-space.v1"
    )
    assert (
        json_canvas_text_fit_combining_space["functional_head"]
        == "fa04a9970466dec9403f814aa05139c6b2d09f63"
    )
    assert (
        json_canvas_text_fit_combining_space["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_combining_space["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_zero_advance["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_ZERO_ADVANCE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-zero-advance-20260930/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_zero_advance["schema_version"],
    }
    assert json_canvas_text_fit_combining_space["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_combining_space, "evidence_digest"
    )
    assert set(json_canvas_text_fit_combining_space["source_bindings"]) == (
        json_canvas_text_fit_combining_space_superseded_files
    )
    for name, expected in json_canvas_text_fit_combining_space[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_fallback_carry_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_combining_space["checks"] == {
        "historical_zero_advance_acceptance_left_immutable": True,
        "already_stripped_collapsible_edge_whitespace_normalized_before_grapheme_fit": True,
        "emitted_combining_mark_line_refit_to_geometry": True,
        "existing_grapheme_and_work_caps_preserved": True,
        "focused_combining_and_regression_tests_passed": True,
        "native_document_and_diagram_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_case_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    assert json_canvas_text_fit_combining_space["check_evidence"][
        "focused_combining_and_regression_tests_passed"
    ]["passed_count"] == 7
    assert json_canvas_text_fit_combining_space["check_evidence"][
        "browser_smoke_passed"
    ]["passed_count"] == 7
    combining_readback = json_canvas_text_fit_combining_space["check_evidence"][
        "exact_case_browser_readback_passed"
    ]
    assert combining_readback["source_label"] == " ́BBBB"
    assert combining_readback["rendered_label"] == "́BB…"
    assert combining_readback["truncated"] is True
    assert combining_readback["all_text_boxes_within_node_bounds"] is True
    assert (
        "current-head Codex settlement after the later evidence commit"
        in json_canvas_text_fit_combining_space["does_not_establish"]
    )

    json_canvas_text_fit_fallback_carry = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_FALLBACK_CARRY_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_fallback_carry["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-fallback-carry.v1"
    )
    assert (
        json_canvas_text_fit_fallback_carry["functional_head"]
        == "21ea3248e02f63a68b701624ad925e3fb90ac2a4"
    )
    assert (
        json_canvas_text_fit_fallback_carry["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_fallback_carry["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_combining_space["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_COMBINING_SPACE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-combining-space-20260930/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_combining_space["schema_version"],
    }
    assert json_canvas_text_fit_fallback_carry["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_fallback_carry, "evidence_digest"
    )
    assert set(json_canvas_text_fit_fallback_carry["source_bindings"]) == (
        json_canvas_text_fit_fallback_carry_superseded_files
    )
    for name, expected in json_canvas_text_fit_fallback_carry[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_independent_review_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_fallback_carry["checks"] == {
        "historical_combining_space_acceptance_left_immutable": True,
        "wide_fallback_punctuation_and_symbols_budgeted_conservatively": True,
        "fallback_width_calibration_uses_font_and_browser_measurements": True,
        "post_trim_wrapped_lines_refit_to_geometry": True,
        "internal_combining_space_carry_no_longer_silently_overflows": True,
        "existing_grapheme_and_work_caps_preserved": True,
        "focused_wide_and_carry_regressions_passed": True,
        "native_document_and_diagram_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_case_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    assert json_canvas_text_fit_fallback_carry["check_evidence"][
        "fallback_width_calibration_uses_font_and_browser_measurements"
    ]["calibrated_range_count"] == 50
    assert json_canvas_text_fit_fallback_carry["check_evidence"][
        "focused_wide_and_carry_regressions_passed"
    ]["passed_count"] == 10
    assert json_canvas_text_fit_fallback_carry["check_evidence"][
        "browser_smoke_passed"
    ]["passed_count"] == 7
    fallback_carry_readback = json_canvas_text_fit_fallback_carry["check_evidence"][
        "exact_case_browser_readback_passed"
    ]
    assert fallback_carry_readback["wide_fallback"]["rendered"] == "‰‰‰‰‰‰…"
    assert fallback_carry_readback["wide_fallback"]["truncated"] is True
    assert (
        fallback_carry_readback["wide_fallback"]["all_text_boxes_within_node_bounds"]
        is True
    )
    assert fallback_carry_readback["internal_carry"]["rendered"] == "éBBBB"
    assert fallback_carry_readback["internal_carry"]["truncated"] is False
    assert (
        fallback_carry_readback["internal_carry"]["all_text_boxes_within_node_bounds"]
        is True
    )
    assert (
        "current-head Codex settlement after the later evidence commit"
        in json_canvas_text_fit_fallback_carry["does_not_establish"]
    )

    json_canvas_text_fit_independent_review = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDEPENDENT_REVIEW_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_independent_review["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-independent-review.v1"
    )
    assert (
        json_canvas_text_fit_independent_review["functional_head"]
        == "aff9ff10032d49bf641e1726450cf9c3b51f3939"
    )
    assert (
        json_canvas_text_fit_independent_review["integrated_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_independent_review["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_fallback_carry["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_FALLBACK_CARRY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-fallback-carry-20260930/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_fallback_carry["schema_version"],
    }
    assert json_canvas_text_fit_independent_review["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_independent_review, "evidence_digest"
    )
    assert set(json_canvas_text_fit_independent_review["source_bindings"]) == (
        json_canvas_text_fit_independent_review_superseded_files
    )
    for name, expected in json_canvas_text_fit_independent_review[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_wide_letters_superseded_files:
            assert _historical_source_sha256(name) == expected
    review_debt = json_canvas_text_fit_independent_review["review_debt"]
    assert review_debt["rejected_head"] == "a4ebdbf1d7757556843bc4fe62a86d79df2cbd55"
    assert review_debt["verdict"] == "REJECT_THIS_REVISION"
    assert review_debt["material_findings"] == 2
    assert review_debt["disposition"] == "remediated_in_new_functional_revision"
    assert json_canvas_text_fit_independent_review["checks"] == {
        "historical_fallback_carry_acceptance_left_immutable": True,
        "rejected_revision_not_reused_as_accepted_revision": True,
        "line_start_carry_normalized_before_width_accounting": True,
        "post_trim_early_abort_removed": True,
        "fallback_calibration_extended_to_all_measured_over_0_9em_candidates": True,
        "fallback_calibration_uses_font_and_browser_measurements": True,
        "emoji_presentation_width_contract_isolated_from_plain_fallback_calibration": True,
        "literal_xml_replacement_width_budgeted_conservatively": True,
        "existing_grapheme_and_work_caps_preserved": True,
        "focused_review_regressions_passed": True,
        "native_document_and_diagram_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_dejavu_browser_readback_passed": True,
        "visual_readback_passed": True,
    }
    calibration = json_canvas_text_fit_independent_review["check_evidence"][
        "fallback_calibration_uses_font_and_browser_measurements"
    ]
    assert calibration["calibrated_codepoint_count"] == 143
    assert calibration["calibrated_range_count"] == 83
    assert calibration["threshold_em"] == 0.9
    assert json_canvas_text_fit_independent_review["check_evidence"][
        "focused_review_regressions_passed"
    ]["passed_count"] == 11
    assert json_canvas_text_fit_independent_review["check_evidence"][
        "browser_smoke_passed"
    ]["passed_count"] == 7
    independent_readback = json_canvas_text_fit_independent_review["check_evidence"][
        "exact_dejavu_browser_readback_passed"
    ]
    assert independent_readback["forced_font"] == "DejaVu Sans Bold"
    assert independent_readback["emdash"]["rendered"] == "——————————"
    assert independent_readback["emdash"]["all_text_boxes_within_node_bounds"] is True
    assert independent_readback["internal_carry"]["rendered"] == "éBBBB"
    assert independent_readback["internal_carry"]["truncated"] is False
    assert independent_readback["internal_carry"]["all_text_boxes_within_node_bounds"] is True
    assert independent_readback["emoji_presentation"]["rendered"] == "©️"
    assert independent_readback["emoji_presentation"]["truncated"] is False
    assert (
        independent_readback["emoji_presentation"]["all_text_boxes_within_node_bounds"]
        is True
    )
    assert (
        "independent review PASS for functional head aff9ff10032d49bf641e1726450cf9c3b51f3939"
        in json_canvas_text_fit_independent_review["does_not_establish"]
    )

    json_canvas_text_fit_wide_letters = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_WIDE_LETTERS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_wide_letters["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-wide-letters.v1"
    )
    assert (
        json_canvas_text_fit_wide_letters["functional_head"]
        == "64605f7b71b4e4be1c71ead5841db5cc78821497"
    )
    assert (
        json_canvas_text_fit_wide_letters["base_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_wide_letters["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_independent_review["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDEPENDENT_REVIEW_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-independent-review-20260930/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_independent_review["schema_version"],
    }
    assert json_canvas_text_fit_wide_letters["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_wide_letters, "evidence_digest"
    )
    assert set(json_canvas_text_fit_wide_letters["source_bindings"]) == (
        json_canvas_text_fit_wide_letters_superseded_files
    )
    for name, expected in json_canvas_text_fit_wide_letters["source_bindings"].items():
        if name not in json_canvas_text_fit_review_remediation_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_wide_letters["checks"] == {
        "historical_independent_review_acceptance_left_immutable": True,
        "u1675_reproduced_as_prior_underbudget_case": True,
        "non_ascii_letter_floor_is_script_aware": True,
        "ascii_letter_metrics_left_unchanged": True,
        "east_asian_wide_floor_preserved_conservatively": True,
        "myanmar_and_canadian_syllabics_extremes_are_tiered": True,
        "shaping_script_zwj_uses_shaping_aware_metric": True,
        "focused_renderer_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "code_suite_excluding_successor_binding_gate_passed": True,
        "exact_u1675_dejavu_bbox_passed": True,
        "successor_full_validate_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
    }
    wide_readback = json_canvas_text_fit_wide_letters["check_evidence"][
        "exact_u1675_dejavu_bbox_passed"
    ]
    assert wide_readback["forced_font"] == "DejaVu Sans"
    assert wide_readback["rendered"] == "ᙵᙵᙵᙵᙵ…"
    assert wide_readback["truncated"] is True
    assert wide_readback["all_text_boxes_within_node_bounds"] is True
    assert wide_readback["text_bbox"]["right"] <= wide_readback["node_bbox"]["width"]
    assert wide_readback["text_bbox"]["bottom"] <= wide_readback["node_bbox"]["height"]
    assert (
        "independent review PASS for functional head 64605f7b71b4e4be1c71ead5841db5cc78821497"
        in json_canvas_text_fit_wide_letters["does_not_establish"]
    )

    json_canvas_text_fit_review_remediation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_REMEDIATION_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_review_remediation["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-review-remediation.v1"
    )
    assert (
        json_canvas_text_fit_review_remediation["functional_head"]
        == "bccbce5cc345784ab35d76c34f8d450652a0b87a"
    )
    assert (
        json_canvas_text_fit_review_remediation["base_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_review_remediation["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_wide_letters["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_WIDE_LETTERS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-wide-letters-20260930/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_wide_letters["schema_version"],
    }
    assert json_canvas_text_fit_review_remediation["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_review_remediation, "evidence_digest"
    )
    assert set(json_canvas_text_fit_review_remediation["source_bindings"]) == (
        json_canvas_text_fit_review_remediation_superseded_files
    )
    for name, expected in json_canvas_text_fit_review_remediation[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_unicode_remediation_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_review_remediation["checks"] == {
        "historical_wide_letter_acceptance_left_immutable": True,
        "rejected_revision_not_reused_as_accepted_revision": True,
        "generic_non_ascii_letter_baseline_restored_to_0_9em": True,
        "measured_letter_outliers_calibrated_separately": True,
        "full_bmp_letter_scan_has_no_underestimates": True,
        "u1675_remains_conservatively_truncated": True,
        "canadian_tail_measurement_disproves_hidden_overflow_claim": True,
        "shaping_script_zwj_budget_is_non_linear": True,
        "shaping_script_wide_single_letter_outliers_preserved": True,
        "fsi_source_normalized_once_per_projection": True,
        "fsi_pathological_pair_probe_is_bounded": True,
        "focused_renderer_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed_after_fresh_profile_retry": True,
        "exact_browser_geometry_and_performance_probe_passed": True,
        "successor_full_validate_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
    }
    remediation_review_debt = json_canvas_text_fit_review_remediation["review_debt"]
    assert remediation_review_debt["rejected_head"] == (
        "50b51f71862e63208e7c0f675537c2c27920f230"
    )
    assert remediation_review_debt["verdict"] == "REJECT_THIS_REVISION"
    assert remediation_review_debt["material_findings"] == 3
    assert [item["disposition"] for item in remediation_review_debt["dispositions"]] == [
        "confirmed_and_remediated",
        "not_reproduced_and_disproved_by_measurement",
        "confirmed_and_remediated",
    ]
    bmp_scan = json_canvas_text_fit_review_remediation["check_evidence"][
        "full_bmp_letter_scan"
    ]
    assert bmp_scan["sample_count"] == 48913
    assert bmp_scan["under_count"] == 0
    assert json_canvas_text_fit_review_remediation["check_evidence"][
        "successor_full_validate_passed"
    ]["passed_count"] == 1583
    remediation_browser = json_canvas_text_fit_review_remediation["check_evidence"][
        "exact_browser_geometry_and_performance_probe"
    ]
    assert remediation_browser["fsi_pair_count"] == 4000
    assert remediation_browser["cases"]["u1675"]["truncated"] is True
    assert remediation_browser["cases"]["u1675"]["inside"] is True
    assert remediation_browser["cases"]["canadian_tail_u1677"]["truncated"] is False
    assert remediation_browser["cases"]["canadian_tail_u1677"]["inside"] is True
    assert remediation_browser["cases"]["devanagari_zwj"]["inside"] is True
    assert remediation_browser["cases"]["malayalam_zwj"]["inside"] is True
    assert remediation_browser["cases"]["malayalam_wide_zwj"]["inside"] is True
    assert (
        "independent review PASS for functional head bccbce5cc345784ab35d76c34f8d450652a0b87a"
        in json_canvas_text_fit_review_remediation["does_not_establish"]
    )


    json_canvas_text_fit_unicode_remediation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_UNICODE_REMEDIATION_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_unicode_remediation["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-unicode-remediation.v1"
    )
    assert (
        json_canvas_text_fit_unicode_remediation["functional_head"]
        == "aca0edd884097741cf1ab5816c163293fef48de4"
    )
    assert (
        json_canvas_text_fit_unicode_remediation["base_main_head"]
        == "7a51dfa618a926f88ce14a96144c1bd360f203b5"
    )
    assert json_canvas_text_fit_unicode_remediation["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_review_remediation["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_REMEDIATION_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-review-remediation-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_review_remediation["schema_version"],
    }
    assert json_canvas_text_fit_unicode_remediation["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_unicode_remediation, "evidence_digest"
    )
    assert set(json_canvas_text_fit_unicode_remediation["source_bindings"]) == (
        json_canvas_text_fit_unicode_remediation_superseded_files
    )
    for name, expected in json_canvas_text_fit_unicode_remediation[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_review_hardening_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_unicode_remediation["checks"] == {
        "historical_review_remediation_acceptance_left_immutable": True,
        "rejected_revision_not_reused_as_accepted_revision": True,
        "u1677_tail_floor_removed": True,
        "full_bmp_letter_scan_has_no_underestimates": True,
        "supplementary_letter_calibration_is_range_bounded": True,
        "full_supplementary_letter_scan_has_no_underestimates": True,
        "multi_letter_shaping_zwj_fallback_is_script_calibrated": True,
        "fsi_resolver_avoids_suffix_slicing": True,
        "fsi_scaling_probe_is_bounded": True,
        "focused_renderer_modules_passed": True,
        "static_validation_passed": True,
        "browser_smoke_passed": True,
        "exact_browser_and_performance_probe_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "git_show_check_passed": True,
    }
    unicode_review_debt = json_canvas_text_fit_unicode_remediation["review_debt"]
    assert unicode_review_debt["rejected_head"] == (
        "437ec208423b6025f6e90bb360476e3548e7b860"
    )
    assert unicode_review_debt["verdict"] == "REJECT_THIS_REVISION"
    assert unicode_review_debt["material_findings"] == 4
    assert [item["disposition"] for item in unicode_review_debt["dispositions"]] == [
        "confirmed_and_remediated",
        "confirmed_and_remediated",
        "confirmed_and_remediated",
        "disproved_by_full_measurement",
    ]
    unicode_github_debt = json_canvas_text_fit_unicode_remediation["github_review_debt"]
    assert unicode_github_debt["thread_id"] == "PRRT_kwDOTGqvHc6nwDCP"
    assert unicode_github_debt["comment_id"] == 4150423149
    assert unicode_github_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    unicode_bmp = json_canvas_text_fit_unicode_remediation["check_evidence"][
        "full_bmp_letter_scan"
    ]
    assert unicode_bmp["sample_count"] == 48913
    assert unicode_bmp["under_count"] == 0
    unicode_supplementary = json_canvas_text_fit_unicode_remediation["check_evidence"][
        "full_supplementary_letter_scan"
    ]
    assert unicode_supplementary["sample_count"] == 87761
    assert unicode_supplementary["under_count"] == 0
    assert unicode_supplementary["calibrated_range_count"] == 216
    assert unicode_supplementary["ranges_sorted_nonoverlap"] is True
    assert unicode_supplementary["u1030c_estimate_em"] == 1.45
    assert unicode_supplementary["u12219_estimate_em"] == 4.05
    unicode_probe = json_canvas_text_fit_unicode_remediation["check_evidence"][
        "exact_browser_and_performance_probe"
    ]
    assert unicode_probe["under_count"] == 0
    assert unicode_probe["cases"]["u1030c"]["estimate_em"] >= (
        unicode_probe["cases"]["u1030c"]["actual_max_em"]
    )
    assert unicode_probe["cases"]["malayalam_chain"]["estimate_em"] >= (
        unicode_probe["cases"]["malayalam_chain"]["actual_max_em"]
    )
    assert unicode_probe["cases"]["myanmar_chain"]["estimate_em"] >= (
        unicode_probe["cases"]["myanmar_chain"]["actual_max_em"]
    )
    assert unicode_probe["cases"]["balinese_chain"]["estimate_em"] >= (
        unicode_probe["cases"]["balinese_chain"]["actual_max_em"]
    )
    unicode_pre_validate = json_canvas_text_fit_unicode_remediation["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert unicode_pre_validate["result"] == "expected_binding_gate_failure"
    assert unicode_pre_validate["passed_count"] == 1583
    assert unicode_pre_validate["failed_count"] == 1
    assert (
        "independent review PASS for functional head "
        "aca0edd884097741cf1ab5816c163293fef48de4"
        in json_canvas_text_fit_unicode_remediation["does_not_establish"]
    )

    json_canvas_text_fit_claim_integrity = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_CLAIM_INTEGRITY_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        json_canvas_text_fit_claim_integrity["schema_version"]
        == "schauwerk-schaubild-json-canvas-text-fit-claim-integrity.v1"
    )
    assert json_canvas_text_fit_claim_integrity["functional_head"] == (
        "aca0edd884097741cf1ab5816c163293fef48de4"
    )
    assert json_canvas_text_fit_claim_integrity["evidence_predecessor_head"] == (
        "4686cb38154e7c24b9bfb53ae23f82c9fdf79c22"
    )
    assert json_canvas_text_fit_claim_integrity["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_unicode_remediation["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_UNICODE_REMEDIATION_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-unicode-remediation-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_unicode_remediation["schema_version"],
    }
    assert json_canvas_text_fit_claim_integrity["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_claim_integrity, "evidence_digest"
    )
    for name, expected in json_canvas_text_fit_claim_integrity[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_review_hardening_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_claim_integrity["checks"] == {
        "historical_review_remediation_acceptance_left_immutable": True,
        "historical_non_linear_zwj_claim_is_explicitly_superseded": True,
        "current_multi_letter_shaping_zwj_fallback_is_intentionally_linear": True,
        "linear_fallback_applies_only_to_two_or_more_visible_letters": True,
        "current_browser_probe_remains_non_underestimating_for_bound_cases": True,
        "rejected_revision_not_reused_as_accepted_revision": True,
    }
    claim_correction = json_canvas_text_fit_claim_integrity[
        "historical_claim_correction"
    ]
    assert claim_correction["status"] == "superseded"
    assert (
        claim_correction["source_receipt"]
        == "docs/operators/evidence/"
        "schaubild-json-canvas-text-fit-review-remediation-20261001/"
        "acceptance-receipt.json"
    )
    assert "intentionally sums script-calibrated per-letter fallback floors" in (
        claim_correction["current_truth"]
    )
    assert (
        json_canvas_text_fit_claim_integrity["current_behavior"]["fallback"]
        == "sum script-calibrated per-letter fallback floors"
    )
    claim_review_debt = json_canvas_text_fit_claim_integrity["review_debt"]
    assert claim_review_debt["rejected_head"] == (
        "4686cb38154e7c24b9bfb53ae23f82c9fdf79c22"
    )
    assert claim_review_debt["verdict"] == "REJECT_THIS_REVISION"
    assert claim_review_debt["material_findings"] == 1
    assert claim_review_debt["disposition"]["status"] == (
        "confirmed_claim_integrity_defect_and_remediated_by_successor"
    )
    assert (
        "independent review PASS for the successor evidence head"
        in json_canvas_text_fit_claim_integrity["does_not_establish"]
    )

    claim_integrity_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_CLAIM_INTEGRITY_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert claim_integrity_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-claim-integrity-validation.v1"
    )
    assert claim_integrity_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-claim-integrity-20261001/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_CLAIM_INTEGRITY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert claim_integrity_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "672c2d538ab253ecf9b5117074d4c9a5a626168f3efa61c921b0e40d66fc70ad",
    }


    json_canvas_text_fit_review_hardening = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_HARDENING_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_review_hardening["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-review-hardening.v1"
    )
    assert json_canvas_text_fit_review_hardening["functional_head"] == (
        "3f3d8da49b6bb5be0c207eab9686d94a54b9fb3b"
    )
    assert json_canvas_text_fit_review_hardening["evidence_predecessor_head"] == (
        "67b19ae362e00f38d6fef98c0133cfaea426e544"
    )
    assert json_canvas_text_fit_review_hardening["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_claim_integrity["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_CLAIM_INTEGRITY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-claim-integrity-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_claim_integrity["schema_version"],
    }
    assert json_canvas_text_fit_review_hardening["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_review_hardening, "evidence_digest"
    )
    assert set(json_canvas_text_fit_review_hardening["source_bindings"]) == (
        json_canvas_text_fit_review_hardening_superseded_files
    )
    for name, expected in json_canvas_text_fit_review_hardening["source_bindings"].items():
        if name not in json_canvas_text_fit_ascii_fallback_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_review_hardening["checks"] == {
        "claim_integrity_parent_left_immutable": True,
        "fsi_budget_exhaustion_fails_closed": True,
        "fsi_projection_uses_shared_scan_budget": True,
        "publication_successor_binding_added": True,
        "rejected_revision_not_reused_as_accepted_revision": True,
        "shaping_zwj_letter_specialization_preserved": True,
        "shaping_zwj_non_letter_width_uses_canvas_calibration": True,
    }
    review_hardening_debt = json_canvas_text_fit_review_hardening["review_debt"]
    assert review_hardening_debt["rejected_head"] == (
        "67b19ae362e00f38d6fef98c0133cfaea426e544"
    )
    assert review_hardening_debt["decision_review_slot"] == "independent-gemini"
    assert review_hardening_debt["verdict"] == "REJECT_THIS_REVISION"
    assert review_hardening_debt["material_findings"] == 3
    assert [item["status"] for item in review_hardening_debt["dispositions"]] == [
        "confirmed_and_remediated_by_evidence_successor",
        "confirmed_and_remediated_in_functional_head",
        "confirmed_and_remediated_in_functional_head",
    ]
    assert (
        "independent review PASS for the successor evidence head"
        in json_canvas_text_fit_review_hardening["does_not_establish"]
    )

    review_hardening_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_HARDENING_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert review_hardening_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-review-hardening-validation.v1"
    )
    assert review_hardening_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-review-hardening-20261001/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_HARDENING_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert review_hardening_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "b0ffda1271f1bf442946fbc076e0d657d5b2775ac31b35e3669ac83ecc886c2e",
    }

    json_canvas_text_fit_ascii_fallback = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_ASCII_FALLBACK_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_ascii_fallback["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-ascii-fallback.v1"
    )
    assert json_canvas_text_fit_ascii_fallback["functional_head"] == (
        "2048da0ec97914f25c720bf34b48f6c4fa5f0d4b"
    )
    assert json_canvas_text_fit_ascii_fallback["evidence_predecessor_head"] == (
        "7ff4e028b281c545fed9045c78af71770ccf1b29"
    )
    assert json_canvas_text_fit_ascii_fallback["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_review_hardening["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_REVIEW_HARDENING_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-review-hardening-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_review_hardening["schema_version"],
    }
    assert json_canvas_text_fit_ascii_fallback["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_ascii_fallback, "evidence_digest"
    )
    assert set(json_canvas_text_fit_ascii_fallback["source_bindings"]) == (
        json_canvas_text_fit_ascii_fallback_superseded_files
    )
    for name, expected in json_canvas_text_fit_ascii_fallback["source_bindings"].items():
        if name not in json_canvas_text_fit_numeric_fallback_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_ascii_fallback["checks"] == {
        "review_hardening_parent_left_immutable": True,
        "github_ascii_operator_fallback_review_remediated": True,
        "bold_fallback_operators_calibrated_to_0_85em": True,
        "measured_ascii_default_outliers_calibrated_to_0_72em": True,
        "plus_run_reflows_before_fallback_overflow": True,
        "lowercase_run_reflows_before_fallback_overflow": True,
        "existing_unicode_and_zwj_specializations_preserved": True,
        "publication_successor_binding_added": True,
    }
    ascii_github_debt = json_canvas_text_fit_ascii_fallback["github_review_debt"]
    assert ascii_github_debt["thread_id"] == "PRRT_kwDOTGqvHc6n4v26"
    assert ascii_github_debt["comment_id"] == 4153967306
    assert ascii_github_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    ascii_scope = json_canvas_text_fit_ascii_fallback["measurement_scope"]
    assert ascii_scope["operator_measured_max_em"] <= ascii_scope["operator_floor_em"]
    assert ascii_scope["default_measured_max_em"] <= ascii_scope["default_floor_em"]
    assert (
        "universal width safety for arbitrary fonts outside the measured acceptance population"
        in json_canvas_text_fit_ascii_fallback["does_not_establish"]
    )

    ascii_fallback_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_ASCII_FALLBACK_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert ascii_fallback_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-ascii-fallback-validation.v1"
    )
    assert ascii_fallback_validation["functional_head"] == (
        "2048da0ec97914f25c720bf34b48f6c4fa5f0d4b"
    )
    assert ascii_fallback_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-ascii-fallback-20261001/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_ASCII_FALLBACK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert ascii_fallback_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "dd95ff88d8ddcb6e25bf6205c86f5b270b75b68219abc280e2c63e5784cb7c4d",
    }

    json_canvas_text_fit_numeric_fallback = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_NUMERIC_FALLBACK_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_numeric_fallback["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-numeric-fallback.v1"
    )
    assert json_canvas_text_fit_numeric_fallback["functional_head"] == (
        "901c843d0f90b1b5f213a43d50d021ce9d77b849"
    )
    assert json_canvas_text_fit_numeric_fallback["evidence_predecessor_head"] == (
        "3ece0ef7e0e87bad9f68f521226df06cebb937be"
    )
    assert json_canvas_text_fit_numeric_fallback["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_ascii_fallback["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_ASCII_FALLBACK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-ascii-fallback-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_ascii_fallback["schema_version"],
    }
    assert json_canvas_text_fit_numeric_fallback["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_numeric_fallback, "evidence_digest"
    )
    assert set(json_canvas_text_fit_numeric_fallback["source_bindings"]) == (
        json_canvas_text_fit_numeric_fallback_superseded_files
    )
    for name, expected in json_canvas_text_fit_numeric_fallback[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_svg_whitespace_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_numeric_fallback["checks"] == {
        "ascii_fallback_parent_left_immutable": True,
        "github_numeric_fallback_review_remediated": True,
        "all_non_ascii_unicode_numeric_codepoints_measured": True,
        "single_and_ten_glyph_runs_non_underestimating": True,
        "calibrated_ranges_sorted_nonoverlap": True,
        "calibrated_ranges_binary_lookup_exact": True,
        "representative_bmp_and_supplementary_numeric_regressions_passed": True,
        "renderer_modules_passed": True,
        "publication_successor_binding_added": True,
    }
    numeric_review_debt = json_canvas_text_fit_numeric_fallback["github_review_debt"]
    assert numeric_review_debt["thread_id"] == "PRRT_kwDOTGqvHc6oA3Mq"
    assert numeric_review_debt["comment_id"] == 4157252300
    assert numeric_review_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    numeric_scope = json_canvas_text_fit_numeric_fallback["measurement_scope"]
    assert numeric_scope["unicode_categories"] == ["Nd", "Nl", "No"]
    assert numeric_scope["sample_count"] == 1821
    assert numeric_scope["calibrated_range_count"] == 213
    assert numeric_scope["measured_over_base_floor_count"] == 417
    assert numeric_scope["final_under_count"] == 0
    assert numeric_scope["max_codepoint"] == "U+1242B"
    assert numeric_scope["max_measured_em"] < 4.65
    numeric_final_scan = json_canvas_text_fit_numeric_fallback["check_evidence"][
        "final_binary_browser_scan"
    ]
    assert numeric_final_scan["sample_count"] == 1821
    assert numeric_final_scan["under_count"] == 0
    assert numeric_final_scan["calibrated_range_count"] == 213
    assert numeric_final_scan["ranges_sorted_nonoverlap"] is True
    numeric_pre_validate = json_canvas_text_fit_numeric_fallback["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert numeric_pre_validate["result"] == "expected_binding_gate_failure"
    assert numeric_pre_validate["passed_count"] == 1605
    assert numeric_pre_validate["failed_count"] == 1
    assert (
        "universal width safety for arbitrary fonts outside the measured acceptance population"
        in json_canvas_text_fit_numeric_fallback["does_not_establish"]
    )

    numeric_fallback_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_NUMERIC_FALLBACK_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert numeric_fallback_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-numeric-fallback-validation.v1"
    )
    assert numeric_fallback_validation["functional_head"] == (
        "901c843d0f90b1b5f213a43d50d021ce9d77b849"
    )
    assert numeric_fallback_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-numeric-fallback-20261001/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_NUMERIC_FALLBACK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert numeric_fallback_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "210b12597ed566d6694eb941f8cc9fc35e2b456527c2d4a225efd776d129ceb4",
    }

    json_canvas_text_fit_svg_whitespace = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_SVG_WHITESPACE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_svg_whitespace["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-svg-whitespace.v1"
    )
    assert json_canvas_text_fit_svg_whitespace["functional_head"] == (
        "15432349737dfbd9c1a019e73d18ef009a7f8817"
    )
    assert json_canvas_text_fit_svg_whitespace["evidence_predecessor_head"] == (
        "91f0fef452f445015f66291f64dbf24de5c69e57"
    )
    assert json_canvas_text_fit_svg_whitespace["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_numeric_fallback["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_NUMERIC_FALLBACK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-numeric-fallback-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_numeric_fallback["schema_version"],
    }
    assert json_canvas_text_fit_svg_whitespace["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_svg_whitespace, "evidence_digest"
    )
    assert set(json_canvas_text_fit_svg_whitespace["source_bindings"]) == (
        json_canvas_text_fit_svg_whitespace_superseded_files
    )
    for name, expected in json_canvas_text_fit_svg_whitespace[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_geometry_cap_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_svg_whitespace["checks"] == {
        "numeric_fallback_parent_left_immutable": True,
        "github_svg_whitespace_review_remediated": True,
        "svg_inline_whitespace_collapsed_before_grapheme_segmentation": True,
        "whitespace_prefixed_extended_grapheme_wrap_carry_preserved": True,
        "combining_space_carry_regression_preserved": True,
        "renderer_modules_passed": True,
        "browser_smoke_passed": True,
        "exact_case_browser_readback_passed": True,
        "publication_successor_binding_added": True,
    }
    svg_whitespace_debt = json_canvas_text_fit_svg_whitespace["github_review_debt"]
    assert svg_whitespace_debt["thread_id"] == "PRRT_kwDOTGqvHc6oEOx0"
    assert svg_whitespace_debt["comment_id"] == 4158617787
    assert svg_whitespace_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    svg_whitespace_validate = json_canvas_text_fit_svg_whitespace["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert svg_whitespace_validate["result"] == "expected_binding_gate_failure"
    assert svg_whitespace_validate["passed_count"] == 1606
    assert svg_whitespace_validate["failed_count"] == 1
    svg_whitespace_browser = json_canvas_text_fit_svg_whitespace["check_evidence"][
        "exact_case_browser_readback"
    ]
    assert svg_whitespace_browser["result"] == "passed"
    assert svg_whitespace_browser["truncated"] is True
    assert svg_whitespace_browser["all_text_boxes_within_node_bounds"] is True
    assert svg_whitespace_browser["text_right_px"] < svg_whitespace_browser["node_right_px"]

    svg_whitespace_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_SVG_WHITESPACE_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert svg_whitespace_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-svg-whitespace-validation.v1"
    )
    assert svg_whitespace_validation["functional_head"] == (
        "15432349737dfbd9c1a019e73d18ef009a7f8817"
    )
    assert svg_whitespace_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-svg-whitespace-20261001/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_SVG_WHITESPACE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert svg_whitespace_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "91d2d774fd69006557c761dccad19bfa409112adc2e1dfc794851fb49d9b22b4",
    }

    json_canvas_text_fit_geometry_cap = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_GEOMETRY_CAP_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_geometry_cap["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-geometry-cap.v1"
    )
    assert json_canvas_text_fit_geometry_cap["functional_head"] == (
        "c6ded6e3ff8412fe88ced6361b2a5b92738fb634"
    )
    assert json_canvas_text_fit_geometry_cap["evidence_predecessor_head"] == (
        "e4fc308e5633f36c6a837c3d38f33fea3acb8ac8"
    )
    assert json_canvas_text_fit_geometry_cap["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_svg_whitespace["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_SVG_WHITESPACE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-svg-whitespace-20261001/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_svg_whitespace["schema_version"],
    }
    assert json_canvas_text_fit_geometry_cap["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_geometry_cap, "evidence_digest"
    )
    assert set(json_canvas_text_fit_geometry_cap["source_bindings"]) == (
        json_canvas_text_fit_geometry_cap_superseded_files
    )
    for name, expected in json_canvas_text_fit_geometry_cap["source_bindings"].items():
        if name not in json_canvas_text_fit_ellipsis_width_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_geometry_cap["checks"] == {
        "svg_whitespace_parent_left_immutable": True,
        "github_geometry_cap_review_remediated": True,
        "control_free_geometry_cap_applied_before_work_cap": True,
        "zero_advance_control_path_preserved": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "control_equivalence_probe_passed": True,
        "performance_probe_passed": True,
        "browser_readiness_flake_cleared_by_isolated_rerun": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    geometry_debt = json_canvas_text_fit_geometry_cap["github_review_debt"]
    assert geometry_debt["thread_id"] == "PRRT_kwDOTGqvHc6oFz01"
    assert geometry_debt["comment_id"] == 4159253445
    assert geometry_debt["disposition"] == "confirmed_and_remediated_in_functional_head"
    geometry_probe = json_canvas_text_fit_geometry_cap["check_evidence"][
        "control_equivalence_and_performance"
    ]
    assert geometry_probe["control_cases"] == 6
    assert geometry_probe["source_cluster_count"] == 19000
    assert geometry_probe["geometry_cluster_limit"] == 21
    assert geometry_probe["work_cluster_limit"] == 8193
    assert geometry_probe["loop_count"] == 128
    assert geometry_probe["prefix_clusters"] == 21
    assert geometry_probe["elapsed_seconds"] < 1.0
    geometry_pre_validate = json_canvas_text_fit_geometry_cap["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert geometry_pre_validate["result"] == "expected_binding_gate_failure"
    assert geometry_pre_validate["passed_count"] == 1607
    assert geometry_pre_validate["failed_count"] == 1
    geometry_browser_retry = json_canvas_text_fit_geometry_cap["check_evidence"][
        "isolated_browser_readiness_retry"
    ]
    assert geometry_browser_retry["result"] == "passed"

    geometry_cap_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_GEOMETRY_CAP_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert geometry_cap_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-geometry-cap-validation.v1"
    )
    assert geometry_cap_validation["functional_head"] == (
        "c6ded6e3ff8412fe88ced6361b2a5b92738fb634"
    )
    assert geometry_cap_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-geometry-cap-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_GEOMETRY_CAP_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert geometry_cap_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "d016758ca6e636385f52ac5a788481ac001b0192e87237a4ac201c2508970eda",
    }

    json_canvas_text_fit_ellipsis_width = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_ELLIPSIS_WIDTH_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_ellipsis_width["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-ellipsis-width.v1"
    )
    assert json_canvas_text_fit_ellipsis_width["functional_head"] == (
        "7098f102f898493e7129d297bd2495bf8d4a61cc"
    )
    assert json_canvas_text_fit_ellipsis_width["evidence_predecessor_head"] == (
        "8ef89166bdd40276d157c474fa5594fed5a64db8"
    )
    assert json_canvas_text_fit_ellipsis_width["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_geometry_cap["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_GEOMETRY_CAP_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-geometry-cap-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_geometry_cap["schema_version"],
    }
    assert json_canvas_text_fit_ellipsis_width["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_ellipsis_width, "evidence_digest"
    )
    assert set(json_canvas_text_fit_ellipsis_width["source_bindings"]) == (
        json_canvas_text_fit_ellipsis_width_superseded_files
    )
    for name, expected in json_canvas_text_fit_ellipsis_width["source_bindings"].items():
        if name not in json_canvas_text_fit_indic_zwj_floor_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_ellipsis_width["checks"] == {
        "geometry_cap_parent_left_immutable": True,
        "github_ellipsis_width_review_remediated": True,
        "existing_ellipsis_width_checked_before_retention": True,
        "oversized_ellipsis_dropped": True,
        "fitting_ellipsis_preserved": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "browser_readiness_flake_cleared_by_isolated_rerun": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    ellipsis_debt = json_canvas_text_fit_ellipsis_width["github_review_debt"]
    assert ellipsis_debt["thread_id"] == "PRRT_kwDOTGqvHc6oOOUp"
    assert ellipsis_debt["comment_id"] == 4162726312
    assert ellipsis_debt["disposition"] == "confirmed_and_remediated_in_functional_head"
    ellipsis_reproduction = json_canvas_text_fit_ellipsis_width["check_evidence"][
        "original_reproduction"
    ]
    assert ellipsis_reproduction["result"] == "confirmed_width_contract_violation"
    assert ellipsis_reproduction["ellipsis_width_px"] > ellipsis_reproduction["available_width_px"]
    ellipsis_pre_validate = json_canvas_text_fit_ellipsis_width["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert ellipsis_pre_validate["result"] == "expected_binding_gate_failure"
    assert ellipsis_pre_validate["passed_count"] == 1608
    assert ellipsis_pre_validate["failed_count"] == 1
    ellipsis_browser_retry = json_canvas_text_fit_ellipsis_width["check_evidence"][
        "isolated_browser_readiness_retry"
    ]
    assert ellipsis_browser_retry["result"] == "passed"

    ellipsis_width_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_ELLIPSIS_WIDTH_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert ellipsis_width_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-ellipsis-width-validation.v1"
    )
    assert ellipsis_width_validation["functional_head"] == (
        "7098f102f898493e7129d297bd2495bf8d4a61cc"
    )
    assert ellipsis_width_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-ellipsis-width-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_ELLIPSIS_WIDTH_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert ellipsis_width_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "7f393a43a8ad7749d5bd53bae5d33cc41f1aada1af1d447828414240edc01713",
    }

    json_canvas_text_fit_indic_zwj_floor = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDIC_ZWJ_FLOOR_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_indic_zwj_floor["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-indic-zwj-floor.v1"
    )
    assert json_canvas_text_fit_indic_zwj_floor["functional_head"] == (
        "f025693f44a37e1563775a18b834569d3f655b3a"
    )
    assert json_canvas_text_fit_indic_zwj_floor["evidence_predecessor_head"] == (
        "1b9061207515836d8de8d2fa7da4a82814b2486e"
    )
    assert json_canvas_text_fit_indic_zwj_floor["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_ellipsis_width["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_ELLIPSIS_WIDTH_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-ellipsis-width-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_ellipsis_width["schema_version"],
    }
    assert json_canvas_text_fit_indic_zwj_floor["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_indic_zwj_floor, "evidence_digest"
    )
    assert set(json_canvas_text_fit_indic_zwj_floor["source_bindings"]) == (
        json_canvas_text_fit_indic_zwj_floor_superseded_files
    )
    for name, expected in json_canvas_text_fit_indic_zwj_floor["source_bindings"].items():
        if name not in json_canvas_text_fit_final_invariants_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_indic_zwj_floor["checks"] == {
        "ellipsis_width_parent_left_immutable": True,
        "independent_review_linear_floor_finding_remediated": True,
        "independent_review_incb_expansion_rejected_against_current_ucd": True,
        "per_letter_isolated_fallback_floor_applied": True,
        "incb_snapshot_left_unchanged": True,
        "focused_indic_regressions_passed": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "diff_hygiene_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    review = json_canvas_text_fit_indic_zwj_floor["independent_review"]
    assert review["reviewed_head"] == "1b9061207515836d8de8d2fa7da4a82814b2486e"
    assert review["verdict"] == "NEEDS_CHANGE"
    assert [item["disposition"] for item in review["findings"]] == [
        "confirmed_and_remediated_in_functional_head",
        "not_applicable_current_unicode_virama_scripts",
    ]
    assert review["findings"][1]["current_virama_scripts"] == [
        "Balinese","Bengali","Devanagari","Gujarati","Javanese","Malayalam","Oriya","Telugu"
    ]
    floor_probe = json_canvas_text_fit_indic_zwj_floor["check_evidence"][
        "pre_fix_floor_probe"
    ]
    assert set(floor_probe["under_budget_scripts"]) == {
        "Bengali","Devanagari","Gujarati","Malayalam","Telugu"
    }
    assert floor_probe["gurmukhi_cluster_count"] == 2
    pre_validate = json_canvas_text_fit_indic_zwj_floor["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert pre_validate["result"] == "expected_binding_gate_failure"
    assert pre_validate["passed_count"] == 1615
    assert pre_validate["failed_count"] == 1

    indic_zwj_floor_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDIC_ZWJ_FLOOR_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert indic_zwj_floor_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-indic-zwj-floor-validation.v1"
    )
    assert indic_zwj_floor_validation["functional_head"] == (
        "f025693f44a37e1563775a18b834569d3f655b3a"
    )
    assert indic_zwj_floor_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-indic-zwj-floor-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDIC_ZWJ_FLOOR_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert indic_zwj_floor_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "d3167d937dcf8f5692bd7a59fcf6c0d12f3558194a832332cb70d47f4c4814d7",
    }

    json_canvas_text_fit_final_invariants = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_INVARIANTS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_final_invariants["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-final-invariants.v1"
    )
    assert json_canvas_text_fit_final_invariants["intermediate_functional_head"] == (
        "236c717e62e2eb3b35e0f6ba2602fd085bd96308"
    )
    assert json_canvas_text_fit_final_invariants["functional_head"] == (
        "f3213a17674d379edddc9242f0d270acae4a940e"
    )
    assert json_canvas_text_fit_final_invariants["evidence_predecessor_head"] == (
        "75474e6d82494dda219c5ebabe2c93d589db3477"
    )
    assert json_canvas_text_fit_final_invariants["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_indic_zwj_floor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_INDIC_ZWJ_FLOOR_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-indic-zwj-floor-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_indic_zwj_floor["schema_version"],
    }
    assert json_canvas_text_fit_final_invariants["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_final_invariants, "evidence_digest"
    )
    assert set(json_canvas_text_fit_final_invariants["source_bindings"]) == (
        json_canvas_text_fit_final_invariants_superseded_files
    )
    for name, expected in json_canvas_text_fit_final_invariants[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_emoji_presentation_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_final_invariants["checks"] == {
        "indic_zwj_parent_left_immutable": True,
        "github_zero_width_geometry_review_remediated": True,
        "github_bidi_projection_review_remediated": True,
        "github_combining_carry_review_remediated": True,
        "independent_single_letter_zwj_review_remediated": True,
        "github_supplementary_pictographic_review_remediated": True,
        "single_letter_shaping_zwj_uses_isolated_floor": True,
        "supplementary_pictographic_fallback_measured_and_bounded": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "diff_hygiene_passed": True,
        "browser_readiness_flake_cleared_by_isolated_rerun": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    final_github_debt = json_canvas_text_fit_final_invariants["github_review_debt"]
    assert [item["thread_id"] for item in final_github_debt] == [
        "PRRT_kwDOTGqvHc6oObs1",
        "PRRT_kwDOTGqvHc6oObz1",
        "PRRT_kwDOTGqvHc6oObz3",
        "PRRT_kwDOTGqvHc6oOw2p",
    ]
    assert all(
        item["disposition"].startswith("confirmed_and_remediated")
        for item in final_github_debt
    )
    final_independent = json_canvas_text_fit_final_invariants[
        "independent_review_debt"
    ]
    assert final_independent["reviewed_head"] == (
        "75474e6d82494dda219c5ebabe2c93d589db3477"
    )
    assert final_independent["verdict"] == "NEEDS_CHANGE"
    assert final_independent["finding"]["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    final_measurement = json_canvas_text_fit_final_invariants["measurement_scope"]
    assert final_measurement["max_measured_codepoint"] == "U+1F634"
    assert final_measurement["max_measured_em"] < (
        final_measurement["supplementary_pictographic_floor_em"]
    )
    final_pre_validate = json_canvas_text_fit_final_invariants["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert final_pre_validate["result"] == "expected_binding_gate_failure"
    assert final_pre_validate["passed_count"] == 1625
    assert final_pre_validate["failed_count"] == 1

    final_invariants_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_INVARIANTS_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert final_invariants_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-final-invariants-validation.v1"
    )
    assert final_invariants_validation["functional_head"] == (
        "f3213a17674d379edddc9242f0d270acae4a940e"
    )
    assert final_invariants_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-final-invariants-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_INVARIANTS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert final_invariants_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "6dcb8b264e85751a4cde5d176be7481ea3d370fbe59079d5b0932e7154067191",
    }

    json_canvas_text_fit_emoji_presentation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_EMOJI_PRESENTATION_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_emoji_presentation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-emoji-presentation.v1"
    )
    assert json_canvas_text_fit_emoji_presentation["functional_head"] == (
        "cb21e7ee40dbe87b0cbf999aaae989c7c8a1bf74"
    )
    assert json_canvas_text_fit_emoji_presentation["evidence_predecessor_head"] == (
        "927612360df5d11fad57426db96c7f30bc2955b0"
    )
    assert json_canvas_text_fit_emoji_presentation["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_final_invariants["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_FINAL_INVARIANTS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-final-invariants-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_final_invariants["schema_version"],
    }
    assert json_canvas_text_fit_emoji_presentation["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_emoji_presentation, "evidence_digest"
    )
    assert set(json_canvas_text_fit_emoji_presentation["source_bindings"]) == (
        json_canvas_text_fit_emoji_presentation_superseded_files
    )
    for name, expected in json_canvas_text_fit_emoji_presentation[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_markdown_linear_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_emoji_presentation["checks"] == {
        "final_invariants_parent_left_immutable": True,
        "github_emoji_presentation_review_remediated": True,
        "emoji_presentation_floor_measured_in_chromium": True,
        "supplementary_vs16_scan_bounded_all_extended_pictographic_candidates": True,
        "svg_text_measurement_matches_canvas_scan": True,
        "plain_supplementary_pictographic_floor_preserved": True,
        "keycap_and_bmp_presentation_paths_covered": True,
        "focused_regressions_passed": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "diff_hygiene_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    emoji_debt = json_canvas_text_fit_emoji_presentation["github_review_debt"]
    assert emoji_debt["thread_id"] == "PRRT_kwDOTGqvHc6oPQ8u"
    assert emoji_debt["comment_id"] == 4163159044
    assert emoji_debt["disposition"] == "confirmed_and_remediated_in_functional_head"
    emoji_measure = json_canvas_text_fit_emoji_presentation["measurement_scope"]
    assert emoji_measure["supplementary_extended_pictographic_codepoint_count"] == 2678
    assert emoji_measure["chromium_canvas_scan"]["inter_arial_sans_max_em"] < (
        emoji_measure["emoji_presentation_floor_em"]
    )
    assert emoji_measure["chromium_canvas_scan"]["dejavu_sans_max_em"] < (
        emoji_measure["emoji_presentation_floor_em"]
    )
    emoji_pre_validate = json_canvas_text_fit_emoji_presentation["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert emoji_pre_validate["result"] == "expected_binding_gate_failure"
    assert emoji_pre_validate["passed_count"] == 1628
    assert emoji_pre_validate["failed_count"] == 1

    emoji_presentation_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_EMOJI_PRESENTATION_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert emoji_presentation_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-emoji-presentation-validation.v1"
    )
    assert emoji_presentation_validation["functional_head"] == (
        "cb21e7ee40dbe87b0cbf999aaae989c7c8a1bf74"
    )
    assert emoji_presentation_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-emoji-presentation-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_EMOJI_PRESENTATION_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert emoji_presentation_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "3f78429f0adbe21cbf51d5df2093961e9ef625ef746176aea55fe31faf34fe14",
    }

    json_canvas_text_fit_markdown_linear = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_MARKDOWN_LINEAR_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_markdown_linear["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-markdown-linear.v1"
    )
    assert json_canvas_text_fit_markdown_linear["functional_head"] == (
        "e609de6bd3510111a3094e2ba0de23f4857ef489"
    )
    assert json_canvas_text_fit_markdown_linear["evidence_predecessor_head"] == (
        "c080f7c995d9aa722ef9b95b5a4fbda815351880"
    )
    assert json_canvas_text_fit_markdown_linear["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_emoji_presentation["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_EMOJI_PRESENTATION_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-emoji-presentation-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_emoji_presentation["schema_version"],
    }
    assert json_canvas_text_fit_markdown_linear["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_markdown_linear, "evidence_digest"
    )
    assert set(json_canvas_text_fit_markdown_linear["source_bindings"]) == (
        json_canvas_text_fit_markdown_linear_superseded_files
    )
    for name, expected in json_canvas_text_fit_markdown_linear[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_vertical_marker_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_markdown_linear["checks"] == {
        "emoji_presentation_parent_left_immutable": True,
        "github_markdown_regex_review_remediated": True,
        "markdown_link_parser_linearized": True,
        "legacy_markdown_link_semantics_preserved": True,
        "large_unmatched_brackets_bounded": True,
        "focused_regressions_passed": True,
        "differential_semantics_probe_passed": True,
        "performance_probe_passed": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "diff_hygiene_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    markdown_debt = json_canvas_text_fit_markdown_linear["github_review_debt"]
    assert markdown_debt["review_id"] == "PRR_kwDOTGqvHc8AAAABQTWU6w"
    assert markdown_debt["reviewed_head"] == (
        "c080f7c995d9aa722ef9b95b5a4fbda815351880"
    )
    assert markdown_debt["disposition"] == "confirmed_and_remediated_in_functional_head"
    markdown_perf = json_canvas_text_fit_markdown_linear["performance_evidence"]
    assert markdown_perf["differential_case_count"] == 12800
    assert markdown_perf["differential_mismatch_count"] == 0
    assert markdown_perf["post_fix"]["brackets_32000_seconds"] < 0.01
    markdown_pre_validate = json_canvas_text_fit_markdown_linear["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert markdown_pre_validate["result"] == "expected_binding_gate_failure"
    assert markdown_pre_validate["passed_count"] == 1634
    assert markdown_pre_validate["failed_count"] == 1

    markdown_linear_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_MARKDOWN_LINEAR_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert markdown_linear_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-markdown-linear-validation.v1"
    )
    assert markdown_linear_validation["functional_head"] == (
        "e609de6bd3510111a3094e2ba0de23f4857ef489"
    )
    assert markdown_linear_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-markdown-linear-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_MARKDOWN_LINEAR_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert markdown_linear_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "9dd6bada04ddccad5b9ae5850e63f85ed474e2afb5e7f96fc359090432cae13b",
    }

    json_canvas_text_fit_vertical_marker = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VERTICAL_MARKER_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_vertical_marker["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-vertical-marker.v1"
    )
    assert json_canvas_text_fit_vertical_marker["functional_head"] == (
        "95629e6e83c2153ab8d4ceffafcf32f8e39722eb"
    )
    assert json_canvas_text_fit_vertical_marker["evidence_predecessor_head"] == (
        "00ec7ab9b333afedf3cb1a0f5f6d761011e8d0b7"
    )
    assert json_canvas_text_fit_vertical_marker["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_markdown_linear["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_MARKDOWN_LINEAR_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-markdown-linear-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_markdown_linear["schema_version"],
    }
    assert json_canvas_text_fit_vertical_marker["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_vertical_marker, "evidence_digest"
    )
    assert set(json_canvas_text_fit_vertical_marker["source_bindings"]) == (
        json_canvas_text_fit_vertical_marker_superseded_files
    )
    for name, expected in json_canvas_text_fit_vertical_marker[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_supplementary_symbols_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_vertical_marker["checks"] == {
        "markdown_linear_parent_left_immutable": True,
        "github_vertical_marker_review_remediated": True,
        "horizontal_marker_fit_preserved": True,
        "vertical_marker_fit_uses_existing_minimum_baseline": True,
        "too_short_nodes_emit_no_clipped_marker": True,
        "normal_minimum_height_content_fit_preserved": True,
        "focused_regressions_passed": True,
        "renderer_modules_passed": True,
        "static_validation_passed": True,
        "diff_hygiene_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    vertical_debt = json_canvas_text_fit_vertical_marker["github_review_debt"]
    assert vertical_debt["thread_id"] == "PRRT_kwDOTGqvHc6oQQ8x"
    assert vertical_debt["comment_id"] == 4163573076
    assert vertical_debt["disposition"] == "confirmed_and_remediated_in_functional_head"
    vertical_geometry = json_canvas_text_fit_vertical_marker["geometry_scope"]
    assert vertical_geometry["minimum_font_size_px"] == 12
    assert vertical_geometry["minimum_first_baseline_offset_px"] == 24
    assert vertical_geometry["height_28_result"] == "truncated_without_marker"
    assert vertical_geometry["height_29_result"] == "content_line_fits_at_baseline_24"
    vertical_pre_validate = json_canvas_text_fit_vertical_marker["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert vertical_pre_validate["result"] == "expected_binding_gate_failure"
    assert vertical_pre_validate["passed_count"] == 1635
    assert vertical_pre_validate["failed_count"] == 1

    vertical_marker_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VERTICAL_MARKER_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert vertical_marker_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-vertical-marker-validation.v1"
    )
    assert vertical_marker_validation["functional_head"] == (
        "95629e6e83c2153ab8d4ceffafcf32f8e39722eb"
    )
    assert vertical_marker_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-vertical-marker-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VERTICAL_MARKER_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert vertical_marker_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "8309e21bda54e9fec49c32350dd2dc920c82585e9b566a4af8af1eb210c82bd6",
    }

    json_canvas_text_fit_supplementary_symbols = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_SUPPLEMENTARY_SYMBOLS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_supplementary_symbols["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-supplementary-symbols.v1"
    )
    assert json_canvas_text_fit_supplementary_symbols["functional_head"] == (
        "1bbaa12a488591faf5c653c1be2bcf5c4c2adfad"
    )
    assert json_canvas_text_fit_supplementary_symbols[
        "evidence_predecessor_head"
    ] == "e507a028f3291fd78a2d7aac1b8026f7432ef74c"
    assert json_canvas_text_fit_supplementary_symbols["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_vertical_marker["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VERTICAL_MARKER_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-vertical-marker-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_vertical_marker["schema_version"],
    }
    assert json_canvas_text_fit_supplementary_symbols[
        "evidence_digest"
    ] == digest_mapping(
        json_canvas_text_fit_supplementary_symbols, "evidence_digest"
    )
    assert set(json_canvas_text_fit_supplementary_symbols["source_bindings"]) == (
        json_canvas_text_fit_supplementary_symbols_superseded_files
    )
    for name, expected in json_canvas_text_fit_supplementary_symbols[
        "source_bindings"
    ].items():
        if name not in json_canvas_text_fit_private_use_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_supplementary_symbols["checks"] == {
        "vertical_marker_parent_left_immutable": True,
        "github_supplementary_symbol_review_remediated": True,
        "supplementary_so_scan_covered_all_candidates": True,
        "acceptance_font_population_measured_in_chromium": True,
        "countercheck_outliers_closed": True,
        "calibration_ranges_sorted_nonoverlap": True,
        "reviewed_domino_budgeted_conservatively": True,
        "focused_regressions_passed": True,
        "complete_supplementary_so_scan_passed": True,
        "diff_hygiene_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    supplementary_debt = json_canvas_text_fit_supplementary_symbols[
        "github_review_debt"
    ]
    assert supplementary_debt["thread_id"] == "PRRT_kwDOTGqvHc6oTWSk"
    assert supplementary_debt["comment_id"] == 4164846704
    assert supplementary_debt["reviewed_head"] == (
        "e507a028f3291fd78a2d7aac1b8026f7432ef74c"
    )
    assert supplementary_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    supplementary_measure = json_canvas_text_fit_supplementary_symbols[
        "measurement_scope"
    ]
    assert supplementary_measure["sample_count"] == 3903
    assert supplementary_measure["under_count"] == 0
    assert supplementary_measure["calibration_range_count"] == 235
    assert supplementary_measure["ranges_sorted_nonoverlap"] is True
    assert len(supplementary_measure["countercheck_outliers"]) == 4
    assert all(
        item["post_fix_estimate_em"] >= item["measured_max_em"]
        for item in supplementary_measure["countercheck_outliers"]
    )
    supplementary_pre_validate = json_canvas_text_fit_supplementary_symbols[
        "check_evidence"
    ]["pre_successor_full_validate"]
    assert supplementary_pre_validate["result"] == "expected_binding_gate_failure"
    assert supplementary_pre_validate["passed_count"] == 1644
    assert supplementary_pre_validate["failed_count"] == 1

    supplementary_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_SUPPLEMENTARY_SYMBOLS_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert supplementary_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-supplementary-symbols-validation.v1"
    )
    assert supplementary_validation["functional_head"] == (
        "1bbaa12a488591faf5c653c1be2bcf5c4c2adfad"
    )
    assert supplementary_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-supplementary-symbols-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_SUPPLEMENTARY_SYMBOLS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert supplementary_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "0a80fafeedfb4ff4ecc54eff15de2b789473830230534f022aebe877129f1081",
    }

    json_canvas_text_fit_viewer_startup = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_viewer_startup["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-viewer-startup.v1"
    )
    assert json_canvas_text_fit_viewer_startup["functional_head"] == (
        "7939d9389b3d31f84170660c39616998e5ef3574"
    )
    assert json_canvas_text_fit_viewer_startup["evidence_predecessor_head"] == (
        "5d672a3ca712e469e38439613681037126282a5c"
    )
    assert json_canvas_text_fit_viewer_startup["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_supplementary_symbols["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_SUPPLEMENTARY_SYMBOLS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-supplementary-symbols-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_supplementary_symbols["schema_version"],
    }
    assert json_canvas_text_fit_viewer_startup["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_viewer_startup, "evidence_digest"
    )
    assert set(json_canvas_text_fit_viewer_startup["source_bindings"]) == (
        json_canvas_text_fit_viewer_startup_superseded_files
    )
    for name, expected in json_canvas_text_fit_viewer_startup["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            json_canvas_text_fit_viewer_startup_status_superseded_files
            | ui_controls_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_viewer_startup["checks"] == {
        "supplementary_symbols_parent_left_immutable": True,
        "public_head_browser_baseline_passed": True,
        "startup_flake_reproduced": True,
        "test_only_yield_hardening_proved_insufficient": True,
        "viewer_startup_timer_fallback_idempotent": True,
        "prototype_repeatability_passed": True,
        "exact_functional_head_repeatability_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    startup_contract = json_canvas_text_fit_viewer_startup["startup_contract"]
    assert startup_contract == {
        "primary_scheduler": "requestAnimationFrame",
        "fallback_scheduler": "setTimeout",
        "fallback_delay_ms": 50,
        "initialization_idempotent": True,
        "preserves_storage_failure_status": True,
        "fit_runs_after_startup_repair_persistence_failure": True,
    }
    startup_pre_validate = json_canvas_text_fit_viewer_startup["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert startup_pre_validate["result"] == "expected_binding_gate_failure"
    assert startup_pre_validate["passed_count"] == 1644
    assert startup_pre_validate["failed_count"] == 1

    viewer_startup_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert viewer_startup_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-viewer-startup-validation.v1"
    )
    assert viewer_startup_validation["functional_head"] == (
        "7939d9389b3d31f84170660c39616998e5ef3574"
    )
    assert viewer_startup_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-viewer-startup-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert viewer_startup_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "77c475cc751d3a45f2bcce8fa089e1fa8d5d1e48d198dd662625347de5b30748",
    }

    json_canvas_text_fit_viewer_startup_status = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_STATUS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_viewer_startup_status["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-viewer-startup-status.v1"
    )
    assert json_canvas_text_fit_viewer_startup_status["functional_head"] == (
        "006058e014e45d80d6fa2ba9126d88502c94bfa1"
    )
    assert json_canvas_text_fit_viewer_startup_status["evidence_predecessor_head"] == (
        "7048d76db0ff49796f68f5e1fa50c1fbe3da9f02"
    )
    assert json_canvas_text_fit_viewer_startup_status["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_viewer_startup["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-viewer-startup-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_viewer_startup["schema_version"],
    }
    assert json_canvas_text_fit_viewer_startup_status["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_viewer_startup_status, "evidence_digest"
    )
    assert set(json_canvas_text_fit_viewer_startup_status["source_bindings"]) == (
        json_canvas_text_fit_viewer_startup_status_superseded_files
    )
    for name, expected in json_canvas_text_fit_viewer_startup_status[
        "source_bindings"
    ].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in ui_controls_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_viewer_startup_status["checks"] == {
        "viewer_startup_parent_left_immutable": True,
        "browser_test_remains_parent_owned_and_byte_identical": True,
        "startup_status_race_reproduced": True,
        "status_guard_preserves_later_user_messages": True,
        "startup_readiness_remains_repeatable": True,
        "product_limit_status_remains_repeatable": True,
        "browser_module_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    assert json_canvas_text_fit_viewer_startup_status["status_contract"] == {
        "startup_status_snapshot_captured_before_scheduling": True,
        "fit_always_runs": True,
        "document_publication_always_runs_when_hosted": True,
        "startup_fit_announces_only_when_status_is_unchanged": True,
        "storage_failure_status_is_not_overwritten": True,
        "later_user_status_is_not_overwritten": True,
    }
    status_pre_validate = json_canvas_text_fit_viewer_startup_status["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert status_pre_validate["result"] == "expected_binding_gate_failure"
    assert status_pre_validate["passed_count"] == 1644
    assert status_pre_validate["failed_count"] == 1

    viewer_startup_status_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_STATUS_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert viewer_startup_status_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-viewer-startup-status-validation.v1"
    )
    assert viewer_startup_status_validation["functional_head"] == (
        "006058e014e45d80d6fa2ba9126d88502c94bfa1"
    )
    assert viewer_startup_status_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-viewer-startup-status-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_STATUS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert viewer_startup_status_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "0fe14fcd7f9c9639256e61cb14f72c1ad36c226adbb3e7a0ff3daee440401715",
    }

    json_canvas_text_fit_private_use = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_PRIVATE_USE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert json_canvas_text_fit_private_use["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-private-use.v1"
    )
    assert json_canvas_text_fit_private_use["functional_head"] == (
        "ca014372ee498e0be0274b4f00106817f265c150"
    )
    assert json_canvas_text_fit_private_use["evidence_predecessor_head"] == (
        "86cecc36e7d7df74c317da5b76bb684c962c5ef4"
    )
    assert json_canvas_text_fit_private_use["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_viewer_startup_status["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_VIEWER_STARTUP_STATUS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-viewer-startup-status-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_viewer_startup_status["schema_version"],
    }
    assert json_canvas_text_fit_private_use["evidence_digest"] == digest_mapping(
        json_canvas_text_fit_private_use, "evidence_digest"
    )
    assert set(json_canvas_text_fit_private_use["source_bindings"]) == (
        json_canvas_text_fit_private_use_superseded_files
    )
    for name, expected in json_canvas_text_fit_private_use["source_bindings"].items():
        if name not in edge_label_width_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert json_canvas_text_fit_private_use["checks"] == {
        "viewer_startup_status_parent_left_immutable": True,
        "github_private_use_review_remediated": True,
        "complete_private_use_population_measured": True,
        "acceptance_font_population_measured_in_chromium": True,
        "private_use_floor_covers_measured_maximum": True,
        "focused_regressions_passed": True,
        "complete_private_use_estimator_scan_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    private_use_debt = json_canvas_text_fit_private_use["github_review_debt"]
    assert private_use_debt["thread_id"] == "PRRT_kwDOTGqvHc6oVirw"
    assert private_use_debt["comment_id"] == 4165744379
    assert private_use_debt["reviewed_head"] == (
        "86cecc36e7d7df74c317da5b76bb684c962c5ef4"
    )
    assert private_use_debt["disposition"] == (
        "confirmed_and_remediated_in_functional_head"
    )
    private_use_measure = json_canvas_text_fit_private_use["measurement_scope"]
    assert private_use_measure["sample_count"] == 137468
    assert private_use_measure["post_fix_floor_em"] == 1.4
    assert private_use_measure["post_fix_under_count"] == 0
    assert private_use_measure["measured_maximum"]["width_em"] < 1.4
    private_use_pre_validate = json_canvas_text_fit_private_use["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert private_use_pre_validate["result"] == "expected_binding_gate_failure"
    assert private_use_pre_validate["passed_count"] == 1648
    assert private_use_pre_validate["failed_count"] == 1

    private_use_validation = json.loads(
        (
            SCHAUBILD_JSON_CANVAS_TEXT_FIT_PRIVATE_USE_EVIDENCE
            / "validation-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert private_use_validation["schema_version"] == (
        "schauwerk-schaubild-json-canvas-text-fit-private-use-validation.v1"
    )
    assert private_use_validation["functional_head"] == (
        "ca014372ee498e0be0274b4f00106817f265c150"
    )
    assert private_use_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-private-use-20261002/"
            "acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_PRIVATE_USE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
    }
    assert private_use_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "ee4ccf0cf301b767322176448f82b55c0c6ad38945c8edc502c7b171fdf66926",
    }

    ui_controls = json.loads(
        (SCHAUBILD_UI_CONTROLS_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        ui_controls["schema_version"]
        == "schauwerk-schaubild-ui-controls-overhaul.v1"
    )
    assert (
        ui_controls["functional_head"]
        == "42484490a4e8a7dd0e1feba96ade81b7807bc7ac"
    )
    assert ui_controls["parent_evidence"] == {
        "evidence_digest": json_canvas_text_fit_private_use["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_JSON_CANVAS_TEXT_FIT_PRIVATE_USE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-json-canvas-text-fit-private-use-20261002/"
            "acceptance-receipt.json"
        ),
        "schema_version": json_canvas_text_fit_private_use["schema_version"],
    }
    assert ui_controls["evidence_digest"] == digest_mapping(
        ui_controls, "evidence_digest"
    )
    assert set(ui_controls["source_bindings"]) == ui_controls_superseded_files
    for name, expected in ui_controls["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            ui_controls_resize_superseded_files
            | content_editing_superseded_files
            | focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert ui_controls["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "native_host_legacy_only_controls_hidden": True,
        "native_output_controls_reduced_to_supported_actions": True,
        "selection_dependent_edit_controls_stateful": True,
        "hosted_native_toolbar_compacted": True,
        "responsive_toolbar_has_no_horizontal_overflow": True,
        "focus_controls_clear_of_editor_stage": True,
        "focused_tests_passed": True,
        "exact_head_visual_readback_passed": True,
        "responsive_760_readback_passed": True,
    }
    ui_test_evidence = ui_controls["check_evidence"]["focused_tests_passed"]
    assert ui_test_evidence["functional_head"] == ui_controls["functional_head"]
    assert ui_test_evidence["job_unit"] == "grabowski-job-8dd00e04e83a"
    assert ui_test_evidence["passed_count"] == 8
    ui_visual_evidence = ui_controls["check_evidence"][
        "exact_head_visual_readback_passed"
    ]
    assert ui_visual_evidence["functional_head"] == ui_controls["functional_head"]
    assert ui_visual_evidence["job_unit"] == "grabowski-job-f343eb8e0d3a"
    assert ui_visual_evidence["normal_mode"]["no_outer_overlap"] is True
    assert ui_visual_evidence["normal_mode"]["no_horizontal_overflow"] is True
    assert ui_visual_evidence["focus_mode"]["no_outer_overlap"] is True
    assert ui_visual_evidence["focus_mode"]["no_horizontal_overflow"] is True
    assert ui_visual_evidence["focus_mode"]["outer_controls_max_bottom_px"] == 48
    assert ui_visual_evidence["focus_mode"]["editor_frame_top_px"] == 60
    assert ui_visual_evidence["screenshots_sha256"] == {
        "normal": "89a05a11b40d94ba6bf2493b06002d1e947c6909221a44897e342970249d77ee",
        "focus": "cdc7cba5d0fcb2e96cd2b71ff8c25720551674440624d53d27184db4739e3bcc",
    }
    ui_responsive_evidence = ui_controls["check_evidence"][
        "responsive_760_readback_passed"
    ]
    assert ui_responsive_evidence["functional_head"] == ui_controls["functional_head"]
    assert ui_responsive_evidence["job_unit"] == "grabowski-job-e0ea61477e37"
    assert ui_responsive_evidence["viewport_css_px"] == {"width": 760, "height": 900}
    assert ui_responsive_evidence["normal_mode"]["no_outer_overlap"] is True
    assert ui_responsive_evidence["normal_mode"]["no_horizontal_overflow"] is True
    assert ui_responsive_evidence["focus_mode"]["no_outer_overlap"] is True
    assert ui_responsive_evidence["focus_mode"]["no_horizontal_overflow"] is True
    assert ui_responsive_evidence["screenshots_sha256"] == {
        "normal": "df7417be086fbf2c20fa73f91d92605de6666eab5e40af029df41091e51f5282",
        "focus": "e97913c6e18325b42c51739f6f240687d0ac3208ea2095f8e73b607af47484e0",
    }
    assert (
        "user visual acceptance of the UI revision"
        in ui_controls["does_not_establish"]
    )
    assert (
        "runtime publication or Commonthing integration/deployment"
        in ui_controls["does_not_establish"]
    )

    ui_controls_resize = json.loads(
        (
            SCHAUBILD_UI_CONTROLS_RESIZE_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        ui_controls_resize["schema_version"]
        == "schauwerk-schaubild-ui-controls-resize.v1"
    )
    assert (
        ui_controls_resize["functional_head"]
        == "4a52b78858e646e78d5e2ad78d6f9aa8b0626505"
    )
    assert ui_controls_resize["parent_evidence"] == {
        "evidence_digest": ui_controls["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_UI_CONTROLS_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-ui-controls-20261002/acceptance-receipt.json"
        ),
        "schema_version": ui_controls["schema_version"],
    }
    assert ui_controls_resize["evidence_digest"] == digest_mapping(
        ui_controls_resize, "evidence_digest"
    )
    assert set(ui_controls_resize["source_bindings"]) == (
        ui_controls_resize_superseded_files
    )
    for name, expected in ui_controls_resize["source_bindings"].items():
        if name in (
            single_workspace_max_canvas_superseded_files
            | single_workspace_review_closure_superseded_files
        ):
            continue
        if name not in (
            focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert ui_controls_resize["checks"] == {
        "parent_acceptance_left_immutable": True,
        "fitted_view_refits_on_viewport_resize": True,
        "manual_zoom_survives_viewport_resize": True,
        "responsive_shrink_keeps_nodes_visible": True,
        "no_horizontal_overflow_after_resize": True,
        "focused_tests_passed": True,
        "exact_head_resize_readback_passed": True,
    }
    resize_tests = ui_controls_resize["check_evidence"]["focused_tests_passed"]
    assert resize_tests["functional_head"] == ui_controls_resize["functional_head"]
    assert resize_tests["job_unit"] == "grabowski-job-671055e9d93e"
    assert resize_tests["passed_count"] == 8
    resize_readback = ui_controls_resize["check_evidence"][
        "exact_head_resize_readback_passed"
    ]
    assert resize_readback["functional_head"] == ui_controls_resize["functional_head"]
    assert resize_readback["job_unit"] == "grabowski-job-cf4484a8a336"
    assert resize_readback["fitted_after_shrink_430"]["all_nodes_inside"] is True
    assert (
        resize_readback["fitted_after_shrink_430"]["auto_refit_changed_transform"]
        is True
    )
    assert resize_readback["manual_view"][
        "preserved_across_430_to_390_resize"
    ] is True
    assert resize_readback["refit_after_manual_view"]["all_nodes_inside"] is True
    assert (
        "user visual acceptance of the resize successor revision"
        in ui_controls_resize["does_not_establish"]
    )

    smoke_pipefail = json.loads(
        (
            SCHAUBILD_NATIVE_SMOKE_PIPEFAIL_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        smoke_pipefail["schema_version"]
        == "schauwerk-schaubild-native-smoke-pipefail.v1"
    )
    assert (
        smoke_pipefail["functional_head"]
        == "b064c164b7bb2fd39fd43e5349dd822f88163f7d"
    )
    assert smoke_pipefail["parent_evidence"] == {
        "evidence_digest": ui_controls_resize["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_UI_CONTROLS_RESIZE_EVIDENCE / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-ui-controls-resize-20261002/acceptance-receipt.json"
        ),
        "schema_version": ui_controls_resize["schema_version"],
    }
    assert smoke_pipefail["evidence_digest"] == digest_mapping(
        smoke_pipefail, "evidence_digest"
    )
    assert set(smoke_pipefail["source_bindings"]) == smoke_pipefail_superseded_files
    d2_oci_successor = json.loads(
        (
            ROOT / "docs/operators/evidence/schaubild-d2-oci-20261105/technical-proof.json"
        ).read_text(encoding="utf-8")
    )
    assert set(d2_oci_successor["source_bindings"]) == {
        "Dockerfile",
        "scripts/ci/smoke-native-schaubild-runtime.sh",
    }
    for name, expected in smoke_pipefail["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name in d2_oci_successor["source_bindings"]:
            assert (
                _historical_source_sha256(name)
                == d2_oci_successor["source_bindings"][name]
            )
        elif name not in content_editing_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert smoke_pipefail["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "merged_main_native_image_failure_observed": True,
        "smoke_exit_23_observed_on_github_runner": True,
        "viewer_marker_has_large_trailing_response": True,
        "early_exit_pipe_removed_from_smoke": True,
        "exact_merged_main_local_image_build_passed": True,
        "exact_runtime_smoke_passed_locally": True,
        "targeted_pipe_safety_regression_passed": True,
        "patched_smoke_twenty_repetitions_passed": True,
    }
    smoke_failure = smoke_pipefail["check_evidence"][
        "merged_main_native_image_failure_observed"
    ]
    assert smoke_failure["merge_commit"] == "893b69a8316bd3967be9b633b4bbb70ebf5b8d00"
    assert smoke_failure["workflow_run_id"] == 37076760340
    assert smoke_failure["observed_exit_code"] == 23
    smoke_repeat = smoke_pipefail["check_evidence"][
        "patched_smoke_twenty_repetitions_passed"
    ]
    assert smoke_repeat["repetitions"] == 20
    assert smoke_repeat["passed"] == 20
    assert (
        "unique root-cause certainty for the single GitHub Actions exit-23 event"
        in smoke_pipefail["does_not_establish"]
    )
    assert (
        "successful workflow_dispatch publication of the final image"
        in smoke_pipefail["does_not_establish"]
    )

    edge_label_width = json.loads(
        (SCHAUBILD_EDGE_LABEL_WIDTH_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        edge_label_width["schema_version"]
        == "schauwerk-schaubild-edge-label-width.v1"
    )
    assert (
        edge_label_width["functional_head"]
        == "6bdecfd5f9abf20b6b1eb8b3eb240421450bc136"
    )
    assert edge_label_width["parent_evidence"] == {
        "evidence_digest": smoke_pipefail["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_NATIVE_SMOKE_PIPEFAIL_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-native-smoke-pipefail-20261003/acceptance-receipt.json"
        ),
        "schema_version": smoke_pipefail["schema_version"],
    }
    assert edge_label_width["evidence_digest"] == digest_mapping(
        edge_label_width, "evidence_digest"
    )
    assert set(edge_label_width["source_bindings"]) == edge_label_width_superseded_files
    label_successor = _schaubild_label_readability_proof()
    # The receipt digest and predecessor bytes are checked above. It records a
    # historical revision, not a permanent SHA pin on today's renderer.
    assert set(edge_label_width["source_bindings"]) & set(
        label_successor["source_bindings"]
    )
    assert edge_label_width["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "ordinary_edge_label_reproduction_fixed": True,
        "label_box_uses_bounded_render_width_model": True,
        "existing_long_and_pathological_truncation_regressions_passed": True,
        "targeted_regressions_passed": True,
        "exact_functional_head_render_readback_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    edge_label_targeted = edge_label_width["check_evidence"]["targeted_regressions"]
    assert edge_label_targeted["functional_head"] == edge_label_width["functional_head"]
    assert edge_label_targeted["job_unit"] == "grabowski-job-c5d25a395568"
    assert edge_label_targeted["passed_count"] == 4
    assert edge_label_targeted["result"] == "passed"
    edge_label_readback = edge_label_width["check_evidence"]["exact_render_readback"]
    assert edge_label_readback == {
        "functional_head": edge_label_width["functional_head"],
        "job_unit": "grabowski-job-d5fca91300fe",
        "finalization_receipt_sha256": (
            "0137baf3d5fe7bbe2785c9b7b25048b0f4d70595a51f455d7c9329a0ce743d05"
        ),
        "label": "trägt bei zu",
        "rendered_text": "trägt bei zu",
        "title": "trägt bei zu",
        "truncated": False,
        "box_width_px": 132.0,
        "result": "passed",
    }
    edge_label_pre_validate = edge_label_width["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert edge_label_pre_validate["result"] == "expected_binding_gate_failure"
    assert edge_label_pre_validate["passed_count"] == 1650
    assert edge_label_pre_validate["failed_count"] == 1
    assert (
        "browser-level visual acceptance of the successor"
        in edge_label_width["does_not_establish"]
    )

    edge_label_width_validation = json.loads(
        (SCHAUBILD_EDGE_LABEL_WIDTH_EVIDENCE / "validation-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert edge_label_width_validation["schema_version"] == (
        "schauwerk-schaubild-edge-label-width-validation.v1"
    )
    assert edge_label_width_validation["evidence_successor_head"] == (
        "b96e7aae38185752dc6c48dec103ec7fd8413b25"
    )
    assert (
        edge_label_width_validation["functional_head"]
        == edge_label_width["functional_head"]
    )
    assert edge_label_width_validation["acceptance_receipt"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-edge-label-width-20261003/acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_EDGE_LABEL_WIDTH_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
    }
    assert edge_label_width_validation["publication_fixture"] == {
        "path": "tests/publication/test_publication_fixtures.py",
        "file_sha256": "10d852c12346ba98674c0157bdb2e34e6f7dba58a3102abe3d14e0fcc7da5491",
    }
    assert edge_label_width_validation["full_validation"] == {
        "job_unit": "grabowski-job-dfd559c9493a",
        "finalization_receipt_sha256": (
            "b424529a5269213e952679781319b3d07d6aa8af1a3dd290f54ad16b2686a003"
        ),
        "passed_count": 1651,
        "failed_count": 0,
        "result": "passed",
    }

    content_editing = json.loads(
        (SCHAUBILD_CONTENT_EDITING_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert (
        content_editing["schema_version"]
        == "schauwerk-schaubild-content-editing.v1"
    )
    assert (
        content_editing["functional_head"]
        == "81738c302c5f77c24ceae52db9dfe31a7e0619bc"
    )
    assert content_editing["parent_evidence"] == {
        "evidence_digest": edge_label_width["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_EDGE_LABEL_WIDTH_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-edge-label-width-20261003/acceptance-receipt.json"
        ),
        "schema_version": edge_label_width["schema_version"],
    }
    assert content_editing["evidence_digest"] == digest_mapping(
        content_editing, "evidence_digest"
    )
    assert set(content_editing["source_bindings"]) == content_editing_superseded_files
    for name, expected in content_editing["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_recovery_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "canonical_representation_content_editable": True,
        "text_edit_scope_preserves_structural_semantics": True,
        "stale_input_digest_removed_before_revalidation": True,
        "edited_representation_revalidated_and_rerendered": True,
        "title_syncs_workspace_draft_and_export_basename": True,
        "representation_retry_and_stale_svg_recovery_extended": True,
        "focused_tests_passed": True,
        "relevant_regressions_passed": True,
        "managed_browser_content_roundtrip_passed": True,
        "exact_dialog_pixel_readback_passed": True,
        "responsive_760_readback_passed": True,
        "pre_successor_full_validate_failed_only_on_expected_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    content_focused = content_editing["check_evidence"]["focused_tests"]
    assert content_focused == {
        "functional_head": content_editing["functional_head"],
        "job_unit": "grabowski-job-1290a14a3985",
        "argv_sha256": (
            "efc4a4a993934e65865838fffd03a8c7147096de6054df15af81bc46122d3b73"
        ),
        "finalization_receipt_sha256": (
            "eb92f500f4519b56328ad9645f65cbdedfd98d1e089bda8b500212494b63e09c"
        ),
        "passed_count": 3,
        "result": "passed",
    }
    content_regressions = content_editing["check_evidence"]["relevant_regressions"]
    assert content_regressions["functional_head"] == content_editing["functional_head"]
    assert content_regressions["job_unit"] == "grabowski-job-4a3a86130724"
    assert content_regressions["finalization_receipt_sha256"] == (
        "8a2744e1dfe68b8de726b57bc1ad7410885087de9c7be943041872c0de2f650a"
    )
    assert content_regressions["passed_count"] == 361
    assert content_regressions["result"] == "passed"
    content_browser = content_editing["check_evidence"][
        "managed_browser_content_roundtrip"
    ]
    assert content_browser["functional_head"] == content_editing["functional_head"]
    assert content_browser["worker_id"] == "3ea44ef909d44b1facae"
    assert content_browser["snapshot_id"] == (
        "bsid2_c9a79df0a7135d7d989799bf357ac0a4914b97d79f64e2c03aed908843143cc4"
    )
    assert content_browser["audit_record_sha256"] == (
        "8104ea2de6ac902a22120ba77517daa61328ca01fec23dd2174d0ebf3e1c7a6c"
    )
    assert content_browser["result_label"] == "CONTENT EDIT TITLE PASS"
    assert content_browser["result"] == "passed"
    content_visual = content_editing["check_evidence"]["exact_dialog_pixel_readback"]
    assert content_visual["functional_head"] == content_editing["functional_head"]
    assert content_visual["job_unit"] == "grabowski-job-c5ef2bc6dbc7"
    assert content_visual["finalization_receipt_sha256"] == (
        "e6e0c07eca04f710dd52b47faf766dd8220cc276a26f80899887105a18fbdad0"
    )
    assert content_visual["viewport_css_px"] == {"width": 1024, "height": 768}
    assert content_visual["dialog"]["open"] is True
    assert content_visual["dialog"]["horizontal_overflow"] is False
    assert content_visual["fields"]["vertical_scroll_expected"] is True
    assert content_visual["page_horizontal_overflow"] is False
    assert content_visual["controls"] == 31
    assert content_visual["save_visible"] is True
    assert content_visual["close_visible"] is True
    assert content_visual["screenshot_sha256"] == (
        "a38b0897f221f096cad713394f3cf635dab1c0705f89bf2fcf5217f93a674416"
    )
    content_responsive = content_editing["check_evidence"]["responsive_760_readback"]
    assert content_responsive["functional_head"] == content_editing["functional_head"]
    assert content_responsive["job_unit"] == "grabowski-job-c5ef2bc6dbc7"
    assert content_responsive["viewport_css_px"] == {"width": 760, "height": 900}
    assert content_responsive["dialog"]["open"] is True
    assert content_responsive["dialog"]["horizontal_overflow"] is False
    assert content_responsive["fields"]["vertical_scroll_expected"] is True
    assert content_responsive["page_horizontal_overflow"] is False
    assert content_responsive["controls"] == 31
    assert content_responsive["save_visible"] is True
    assert content_responsive["close_visible"] is True
    assert content_responsive["screenshot_sha256"] == (
        "25ab49c03a51d6ff7d73bb19b782dfb0cf1e66c47f2d74f7b6eec78d61136851"
    )
    content_pre_validate = content_editing["check_evidence"]["pre_successor_full_validate"]
    assert content_pre_validate["github_workflow_run_id"] == 37143524097
    assert content_pre_validate["result"] == "expected_binding_gate_failure"
    assert content_pre_validate["passed_count"] == 1644
    assert content_pre_validate["failed_count"] == 1
    assert content_pre_validate["failing_test"] == (
        "tests/publication/test_publication_fixtures.py::"
        "test_infrastructure_hardening_acceptance_and_successor_bind_security_revisions"
    )
    assert (
        "user visual acceptance or aesthetic approval of the content editor revision"
        in content_editing["does_not_establish"]
    )
    assert (
        "Commonthing release-lock promotion or production deployment"
        in content_editing["does_not_establish"]
    )

    content_editing_recovery = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_RECOVERY_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_recovery["schema_version"]
        == "schauwerk-schaubild-content-editing-recovery.v1"
    )
    assert (
        content_editing_recovery["functional_head"]
        == "1f69cf0782be9a691db29064be8f176587c0774b"
    )
    assert content_editing_recovery["parent_evidence"] == {
        "evidence_digest": content_editing["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_CONTENT_EDITING_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-20261003/acceptance-receipt.json"
        ),
        "schema_version": content_editing["schema_version"],
    }
    assert content_editing_recovery["evidence_digest"] == digest_mapping(
        content_editing_recovery, "evidence_digest"
    )
    assert (
        set(content_editing_recovery["source_bindings"])
        == content_editing_recovery_superseded_files
    )
    for name, expected in content_editing_recovery["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_form_submit_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing_recovery["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "dragged_layout_overrides_migrate_across_content_digest": True,
        "transient_recovery_draft_uses_candidate_title": True,
        "last_valid_representation_retained_across_retry": True,
        "permanent_rejection_restores_valid_draft": True,
        "representation_restore_resyncs_title": True,
        "structural_edit_scope_unchanged": True,
        "focused_recovery_tests_passed": True,
        "relevant_regressions_passed": True,
        "ruff_passed": True,
        "github_p2_findings_addressed_locally": True,
    }
    recovery_focused = content_editing_recovery["check_evidence"][
        "focused_recovery_tests"
    ]
    assert recovery_focused == {
        "functional_head": content_editing_recovery["functional_head"],
        "job_unit": "grabowski-job-0a34792fbb37",
        "argv_sha256": (
            "421d8f8717effa0504487ad279df0fff156dc08de7d2e59390bbf2ca3457268a"
        ),
        "finalization_receipt_sha256": (
            "25df003fd59a192edd0883117eb1a57451d3ca2500edf7c2d9b0ab932e21acc6"
        ),
        "passed_count": 4,
        "result": "passed",
    }
    recovery_regressions = content_editing_recovery["check_evidence"][
        "relevant_regressions"
    ]
    assert recovery_regressions["functional_head"] == content_editing_recovery[
        "functional_head"
    ]
    assert recovery_regressions["job_unit"] == "grabowski-job-f444abd9b8bb"
    assert recovery_regressions["argv_sha256"] == (
        "febde5bfb8a9555ac8e1bc665601cd354dc825992afa0f37e0e11e8c9c580545"
    )
    assert recovery_regressions["finalization_receipt_sha256"] == (
        "fc3d37d23d0242af1c62d8cc90729791ac860adc1bfb82a763387189c56ae5d3"
    )
    assert recovery_regressions["passed_count"] == 362
    assert recovery_regressions["result"] == "passed"
    recovery_review = content_editing_recovery["check_evidence"][
        "github_review_findings"
    ]
    assert recovery_review["source_head"] == (
        "46c909f55a79e7e5f5dabf9001be5004667a24db"
    )
    assert recovery_review["addressed_by_functional_head"] == (
        content_editing_recovery["functional_head"]
    )
    assert [finding["comment_id"] for finding in recovery_review["findings"]] == [
        4174293899,
        4174380757,
        4174380762,
    ]
    assert recovery_review["current_head_rereview_established"] is False
    recovery_observer = content_editing_recovery["check_evidence"][
        "independent_readback"
    ]
    assert recovery_observer["observer"] == "grosser-adler"
    assert recovery_observer["head"] == content_editing_recovery["functional_head"]
    assert recovery_observer["worktree_clean"] is True
    assert recovery_observer["untracked_present"] is False
    assert (
        "GitHub CI success on the recovery successor evidence head"
        in content_editing_recovery["does_not_establish"]
    )
    assert (
        "current-head Codex rereview settlement"
        in content_editing_recovery["does_not_establish"]
    )
    assert (
        "user visual acceptance or aesthetic approval of the recovery revision"
        in content_editing_recovery["does_not_establish"]
    )

    content_editing_form_submit = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_FORM_SUBMIT_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_form_submit["schema_version"]
        == "schauwerk-schaubild-content-editing-form-submit.v1"
    )
    assert (
        content_editing_form_submit["functional_head"]
        == "13de99b581e7fa820e1db5935674f9c881d08904"
    )
    assert content_editing_form_submit["parent_evidence"] == {
        "evidence_digest": content_editing_recovery["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_RECOVERY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-recovery-20261003/acceptance-receipt.json"
        ),
        "schema_version": content_editing_recovery["schema_version"],
    }
    assert content_editing_form_submit["evidence_digest"] == digest_mapping(
        content_editing_form_submit, "evidence_digest"
    )
    assert (
        set(content_editing_form_submit["source_bindings"])
        == content_editing_form_submit_superseded_files
    )
    for name, expected in content_editing_form_submit["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_valid_draft_recovery_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing_form_submit["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "cancel_controls_are_non_submit_buttons": True,
        "form_submit_is_the_only_save_action": True,
        "implicit_form_submission_routes_to_save": True,
        "explicit_cancel_does_not_mutate_active_title": True,
        "submitted_title_rerenders_and_persists": True,
        "structural_edit_scope_unchanged": True,
        "recovery_and_layout_semantics_preserved": True,
        "focused_content_recovery_tests_passed": True,
        "relevant_regressions_passed": True,
        "browser_dom_form_contract_passed": True,
        "ruff_passed": True,
        "github_p2_finding_addressed_locally": True,
    }
    form_submit_focused = content_editing_form_submit["check_evidence"][
        "focused_content_recovery_tests"
    ]
    assert form_submit_focused == {
        "functional_head": content_editing_form_submit["functional_head"],
        "job_unit": "grabowski-job-cfecab65e86f",
        "argv_sha256": (
            "b5953f84c136f86fa89e5ac2cde0c35691dba3dd7b15e11cc792d2264ceaac91"
        ),
        "finalization_receipt_sha256": (
            "1021c97060f6c194d4cabde4c797d995e51ad379f3916d68110bd47b5c68660d"
        ),
        "passed_count": 3,
        "result": "passed",
    }
    form_submit_regressions = content_editing_form_submit["check_evidence"][
        "relevant_regressions"
    ]
    assert form_submit_regressions["functional_head"] == (
        content_editing_form_submit["functional_head"]
    )
    assert form_submit_regressions["job_unit"] == "grabowski-job-650fbbec3406"
    assert form_submit_regressions["argv_sha256"] == (
        "c0a631659d87aa204e6e066920528ae6c0a74a843f062e7aad9ee4fd82cf52e7"
    )
    assert form_submit_regressions["finalization_receipt_sha256"] == (
        "178bc6983ad081782b16b2cc205660c63c50b1efa2855124882bf5676e0f9ef3"
    )
    assert form_submit_regressions["passed_count"] == 362
    assert form_submit_regressions["result"] == "passed"
    form_submit_browser = content_editing_form_submit["check_evidence"][
        "browser_dom_form_contract"
    ]
    assert form_submit_browser["functional_head"] == (
        content_editing_form_submit["functional_head"]
    )
    assert form_submit_browser["job_unit"] == "grabowski-job-2ba8528a3c5a"
    assert form_submit_browser["argv_sha256"] == (
        "91d3ca38227df881961f1c8c56660e6dae9875ecebb315b8926cf232e76a7401"
    )
    assert form_submit_browser["finalization_receipt_sha256"] == (
        "8ca40af895093cebbfbfa1de5004d8267d700a04b204da92c709b7ec27c492f8"
    )
    assert form_submit_browser["native_render_post_count"] == 2
    assert form_submit_browser["result"] == "passed"
    form_submit_ruff = content_editing_form_submit["check_evidence"]["ruff"]
    assert form_submit_ruff["job_unit"] == "grabowski-job-26fcfe94bd6c"
    assert form_submit_ruff["argv_sha256"] == (
        "22a1ae3fc19fccb1103745ccee4d29b0ce9474af3fd43396c7b263d4f4de2220"
    )
    assert form_submit_ruff["finalization_receipt_sha256"] == (
        "edc22c46ebe1b835645d1655a848a53faf55e86345c6ac20a7785493ebfed5c8"
    )
    assert form_submit_ruff["result"] == "passed"
    form_submit_review = content_editing_form_submit["check_evidence"][
        "github_review_finding"
    ]
    assert form_submit_review["source_head"] == (
        "fbf5072ef2108f5c6637ecc906f7569cb4c963aa"
    )
    assert form_submit_review["addressed_by_functional_head"] == (
        content_editing_form_submit["functional_head"]
    )
    assert [finding["comment_id"] for finding in form_submit_review["findings"]] == [
        4174576979
    ]
    assert form_submit_review["current_head_rereview_established"] is False
    form_submit_observer = content_editing_form_submit["check_evidence"][
        "independent_readback"
    ]
    assert form_submit_observer["observer"] == "grosser-adler"
    assert (
        form_submit_observer["head"]
        == content_editing_form_submit["functional_head"]
    )
    assert form_submit_observer["worktree_clean"] is True
    assert form_submit_observer["untracked_present"] is False
    assert (
        "current-head Codex rereview settlement"
        in content_editing_form_submit["does_not_establish"]
    )
    assert (
        "user visual acceptance or aesthetic approval of the form-submit revision"
        in content_editing_form_submit["does_not_establish"]
    )

    content_editing_valid_draft_recovery = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_VALID_DRAFT_RECOVERY_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_valid_draft_recovery["schema_version"]
        == "schauwerk-schaubild-content-editing-valid-draft-recovery.v1"
    )
    assert (
        content_editing_valid_draft_recovery["functional_head"]
        == "b38786e132e15a1efa188a940f8a9fdfbf5cdbf4"
    )
    assert content_editing_valid_draft_recovery["parent_evidence"] == {
        "evidence_digest": content_editing_form_submit["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_FORM_SUBMIT_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-form-submit-20261003/acceptance-receipt.json"
        ),
        "schema_version": content_editing_form_submit["schema_version"],
    }
    assert content_editing_valid_draft_recovery["evidence_digest"] == digest_mapping(
        content_editing_valid_draft_recovery, "evidence_digest"
    )
    assert (
        set(content_editing_valid_draft_recovery["source_bindings"])
        == content_editing_valid_draft_recovery_superseded_files
    )
    for name, expected in content_editing_valid_draft_recovery["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_recovery_layout_reload_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing_valid_draft_recovery["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "transient_candidate_retains_last_valid_representation": True,
        "transient_candidate_retains_last_valid_title": True,
        "invalid_recovery_restore_falls_back_once": True,
        "valid_fallback_is_revalidated_and_rerendered": True,
        "invalid_candidate_draft_replaced_by_valid_draft": True,
        "normal_successful_restore_behavior_preserved": True,
        "active_frame_retry_recovery_preserved": True,
        "layout_and_form_submit_semantics_preserved": True,
        "focused_recovery_tests_passed": True,
        "relevant_regressions_passed": True,
        "ruff_passed": True,
        "github_p2_finding_addressed_locally": True,
    }
    valid_draft_focused = content_editing_valid_draft_recovery["check_evidence"][
        "focused_recovery_tests"
    ]
    assert valid_draft_focused["job_unit"] == "grabowski-job-3d02019dc0c3"
    assert valid_draft_focused["argv_sha256"] == (
        "0141e08a56fd70d432d5aff8d47376ee8a302a5d6c0b9db7d443adba2fd34969"
    )
    assert valid_draft_focused["finalization_receipt_sha256"] == (
        "9c20360fc53feab57ecded6781985e6a49367fd0ec50398cc4d5d51e6a41a791"
    )
    assert valid_draft_focused["passed_count"] == 3
    assert valid_draft_focused["result"] == "passed"
    valid_draft_regressions = content_editing_valid_draft_recovery["check_evidence"][
        "relevant_regressions"
    ]
    assert valid_draft_regressions["job_unit"] == "grabowski-job-073cca4bb3b9"
    assert valid_draft_regressions["finalization_receipt_sha256"] == (
        "63665471935e3da3fb049cebfa4dbdfcf09422ae17f916e478dc633a0b01bf9a"
    )
    assert valid_draft_regressions["passed_count"] == 362
    assert valid_draft_regressions["result"] == "passed"
    valid_draft_review = content_editing_valid_draft_recovery["check_evidence"][
        "github_review_finding"
    ]
    assert valid_draft_review["source_head"] == (
        "8f23e87569ca0e8886b57e2c8b3e70021f8a93a9"
    )
    assert valid_draft_review["addressed_by_functional_head"] == (
        content_editing_valid_draft_recovery["functional_head"]
    )
    assert [finding["comment_id"] for finding in valid_draft_review["findings"]] == [
        4174922822
    ]
    assert valid_draft_review["current_head_rereview_established"] is False
    valid_draft_observer = content_editing_valid_draft_recovery["check_evidence"][
        "independent_readback"
    ]
    assert valid_draft_observer["observer"] == "grosser-adler"
    assert valid_draft_observer["head"] == (
        content_editing_valid_draft_recovery["functional_head"]
    )
    assert valid_draft_observer["worktree_clean"] is True
    assert valid_draft_observer["untracked_present"] is False

    content_editing_recovery_layout_reload = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_RECOVERY_LAYOUT_RELOAD_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_recovery_layout_reload["schema_version"]
        == "schauwerk-schaubild-content-editing-recovery-layout-reload.v1"
    )
    assert (
        content_editing_recovery_layout_reload["functional_head"]
        == "340f3fa77fa96e319fbdb9f1457ba2b2fe437c74"
    )
    assert content_editing_recovery_layout_reload["parent_evidence"] == {
        "evidence_digest": content_editing_valid_draft_recovery["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_VALID_DRAFT_RECOVERY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-valid-draft-recovery-20261003/"
            "acceptance-receipt.json"
        ),
        "schema_version": content_editing_valid_draft_recovery["schema_version"],
    }
    assert content_editing_recovery_layout_reload["evidence_digest"] == digest_mapping(
        content_editing_recovery_layout_reload, "evidence_digest"
    )
    assert (
        set(content_editing_recovery_layout_reload["source_bindings"])
        == content_editing_recovery_layout_reload_superseded_files
    )
    for name, expected in content_editing_recovery_layout_reload[
        "source_bindings"
    ].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_save_feedback_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing_recovery_layout_reload["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "transient_recovery_draft_retains_valid_input_digest": True,
        "successful_reload_candidate_migrates_layout_from_valid_digest": True,
        "successful_reload_candidate_advances_native_input_digest": True,
        "same_session_layout_migration_preserved": True,
        "invalid_recovery_fallback_preserved": True,
        "json_canvas_recovery_contract_unchanged": True,
        "structural_edit_scope_unchanged": True,
        "focused_recovery_tests_passed": True,
        "relevant_regressions_passed": True,
        "ruff_passed": True,
        "git_diff_check_passed": True,
        "independent_p2_finding_addressed_locally": True,
    }
    recovery_layout_focused = content_editing_recovery_layout_reload[
        "check_evidence"
    ]["focused_recovery_tests"]
    assert recovery_layout_focused["job_unit"] == "grabowski-job-636e445eafa3"
    assert recovery_layout_focused["argv_sha256"] == (
        "9e76d3956c427a371fbd0306fb693eecc1a54c0188c618b9897ac0e0340c2ce7"
    )
    assert recovery_layout_focused["finalization_receipt_sha256"] == (
        "066483b8b84f2669fed06d45d381fe16d53dd922af70d58f72f8c277e1eb14c1"
    )
    assert recovery_layout_focused["passed_count"] == 5
    assert recovery_layout_focused["result"] == "passed"
    recovery_layout_regressions = content_editing_recovery_layout_reload[
        "check_evidence"
    ]["relevant_regressions"]
    assert recovery_layout_regressions["job_unit"] == "grabowski-job-4481d3468521"
    assert recovery_layout_regressions["argv_sha256"] == (
        "e6a1018f883e08bd0b0bdfd5cc7a18ea2aee61fe0c2b3c1f66cd006d04761fc5"
    )
    assert recovery_layout_regressions["finalization_receipt_sha256"] == (
        "ab7b1ed3902b28ba9a55cfba67c6a6ab0fabc6b11a951d3a3c2d7908e34150c1"
    )
    assert recovery_layout_regressions["passed_count"] == 362
    assert recovery_layout_regressions["result"] == "passed"
    recovery_layout_ruff = content_editing_recovery_layout_reload["check_evidence"][
        "ruff"
    ]
    assert recovery_layout_ruff["job_unit"] == "grabowski-job-dbe77daf6617"
    assert recovery_layout_ruff["argv_sha256"] == (
        "451517681a2225de1900b605bb560efb343589b5fd619b42b975053c64fc6b2a"
    )
    assert recovery_layout_ruff["finalization_receipt_sha256"] == (
        "c9ba81fa0a1f5864c5e1e1230b887f5f80c220b2a1d9119d601c8493d39bf908"
    )
    assert recovery_layout_ruff["result"] == "passed"
    recovery_layout_diff = content_editing_recovery_layout_reload["check_evidence"][
        "git_diff_check"
    ]
    assert recovery_layout_diff["argv_sha256"] == (
        "83179ff6b9b54026202766f61a37704b0dbf448f592a0d03818d10380194f454"
    )
    assert recovery_layout_diff["result"] == "passed"
    recovery_layout_review = content_editing_recovery_layout_reload[
        "check_evidence"
    ]["independent_review_finding"]
    assert recovery_layout_review["source_head"] == (
        "943c61a9ad2f5f3f4591ccbafdf1fb5e24499490"
    )
    assert recovery_layout_review["addressed_by_functional_head"] == (
        content_editing_recovery_layout_reload["functional_head"]
    )
    assert recovery_layout_review["job_unit"] == "grabowski-job-68519e4a85cb"
    assert recovery_layout_review["job_finalization_receipt_sha256"] == (
        "0efec4e4a78543da992f5a658a45d75fd5b586cd87ec6d0819633759c7329c84"
    )
    assert recovery_layout_review["role_receipt_sha256"] == (
        "c1194fd304641b0a7cf1aefa1311e8df27c97cf7ea75f4895d47f64cc8c5b180"
    )
    assert recovery_layout_review["finding"]["severity"] == "P2"
    assert recovery_layout_review["finding"]["path"] == (
        "src/schauwerk/resources/standalone_editor/assets.py"
    )
    assert recovery_layout_review["current_head_rereview_established"] is False
    recovery_layout_observer = content_editing_recovery_layout_reload[
        "check_evidence"
    ]["independent_readback"]
    assert recovery_layout_observer["observer"] == "grosser-adler"
    assert recovery_layout_observer["head"] == (
        content_editing_recovery_layout_reload["functional_head"]
    )
    assert recovery_layout_observer["worktree_clean"] is True
    assert recovery_layout_observer["untracked_present"] is False
    assert (
        "current-head independent rereview settlement"
        in content_editing_recovery_layout_reload["does_not_establish"]
    )

    content_editing_save_feedback = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_SAVE_FEEDBACK_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_save_feedback["schema_version"]
        == "schauwerk-schaubild-content-editing-save-feedback.v1"
    )
    assert (
        content_editing_save_feedback["functional_head"]
        == "a296fa03cc2d01c3eb90f95f8299ebe78daad9b1"
    )
    assert content_editing_save_feedback["parent_evidence"] == {
        "evidence_digest": content_editing_recovery_layout_reload["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_RECOVERY_LAYOUT_RELOAD_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-recovery-layout-reload-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": content_editing_recovery_layout_reload["schema_version"],
    }
    assert content_editing_save_feedback["evidence_digest"] == digest_mapping(
        content_editing_save_feedback, "evidence_digest"
    )
    assert (
        set(content_editing_save_feedback["source_bindings"])
        == content_editing_save_feedback_superseded_files
    )
    for name, expected in content_editing_save_feedback["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in content_editing_recovery_save_hardening_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert content_editing_save_feedback["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "content_dialog_has_visible_role_alert_feedback": True,
        "server_required_content_fields_use_native_required_validation": True,
        "server_rejection_keeps_dialog_open_and_exposes_message": True,
        "transient_failure_keeps_dialog_open_and_exposes_message": True,
        "local_draft_failure_keeps_dialog_open": True,
        "local_draft_failure_preserves_unsaved_warning": True,
        "fully_persisted_save_closes_dialog": True,
        "escape_cancel_blocked_while_save_in_flight": True,
        "escape_cancel_restored_after_save": True,
        "launch_outcome_distinguishes_render_from_draft_persistence": True,
        "layout_and_recovery_semantics_preserved": True,
        "structural_edit_scope_unchanged": True,
        "focused_save_tests_passed": True,
        "relevant_regressions_passed": True,
        "ruff_passed": True,
        "git_diff_check_passed": True,
        "current_head_review_findings_addressed_locally": True,
    }
    save_feedback_focused = content_editing_save_feedback["check_evidence"][
        "focused_save_tests"
    ]
    assert save_feedback_focused["job_unit"] == "grabowski-job-a63b776701b3"
    assert save_feedback_focused["argv_sha256"] == (
        "002cc366adcc9008b3952c1de65371831d08eb4a3974c0829bd8c95674785d91"
    )
    assert save_feedback_focused["finalization_receipt_sha256"] == (
        "d8aab024dd2ad23235498b90c347d3cf77745f3154a98ceb5cbb83bac0b7d377"
    )
    assert save_feedback_focused["passed_count"] == 3
    assert save_feedback_focused["result"] == "passed"
    save_feedback_regressions = content_editing_save_feedback["check_evidence"][
        "relevant_regressions"
    ]
    assert save_feedback_regressions["job_unit"] == "grabowski-job-7b7b0dd044c0"
    assert save_feedback_regressions["argv_sha256"] == (
        "718d8d703096c2b8cc4298ccc89b8328c0cb83915bf0a50800df373a5c38aec7"
    )
    assert save_feedback_regressions["finalization_receipt_sha256"] == (
        "8ca563b698167aaa392a063752a359cc756558737d1a0e01e26791e2cf79d4fb"
    )
    assert save_feedback_regressions["result"] == "passed"
    save_feedback_ruff = content_editing_save_feedback["check_evidence"]["ruff"]
    assert save_feedback_ruff["job_unit"] == "grabowski-job-e25b30ba3932"
    assert save_feedback_ruff["argv_sha256"] == (
        "25a737880deaf478d726380c221b9eaa407f4aee0ab68c0f102be939f1f98ba7"
    )
    assert save_feedback_ruff["finalization_receipt_sha256"] == (
        "4c0c2b2e1556a9219ccf701422ad10dc7ab1a666cceab39809e61df999b9a3ca"
    )
    assert save_feedback_ruff["result"] == "passed"
    save_feedback_diff = content_editing_save_feedback["check_evidence"][
        "git_diff_check"
    ]
    assert save_feedback_diff["argv_sha256"] == (
        "1fc0f7e9a1d10b09e848b3f6cc5e99d8db617e87345068bfcc5c5752f1a6b6e7"
    )
    assert save_feedback_diff["result"] == "passed"
    save_feedback_github = content_editing_save_feedback["check_evidence"][
        "github_review_finding"
    ]
    assert save_feedback_github["source_head"] == (
        "c644ebceb125868fc7b7694dd6bb799bbcd22764"
    )
    assert save_feedback_github["addressed_by_functional_head"] == (
        content_editing_save_feedback["functional_head"]
    )
    assert save_feedback_github["review_id"] == 5403413131
    assert save_feedback_github["finding"]["comment_id"] == 4175355203
    assert save_feedback_github["finding"]["severity"] == "P2"
    assert save_feedback_github["current_head_rereview_established"] is False
    save_feedback_independent = content_editing_save_feedback["check_evidence"][
        "independent_review_findings"
    ]
    assert save_feedback_independent["source_head"] == (
        "c644ebceb125868fc7b7694dd6bb799bbcd22764"
    )
    assert save_feedback_independent["addressed_by_functional_head"] == (
        content_editing_save_feedback["functional_head"]
    )
    assert save_feedback_independent["job_unit"] == "grabowski-job-e98b85776cea"
    assert save_feedback_independent["job_finalization_receipt_sha256"] == (
        "eead9a100c912dbcb039015979dc42d4020664ccca65dbbff44ffd5bb178f33b"
    )
    assert save_feedback_independent["role_receipt_sha256"] == (
        "e30fc35a98d6b86e31488229d871bb9911e0d73635475edd23592879525d72db"
    )
    assert [finding["severity"] for finding in save_feedback_independent["findings"]] == [
        "P2",
        "P3",
    ]
    assert save_feedback_independent["current_head_rereview_established"] is False
    save_feedback_observer = content_editing_save_feedback["check_evidence"][
        "independent_readback"
    ]
    assert save_feedback_observer["observer"] == "grosser-adler"
    assert save_feedback_observer["head"] == (
        content_editing_save_feedback["functional_head"]
    )
    assert save_feedback_observer["worktree_clean"] is True
    assert save_feedback_observer["untracked_present"] is False
    assert (
        "current-head independent rereview settlement"
        in content_editing_save_feedback["does_not_establish"]
    )

    content_editing_recovery_save_hardening = json.loads(
        (
            SCHAUBILD_CONTENT_EDITING_RECOVERY_SAVE_HARDENING_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        content_editing_recovery_save_hardening["schema_version"]
        == "schauwerk-schaubild-content-editing-recovery-save-hardening.v1"
    )
    assert (
        content_editing_recovery_save_hardening["functional_head"]
        == "ae91b379f55a27ba05e6765425729eec8cd8ab3d"
    )
    assert content_editing_recovery_save_hardening["parent_evidence"] == {
        "evidence_digest": content_editing_save_feedback["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_SAVE_FEEDBACK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-save-feedback-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": content_editing_save_feedback["schema_version"],
    }
    assert content_editing_recovery_save_hardening["evidence_digest"] == digest_mapping(
        content_editing_recovery_save_hardening, "evidence_digest"
    )
    assert (
        set(content_editing_recovery_save_hardening["source_bindings"])
        == content_editing_recovery_save_hardening_superseded_files
    )
    for name, expected in content_editing_recovery_save_hardening[
        "source_bindings"
    ].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            focus_default_superseded_files
            | focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert content_editing_recovery_save_hardening["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "combined_render_and_local_draft_failure_exposes_persistence_loss": True,
        "combined_failure_launch_outcome_binds_draft_saved_false": True,
        "layout_reset_clears_stale_target_digest_overrides": True,
        "content_fields_are_inert_while_save_is_in_flight": True,
        "content_fields_are_reenabled_after_save": True,
        "content_dialog_feedback_contract_preserved": True,
        "server_validation_remains_authoritative": True,
        "layout_and_recovery_semantics_preserved": True,
        "structural_edit_scope_unchanged": True,
        "focused_hardening_tests_passed": True,
        "relevant_regressions_passed": True,
        "ruff_passed": True,
        "git_diff_check_passed": True,
        "exact_head_independent_findings_addressed_locally": True,
    }
    hardening_focused = content_editing_recovery_save_hardening["check_evidence"][
        "focused_hardening_tests"
    ]
    assert hardening_focused["job_unit"] == "grabowski-job-8b16a49c2254"
    assert hardening_focused["argv_sha256"] == (
        "d497d73d9aa272647ac05aa2bff523ca46f9ee2c249a7945560e68ddd2f1895b"
    )
    assert hardening_focused["finalization_receipt_sha256"] == (
        "daa181494fcd1ec9fc882a6805a43c2fe4515ba4ab5324b199c2cf44d75cb621"
    )
    assert hardening_focused["passed_count"] == 3
    assert hardening_focused["result"] == "passed"
    hardening_regressions = content_editing_recovery_save_hardening["check_evidence"][
        "relevant_regressions"
    ]
    assert hardening_regressions["job_unit"] == "grabowski-job-626a18625785"
    assert hardening_regressions["argv_sha256"] == (
        "56a11f0dd53d491170156730b4dd92419811e4dd1c22ef951b6655076b97f7cd"
    )
    assert hardening_regressions["finalization_receipt_sha256"] == (
        "7496a344c5428b2c0c72573d296722458ba2354dc1634beff69d4030b19efc62"
    )
    assert hardening_regressions["result"] == "passed"
    hardening_ruff = content_editing_recovery_save_hardening["check_evidence"]["ruff"]
    assert hardening_ruff["job_unit"] == "grabowski-job-03b4f886f2f4"
    assert hardening_ruff["argv_sha256"] == (
        "afba15ce35a0f9747ba46bbf213025cd2ff55e6f6642940ada8ed1cdb4a4db8b"
    )
    assert hardening_ruff["finalization_receipt_sha256"] == (
        "43ce8646b864cb062036b9ab5abe579851060ae28d6fdb7fa6af61bf1635e261"
    )
    assert hardening_ruff["result"] == "passed"
    hardening_diff = content_editing_recovery_save_hardening["check_evidence"][
        "git_diff_check"
    ]
    assert hardening_diff["argv_sha256"] == (
        "88f60d1fe46f92cfd100e440f36ce27980a18144d707a71c2b67193157b583d4"
    )
    assert hardening_diff["result"] == "passed"
    hardening_codex = content_editing_recovery_save_hardening["check_evidence"][
        "independent_codex_finding"
    ]
    assert hardening_codex["source_head"] == (
        "cda2a303824da71128b8885308726ad52df7d5af"
    )
    assert hardening_codex["addressed_by_functional_head"] == (
        content_editing_recovery_save_hardening["functional_head"]
    )
    assert hardening_codex["job_unit"] == "grabowski-job-887b30e2fed3"
    assert hardening_codex["job_finalization_receipt_sha256"] == (
        "13adf47216bccd6b54f5832ecd78f2fdc3e9ebfe5f4a115c2386d26d76a7d624"
    )
    assert hardening_codex["role_receipt_sha256"] == (
        "c27946dcf4be9dcb485b994a1a617c161165a94abf24b52500441fa3a7a52f02"
    )
    assert hardening_codex["finding"]["severity"] == "P2"
    assert hardening_codex["current_head_rereview_established"] is False
    hardening_claude = content_editing_recovery_save_hardening["check_evidence"][
        "independent_claude_findings"
    ]
    assert hardening_claude["source_head"] == (
        "cda2a303824da71128b8885308726ad52df7d5af"
    )
    assert hardening_claude["addressed_by_functional_head"] == (
        content_editing_recovery_save_hardening["functional_head"]
    )
    assert hardening_claude["job_unit"] == "grabowski-job-272917de5165"
    assert hardening_claude["job_finalization_receipt_sha256"] == (
        "c9ba78a20f9ec84e2ccb182c2116e63e1050f47d11ce7f7d4aa14dc3c72855ea"
    )
    assert hardening_claude["role_receipt_sha256"] == (
        "41b7d7578afc3bccf90021dca3e98d01adac8f7ece1266c978efaa731f60cd9f"
    )
    assert [finding["id"] for finding in hardening_claude["findings"]] == ["F1", "F2"]
    assert hardening_claude["current_head_rereview_established"] is False
    hardening_observer = content_editing_recovery_save_hardening["check_evidence"][
        "independent_readback"
    ]
    assert hardening_observer["observer"] == "grosser-adler"
    assert hardening_observer["head"] == (
        content_editing_recovery_save_hardening["functional_head"]
    )
    assert hardening_observer["worktree_clean"] is True
    assert hardening_observer["untracked_present"] is False
    assert (
        "current-head independent rereview settlement"
        in content_editing_recovery_save_hardening["does_not_establish"]
    )

    focus_default = json.loads(
        (SCHAUBILD_FOCUS_DEFAULT_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert focus_default["schema_version"] == "schauwerk-schaubild-focus-default.v1"
    assert focus_default["functional_head"] == "10436f06b8216a8930f5f0c16e2b8c7b8592e2c4"
    assert focus_default["parent_evidence"] == {
        "evidence_digest": content_editing_recovery_save_hardening["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_CONTENT_EDITING_RECOVERY_SAVE_HARDENING_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-content-editing-recovery-save-hardening-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": content_editing_recovery_save_hardening["schema_version"],
    }
    assert focus_default["evidence_digest"] == digest_mapping(
        focus_default, "evidence_digest"
    )
    assert set(focus_default["source_bindings"]) == focus_default_superseded_files
    for name, expected in focus_default["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in (
            focus_default_review_fix_superseded_files
            | single_workspace_exports_superseded_files
        ):
            assert _historical_source_sha256(name) == expected
    assert focus_default["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "focus_mode_default_on_workspace_entry": True,
        "explicit_focus_exit_not_overridden_by_internal_rerender": True,
        "focus_stage_vertical_gutter_removed": True,
        "close_control_remains_visible_overlay": True,
        "hosted_native_toolbar_reserves_close_overlay_width": True,
        "exact_head_relevant_visual_regressions_passed": True,
        "exact_head_visual_readback_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "publication_successor_binding_added": True,
    }
    focus_visual_regressions = focus_default["check_evidence"][
        "relevant_visual_regressions"
    ]
    assert focus_visual_regressions["functional_head"] == focus_default["functional_head"]
    assert focus_visual_regressions["task_id"] == "851799a745ac4a3e95e727ba"
    assert focus_visual_regressions["outcome_receipt_sha256"] == (
        "65260b0ab7ef09a81ee0ac8afa2fc87f103d6296c2841772d35ffa46d251ff90"
    )
    assert focus_visual_regressions["result"] == "passed"
    focus_visual_readback = focus_default["check_evidence"]["visual_readback"]
    assert focus_visual_readback["functional_head"] == focus_default["functional_head"]
    assert focus_visual_readback["task_id"] == "abd527f3698f458c80060221"
    assert focus_visual_readback["screenshot_sha256"] == (
        "877add2d3114a29df62d59c42d78c6d583922a387310ec62f4041a661ddaba58"
    )
    assert focus_visual_readback["observations"] == {
        "vertical_focus_gutter_present": False,
        "close_control_visible_top_right": True,
        "native_toolbar_visible": True,
        "workspace_uses_full_height": True,
    }
    assert focus_visual_readback["result"] == "passed"
    focus_pre_successor = focus_default["check_evidence"]["pre_successor_full_validate"]
    assert focus_pre_successor["functional_head"] == focus_default["functional_head"]
    assert focus_pre_successor["task_id"] == "b5d510f4b2b6450d92200cb7"
    assert focus_pre_successor["passed_count"] == 1653
    assert focus_pre_successor["failed_count"] == 1
    assert focus_pre_successor["failure_class"] == "expected_successor_binding_gate"
    assert (
        "user visual acceptance or aesthetic approval of this revision"
        in focus_default["does_not_establish"]
    )
    assert "independent review or reviewer settlement" in focus_default["does_not_establish"]

    focus_default_review_fix = json.loads(
        (
            SCHAUBILD_FOCUS_DEFAULT_REVIEW_FIX_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        focus_default_review_fix["schema_version"]
        == "schauwerk-schaubild-focus-default-review-fixes.v1"
    )
    assert (
        focus_default_review_fix["functional_head"]
        == "6c693670d050907856e2988e6018420aaa0d3b64"
    )
    assert focus_default_review_fix["parent_evidence"] == {
        "evidence_digest": focus_default["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_FOCUS_DEFAULT_EVIDENCE / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-focus-default-20261004/acceptance-receipt.json"
        ),
        "schema_version": focus_default["schema_version"],
    }
    assert focus_default_review_fix["evidence_digest"] == digest_mapping(
        focus_default_review_fix, "evidence_digest"
    )
    assert (
        set(focus_default_review_fix["source_bindings"])
        == focus_default_review_fix_superseded_files
    )
    for name, expected in focus_default_review_fix["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in single_workspace_exports_superseded_files:
            if name in _edge_budget_source_successor_proof()["source_bindings"]:
                # Historical acceptance stays immutable; bind current test bytes
                # through the technical successor's exact predecessor SHA.
                expected = _current_source_digest(name, expected)
            assert _historical_source_sha256(name) == expected
    assert focus_default_review_fix["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "current_pr_p2_findings_reproduced_and_addressed": True,
        "canonical_embedded_native_toolbar_reserves_close_overlay_width": True,
        "legacy_focus_toolbar_kept_clear_without_top_height_gutter": True,
        "legacy_focus_hides_redundant_host_font_controls": True,
        "post_product_change_is_test_contract_only": True,
        "relevant_visual_regressions_passed": True,
        "native_canonical_browser_readback_passed": True,
        "legacy_browser_readback_passed": True,
        "exact_head_full_validate_failed_only_on_successor_binding_gate": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    review_findings = focus_default_review_fix["check_evidence"]["github_review_findings"]
    assert review_findings["pull_request"] == 201
    assert review_findings["review_id"] == 5405057099
    assert review_findings["source_head"] == "10436f06b8216a8930f5f0c16e2b8c7b8592e2c4"
    assert review_findings["addressed_by_product_fix_head"] == (
        focus_default_review_fix["product_fix_head"]
    )
    assert [finding["comment_id"] for finding in review_findings["findings"]] == [
        4176769631,
        4176769635,
    ]
    assert review_findings["current_head_rereview_established"] is False
    native_readback = focus_default_review_fix["check_evidence"][
        "native_canonical_browser_readback"
    ]
    assert native_readback["task_id"] == "e2289e8c5fe1410e93191a45"
    assert native_readback["result"] == "passed"
    assert native_readback["metrics"]["toolbar_padding_right_px"] == 58.0
    assert native_readback["metrics"]["controls_right_px"] <= (
        native_readback["metrics"]["toolbar_right_px"] - 50.0
    )
    legacy_readback = focus_default_review_fix["check_evidence"][
        "legacy_browser_readback"
    ]
    assert legacy_readback["task_id"] == "9b5ecba41cfb4dcdb9acf9d6"
    assert legacy_readback["result"] == "passed"
    assert legacy_readback["metrics"]["editor_frame_top_px"] == 0.0
    assert legacy_readback["metrics"]["editor_frame_right_px"] < (
        legacy_readback["metrics"]["close_left_px"]
    )
    assert legacy_readback["metrics"]["host_font_controls_display"] == "none"
    pre_successor = focus_default_review_fix["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert pre_successor["functional_head"] == focus_default_review_fix["functional_head"]
    assert pre_successor["task_id"] == "cff48fcadcee41efb95f5466"
    assert pre_successor["passed_count"] == 1653
    assert pre_successor["failed_count"] == 1
    assert pre_successor["failure_class"] == "expected_successor_binding_gate"
    assert (
        "current-head GitHub reviewer settlement after the two recorded P2 findings"
        in focus_default_review_fix["does_not_establish"]
    )
    assert (
        "independent review of the review-fix revision"
        in focus_default_review_fix["does_not_establish"]
    )

    single_workspace_exports = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_EXPORTS_EVIDENCE / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_exports["schema_version"]
        == "schauwerk-schaubild-single-workspace-exports.v1"
    )
    assert (
        single_workspace_exports["functional_head"]
        == "896f34348da2e15489b0155d12661bdfe01c0b5e"
    )
    assert single_workspace_exports["parent_evidence"] == {
        "evidence_digest": focus_default_review_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_FOCUS_DEFAULT_REVIEW_FIX_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-focus-default-review-fixes-20261004/acceptance-receipt.json"
        ),
        "schema_version": focus_default_review_fix["schema_version"],
    }
    assert single_workspace_exports["evidence_digest"] == digest_mapping(
        single_workspace_exports, "evidence_digest"
    )
    assert (
        set(single_workspace_exports["source_bindings"])
        == single_workspace_exports_superseded_files
    )
    for name, expected in single_workspace_exports["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in single_workspace_review_fix_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert single_workspace_exports["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "compact_workspace_removed": True,
        "single_full_height_workspace_only": True,
        "exports_available_in_full_workspace": True,
        "close_control_is_separate_top_right_overlay": True,
        "native_export_dock_clears_bottom_status_bar": True,
        "exact_head_focused_visual_regressions_passed": True,
        "exact_head_native_browser_readback_passed": True,
        "exact_head_full_validate_failed_only_on_successor_binding_gate": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    single_workspace_focused = single_workspace_exports["check_evidence"][
        "focused_visual_regressions"
    ]
    assert single_workspace_focused["functional_head"] == (
        single_workspace_exports["functional_head"]
    )
    assert single_workspace_focused["job_id"] == "26cbea2a092a"
    assert single_workspace_focused["passed_count"] == 128
    assert single_workspace_focused["result"] == "passed"
    single_workspace_readback = single_workspace_exports["check_evidence"][
        "native_browser_readback"
    ]
    assert single_workspace_readback["functional_head"] == (
        single_workspace_exports["functional_head"]
    )
    assert single_workspace_readback["job_id"] == "05fb9c0187ff"
    assert single_workspace_readback["screenshot_sha256"] == (
        "b7b0f2ee18730eb3d4f638b6d652f4e25d82905be24f9ab3d37f4338243d6a71"
    )
    assert single_workspace_readback["metrics"]["frame"] == {
        "x": 0,
        "y": 0,
        "width": 1366,
        "height": 1024,
        "right": 1366,
        "bottom": 1024,
    }
    assert single_workspace_readback["metrics"]["export_dock"]["bottom"] == 980
    assert single_workspace_readback["metrics"]["bottom_status_clearance_px"] == 44
    assert single_workspace_readback["metrics"]["visible_host_controls"] == [
        "Inhalt",
        "Quelle",
        "SVG",
    ]
    assert single_workspace_readback["result"] == "passed"
    single_workspace_pre_successor = single_workspace_exports["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert single_workspace_pre_successor["passed_count"] == 1653
    assert single_workspace_pre_successor["failed_count"] == 1
    assert (
        single_workspace_pre_successor["failure_class"]
        == "expected_successor_binding_gate"
    )
    single_workspace_observer = single_workspace_exports["check_evidence"][
        "independent_observer_readback"
    ]
    assert single_workspace_observer["observer"] == "grosser-adler"
    assert single_workspace_observer["functional_head"] == (
        single_workspace_exports["functional_head"]
    )
    assert single_workspace_observer["worktree_clean"] is True
    assert single_workspace_observer["untracked_present"] is False
    assert single_workspace_observer["finding_count"] == 0
    assert single_workspace_observer["result"] == "passed"
    single_workspace_diff = single_workspace_exports["check_evidence"]["git_diff_check"]
    assert single_workspace_diff["diff_sha256"] == (
        "f19ad1210e3495bc0f0302f216613454268abf6efcf41824aff1f0c2dc6fe010"
    )
    assert single_workspace_diff["result"] == "passed"
    assert (
        "independent review or reviewer settlement"
        in single_workspace_exports["does_not_establish"]
    )

    single_workspace_review_fix = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_REVIEW_FIX_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_review_fix["schema_version"]
        == "schauwerk-schaubild-single-workspace-review-fixes.v1"
    )
    assert (
        single_workspace_review_fix["functional_head"]
        == "81ae81e2b196b605aa07dbf81329147f449008da"
    )
    assert single_workspace_review_fix["parent_evidence"] == {
        "evidence_digest": single_workspace_exports["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_EXPORTS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-exports-20261004/acceptance-receipt.json"
        ),
        "schema_version": single_workspace_exports["schema_version"],
    }
    assert single_workspace_review_fix["evidence_digest"] == digest_mapping(
        single_workspace_review_fix, "evidence_digest"
    )
    assert (
        set(single_workspace_review_fix["source_bindings"])
        == single_workspace_review_fix_superseded_files
    )
    for name, expected in single_workspace_review_fix["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in single_workspace_mobile_status_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert single_workspace_review_fix["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "advisory_review_findings_reproduced_and_addressed": True,
        "legacy_close_overlay_clears_embedded_editor": True,
        "legacy_export_dock_clears_embedded_editor": True,
        "legacy_redundant_host_edit_controls_hidden": True,
        "workspace_status_visible_in_legacy_mode": True,
        "workspace_status_visible_in_native_mode": True,
        "native_full_height_workspace_preserved": True,
        "exact_head_focused_regressions_passed": True,
        "exact_head_legacy_browser_readback_passed": True,
        "exact_head_native_browser_readback_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    review_fix_findings = single_workspace_review_fix["check_evidence"][
        "advisory_review_findings"
    ]
    assert review_fix_findings["source_head"] == (
        "e568c49117dba012ea12116517c2d252c2ce941d"
    )
    assert review_fix_findings["addressed_by_functional_head"] == (
        single_workspace_review_fix["functional_head"]
    )
    assert review_fix_findings["structured_decision_review_valid"] is False
    assert [finding["id"] for finding in review_fix_findings["findings"]] == [
        "F1",
        "F2",
    ]
    focused = single_workspace_review_fix["check_evidence"]["focused_regressions"]
    assert focused["job_id"] == "922084aab5b3"
    assert focused["passed_count"] == 128
    assert focused["result"] == "passed"
    legacy = single_workspace_review_fix["check_evidence"]["legacy_browser_readback"]
    assert legacy["job_id"] == "2bc59770ed54"
    assert legacy["screenshot_sha256"] == (
        "323a1051018e50377f017b0793ba22b35a995aac6873e18dc003102a893d9797"
    )
    assert legacy["metrics"]["no_close_overlap"] is True
    assert legacy["metrics"]["no_dock_overlap"] is True
    assert legacy["metrics"]["status_visible"] is True
    assert legacy["metrics"]["visible_host_controls"] == ["Projekt", "PNG", "SVG"]
    assert legacy["result"] == "passed"
    native = single_workspace_review_fix["check_evidence"]["native_browser_readback"]
    assert native["job_id"] == "fc98033a9693"
    assert native["screenshot_sha256"] == (
        "c3ff0aa51429cca4a2c285199170466d71f1067074a53f709341ac4b62cdf79c"
    )
    assert native["metrics"]["frame"] == {
        "x": 0,
        "y": 0,
        "width": 1366,
        "height": 1024,
        "right": 1366,
        "bottom": 1024,
    }
    assert native["metrics"]["status_visible"] is True
    assert native["result"] == "passed"
    pre_successor = single_workspace_review_fix["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert pre_successor["passed_count"] == 1653
    assert pre_successor["failed_count"] == 1
    assert pre_successor["failure_class"] == "expected_successor_binding_gate"
    review_fix_diff = single_workspace_review_fix["check_evidence"]["git_diff_check"]
    assert review_fix_diff["diff_sha256"] == (
        "5e20f112b880cd37f13fa2dadbaf3b288ce9111b3ff0b5159098113016497415"
    )
    assert review_fix_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer settlement on the review-fix revision"
        in single_workspace_review_fix["does_not_establish"]
    )

    single_workspace_mobile_status = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_MOBILE_STATUS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_mobile_status["schema_version"]
        == "schauwerk-schaubild-single-workspace-mobile-status.v1"
    )
    assert (
        single_workspace_mobile_status["functional_head"]
        == "adc16745e90d9b0b90d96080cbf059f672092794"
    )
    assert single_workspace_mobile_status["parent_evidence"] == {
        "evidence_digest": single_workspace_review_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_REVIEW_FIX_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-review-fixes-20261004/acceptance-receipt.json"
        ),
        "schema_version": single_workspace_review_fix["schema_version"],
    }
    assert single_workspace_mobile_status["evidence_digest"] == digest_mapping(
        single_workspace_mobile_status, "evidence_digest"
    )
    assert (
        set(single_workspace_mobile_status["source_bindings"])
        == single_workspace_mobile_status_superseded_files
    )
    for name, expected in single_workspace_mobile_status["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in single_workspace_wrapped_dock_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert single_workspace_mobile_status["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "current_head_p2_reproduced_and_addressed": True,
        "decision_bound_review_finding_reproduced_and_addressed": True,
        "mobile_status_clears_full_width_dock_native": True,
        "mobile_status_clears_full_width_dock_legacy": True,
        "native_full_height_workspace_preserved": True,
        "legacy_close_and_dock_clearances_preserved": True,
        "exact_head_focused_regressions_passed": True,
        "exact_head_mobile_native_browser_readback_passed": True,
        "exact_head_mobile_legacy_browser_readback_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    mobile_findings = single_workspace_mobile_status["check_evidence"][
        "review_findings"
    ]
    assert mobile_findings["source_head"] == (
        "d6af3079cc393bc2e723b3eb06593dde6f9935f4"
    )
    assert mobile_findings["github_codex"]["comment_id"] == 4178041831
    assert mobile_findings["github_codex"]["severity"] == "P2"
    assert mobile_findings["decision_bound_grok"]["job_id"] == "6070e07c4fe9"
    assert mobile_findings["decision_bound_grok"]["verdict"] == "NEEDS_CHANGE"
    assert mobile_findings["decision_bound_grok"]["finding_id"] == "F1"
    assert mobile_findings["addressed_by_functional_head"] == (
        single_workspace_mobile_status["functional_head"]
    )
    mobile_focused = single_workspace_mobile_status["check_evidence"][
        "focused_regressions"
    ]
    assert mobile_focused["job_id"] == "e164df021296"
    assert mobile_focused["passed_count"] == 128
    assert mobile_focused["result"] == "passed"
    mobile_legacy = single_workspace_mobile_status["check_evidence"][
        "mobile_legacy_browser_readback"
    ]
    assert mobile_legacy["job_id"] == "c32ad1e889b1"
    assert mobile_legacy["viewport"] == {"width": 760, "height": 900}
    assert mobile_legacy["metrics"]["status_clears_dock"] is True
    assert mobile_legacy["metrics"]["frame_clears_dock"] is True
    assert mobile_legacy["metrics"]["frame_clears_close"] is True
    assert mobile_legacy["metrics"]["visible_host_controls"] == [
        "Projekt",
        "PNG",
        "SVG",
    ]
    assert mobile_legacy["screenshot_sha256"] == (
        "fb6f144cb25f09739dc20e6eece61cef86effb3e137a1b1a156fb854276529ed"
    )
    assert mobile_legacy["result"] == "passed"
    mobile_native = single_workspace_mobile_status["check_evidence"][
        "mobile_native_browser_readback"
    ]
    assert mobile_native["job_id"] == "e59161b84632"
    assert mobile_native["viewport"] == {"width": 760, "height": 900}
    assert mobile_native["metrics"]["frame"] == {
        "x": 0,
        "y": 0,
        "width": 760,
        "height": 900,
        "right": 760,
        "bottom": 900,
    }
    assert mobile_native["metrics"]["status_clears_dock"] is True
    assert mobile_native["metrics"]["visible_host_controls"] == [
        "Inhalt",
        "Quelle",
        "SVG",
    ]
    assert mobile_native["screenshot_sha256"] == (
        "00aa39eb455ed8e03ab84b1adc19a43fa503f20f86d72afcaad5ac6a4740fb77"
    )
    assert mobile_native["result"] == "passed"
    mobile_pre_successor = single_workspace_mobile_status["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert mobile_pre_successor["passed_count"] == 1653
    assert mobile_pre_successor["failed_count"] == 1
    assert (
        mobile_pre_successor["failure_class"]
        == "expected_successor_binding_gate"
    )
    mobile_observer = single_workspace_mobile_status["check_evidence"][
        "independent_observer_readback"
    ]
    assert mobile_observer["observer"] == "grosser-adler"
    assert mobile_observer["functional_head"] == (
        single_workspace_mobile_status["functional_head"]
    )
    assert mobile_observer["finding_count"] == 0
    assert mobile_observer["projection_complete"] is True
    assert mobile_observer["result"] == "passed"
    mobile_diff = single_workspace_mobile_status["check_evidence"]["git_diff_check"]
    assert mobile_diff["diff_sha256"] == (
        "cb4d60299e491b380d73a00098ed8415ce92bf9ed9c0133a300a7773332f9469"
    )
    assert mobile_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer PASS on the mobile-status successor revision"
        in single_workspace_mobile_status["does_not_establish"]
    )

    single_workspace_wrapped_dock = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_WRAPPED_DOCK_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_wrapped_dock["schema_version"]
        == "schauwerk-schaubild-single-workspace-wrapped-dock.v1"
    )
    assert (
        single_workspace_wrapped_dock["functional_head"]
        == "0fbd1e5373fd79c388b28756001de2c16b76b7a3"
    )
    assert single_workspace_wrapped_dock["parent_evidence"] == {
        "evidence_digest": single_workspace_mobile_status["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_MOBILE_STATUS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-mobile-status-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_mobile_status["schema_version"],
    }
    assert single_workspace_wrapped_dock["evidence_digest"] == digest_mapping(
        single_workspace_wrapped_dock, "evidence_digest"
    )
    assert (
        set(single_workspace_wrapped_dock["source_bindings"])
        == single_workspace_wrapped_dock_superseded_files
    )
    for name, expected in single_workspace_wrapped_dock["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        if name not in single_workspace_dark_status_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert single_workspace_wrapped_dock["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "current_head_review_threads_reproduced_and_addressed": True,
        "wrapped_download_state_reproduced_at_320px": True,
        "runtime_dock_height_tracks_actual_layout": True,
        "mobile_status_clears_wrapped_dock_native": True,
        "mobile_status_clears_wrapped_dock_legacy": True,
        "legacy_editor_reserves_wrapped_dock_height": True,
        "native_full_height_workspace_preserved": True,
        "exact_head_focused_regressions_passed": True,
        "exact_head_browser_readbacks_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    wrapped_findings = single_workspace_wrapped_dock["check_evidence"]["review_findings"]
    assert wrapped_findings["source_head"] == (
        "4d49b1c925d00a7edccc0804bd9636c0af1be4b0"
    )
    assert [
        finding["comment_id"] for finding in wrapped_findings["github_codex"]
    ] == [4178041831, 4178200305]
    wrapped_reproduction = wrapped_findings["pre_fix_reproduction"]
    assert wrapped_reproduction["job_id"] == "ddc5a6b6c740"
    assert wrapped_reproduction["viewport"] == {"width": 320, "height": 740}
    assert wrapped_reproduction["dock_height_px"] == 102
    assert wrapped_reproduction["status_dock_overlap_px"] == 28
    assert wrapped_reproduction["result"] == "reproduced"
    assert wrapped_findings["addressed_by_functional_head"] == (
        single_workspace_wrapped_dock["functional_head"]
    )

    wrapped_focused = single_workspace_wrapped_dock["check_evidence"][
        "focused_regressions"
    ]
    assert wrapped_focused["functional_head"] == (
        single_workspace_wrapped_dock["functional_head"]
    )
    assert wrapped_focused["job_id"] == "dbabb954d081"
    assert wrapped_focused["passed_count"] == 130
    assert wrapped_focused["result"] == "passed"

    wrapped_browser = single_workspace_wrapped_dock["check_evidence"][
        "browser_readbacks"
    ]
    assert wrapped_browser["job_id"] == "f90025a3a24f"
    assert wrapped_browser["result"] == "passed"
    for state in ("native_320", "native_760", "legacy_320", "legacy_760"):
        assert wrapped_browser["states"][state]["status_clears_dock"] is True
        assert wrapped_browser["states"][state]["status_dock_overlap_px"] == 0
    assert wrapped_browser["states"]["native_320"]["dock"]["height"] == 102
    assert wrapped_browser["states"]["native_320"]["dock_height_css"] == "102px"
    assert wrapped_browser["states"]["native_320"]["download_label"] == "Quelle speichern"
    assert wrapped_browser["states"]["legacy_320"]["dock"]["height"] == 101
    assert wrapped_browser["states"]["legacy_320"]["dock_height_css"] == "101px"
    assert wrapped_browser["states"]["legacy_320"]["download_label"] == "Projekt speichern"
    assert wrapped_browser["states"]["legacy_320"]["frame_clears_dock"] is True
    assert wrapped_browser["states"]["legacy_320"]["frame_clears_close"] is True
    assert wrapped_browser["states"]["legacy_760"]["frame_clears_dock"] is True
    assert wrapped_browser["states"]["legacy_760"]["frame_clears_close"] is True

    wrapped_pre_successor = single_workspace_wrapped_dock["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert wrapped_pre_successor["job_id"] == "6ac8e7353627"
    assert wrapped_pre_successor["passed_count"] == 1655
    assert wrapped_pre_successor["failed_count"] == 1
    assert (
        wrapped_pre_successor["failure_class"]
        == "expected_successor_binding_gate"
    )
    wrapped_observer = single_workspace_wrapped_dock["check_evidence"][
        "independent_observer_readback"
    ]
    assert wrapped_observer["observer"] == "grosser-adler"
    assert wrapped_observer["functional_head"] == (
        single_workspace_wrapped_dock["functional_head"]
    )
    assert wrapped_observer["worktree_clean"] is True
    assert wrapped_observer["untracked_present"] is False
    assert wrapped_observer["finding_count"] == 0
    assert wrapped_observer["projection_complete"] is True
    assert wrapped_observer["result"] == "passed"
    wrapped_diff = single_workspace_wrapped_dock["check_evidence"]["git_diff_check"]
    assert wrapped_diff["base_sha"] == "4d49b1c925d00a7edccc0804bd9636c0af1be4b0"
    assert wrapped_diff["head_sha"] == (
        single_workspace_wrapped_dock["functional_head"]
    )
    assert wrapped_diff["diff_sha256"] == (
        "70b101cd60a76cf619b4345945cfa5b9f9e5415724808b8bfd3d007d0f962af8"
    )
    assert wrapped_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer PASS on the later successor-evidence head"
        in single_workspace_wrapped_dock["does_not_establish"]
    )

    single_workspace_dark_status = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_DARK_STATUS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_dark_status["schema_version"]
        == "schauwerk-schaubild-single-workspace-dark-status.v1"
    )
    assert (
        single_workspace_dark_status["functional_head"]
        == "1cefe05c2c46af180b024cb32bf2cccef10d7397"
    )
    assert single_workspace_dark_status["parent_evidence"] == {
        "evidence_digest": single_workspace_wrapped_dock["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_WRAPPED_DOCK_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-wrapped-dock-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_wrapped_dock["schema_version"],
    }
    assert single_workspace_dark_status["evidence_digest"] == digest_mapping(
        single_workspace_dark_status, "evidence_digest"
    )
    assert (
        set(single_workspace_dark_status["source_bindings"])
        == single_workspace_dark_status_superseded_files
    )
    for name, expected in single_workspace_dark_status["source_bindings"].items():
        if name in single_workspace_max_canvas_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert single_workspace_dark_status["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "current_head_dark_mode_p2_reproduced_and_addressed": True,
        "mobile_dark_status_uses_dark_surface_native": True,
        "mobile_dark_status_uses_dark_surface_legacy": True,
        "mobile_dark_status_uses_high_contrast_text_native": True,
        "mobile_dark_status_uses_high_contrast_text_legacy": True,
        "wrapped_dock_clearance_preserved_native": True,
        "wrapped_dock_clearance_preserved_legacy": True,
        "legacy_editor_clearances_preserved": True,
        "exact_head_focused_regressions_passed": True,
        "exact_head_dark_browser_readbacks_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    dark_finding = single_workspace_dark_status["check_evidence"]["review_finding"]
    assert dark_finding["source_head"] == "01e425933d1fd3c93d7651f23fda9ec16c4592ab"
    assert dark_finding["thread_id"] == "PRRT_kwDOTGqvHc6o1H7r"
    assert dark_finding["comment_id"] == 4178743939
    assert dark_finding["pre_fix_reproduction"]["computed_status"] == {
        "background": "rgba(255, 255, 255, 0.9)",
        "color": "rgb(162, 166, 181)",
        "border_color": "rgb(44, 47, 59)",
    }
    assert dark_finding["addressed_by_functional_head"] == (
        single_workspace_dark_status["functional_head"]
    )
    dark_focused = single_workspace_dark_status["check_evidence"][
        "focused_regressions"
    ]
    assert dark_focused["job_id"] == "84604d065ec0"
    assert dark_focused["passed_count"] == 130
    assert dark_focused["result"] == "passed"
    for key, job_id in (
        ("dark_native_browser_readback", "a14cd91ea742"),
        ("dark_legacy_browser_readback", "ec9a4f77a3d7"),
    ):
        readback = single_workspace_dark_status["check_evidence"][key]
        assert readback["job_id"] == job_id
        assert readback["computed_status"] == {
            "background": "rgba(24, 26, 36, 0.92)",
            "color": "rgb(240, 241, 247)",
            "border_color": "rgb(58, 62, 75)",
        }
        assert readback["status_dock_gap_px"] == 8
        assert readback["status_dock_overlap_px"] == 0
        assert readback["result"] == "passed"
    dark_legacy = single_workspace_dark_status["check_evidence"][
        "dark_legacy_browser_readback"
    ]
    assert dark_legacy["frame_dock_gap_px"] == 8
    assert dark_legacy["frame_close_gap_px"] == 8
    dark_pre_successor = single_workspace_dark_status["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert dark_pre_successor["job_id"] == "abfbbd741027"
    assert dark_pre_successor["passed_count"] == 1655
    assert dark_pre_successor["failed_count"] == 1
    assert (
        dark_pre_successor["failure_class"]
        == "expected_successor_binding_gate"
    )
    dark_observer = single_workspace_dark_status["check_evidence"][
        "independent_observer_readback"
    ]
    assert dark_observer["observer"] == "grosser-adler"
    assert dark_observer["functional_head"] == (
        single_workspace_dark_status["functional_head"]
    )
    assert dark_observer["worktree_clean"] is True
    assert dark_observer["untracked_present"] is False
    assert dark_observer["finding_count"] == 0
    assert dark_observer["projection_complete"] is True
    dark_diff = single_workspace_dark_status["check_evidence"]["git_diff_check"]
    assert dark_diff["base_sha"] == "01e425933d1fd3c93d7651f23fda9ec16c4592ab"
    assert dark_diff["head_sha"] == single_workspace_dark_status["functional_head"]
    assert dark_diff["diff_sha256"] == (
        "8f1a759281f778770ff89339adcb13349cf7a5d5fa60b9299ac94fd073405f12"
    )
    assert dark_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer PASS on the later successor-evidence head"
        in single_workspace_dark_status["does_not_establish"]
    )

    single_workspace_max_canvas = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_MAX_CANVAS_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_max_canvas["schema_version"]
        == "schauwerk-schaubild-single-workspace-max-canvas.v1"
    )
    assert (
        single_workspace_max_canvas["functional_head"]
        == "eea29caf4f212125e734894a479d612fe9e9ef42"
    )
    assert single_workspace_max_canvas["parent_evidence"] == {
        "evidence_digest": single_workspace_dark_status["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_DARK_STATUS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-dark-status-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_dark_status["schema_version"],
    }
    assert single_workspace_max_canvas["evidence_digest"] == digest_mapping(
        single_workspace_max_canvas, "evidence_digest"
    )
    assert (
        set(single_workspace_max_canvas["source_bindings"])
        == single_workspace_max_canvas_superseded_files
    )
    for name, expected in single_workspace_max_canvas["source_bindings"].items():
        if name in (
            single_workspace_fit_clearance_superseded_files
            | single_workspace_review_closure_superseded_files
            | single_workspace_review_hardening_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert single_workspace_max_canvas["checks"]["single_workspace_only_after_open"] is True
    assert (
        single_workspace_max_canvas["checks"]["export_popover_closes_after_export_action"]
        is True
    )
    assert (
        single_workspace_max_canvas["checks"]["engine_specific_export_capabilities_preserved"]
        is True
    )
    max_focused = single_workspace_max_canvas["check_evidence"]["focused_regressions"]
    assert max_focused["job_id"] == "04d5eaa80cdb4e7585dfc800"
    assert max_focused["passed_count"] == 32
    assert max_focused["result"] == "passed"
    max_smoke = single_workspace_max_canvas["check_evidence"]["browser_smoke"]
    assert max_smoke["job_id"] == "cbb7f605fc3f4e0d9bca42d9"
    assert max_smoke["passed_count"] == 7
    assert max_smoke["result"] == "passed"
    max_visual = single_workspace_max_canvas["check_evidence"]["visual_readback"]
    assert max_visual["job_id"] == "5f176639c0064efda87292ca"
    assert max_visual["result"] == "passed"
    for state in (
        "native_desktop_light",
        "native_mobile_dark",
        "legacy_desktop_light",
        "legacy_mobile_dark",
    ):
        assert max_visual["states"][state]["export_menu_open_after_action"] is False
        assert max_visual["states"][state]["download_visible_after_action"] is True
        assert max_visual["states"][state]["result"] == "passed"
    max_pre = single_workspace_max_canvas["check_evidence"]["pre_successor_full_validate"]
    assert max_pre["job_id"] == "41156c29cdd5425581d5ba3a"
    assert max_pre["passed_count"] == 1658
    assert max_pre["failed_count"] == 1
    assert max_pre["failure_class"] == "expected_successor_binding_gate"
    max_observer = single_workspace_max_canvas["check_evidence"][
        "independent_observer_readback"
    ]
    assert max_observer["observer"] == "grosser-adler"
    assert max_observer["functional_head"] == single_workspace_max_canvas["functional_head"]
    assert max_observer["worktree_clean"] is True
    assert max_observer["untracked_present"] is False
    assert max_observer["finding_count"] == 0
    assert max_observer["result"] == "passed"
    assert single_workspace_max_canvas["check_evidence"]["git_diff_check"] == {
        "base_sha": "8ec2042d565008a171d46b84415065904748e29b",
        "head_sha": "eea29caf4f212125e734894a479d612fe9e9ef42",
        "diff_sha256": "67abebb2c17a6ccd3e73dbbe4da373737f86a6000d83b332be106df5b11690d1",
        "diff_bytes": 71784,
        "result": "passed",
    }

    single_workspace_fit_clearance = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_FIT_CLEARANCE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert (
        single_workspace_fit_clearance["schema_version"]
        == "schauwerk-schaubild-single-workspace-fit-clearance.v1"
    )
    assert (
        single_workspace_fit_clearance["functional_head"]
        == "fc0e1844efa945adccdc1e0a92296c44a778bd8b"
    )
    assert single_workspace_fit_clearance["parent_evidence"] == {
        "evidence_digest": single_workspace_max_canvas["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_MAX_CANVAS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-max-canvas-20261005/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_max_canvas["schema_version"],
    }
    assert single_workspace_fit_clearance["evidence_digest"] == digest_mapping(
        single_workspace_fit_clearance, "evidence_digest"
    )
    assert (
        set(single_workspace_fit_clearance["source_bindings"])
        == single_workspace_fit_clearance_superseded_files
    )
    for name, expected in single_workspace_fit_clearance["source_bindings"].items():
        if name in (
            single_workspace_review_closure_superseded_files
            | single_workspace_review_hardening_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    fit_finding = single_workspace_fit_clearance["check_evidence"]["review_finding"]
    assert fit_finding["thread_id"] == "PRRT_kwDOTGqvHc6o8b6l"
    assert fit_finding["comment_id"] == 4181740632
    fit_contract = single_workspace_fit_clearance["check_evidence"]["fit_contract"]
    assert fit_contract["standalone_padding_px"] == 48
    assert fit_contract["embedded_padding_px"] == {
        "top": 60,
        "right": 48,
        "bottom": 104,
        "left": 48,
    }
    fit_focused = single_workspace_fit_clearance["check_evidence"][
        "exact_head_focused_regressions"
    ]
    assert fit_focused["job_id"] == "3f1962c08238436abf2a98f2"
    assert fit_focused["passed_count"] == 30
    assert fit_focused["result"] == "passed"
    fit_smoke = single_workspace_fit_clearance["check_evidence"][
        "exact_head_browser_smoke"
    ]
    assert fit_smoke["job_id"] == "b66b2fa8ad2c4633979458da"
    assert fit_smoke["passed_count"] == 7
    fit_visual = single_workspace_fit_clearance["check_evidence"]["visual_readback"]
    for state in ("native_desktop_light", "native_mobile_dark"):
        assert fit_visual["states"][state]["host_clearance_px"] > 8
        assert fit_visual["states"][state]["native_toolbar_clearance_px"] > 6
    fit_tablet = single_workspace_fit_clearance["check_evidence"][
        "tablet_visual_readback"
    ]
    assert fit_tablet["viewport"] == {"width": 1024, "height": 768}
    assert fit_tablet["host_clearance_px"] > 8
    assert fit_tablet["native_toolbar_clearance_px"] > 6
    fit_pre = single_workspace_fit_clearance["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert fit_pre["passed_count"] == 1658
    assert fit_pre["failed_count"] == 1
    assert fit_pre["failure_class"] == "expected_successor_binding_gate"
    assert single_workspace_fit_clearance["check_evidence"]["git_diff_check"] == {
        "base_sha": "1e1be1742147a5dbb72dc82ed3c3fe75a2258844",
        "head_sha": "fc0e1844efa945adccdc1e0a92296c44a778bd8b",
        "diff_sha256": "4d8262a605f32cd7d7b1209dd946b983e5b7b3cd5078011fb8bf9832b13904f7",
        "diff_bytes": 8188,
        "result": "passed",
    }

    review_closure = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_REVIEW_CLOSURE_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert review_closure["schema_version"] == (
        "schauwerk-schaubild-single-workspace-review-closure.v1"
    )
    assert (
        review_closure["functional_head"]
        == "8fe4d77638e66178a58e7503f3db8b716557efd1"
    )
    assert review_closure["parent_evidence"] == {
        "evidence_digest": single_workspace_fit_clearance["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_FIT_CLEARANCE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-fit-clearance-20261005/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_fit_clearance["schema_version"],
    }
    assert review_closure["evidence_digest"] == digest_mapping(
        review_closure, "evidence_digest"
    )
    assert (
        set(review_closure["source_bindings"])
        == single_workspace_review_closure_superseded_files
    )
    for name, expected in review_closure["source_bindings"].items():
        if name in (
            single_workspace_review_hardening_superseded_files
            | single_workspace_mobile_320_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(review_closure["checks"].values())
    review_evidence = review_closure["check_evidence"]
    pre_validate = review_evidence["pre_successor_full_validate"]
    assert pre_validate["functional_head"] == review_closure["functional_head"]
    assert pre_validate["task_id"] == "b93f619d6783470fa502dc60"
    assert pre_validate["passed_count"] == 1662
    assert pre_validate["failed_count"] == 1
    assert pre_validate["failure_class"] == "expected_successor_binding_gate"
    browser = review_evidence["browser_smoke"]
    assert browser["functional_head"] == review_closure["functional_head"]
    assert browser["task_id"] == "78b2146cf6374642b8601961"
    assert browser["passed_count"] == 13
    assert browser["failed_count"] == 0
    assert browser["result"] == "passed"
    visual = review_evidence["visual_readback"]
    readback_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_REVIEW_CLOSURE_EVIDENCE
        / "visual-readback.json"
    ).read_bytes()
    assert visual["readback_json_sha256"] == hashlib.sha256(readback_bytes).hexdigest()
    readback = json.loads(readback_bytes)
    assert readback["head"] == review_closure["functional_head"]
    assert len(readback["cases"]) == 6
    for case in ("process-status-mobile-dark", "process-status-431-dark"):
        process = readback["cases"][case]["processStatus"]
        assert process["text"] == "Ziel für die neue Verbindung auswählen"
        assert process["whiteSpace"] == "normal"
        assert process["textOverflow"] == "clip"
        assert process["scrollWidth"] <= process["clientWidth"] + 1
        assert process["scrollHeight"] <= process["clientHeight"] + 1
    drawio = readback["cases"]["drawio-export-mobile-dark"]
    assert drawio["exportClosed"] is True
    assert drawio["gap"] >= 6
    assert drawio["popover"]["x"] >= 0
    assert drawio["button"]["x"] >= 0
    for case in ("native-desktop-light", "native-tablet-light", "native-mobile-dark"):
        measured = readback["cases"][case]
        assert measured["hostClearance"] >= 8
        assert measured["nativeClearance"] >= 6
        assert measured["stage"]["width"] == measured["viewport"]["width"]
        assert measured["stage"]["height"] == measured["viewport"]["height"]
    for case in readback["cases"].values():
        assert len(case["screenshot_sha256"]) == 64
    assert visual["result"] == "passed"
    assert review_evidence["git_diff_check"]["result"] == "passed"

    review_self = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_REVIEW_CLOSURE_EVIDENCE
            / "grabowski-self-review.json"
        ).read_text(encoding="utf-8")
    )
    assert review_self["functional_head"] == review_closure["functional_head"]
    assert len(review_self["passes"]) == 5
    assert review_self["visual_readback_json_sha256"] == visual["readback_json_sha256"]

    review_hardening = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert review_hardening["schema_version"] == (
        "schauwerk-schaubild-single-workspace-review-hardening.v1"
    )
    assert review_hardening["functional_head"] == (
        "0f4384223dde8d8bf5cacc1875a8fbde5f93ce70"
    )
    assert review_hardening["parent_evidence"] == {
        "evidence_digest": review_closure["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_REVIEW_CLOSURE_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-review-closure-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": review_closure["schema_version"],
    }
    assert review_hardening["evidence_digest"] == digest_mapping(
        review_hardening, "evidence_digest"
    )
    assert set(review_hardening["source_bindings"]) == (
        single_workspace_review_hardening_superseded_files
    )
    for name, expected in review_hardening["source_bindings"].items():
        if name in (
            single_workspace_zoom_continuity_superseded_files
            | single_workspace_fit_retry_superseded_files
            | single_workspace_independent_remediation_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(review_hardening["checks"].values())
    hardening_evidence = review_hardening["check_evidence"]
    pre = hardening_evidence["pre_successor_full_validate"]
    assert pre["functional_head"] == review_hardening["functional_head"]
    assert pre["task_id"] == "19a093ab49ca425abc7c967b"
    assert pre["passed_count"] == 1667
    assert pre["failed_count"] == 1
    assert pre["failure_class"] == "expected_successor_binding_gate"
    browser = hardening_evidence["exact_head_browser_smoke"]
    assert browser["functional_head"] == review_hardening["functional_head"]
    assert browser["task_id"] == "50d7e5e805f64d4e9387b9fb"
    assert browser["passed_count"] == 18
    assert browser["failed_count"] == 0
    assert browser["result"] == "passed"
    visual_info = hardening_evidence["visual_readback"]
    visual_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE
        / "visual-readback.json"
    ).read_bytes()
    assert visual_info["readback_json_sha256"] == hashlib.sha256(
        visual_bytes
    ).hexdigest()
    visual_report = json.loads(visual_bytes)
    assert visual_report["head"] == review_hardening["functional_head"]
    assert len(visual_report["cases"]) == visual_info["case_count"] == 8
    for key in ("native-desktop-light", "native-tablet-light",
                "native-mobile-dark", "native-tall-mobile-dark"):
        case = visual_report["cases"][key]
        assert case["hostClearance"] >= 8
        assert case["nativeClearance"] >= 6
        assert case["frame"]["width"] == case["viewport"]["width"]
        assert case["stage"]["height"] == case["viewport"]["height"]
    for key in ("process-status-mobile-dark", "process-status-431-dark",
                "process-status-landscape-dark"):
        status = visual_report["cases"][key]["processStatus"]
        assert status["text"] == "Ziel für die neue Verbindung auswählen"
        assert status["whiteSpace"] == "normal"
        assert status["textOverflow"] == "clip"
        assert status["scrollWidth"] <= status["clientWidth"] + 1
        assert status["scrollHeight"] <= status["clientHeight"] + 1
    drawio = visual_report["cases"]["drawio-export-mobile-dark"]
    assert drawio["gap"] >= 6
    assert drawio["popover"]["x"] >= 0
    assert drawio["button"]["x"] >= 0
    assert drawio["exportClosed"] is True
    for case in visual_report["cases"].values():
        assert len(case["screenshot_sha256"]) == 64
    assert visual_info["result"] == "passed"
    legacy_info = hardening_evidence["legacy_readback"]
    legacy_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE
        / "legacy-visual-readback.json"
    ).read_bytes()
    assert legacy_info["readback_json_sha256"] == hashlib.sha256(
        legacy_bytes
    ).hexdigest()
    legacy_report = json.loads(legacy_bytes)
    assert legacy_report["functional_head"] == review_hardening["functional_head"]
    assert len(legacy_report["cases"]) == legacy_info["case_count"] == 1
    legacy_mobile = legacy_report["cases"]["legacy-dark-mobile"]
    assert legacy_mobile["viewport"]["height"] - legacy_mobile["bar"]["bottom"] >= 40
    assert legacy_mobile["exportGap"] >= 6
    assert len(legacy_mobile["screenshot_sha256"]) == 64
    assert legacy_info["result"] == "passed"
    assert hardening_evidence["visual_acceptance"]["decision"] == "accepted"
    assert hardening_evidence["visual_acceptance"]["functional_head"] == (
        review_hardening["functional_head"]
    )
    assert hardening_evidence["independent_observer_readback"][
        "observed_head"
    ] == review_hardening["functional_head"]
    assert hardening_evidence["independent_observer_readback"][
        "worktree_clean"
    ] is True
    assert hardening_evidence["git_diff_check"] == {
        "base_sha": "5c5759de6ff1e18bbae2f53d13a292d120c23ab2",
        "head_sha": review_hardening["functional_head"],
        "diff_sha256": "e9a0f548f108401337a65f2e8b6a9b111b56c51550e205a76def29945e3481a5",
        "diff_bytes": 14660,
        "result": "passed",
    }
    hardening_self_review = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE
            / "grabowski-self-review.json"
        ).read_text(encoding="utf-8")
    )
    assert hardening_self_review["functional_head"] == (
        review_hardening["functional_head"]
    )
    assert len(hardening_self_review["iterations"]) == 5
    assert hardening_self_review["visual_readback_json_sha256"] == (
        visual_info["readback_json_sha256"]
    )
    assert hardening_self_review["legacy_visual_readback_json_sha256"] == (
        legacy_info["readback_json_sha256"]
    )

    zoom_continuity = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_ZOOM_CONTINUITY_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert zoom_continuity["schema_version"] == (
        "schauwerk-schaubild-single-workspace-zoom-continuity.v1"
    )
    assert zoom_continuity["functional_head"] == (
        "eca81dc0ba825e4ad3477322361f376498034393"
    )
    assert zoom_continuity["parent_evidence"] == {
        "evidence_digest": review_hardening["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_REVIEW_HARDENING_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-review-hardening-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": review_hardening["schema_version"],
    }
    assert zoom_continuity["evidence_digest"] == digest_mapping(
        zoom_continuity, "evidence_digest"
    )
    assert set(zoom_continuity["source_bindings"]) == (
        single_workspace_zoom_continuity_superseded_files
    )
    for name, expected in zoom_continuity["source_bindings"].items():
        if name in single_workspace_fit_retry_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(zoom_continuity["checks"].values())
    zoom_evidence = zoom_continuity["check_evidence"]
    assert zoom_evidence["prior_current_head_independent_review"][
        "verdict"
    ] == "NEEDS_CHANGE"
    assert zoom_evidence["prior_current_head_independent_review"][
        "does_not_establish_new_head_pass"
    ] is True
    pre = zoom_evidence["pre_successor_full_validate"]
    assert pre["functional_head"] == zoom_continuity["functional_head"]
    assert pre["task_id"] == "ed292ad461274cafa9695c1d"
    assert pre["passed_count"] == 1667
    assert pre["failed_count"] == 1
    assert pre["failure_class"] == "expected_successor_binding_gate"
    browser = zoom_evidence["exact_head_browser_smoke"]
    assert browser["functional_head"] == zoom_continuity["functional_head"]
    assert browser["task_id"] == "a4893f78088046478a89c65c"
    assert browser["passed_count"] == 18
    assert browser["failed_count"] == 0
    assert browser["result"] == "passed"
    visual_info = zoom_evidence["visual_readback"]
    visual_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_ZOOM_CONTINUITY_EVIDENCE
        / "visual-readback.json"
    ).read_bytes()
    assert visual_info["readback_json_sha256"] == hashlib.sha256(
        visual_bytes
    ).hexdigest()
    readback = json.loads(visual_bytes)
    assert readback["head"] == zoom_continuity["functional_head"]
    assert len(readback["cases"]) == visual_info["case_count"] == 8
    touch = readback["cases"]["native-tall-mobile-dark"]["touchPinch"]
    assert touch == visual_info["pinch_scales"]
    assert 0 < touch["initial"] < 0.25
    assert touch["inward"] <= touch["initial"] + 1e-6
    assert touch["outward"] > touch["initial"]
    assert abs(touch["outward"] - touch["expectedOutward"]) <= 1e-6
    for case in readback["cases"].values():
        assert len(case["screenshot_sha256"]) == 64
    assert visual_info["result"] == "passed"
    assert zoom_evidence["visual_acceptance"]["result"] == "accepted"
    assert zoom_evidence["visual_acceptance"]["functional_head"] == (
        zoom_continuity["functional_head"]
    )
    assert zoom_evidence["independent_observer_readback"]["observed_head"] == (
        zoom_continuity["functional_head"]
    )
    assert zoom_evidence["independent_observer_readback"]["worktree_clean"] is True
    assert zoom_evidence["git_diff_check"] == {
        "base_sha": "eb02f981025f97e9ca27641d67c02eecc49ca16f",
        "head_sha": zoom_continuity["functional_head"],
        "diff_sha256": "c33c7aeb11e738afc90a694c54ff5276f3d55c18299dff9f750383463dd3a9f8",
        "diff_bytes": 5459,
        "result": "passed",
    }
    zoom_self_review = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_ZOOM_CONTINUITY_EVIDENCE
            / "grabowski-self-review.json"
        ).read_text(encoding="utf-8")
    )
    assert zoom_self_review["functional_head"] == (
        zoom_continuity["functional_head"]
    )
    assert len(zoom_self_review["passes"]) == 5
    assert zoom_self_review["visual_readback_json_sha256"] == (
        visual_info["readback_json_sha256"]
    )

    fit_retry = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert fit_retry["schema_version"] == (
        "schauwerk-schaubild-single-workspace-fit-retry.v1"
    )
    assert fit_retry["functional_head"] == (
        "b63fae1e6ea94e4b3a35f08a47292dbc5b74f549"
    )
    assert fit_retry["parent_evidence"] == {
        "evidence_digest": zoom_continuity["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_ZOOM_CONTINUITY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-zoom-continuity-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": zoom_continuity["schema_version"],
    }
    assert fit_retry["evidence_digest"] == digest_mapping(
        fit_retry, "evidence_digest"
    )
    assert set(fit_retry["source_bindings"]) == (
        single_workspace_fit_retry_superseded_files
    )
    for name, expected in fit_retry["source_bindings"].items():
        if name in (
            single_workspace_popover_anchoring_superseded_files
            | single_workspace_final_review_superseded_files
            | single_workspace_independent_remediation_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(fit_retry["checks"].values())
    fit_checks = fit_retry["check_evidence"]
    assert fit_checks["confirmed_ci_failure"]["observed_clearance_px"] == -7.13
    assert fit_checks["confirmed_ci_failure"][
        "retry_with_clean_chrome_profile_also_failed"
    ] is True
    growth = fit_checks["status_growth_reproduction"]
    assert growth["before_head"] == fit_retry["base_product_head"]
    assert growth["after_head"] == fit_retry["functional_head"]
    assert growth["before_native_clearance_px"] < 0
    assert growth["after_native_clearance_px"] >= 6
    assert growth["bar_height_change_px"] >= 60
    assert growth["result"] == "passed"
    review = fit_checks["prior_independent_review"]
    assert review["reviewed_head"] == fit_retry["base_product_head"]
    assert review["verdict"] == "NEEDS_CHANGE"
    assert review["does_not_prove_new_head_pass"] is True
    recovery = fit_checks["recovery_export_hit_tests"]
    assert recovery["widths"] == [390, 1366]
    assert recovery["result"] == "passed"
    pre = fit_checks["pre_successor_full_validate"]
    assert pre["functional_head"] == fit_retry["functional_head"]
    assert pre["task_id"] == "bd0aa682b31c4c76adadd4a3"
    assert pre["passed_count"] == 1667
    assert pre["failed_count"] == 1
    assert pre["failure_class"] == "expected_successor_binding_gate"
    browser = fit_checks["exact_head_browser_smoke"]
    assert browser["functional_head"] == fit_retry["functional_head"]
    assert browser["task_id"] == "3838d87b0af54d9890204cab"
    assert browser["passed_count"] == 18
    assert browser["failed_count"] == 0
    assert browser["result"] == "passed"
    visual = fit_checks["visual_readback"]
    visual_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE
        / "visual-readback.json"
    ).read_bytes()
    assert visual["readback_json_sha256"] == hashlib.sha256(
        visual_bytes
    ).hexdigest()
    readback = json.loads(visual_bytes)
    assert readback["head"] == fit_retry["functional_head"]
    assert len(readback["cases"]) == visual["case_count"] == 8
    for key in ("native-desktop-light", "native-tablet-light",
                "native-mobile-dark", "native-tall-mobile-dark"):
        case = readback["cases"][key]
        assert case["hostClearance"] >= 8
        assert case["nativeClearance"] >= 6
        assert case["frame"]["width"] == case["viewport"]["width"]
        assert case["stage"]["height"] == case["viewport"]["height"]
    drawio = readback["cases"]["drawio-export-mobile-dark"]
    assert drawio["gap"] >= 6
    assert drawio["popover"]["x"] >= 0
    assert drawio["button"]["x"] >= 0
    for case in readback["cases"].values():
        assert len(case["screenshot_sha256"]) == 64
    assert visual["result"] == "passed"
    stress = fit_checks["status_growth_readback"]
    stress_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE
        / "status-growth-readback.json"
    ).read_bytes()
    assert stress["readback_json_sha256"] == hashlib.sha256(
        stress_bytes
    ).hexdigest()
    stress_report = json.loads(stress_bytes)
    assert stress_report["head"] == fit_retry["functional_head"]
    assert len(stress_report["cases"]) == stress["case_count"] == 1
    status_growth = stress_report["cases"]["status-growth-tall-mobile"]
    assert status_growth["nativeClearance"] >= 6
    assert status_growth["fitStatus"]["barAfterBottom"] - (
        status_growth["fitStatus"]["barBeforeBottom"]
    ) >= 60
    assert status_growth["fitStatus"]["text"] == "Ansicht angepasst"
    assert stress["result"] == "passed"
    assert fit_checks["visual_acceptance"]["decision"] == "accepted"
    assert fit_checks["visual_acceptance"]["functional_head"] == (
        fit_retry["functional_head"]
    )
    assert fit_checks["independent_observer_readback"][
        "observed_head"
    ] == fit_retry["functional_head"]
    assert fit_checks["independent_observer_readback"]["worktree_clean"] is True
    assert fit_checks["git_diff_check"] == {
        "base_sha": "888415a1a812133875a02f565d831fde61acff3e",
        "head_sha": fit_retry["functional_head"],
        "diff_sha256": "a04f5d33f0e2fee02cfd228ae1015b61079e2625196fe015e117d35550a1470b",
        "diff_bytes": 4655,
        "result": "passed",
    }
    fit_self_review = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE
            / "grabowski-self-review.json"
        ).read_text(encoding="utf-8")
    )
    assert fit_self_review["functional_head"] == fit_retry["functional_head"]
    assert len(fit_self_review["passes"]) == 5
    assert fit_self_review["visual_readback_json_sha256"] == (
        visual["readback_json_sha256"]
    )
    assert fit_self_review["status_growth_readback_json_sha256"] == (
        stress["readback_json_sha256"]
    )

    popover_anchor = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_POPOVER_ANCHORING_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert popover_anchor["schema_version"] == (
        "schauwerk-schaubild-single-workspace-popover-anchoring.v1"
    )
    assert popover_anchor["functional_head"] == (
        "36d9d7c2ad50797a4bfa38e39b6f354398fe3089"
    )
    assert popover_anchor["parent_evidence"] == {
        "evidence_digest": fit_retry["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_FIT_RETRY_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-fit-retry-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": fit_retry["schema_version"],
    }
    assert popover_anchor["evidence_digest"] == digest_mapping(
        popover_anchor, "evidence_digest"
    )
    assert set(popover_anchor["source_bindings"]) == (
        single_workspace_popover_anchoring_superseded_files
    )
    for name, expected in popover_anchor["source_bindings"].items():
        if name in single_workspace_final_review_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(popover_anchor["checks"].values())
    pop_checks = popover_anchor["check_evidence"]
    prev = pop_checks["independent_review"]
    assert prev["reviewed_head"] == popover_anchor["base_product_head"]
    assert prev["verdict"] == "NEEDS_CHANGE"
    assert prev["new_head_review_required"] is True
    red = pop_checks["red_before"]
    green = pop_checks["green_after"]
    assert red["head"] == popover_anchor["base_product_head"]
    assert red["result"] == "failed"
    assert red["normal_mode_and_600px_gap_px"] == 56
    assert green["head"] == popover_anchor["functional_head"]
    assert green["mobile_390_px_gap"] == 7
    assert green["mobile_600_px_gap"] == 7
    assert green["result"] == "passed"
    full = pop_checks["pre_successor_full_validate"]
    assert full["head"] == popover_anchor["functional_head"]
    assert full["passed_count"] == 1667
    assert full["failed_count"] == 1
    assert full["failure_class"] == "expected_successor_binding_gate"
    smoke = pop_checks["functional_browser_smoke"]
    assert smoke["head"] == popover_anchor["functional_head"]
    assert smoke["passed_count"] == 18
    assert smoke["failed_count"] == 0
    assert smoke["result"] == "passed"
    readback_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_POPOVER_ANCHORING_EVIDENCE
        / "visual-readback.json"
    ).read_bytes()
    visual = pop_checks["visual_readback"]
    assert hashlib.sha256(readback_bytes).hexdigest() == visual["sha256"]
    report = json.loads(readback_bytes)
    assert report["functional_head"] == popover_anchor["functional_head"]
    assert set(report["cases"]) == {"legacy-dark-mobile", "legacy-dark-tablet"}
    for case in report["cases"].values():
        assert case["beforeCss"]["barBackdrop"] == "none"
        assert case["beforeCss"]["position"] == "fixed"
        assert 6 <= case["exportGap"] <= 14
        assert abs(case["delta"]["x"]) < 1e-6
        assert abs(case["delta"]["y"]) < 1e-6
        assert case["exportPopover"]["right"] <= case["viewport"]["width"] + 0.5
        assert case["beforeHit"] == "BUTTON"
        assert len(case["screenshot_sha256"]) == 64
    assert visual["case_count"] == 2
    assert visual["result"] == "passed"
    assert pop_checks["visual_acceptance"]["decision"] == "accepted"
    assert pop_checks["visual_acceptance"]["head"] == (
        popover_anchor["functional_head"]
    )
    assert pop_checks["observer"]["observed_head"] == (
        popover_anchor["functional_head"]
    )
    assert pop_checks["observer"]["worktree_clean"] is True
    assert pop_checks["git_diff_check"] == {
        "base_sha": "559a89a86e793863b544397d89db6f2db8643256",
        "head_sha": popover_anchor["functional_head"],
        "diff_sha256": "a6c87f9c7be42043887e468f9d29366e447af6e4752079c2405fd92da40c5867",
        "diff_bytes": 2269,
        "result": "passed",
    }
    self_review = json.loads(
        (
            SCHAUBILD_SINGLE_WORKSPACE_POPOVER_ANCHORING_EVIDENCE
            / "grabowski-self-review.json"
        ).read_text(encoding="utf-8")
    )
    assert self_review["functional_head"] == popover_anchor["functional_head"]
    assert len(self_review["passes"]) == 5
    assert self_review["visual_readback_json_sha256"] == visual["sha256"]

    final_review_path = (
        SCHAUBILD_SINGLE_WORKSPACE_FINAL_REVIEW_EVIDENCE / "acceptance-receipt.json"
    )
    final_review = json.loads(final_review_path.read_text(encoding="utf-8"))
    assert final_review["schema_version"] == (
        "schauwerk-schaubild-single-workspace-final-review.v1"
    )
    assert final_review["functional_head"] == (
        "cca926f4a8e9262e65f51b67e59bbf538519481f"
    )
    assert final_review["base_product_head"] == (
        "ea1cb09a9cb1ac79d3cfa10ede6d20e4209402c8"
    )
    assert final_review["parent_evidence"] == {
        "evidence_digest": popover_anchor["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_SINGLE_WORKSPACE_POPOVER_ANCHORING_EVIDENCE
             / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/schaubild-single-workspace-popover-anchoring-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": popover_anchor["schema_version"],
    }
    assert final_review["evidence_digest"] == digest_mapping(
        final_review, "evidence_digest"
    )
    assert set(final_review["source_bindings"]) == (
        single_workspace_final_review_superseded_files
    )
    for name, expected in final_review["source_bindings"].items():
        if name in (
            single_workspace_safe_area_fit_superseded_files
            | single_workspace_safe_area_test_contract_superseded_files
            | single_workspace_mobile_320_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(final_review["checks"].values())
    assert final_review["check_evidence"]["red_before"]["result"] == "failed"
    focused = final_review["check_evidence"]["focused_tests"]
    assert focused["functional_head"] == final_review["functional_head"]
    assert focused["passed_count"] == 8
    assert focused["failed_count"] == 0
    assert focused["result"] == "passed"
    pre = final_review["check_evidence"]["pre_successor_full_validate"]
    assert pre["functional_head"] == final_review["functional_head"]
    assert pre["passed_count"] == 1667
    assert pre["failed_count"] == 1
    assert pre["failure_class"] == "expected_successor_binding_gate"
    visual_binding = final_review["visual_readback"]
    readback_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_FINAL_REVIEW_EVIDENCE / "visual-readback.json"
    ).read_bytes()
    assert visual_binding["sha256"] == hashlib.sha256(readback_bytes).hexdigest()
    readback = json.loads(readback_bytes)
    assert readback["functional_head"] == final_review["functional_head"]
    assert set(readback["cases"]) == {
        "native-mobile", "legacy-mobile", "legacy-431", "legacy-tablet",
    }
    assert visual_binding["case_count"] == 4
    assert set(visual_binding["screenshot_bindings"]) == {
        name + ".png" for name in readback["cases"]
    }
    for name, case in readback["cases"].items():
        assert (case["width"], case["height"]) == {
            "native-mobile": (390, 844),
            "legacy-mobile": (390, 844),
            "legacy-431": (431, 844),
            "legacy-tablet": (600, 900),
        }[name]
        assert 6 <= case["barGap"] <= 14
        assert case["menu"]["x"] >= -0.5
        assert case["menu"]["x"] + case["menu"]["width"] <= case["width"] + 0.5
        if case["width"] <= 520:
            assert case["statusVisibility"] == "hidden"
        else:
            assert case["statusVisibility"] == "visible"
            assert case["overlap"]["width"] == 0
        if name == "native-mobile":
            assert case["nativeNodeCount"] >= 2
        png = (SCHAUBILD_SINGLE_WORKSPACE_FINAL_REVIEW_EVIDENCE / (name + ".png")).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        digest = hashlib.sha256(png).hexdigest()
        assert digest == case["screenshot_sha256"]
        assert digest == visual_binding["screenshot_bindings"][name + ".png"]["sha256"]
        assert len(png) == case["screenshot_bytes"]
        assert len(png) == visual_binding["screenshot_bindings"][name + ".png"]["bytes"]
    assert final_review["check_evidence"]["visual_acceptance"]["decision"] == "accepted"

    safe_area_receipt_path = (
        SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_FIT_EVIDENCE / "acceptance-receipt.json"
    )
    safe_area_receipt = json.loads(safe_area_receipt_path.read_text(encoding="utf-8"))
    assert safe_area_receipt["schema_version"] == (
        "schauwerk-schaubild-single-workspace-safe-area-fit.v1"
    )
    assert safe_area_receipt["functional_head"] == (
        "12c5fb4cd7c7c0ce4e83ccd250189499a4bc7bb9"
    )
    assert safe_area_receipt["base_product_head"] == (
        "4996e39ec2f7c4b21a204bf01b78ee9a21ffe4bc"
    )
    assert safe_area_receipt["parent_evidence"] == {
        "evidence_digest": final_review["evidence_digest"],
        "file_sha256": hashlib.sha256(final_review_path.read_bytes()).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-final-review-20261008/acceptance-receipt.json"
        ),
        "schema_version": final_review["schema_version"],
    }
    assert safe_area_receipt["evidence_digest"] == digest_mapping(
        safe_area_receipt, "evidence_digest"
    )
    assert set(safe_area_receipt["source_bindings"]) == (
        single_workspace_safe_area_fit_superseded_files
    )
    for name, expected in safe_area_receipt["source_bindings"].items():
        if name in (
            single_workspace_mobile_320_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(safe_area_receipt["checks"].values())
    safe_evidence = safe_area_receipt["check_evidence"]
    assert safe_evidence["review_finding"]["pre_fix_host_clearance_px"] < 0
    assert safe_evidence["red_before"]["observed_clearance_px"] < 0
    assert safe_evidence["focused_red_green"]["result"] == "passed"
    assert safe_evidence["postcommit_browser_smoke"]["functional_head"] == (
        safe_area_receipt["functional_head"]
    )
    assert safe_evidence["postcommit_browser_smoke"]["passed_count"] == 19
    assert safe_evidence["postcommit_browser_smoke"]["failed_count"] == 0
    assert safe_evidence["exact_css_viewport"]["head"] == (
        safe_area_receipt["functional_head"]
    )
    assert safe_evidence["visual_acceptance"]["decision"] == "accepted"
    visual_binding = safe_area_receipt["visual_readback"]
    readback_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_FIT_EVIDENCE / "visual-readback.json"
    ).read_bytes()
    assert hashlib.sha256(readback_bytes).hexdigest() == visual_binding["sha256"]
    safe_visual = json.loads(readback_bytes)
    assert safe_visual["schema_version"] == "schauwerk-pr203-safe-area-visual.v1"
    assert safe_visual["functional_head"] == safe_area_receipt["functional_head"]
    expected_css = {
        "mobile-390-normal8": (390, 844, 8),
        "mobile-390-safe44": (390, 844, 44),
        "mobile-431-safe44": (431, 844, 44),
    }
    assert set(safe_visual["cases"]) == set(expected_css)
    assert visual_binding["case_count"] == len(expected_css)
    assert set(visual_binding["screenshot_bindings"]) == {
        key + ".png" for key in expected_css
    }
    for name, values in safe_visual["cases"].items():
        width, height, inset = expected_css[name]
        measured = values["safe"]
        assert values["inset"] == inset
        assert (measured["width"], measured["height"]) == (width, height)
        assert abs(height - measured["barBottom"] - inset) < 1
        assert measured["hostClearance"] >= 7.5
        assert abs(measured["stageWidth"] - width) <= 1
        assert abs(measured["stageHeight"] - height) <= 1
        assert measured["scale"] <= values["normal"]["scale"] + 1e-9
        if name == "mobile-390-safe44":
            assert measured["hostBarHorizontalOverlap"] > 0
        picture = (
            SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_FIT_EVIDENCE / (name + ".png")
        ).read_bytes()
        assert picture[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        picture_digest = hashlib.sha256(picture).hexdigest()
        assert values["screenshot_sha256"] == picture_digest
        assert values["screenshot_bytes"] == len(picture)
        binding = visual_binding["screenshot_bindings"][name + ".png"]
        assert binding["sha256"] == picture_digest
        assert binding["bytes"] == len(picture)
        assert binding["viewport_css_px"] == [width, height]

    test_contract_path = (
        SCHAUBILD_SINGLE_WORKSPACE_SAFE_AREA_TEST_CONTRACT_EVIDENCE
        / "acceptance-receipt.json"
    )
    test_contract = json.loads(test_contract_path.read_text(encoding="utf-8"))
    assert test_contract["schema_version"] == (
        "schauwerk-schaubild-single-workspace-safe-area-test-contract.v1"
    )
    assert test_contract["functional_head"] == (
        "ae92461eb3d94701327151c6b6de18863c5c4e78"
    )
    assert test_contract["base_product_head"] == (
        "12c5fb4cd7c7c0ce4e83ccd250189499a4bc7bb9"
    )
    assert test_contract["parent_evidence"] == {
        "evidence_digest": safe_area_receipt["evidence_digest"],
        "file_sha256": hashlib.sha256(safe_area_receipt_path.read_bytes()).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-safe-area-fit-20261008/acceptance-receipt.json"
        ),
        "schema_version": safe_area_receipt["schema_version"],
    }
    assert test_contract["evidence_digest"] == digest_mapping(
        test_contract, "evidence_digest"
    )
    assert set(test_contract["source_bindings"]) == (
        single_workspace_safe_area_test_contract_superseded_files
    )
    for name, expected in test_contract["source_bindings"].items():
        if name in single_workspace_independent_remediation_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert test_contract["unchanged_production_source_bindings"] == (
        safe_area_receipt["source_bindings"]
    )
    for name, expected in test_contract["unchanged_production_source_bindings"].items():
        if name in (
            single_workspace_mobile_320_superseded_files
            | single_workspace_side_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(test_contract["checks"].values())
    contract_checks = test_contract["check_evidence"]
    assert contract_checks["old_static_test_failure"]["passed_count"] == 1668
    assert contract_checks["old_static_test_failure"]["failed_count"] == 1
    assert contract_checks["new_geometry_contract_test"]["result"] == "passed"
    assert contract_checks["pre_successor_source_digest_gate"]["result"] == "failed"
    inherited = contract_checks["visual_acceptance_inheritance"]
    assert inherited["decision"] == "inherited_from_parent"
    assert inherited["parent_functional_head"] == safe_area_receipt["functional_head"]
    assert inherited["parent_visual_readback_sha256"] == (
        safe_area_receipt["visual_readback"]["sha256"]
    )

    mobile_path = SCHAUBILD_SINGLE_WORKSPACE_MOBILE_320_EVIDENCE / "acceptance-receipt.json"
    mobile = json.loads(mobile_path.read_text(encoding="utf-8"))
    assert mobile["schema_version"] == "schauwerk-schaubild-single-workspace-mobile-320.v1"
    assert mobile["functional_head"] == "de0ba2e47c88d7992a429cf6d882d45d05851b69"
    assert mobile["base_product_head"] == "359588eb2132c09cef9d2aca7d45d06f52410abe"
    assert mobile["parent_evidence"] == {
        "evidence_digest": test_contract["evidence_digest"],
        "file_sha256": hashlib.sha256(test_contract_path.read_bytes()).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-safe-area-test-contract-20261008/acceptance-receipt.json"
        ),
        "schema_version": test_contract["schema_version"],
    }
    assert mobile["evidence_digest"] == digest_mapping(mobile, "evidence_digest")
    assert set(mobile["source_bindings"]) == single_workspace_mobile_320_superseded_files
    for name, expected in mobile["source_bindings"].items():
        if name in (
            single_workspace_side_safearea_superseded_files
            | single_workspace_tap_autofit_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(mobile["checks"].values())
    m_checks = mobile["check_evidence"]
    assert m_checks["red_before"]["result"] == "failed"
    assert "overlap" in m_checks["red_before"]["failure"]
    assert m_checks["targeted_green"]["result"] == "passed"
    assert m_checks["canonical_browser_smoke"]["passed_count"] == 20
    assert m_checks["canonical_browser_smoke"]["failed_count"] == 0
    assert m_checks["runner_filter_parity"]["passed_count"] == 3
    assert m_checks["pre_successor_validate"]["passed_count"] == 1669
    assert m_checks["pre_successor_validate"]["failed_count"] == 1
    assert m_checks["pre_successor_validate"]["ruff_passed"] is True
    assert m_checks["post_import_sort_lint"]["result"] == "passed"
    assert m_checks["visual_acceptance"]["decision"] == "accepted"
    m_visual = mobile["visual_readback"]
    visual_data = (
        SCHAUBILD_SINGLE_WORKSPACE_MOBILE_320_EVIDENCE / "visual-readback.json"
    ).read_bytes()
    assert hashlib.sha256(visual_data).hexdigest() == m_visual["sha256"]
    m_report = json.loads(visual_data)
    assert m_report["schema_version"] == "schauwerk-pr203-mobile-320-visual-readback.v1"
    assert m_report["functional_head"] == mobile["functional_head"]
    assert m_visual["case_count"] == 2
    assert {case["width"] for case in m_report["cases"]} == {320, 390}
    assert set(m_visual["screenshot_bindings"]) == {
        "readback-320x700.png", "readback-390x844.png",
    }
    for case in m_report["cases"]:
        width = case["width"]
        height = 700 if width == 320 else 844
        assert case["height"] == height and case["scrollWidth"] == width
        assert case["bar"]["height"] <= 54 and not case["overlap"]
        assert len(case["controls"]) == 4
        for control in case["controls"]:
            rect = control["rect"]
            assert rect["width"] >= 38 and rect["height"] >= 40
            assert rect["left"] >= -0.5 and rect["right"] <= width + 0.5
        if width == 320:
            download = next(i for i in case["controls"] if i["name"] == "download")
            assert download["ariaLabel"] == "Originalprojekt speichern"
            assert "Speichern" in download["pseudoContent"]
        shot = f"readback-{width}x{height}.png"
        png = (SCHAUBILD_SINGLE_WORKSPACE_MOBILE_320_EVIDENCE / shot).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        sha = hashlib.sha256(png).hexdigest()
        assert sha == case["screenshot_sha256"] == m_visual["screenshot_bindings"][shot]["sha256"]
        assert len(png) == case["screenshot_bytes"]
        assert len(png) == m_visual["screenshot_bindings"][shot]["bytes"]
        assert m_visual["screenshot_bindings"][shot]["viewport_css_px"] == [width, height]

    side_receipt_path = (
        SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE / "acceptance-receipt.json"
    )
    side_safearea = json.loads(side_receipt_path.read_text(encoding="utf-8"))
    assert side_safearea["schema_version"] == (
        "schauwerk-schaubild-single-workspace-side-safearea.v1"
    )
    assert side_safearea["functional_head"] == (
        "88833933230b270ffdfba60aee2b5fe0977623da"
    )
    assert side_safearea["product_css_head"] == (
        "07822fe7e71390f95a50545db778ba45d5780fd0"
    )
    assert side_safearea["parent_evidence"] == {
        "evidence_digest": mobile["evidence_digest"],
        "file_sha256": hashlib.sha256(mobile_path.read_bytes()).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-mobile-320-20261008/acceptance-receipt.json"
        ),
        "schema_version": mobile["schema_version"],
    }
    assert side_safearea["evidence_digest"] == digest_mapping(
        side_safearea, "evidence_digest"
    )
    assert set(side_safearea["source_bindings"]) == (
        single_workspace_side_safearea_superseded_files
    )
    for name, expected in side_safearea["source_bindings"].items():
        if name in (
            single_workspace_ci_font_legacy_superseded_files
            | single_workspace_independent_remediation_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(side_safearea["checks"].values())
    sc = side_safearea["check_evidence"]
    assert sc["red_side_before"]["observed_left_css_px"] < 0
    assert sc["native_prompt_green"]["passed_count"] == 5
    assert sc["native_prompt_green"]["failed_count"] == 0
    assert sc["canonical_browser_smoke"]["passed_count"] == 24
    assert sc["pre_successor_full_validate"]["passed_count"] == 1673
    assert sc["pre_successor_full_validate"]["failed_count"] == 1
    assert sc["corrected_static_css_tests"]["passed_count"] == 8
    assert sc["visual_acceptance"]["decision"] == "accepted"
    side_binding = side_safearea["visual_readbacks"]["side_safe_area"]
    assert side_binding["observed_head"] == side_safearea["product_css_head"]
    assert side_binding["case_count"] == 5
    side_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE / "visual-readback.json"
    ).read_bytes()
    assert hashlib.sha256(side_bytes).hexdigest() == side_binding["sha256"]
    side_report = json.loads(side_bytes)
    assert side_report["schema_version"] == "schauwerk-pr203-side-safearea-visual.v1"
    assert side_report["functional_head"] == side_binding["observed_head"]
    assert len(side_report["cases"]) == 5
    for case in side_report["cases"]:
        width, height = case["width"], case["height"]
        assert (width, height) in {(320, 700), (390, 844)}
        assert case["bar_inside_safe_area"] is True
        assert case["popover_inside_safe_area"] is True
        assert case["overlap"] == []
        filename = case["screenshot_file"]
        png = (SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE / filename).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        sha = hashlib.sha256(png).hexdigest()
        assert sha == case["screenshot_sha256"]
        assert sha == side_binding["screenshots"][filename]["sha256"]
        assert len(png) == case["screenshot_bytes"]
        assert len(png) == side_binding["screenshots"][filename]["bytes"]
    prompt_binding = side_safearea["visual_readbacks"]["native_process_prompt"]
    prompt_bytes = (
        SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE / "prompt-readback.json"
    ).read_bytes()
    assert hashlib.sha256(prompt_bytes).hexdigest() == prompt_binding["sha256"]
    prompt_report = json.loads(prompt_bytes)
    assert prompt_binding["case_count"] == 2
    assert prompt_report["functional_head"] == side_safearea["functional_head"]
    assert prompt_report["schema_version"] == (
        "schauwerk-pr203-native-process-status-visual.v1"
    )
    assert {case["width"] for case in prompt_report["cases"]} == {320, 390}
    for case in prompt_report["cases"]:
        metric = case["nativeProcessStatus"]
        assert metric["statusOverlap"] is False
        assert metric["scrollWidth"] <= metric["clientWidth"] + 1
        assert metric["scrollHeight"] <= metric["clientHeight"] + 1
        assert metric["text"] == "Ziel für die neue Verbindung auswählen"
        filename = f"prompt-native-{case['width']}x{case['height']}.png"
        png = (SCHAUBILD_SINGLE_WORKSPACE_SIDE_SAFEAREA_EVIDENCE / filename).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        sha = hashlib.sha256(png).hexdigest()
        assert sha == case["screenshot_sha256"]
        assert sha == prompt_binding["screenshots"][filename]["sha256"]
        assert len(png) == prompt_binding["screenshots"][filename]["bytes"]

    # A new immutable child supersedes only the three files changed after the
    # accepted side-safearea revision. The parent receipt remains untouched.
    ci_path = SCHAUBILD_SINGLE_WORKSPACE_CI_FONT_LEGACY_EVIDENCE / "acceptance-receipt.json"
    ci_font_legacy = json.loads(ci_path.read_text(encoding="utf-8"))
    assert ci_font_legacy["schema_version"] == (
        "schauwerk-schaubild-single-workspace-ci-font-legacy.v1"
    )
    assert ci_font_legacy["functional_head"] == (
        "7ddd57ca724bf775afacc819dfb10c5ccdc037b3"
    )
    assert ci_font_legacy["capture_checkout_head"] == (
        "728c737ca16c8fe0a4b87c8f05e62acdbd564b4d"
    )
    assert ci_font_legacy["parent_evidence"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-side-safearea-20261008/acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(side_receipt_path.read_bytes()).hexdigest(),
        "evidence_digest": side_safearea["evidence_digest"],
        "schema_version": side_safearea["schema_version"],
    }
    assert ci_font_legacy["evidence_digest"] == digest_mapping(
        ci_font_legacy, "evidence_digest"
    )
    assert set(ci_font_legacy["source_bindings"]) == (
        single_workspace_ci_font_legacy_superseded_files
    )
    for name, expected in ci_font_legacy["source_bindings"].items():
        if name in single_workspace_independent_remediation_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(ci_font_legacy["checks"].values())
    assert (
        ci_font_legacy["check_evidence"]["prior_remote_ci_red"]["failed_parameterized_cases"]
        == 5
    )
    green = ci_font_legacy["check_evidence"]["browser_green"]
    assert green["passed_count"] == 24 and green["failed_count"] == 0
    assert ci_font_legacy["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    before = ci_font_legacy["visual_readbacks"]["before"]
    after = ci_font_legacy["visual_readbacks"]["after"]
    assert before["case_count"] == after["case_count"] == 5
    expected_cases = {
        (320, 700, 0, 0), (320, 700, 44, 0), (320, 700, 0, 44),
        (390, 844, 44, 0), (390, 844, 0, 44),
    }
    for metadata, is_final in ((before, False), (after, True)):
        payload = (ROOT / metadata["path"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == metadata["sha256"]
        report = json.loads(payload)
        assert report["functional_head"] == (
            ci_font_legacy["functional_head"] if is_final
            else ci_font_legacy["capture_checkout_head"]
        )
        assert {
            (case["width"], case["height"],
             case["simulated_safe_inset"]["left"], case["simulated_safe_inset"]["right"])
            for case in report["cases"]
        } == expected_cases
        for case in report["cases"]:
            png = (SCHAUBILD_SINGLE_WORKSPACE_CI_FONT_LEGACY_EVIDENCE
                   / case["screenshot_file"]).read_bytes()
            assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
            assert hashlib.sha256(png).hexdigest() == case["screenshot_sha256"]
            assert len(png) == case["screenshot_bytes"]
            if not is_final:
                continue
            inset = case["simulated_safe_inset"]
            geometry = case["geometry"]
            assert geometry["short"] == '"Speichern"'
            assert geometry["aria"] == "Originalprojekt speichern"
            assert geometry["bar"]["left"] >= inset["left"] - 0.5
            assert geometry["bar"]["right"] <= case["width"] - inset["right"] + 0.5
            assert geometry["popover"]["left"] >= inset["left"] - 0.5
            assert geometry["popover"]["right"] <= case["width"] - inset["right"] + 0.5
            assert abs(geometry["stage"]["width"] - case["width"]) < 1
            assert abs(geometry["stage"]["height"] - case["height"]) < 1
            assert all(
                item["width"] >= 38 and item["height"] >= 40
                and item["left"] >= inset["left"] - 0.5
                and item["right"] <= case["width"] - inset["right"] + 0.5
                for item in geometry["controls"]
            )

    # Preserve the previous receipt's bytes and expose its invalid historical
    # screenshot provenance; only the source-matched child authorizes new source SHA.
    independent_path = (
        SCHAUBILD_SINGLE_WORKSPACE_INDEPENDENT_REMEDIATION_EVIDENCE
        / "acceptance-receipt.json"
    )
    independent_remediation = json.loads(independent_path.read_text(encoding="utf-8"))
    assert independent_remediation["schema_version"] == (
        "schauwerk-schaubild-single-workspace-independent-remediation.v1"
    )
    assert independent_remediation["functional_head"] == (
        "0ef33d9e65d04019171b7c1df848367240d2250d"
    )
    assert independent_remediation["parent_evidence"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-ci-font-legacy-20261008/acceptance-receipt.json"
        ),
        "schema_version": ci_font_legacy["schema_version"],
        "file_sha256": hashlib.sha256(ci_path.read_bytes()).hexdigest(),
        "evidence_digest": ci_font_legacy["evidence_digest"],
    }
    assert independent_remediation["evidence_digest"] == digest_mapping(
        independent_remediation, "evidence_digest"
    )
    assert set(independent_remediation["source_bindings"]) == (
        single_workspace_independent_remediation_superseded_files
    )
    for name, expected in independent_remediation["source_bindings"].items():
        if name in (
            single_workspace_late_review_menus_superseded_files
            | single_workspace_ci_download_superseded_files
            | single_workspace_review_p2_superseded_files
            | single_workspace_pinch_save_superseded_files
            | single_workspace_host_retry_superseded_files
            | single_workspace_ci_save_font_superseded_files
            | single_workspace_legacy_tools_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(independent_remediation["checks"].values())
    independent_checks = independent_remediation["check_evidence"]
    assert independent_checks["prior_visual_invalid"]["review_verdict"] == "NEEDS_CHANGE"
    assert independent_checks["prior_visual_invalid"]["parent_mutation"] is False
    assert independent_checks["visual_acceptance"]["decision"] == "accepted"
    assert independent_checks["browser_smoke"]["passed_count"] == 26
    assert independent_checks["browser_smoke"]["failed_count"] == 0
    assert independent_checks["pre_successor_full_validate"] == {
        "task_id": "ee5790c0ff444717801f94db",
        "passed_count": 1674,
        "failed_count": 2,
        "failures": [
            "expected immutable historical SHA supersession",
            "obsolete Export exact DOM assertion, separately repaired at 0ef33d9",
        ],
        "full_validate_pass_claim": False,
    }
    red = independent_checks["side_fit_red"]["cases"]
    green = independent_checks["side_fit_green"]["cases"]
    assert len(red) == len(green) == 2
    assert all(
        before["clearance_left_px"] < 0 and before["clearance_right_px"] < 0
        and after["clearance_left_px"] >= 8 and after["clearance_right_px"] >= 8
        and before["viewport_css"] == after["viewport_css"]
        and before["simulated_safe_area"] == after["simulated_safe_area"]
        for before, after in zip(red, green)
    )
    independent_visual = independent_remediation["visual_readback"]
    visual_bytes = (ROOT / independent_visual["path"]).read_bytes()
    assert hashlib.sha256(visual_bytes).hexdigest() == independent_visual["sha256"]
    visual_data = json.loads(visual_bytes)
    assert visual_data["functional_head"] == independent_remediation["functional_head"]
    assert visual_data["source_bindings"] == independent_remediation["source_bindings"]
    assert visual_data["native_child_styles_sha256"] == independent_visual[
        "native_css_sha256"
    ]
    assert independent_visual["case_count"] == len(visual_data["cases"]) == 5
    assert len(independent_visual["screenshots"]) == 5
    seen_viewports = set()
    for case in visual_data["cases"]:
        filename = case["screenshot_file"]
        saved = independent_visual["screenshots"][filename]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_INDEPENDENT_REMEDIATION_EVIDENCE / filename
        ).read_bytes()
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert saved["sha256"] == case["screenshot_sha256"] == hashlib.sha256(
            png
        ).hexdigest()
        assert saved["bytes"] == case["screenshot_bytes"] == len(png)
        assert saved["viewport_css"] == [case["width"], case["height"]]
        assert saved["safe_area_simulated"] == case["simulated_safe_inset"]
        key = (
            case["width"],
            case["height"],
            case["simulated_safe_inset"]["left"],
            case["simulated_safe_inset"]["right"],
        )
        seen_viewports.add(key)
        geom = case["geometry"]
        assert geom["native_css_sha256"] == independent_visual["native_css_sha256"]
        assert geom["native_reset_text"] == "↺"
        assert geom["aria"] == "Originalprojekt speichern"
        assert geom["short"] == '"Speichern"'
        left = case["simulated_safe_inset"]["left"]
        right = case["simulated_safe_inset"]["right"]
        assert geom["bar"]["left"] >= left - 0.5
        assert geom["bar"]["right"] <= case["width"] - right + 0.5
        assert geom["popover"]["left"] >= left - 0.5
        assert geom["popover"]["right"] <= case["width"] - right + 0.5
        assert abs(geom["stage"]["width"] - case["width"]) < 1
        assert abs(geom["stage"]["height"] - case["height"]) < 1
        assert all(
            item["width"] >= 38 and item["height"] >= 40
            and item["left"] >= left - 0.5
            and item["right"] <= case["width"] - right + 0.5
            for item in geom["controls"]
        )
    assert seen_viewports == {
        (320, 700, 0, 0),
        (320, 700, 0, 44),
        (320, 700, 44, 0),
        (390, 844, 0, 44),
        (390, 844, 44, 0),
    }

    # The preceding visual acceptance is immutable; this child binds the
    # exact later source revision and only four newly superseded SHA keys.
    late_path = (
        SCHAUBILD_SINGLE_WORKSPACE_LATE_REVIEW_MENUS_EVIDENCE
        / "acceptance-receipt.json"
    )
    late_menus = json.loads(late_path.read_text(encoding="utf-8"))
    assert late_menus["schema_version"] == (
        "schauwerk-schaubild-single-workspace-late-review-menus.v1"
    )
    assert late_menus["functional_head"] == (
        "884968fcdfb9759644ec26692ac1c8f8acb04fc9"
    )
    assert late_menus["parent_evidence"] == {
        "path": (
            "docs/operators/evidence/schaubild-single-workspace-independent-"
            "remediation-20261008/acceptance-receipt.json"
        ),
        "schema_version": independent_remediation["schema_version"],
        "file_sha256": hashlib.sha256(independent_path.read_bytes()).hexdigest(),
        "evidence_digest": independent_remediation["evidence_digest"],
    }
    assert late_menus["evidence_digest"] == digest_mapping(
        late_menus, "evidence_digest"
    )
    assert set(late_menus["source_bindings"]) == (
        single_workspace_late_review_menus_superseded_files
    )
    for name, expected in late_menus["source_bindings"].items():
        if name in (
            single_workspace_ci_download_superseded_files
            | single_workspace_ci_caption_safearea_superseded_files
        ):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(late_menus["checks"].values())
    finding_ids = {item["thread_id"] for item in
                   late_menus["check_evidence"]["codex_review_findings"]}
    assert finding_ids == {
        "PRRT_kwDOTGqvHc6qjHXz",
        "PRRT_kwDOTGqvHc6qjHYA",
    }
    assert late_menus["check_evidence"]["unsupported_details_red"]["failed_cases"] == 5
    green = late_menus["check_evidence"]["focused_green"]
    assert green["native_cases"] == 6 and green["details_cases"] == 5
    browser = late_menus["check_evidence"]["browser_smoke"]
    assert browser["passed_count"] == 27 and browser["failed_count"] == 0
    assert late_menus["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    red = late_menus["check_evidence"]["native_menu_red"]["cases"]
    assert all(item["left"] < 0 for item in red) and len(red) == 2
    visual = late_menus["visual_readback"]
    assert visual["case_count"] == 3 and len(visual["screenshots"]) == 3
    content = (ROOT / visual["path"]).read_bytes()
    assert hashlib.sha256(content).hexdigest() == visual["sha256"]
    report = json.loads(content)
    assert report["functional_head"] == late_menus["functional_head"]
    assert report["schema_version"] == visual["schema_version"]
    assert len(report["cases"]) == 3
    assert {(tuple(c["viewport"]),c["safe_insets"]["left"],c["safe_insets"]["right"])
            for c in report["cases"]} == {
        ((390,844),80,64), ((320,700),64,80), ((640,720),80,80),
    }
    for case in report["cases"]:
        entry = visual["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_LATE_REVIEW_MENUS_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert len(png) == entry["size"] == case["screenshot_bytes"]
        assert hashlib.sha256(png).hexdigest() == entry["sha256"] == case[
            "screenshot_sha256"
        ]
        assert case["edit_menu_safe_left_clearance"] >= 0
        assert case["edit_menu_safe_right_clearance"] >= 0
        assert case["menu"]["left"] >= case["safe_insets"]["left"]
        assert case["menu"]["right"] <= case["viewport"][0] - case[
            "safe_insets"
        ]["right"]
    # Keep the predecessor's immutable native stylesheet digest distinct from
    # the successor's changed production stylesheet.
    assert visual["native_source_css_sha256"] == (
        "1af50ed47c7c4046b569ac53b4f322f23f71ed1057280e67dee5602f1ad8710e"
    )

    # The current mobile download caption has a new production revision; the
    # previous accepted screenshots remain immutable and do not inherit PASS.
    download_path = SCHAUBILD_SINGLE_WORKSPACE_CI_DOWNLOAD_EVIDENCE / "acceptance-receipt.json"
    ci_download = json.loads(download_path.read_text(encoding="utf-8"))
    assert ci_download["schema_version"] == (
        "schauwerk-schaubild-single-workspace-ci-download.v1"
    )
    assert ci_download["functional_head"] == (
        "3f04561d3a1376e052e075b191b92b1f9bd6900e"
    )
    assert ci_download["parent_evidence"] == {
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-late-review-menus-20261008/"
            "acceptance-receipt.json"
        ),
        "schema_version": late_menus["schema_version"],
        "file_sha256": hashlib.sha256(late_path.read_bytes()).hexdigest(),
        "evidence_digest": late_menus["evidence_digest"],
    }
    assert ci_download["evidence_digest"] == digest_mapping(
        ci_download, "evidence_digest"
    )
    assert set(ci_download["source_bindings"]) == (
        single_workspace_ci_download_superseded_files
    )
    for name, expected in ci_download["source_bindings"].items():
        if name in single_workspace_ci_caption_safearea_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(ci_download["checks"].values())
    checks = ci_download["check_evidence"]
    assert checks["prior_remote_red"]["python"] == "3.12"
    assert checks["prior_remote_red"]["failed_cases"] == 5
    assert checks["prior_remote_red"]["job_id"] == 113534469036
    assert checks["local_browser_green"]["case_count"] == 27
    assert checks["local_browser_green"]["failed_count"] == 0
    assert checks["static_green"]["test_count"] == 2
    assert checks["visual_acceptance"]["decision"] == "accepted"
    final_info = ci_download["visual_readback"]
    assert final_info["case_count"] == len(final_info["screenshots"]) == 5
    final_raw = (ROOT / final_info["path"]).read_bytes()
    assert hashlib.sha256(final_raw).hexdigest() == final_info["sha256"]
    final_visual = json.loads(final_raw)
    assert final_visual["functional_head"] == ci_download["functional_head"]
    assert final_visual["schema_version"] == final_info["schema_version"]
    assert len(final_visual["cases"]) == 5
    for name, expected in final_visual["source_bindings"].items():
        if name in (single_workspace_ci_caption_safearea_superseded_files
                    | single_workspace_review_p2_superseded_files
                    | single_workspace_pinch_save_superseded_files
                    | single_workspace_host_retry_superseded_files
                    | single_workspace_ci_save_font_superseded_files
                    | single_workspace_legacy_tools_superseded_files):
            continue
        assert _historical_source_sha256(name) == expected
    assert {
        (c["width"], c["height"], c["simulated_safe_inset"]["left"],
         c["simulated_safe_inset"]["right"])
        for c in final_visual["cases"]
    } == {
        (320, 700, 0, 0), (320, 700, 0, 44), (320, 700, 44, 0),
        (390, 844, 0, 44), (390, 844, 44, 0),
    }
    for case in final_visual["cases"]:
        image = final_info["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_CI_DOWNLOAD_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert len(png) == image["bytes"] == case["screenshot_bytes"]
        assert hashlib.sha256(png).hexdigest() == image["sha256"] == case[
            "screenshot_sha256"
        ]
        geometry = case["geometry"]
        assert geometry["caption_display"] == "none"
        assert geometry["download_scroll_width"] <= geometry["download_client_width"] + 1
        assert geometry["aria"] == geometry["label"] == "Originalprojekt speichern"
        assert geometry["short"] == '"Speichern"'
        left = case["simulated_safe_inset"]["left"]
        right = case["simulated_safe_inset"]["right"]
        assert geometry["bar"]["left"] >= left - 0.5
        assert geometry["bar"]["right"] <= case["width"] - right + 0.5
        assert geometry["popover"]["left"] >= left - 0.5
        assert geometry["popover"]["right"] <= case["width"] - right + 0.5
        assert abs(geometry["stage"]["width"] - case["width"]) < 1
        assert abs(geometry["stage"]["height"] - case["height"]) < 1
    assert final_info["native_css_sha256"] == visual["native_source_css_sha256"]

    # Accept only the exact final post-caption + Native safe-area revision.
    final_path = (
        SCHAUBILD_SINGLE_WORKSPACE_CI_CAPTION_SAFEAREA_EVIDENCE
        / "acceptance-receipt.json"
    )
    final = json.loads(final_path.read_text(encoding="utf-8"))
    assert final["schema_version"] == (
        "schauwerk-schaubild-single-workspace-ci-caption-safearea.v1"
    )
    assert final["functional_head"] == (
        "d6e10ec63c9999f3b21a0a313d762cba341dc14b"
    )
    assert final["parent_evidence"] == {
        "path": str(download_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(download_path.read_bytes()).hexdigest(),
        "evidence_digest": ci_download["evidence_digest"],
        "schema_version": ci_download["schema_version"],
    }
    assert final["evidence_digest"] == digest_mapping(final, "evidence_digest")
    assert set(final["source_bindings"]) == (
        single_workspace_ci_caption_safearea_superseded_files
    )
    for name, expected in final["source_bindings"].items():
        if name in (single_workspace_status_autofit_superseded_files
                    | single_workspace_embedded_host_superseded_files
                    | single_workspace_review_p2_superseded_files
                    | single_workspace_host_retry_superseded_files
                    | single_workspace_ci_save_font_superseded_files
                    | single_workspace_legacy_tools_superseded_files):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(final["checks"].values())
    assert final["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    assert final["check_evidence"]["native_green"]["passed_count"] == 6
    assert final["check_evidence"]["prior_remote_ci_failure"]["python"] == "3.12"
    assert final["check_evidence"]["prior_remote_ci_failure"]["failed_cases"] == 5
    from schauwerk.resources.native_viewer.assets import ASSETS as current_native

    current_native_css_sha = hashlib.sha256(
        current_native["styles.css"].encode("utf-8")
    ).hexdigest()
    # Historic CDP captures are bound to their immutable original CSS revision.
    # New production CSS is checked against the new acceptance source digest.
    native_css_sha = json.loads(
        (SCHAUBILD_SINGLE_WORKSPACE_POINTER_OWNER_EVIDENCE
         / "acceptance-receipt.json").read_text(encoding="utf-8")
    )["visual_readbacks"]["drag"]["native_css_sha256"]
    assert current_native_css_sha != native_css_sha
    old_final_native_css_sha = final["visual_readbacks"]["native"]["native_styles_sha256"]
    assert old_final_native_css_sha != final_info["native_css_sha256"]
    assert native_css_sha != old_final_native_css_sha
    expected_cases = {
        "host": {
            (320, 700, 0, 0), (320, 700, 44, 0), (320, 700, 0, 44),
            (390, 844, 44, 0), (390, 844, 0, 44),
        },
        "native": {
            (320, 700, 64, 80), (390, 844, 80, 64), (640, 720, 80, 80),
        },
    }
    for kind, meta in final["visual_readbacks"].items():
        assert kind in expected_cases
        payload = (ROOT / meta["path"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == meta["sha256"]
        readback = json.loads(payload)
        assert readback["schema_version"] == meta["schema_version"]
        assert readback["functional_head"] == final["functional_head"]
        assert len(readback["cases"]) == meta["case_count"] == len(
            meta["screenshots"]
        )
        assert meta["native_styles_sha256"] == old_final_native_css_sha
        css_binding = (
            readback["native_child_styles_sha256"]
            if kind == "host" else readback["native_styles_sha256"]
        )
        assert css_binding == old_final_native_css_sha
        for name, sha in readback["source_bindings"].items():
            if name in (single_workspace_status_autofit_superseded_files
                        | single_workspace_embedded_host_superseded_files
                        | single_workspace_review_p2_superseded_files
                        | single_workspace_pinch_save_superseded_files
                        | single_workspace_host_retry_superseded_files
                        | single_workspace_ci_save_font_superseded_files
                        | single_workspace_legacy_tools_superseded_files):
                continue
            assert _historical_source_sha256(name) == sha
        seen_cases = set()
        for case in readback["cases"]:
            area = (
                case["simulated_safe_inset"]
                if kind == "host" else case["safe_area"]
            )
            width, height = case["width"], case["height"]
            seen_cases.add((width, height, area["left"], area["right"]))
            entry = meta["screenshots"][case["screenshot_file"]]
            assert entry["viewport"] == [width, height]
            assert entry["safe_area"] == area
            png = (
                SCHAUBILD_SINGLE_WORKSPACE_CI_CAPTION_SAFEAREA_EVIDENCE
                / case["screenshot_file"]
            ).read_bytes()
            assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
            assert int.from_bytes(png[16:20], "big") == width
            assert int.from_bytes(png[20:24], "big") == height
            assert len(png) == entry["bytes"] == case["screenshot_bytes"]
            assert (
                hashlib.sha256(png).hexdigest()
                == entry["sha256"]
                == case["screenshot_sha256"]
            )
            geom = case["geometry"]
            assert geom["bar"]["left"] >= area["left"] - 0.5
            assert geom["bar"]["right"] <= width - area["right"] + 0.5
            assert abs(geom["stage"]["width"] - width) < 1
            assert abs(geom["stage"]["height"] - height) < 1
            if kind == "host":
                assert geom["short"] == "Speichern"
                assert geom["short_display"] == "block"
                assert geom["caption_display"] == "none"
                assert geom["aria"] == geom["label"] == "Originalprojekt speichern"
                assert geom["pseudo_content"] == "none"
                assert geom["download_scroll_width"] <= geom["download_client_width"] + 1
                assert geom["short_scroll_width"] <= geom["short_client_width"] + 1
                assert geom["popover"]["left"] >= area["left"] - 0.5
                assert geom["popover"]["right"] <= width - area["right"] + 0.5
                assert all(
                    item["left"] >= area["left"] - 0.5
                    and item["right"] <= width - area["right"] + 0.5
                    for item in geom["controls"]
                )
            else:
                assert geom["footer"]["left"] >= area["left"] - 0.5
                assert geom["footer"]["right"] <= width - area["right"] + 0.5
                assert geom["edit_menu"]["left"] >= area["left"] - 0.5
                assert geom["edit_menu"]["right"] <= width - area["right"] + 0.5
                assert all(
                    item["left"] >= area["left"] - 0.5
                    and item["right"] <= width - area["right"] + 0.5
                    for item in geom["targets"]
                )
                assert geom["selection_text_length"] >= 100
                if width == 390:
                    assert geom["view"]["height"] <= 100
        assert seen_cases == expected_cases[kind]
    # Rejected/staging screenshots are bound as historical bytes, never granted
    # the final acceptance or treated as a current source.
    unaccepted = final["check_evidence"]["before_unaccepted"]
    assert len(unaccepted) == 3
    for predecessor in unaccepted:
        raw_before = (ROOT / predecessor["path"]).read_bytes()
        assert hashlib.sha256(raw_before).hexdigest() == predecessor["file_sha256"]
        observed = json.loads(raw_before)
        assert observed["functional_head"] == predecessor["functional_head"]
        assert "not inherited" in predecessor["acceptance"]
        for case in observed["cases"]:
            image = (ROOT / predecessor["path"]).parent / case["screenshot_file"]
            assert hashlib.sha256(image.read_bytes()).hexdigest() == (
                case["screenshot_sha256"]
            )

    # The accepted d6e10ec visual package is historical, not inherited after
    # the Native hosted mobile prompt width/source changed at 1e1b1e8.
    prompt_path = (
        SCHAUBILD_SINGLE_WORKSPACE_MOBILE_PROMPT_WIDTH_EVIDENCE
        / "acceptance-receipt.json"
    )
    prompt_acceptance = json.loads(prompt_path.read_text(encoding="utf-8"))
    assert prompt_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-mobile-prompt-width.v1"
    )
    assert prompt_acceptance["functional_head"] == (
        "1e1b1e82dc7b5de16c755a97e9224b803026fc59"
    )
    assert prompt_acceptance["parent_evidence"] == {
        "path": str(final_path.relative_to(ROOT)),
        "schema_version": final["schema_version"],
        "file_sha256": hashlib.sha256(final_path.read_bytes()).hexdigest(),
        "evidence_digest": final["evidence_digest"],
    }
    assert prompt_acceptance["evidence_digest"] == digest_mapping(
        prompt_acceptance, "evidence_digest"
    )
    assert set(prompt_acceptance["source_bindings"]) == (
        single_workspace_mobile_prompt_width_superseded_files
    )
    for name, sha in prompt_acceptance["source_bindings"].items():
        if name in (single_workspace_status_autofit_superseded_files
                    | single_workspace_embedded_host_superseded_files
                    | single_workspace_review_p2_superseded_files
                    | single_workspace_pinch_save_superseded_files
                    | single_workspace_host_retry_superseded_files
                    | single_workspace_ci_save_font_superseded_files
                    | single_workspace_legacy_tools_superseded_files):
            continue
        assert _historical_source_sha256(name) == sha
    assert all(prompt_acceptance["checks"].values())
    prompt_checks = prompt_acceptance["check_evidence"]
    assert prompt_checks["prior_local_red"]["failed_count"] == 3
    assert prompt_checks["focused_browser_green"]["passed_count"] == 11
    assert prompt_checks["focused_browser_green"]["failed_count"] == 0
    assert prompt_checks["visual_acceptance"]["decision"] == "accepted"
    prompt_expected_cases = {
        "host": {
            (320, 700, 0, 0), (320, 700, 44, 0), (320, 700, 0, 44),
            (390, 844, 44, 0), (390, 844, 0, 44),
        },
        "native": {
            (320, 700, 64, 80), (390, 844, 80, 64), (640, 720, 80, 80),
        },
        "process": {
            (320, 700, 0, 0), (320, 700, 44, 0), (320, 700, 0, 44),
        },
    }
    assert set(prompt_acceptance["visual_readbacks"]) == set(prompt_expected_cases)
    for kind, meta in prompt_acceptance["visual_readbacks"].items():
        payload = (ROOT / meta["path"]).read_bytes()
        assert hashlib.sha256(payload).hexdigest() == meta["sha256"]
        readback = json.loads(payload)
        assert readback["schema_version"] == meta["schema_version"]
        assert readback["functional_head"] == prompt_acceptance["functional_head"]
        assert len(readback["cases"]) == meta["case_count"] == len(
            meta["screenshots"]
        )
        assert meta["native_css_sha256"] == native_css_sha
        actual_css_binding = (
            readback["native_styles_sha256"]
            if kind == "native" else readback["native_child_styles_sha256"]
        )
        assert actual_css_binding == native_css_sha
        for name, sha in readback["source_bindings"].items():
            if name in (single_workspace_status_autofit_superseded_files
                        | single_workspace_embedded_host_superseded_files
                        | single_workspace_review_p2_superseded_files
                        | single_workspace_pinch_save_superseded_files
                        | single_workspace_host_retry_superseded_files
                        | single_workspace_ci_save_font_superseded_files
                        | single_workspace_legacy_tools_superseded_files):
                continue
            assert _historical_source_sha256(name) == sha
        covered = set()
        for case in readback["cases"]:
            area = (
                case["safe_area"] if kind == "native"
                else case["simulated_safe_inset"]
            )
            width, height = case["width"], case["height"]
            key = (width, height, area["left"], area["right"])
            assert key not in covered
            covered.add(key)
            evidence_png = (
                SCHAUBILD_SINGLE_WORKSPACE_MOBILE_PROMPT_WIDTH_EVIDENCE
                / case["screenshot_file"]
            ).read_bytes()
            bound = meta["screenshots"][case["screenshot_file"]]
            assert bound["viewport"] == [width, height]
            assert bound["safe_area"] == area
            assert evidence_png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
            assert int.from_bytes(evidence_png[16:20], "big") == width
            assert int.from_bytes(evidence_png[20:24], "big") == height
            assert len(evidence_png) == bound["bytes"] == case["screenshot_bytes"]
            assert (
                hashlib.sha256(evidence_png).hexdigest()
                == bound["sha256"] == case["screenshot_sha256"]
            )
            geom = case["geometry"]
            assert abs(geom["stage"]["width"] - width) < 1
            assert abs(geom["stage"]["height"] - height) < 1
            usable_right = width - area["right"]
            if kind == "host":
                assert geom["bar"]["left"] >= area["left"] - 0.5
                assert geom["bar"]["right"] <= usable_right + 0.5
                assert geom["popover"]["left"] >= area["left"] - 0.5
                assert geom["popover"]["right"] <= usable_right + 0.5
                assert geom["aria"] == geom["label"] == "Originalprojekt speichern"
                assert geom["short"] == "Speichern"
                assert geom["short_display"] == "block"
                assert geom["caption_display"] == "none"
                assert geom["pseudo_content"] == "none"
                assert geom["download_scroll_width"] <= geom["download_client_width"] + 1
                assert geom["short_scroll_width"] <= geom["short_client_width"] + 1
                assert all(
                    x["left"] >= area["left"] - 0.5
                    and x["right"] <= usable_right + 0.5
                    for x in geom["controls"]
                )
            elif kind == "native":
                for name in ("bar", "footer", "edit_menu"):
                    assert geom[name]["left"] >= area["left"] - 0.5
                    assert geom[name]["right"] <= usable_right + 0.5
                assert all(
                    x["left"] >= area["left"] - 0.5
                    and x["right"] <= usable_right + 0.5
                    for x in geom["targets"]
                )
                if width == 390:
                    assert geom["view"]["height"] <= 100
            else:
                assert geom["status_text"] == "Ziel für die neue Verbindung auswählen"
                assert geom["status"]["width"] >= 160
                assert geom["status"]["height"] >= 20
                assert geom["status_scroll_width"] <= geom["status_client_width"] + 1
                assert geom["status_scroll_height"] <= geom["status_client_height"] + 1
                assert geom["overlap_area"] <= 0.5
                assert geom["visibility"] == "visible"
                assert geom["host_bar"]["left"] >= area["left"] - 0.5
                assert geom["host_bar"]["right"] <= usable_right + 0.5
        assert covered == prompt_expected_cases[kind]
    # The 088269c status-autofit revision supersedes two exact source/test SHA
    # bindings without inheriting the prior prompt-width visual acceptance.
    status_path = (
        SCHAUBILD_SINGLE_WORKSPACE_STATUS_AUTOFIT_EVIDENCE
        / "acceptance-receipt.json"
    )
    status_acceptance = json.loads(status_path.read_text(encoding="utf-8"))
    assert status_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-status-autofit.v1"
    )
    assert status_acceptance["functional_head"] == (
        "088269c96f8bdb63b3f7fe0ae964e5c4ddbd5394"
    )
    assert status_acceptance["parent_evidence"] == {
        "path": str(prompt_path.relative_to(ROOT)),
        "schema_version": prompt_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(prompt_path.read_bytes()).hexdigest(),
        "evidence_digest": prompt_acceptance["evidence_digest"],
    }
    assert status_acceptance["evidence_digest"] == digest_mapping(
        status_acceptance, "evidence_digest"
    )
    assert set(status_acceptance["source_bindings"]) == (
        single_workspace_status_autofit_superseded_files
    )
    for name, expected in status_acceptance["source_bindings"].items():
        if name in single_workspace_status_drag_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(status_acceptance["checks"].values())
    assert status_acceptance["check_evidence"]["prior_local_red"]["task_id"] == (
        "e481f696f319476c9a94416b"
    )
    assert status_acceptance["check_evidence"]["focused_browser_green"]["passed_count"] == 2
    assert status_acceptance["check_evidence"]["focused_browser_green"]["failed_count"] == 0
    assert status_acceptance["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    status_meta = status_acceptance["visual_readbacks"]["status_fit"]
    assert set(status_acceptance["visual_readbacks"]) == {"status_fit"}
    status_raw = (ROOT / status_meta["path"]).read_bytes()
    assert hashlib.sha256(status_raw).hexdigest() == status_meta["sha256"]
    status_readback = json.loads(status_raw)
    assert status_readback["schema_version"] == status_meta["schema_version"]
    assert status_readback["functional_head"] == status_acceptance["functional_head"]
    assert status_readback["source_bindings"] == status_acceptance["source_bindings"]
    assert status_meta["native_css_sha256"] == native_css_sha
    assert status_readback["native_child_styles_sha256"] == native_css_sha
    assert len(status_readback["cases"]) == status_meta["case_count"] == 4
    expected_status_cases = {
        (320, 700, 0, 0), (320, 700, 44, 0),
        (390, 844, 44, 0), (390, 844, 0, 44),
    }
    covered_status_cases = set()
    for case in status_readback["cases"]:
        area = case["simulated_safe_inset"]
        width, height = case["width"], case["height"]
        key = (width, height, area["left"], area["right"])
        assert key in expected_status_cases and key not in covered_status_cases
        covered_status_cases.add(key)
        bound = status_meta["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_STATUS_AUTOFIT_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert bound["safe_area"] == area and bound["viewport"] == [width, height]
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        geometry = case["geometry"]
        assert geometry["status_text"].startswith("Produktgrenze erreicht")
        assert geometry["bar_after"]["bottom"] - geometry["bar_before"]["bottom"] > 1
        assert geometry["clearance_after"] >= 8
        assert geometry["status_scroll_width"] <= geometry["status_client_width"] + 1
        assert geometry["status_scroll_height"] <= geometry["status_client_height"] + 1
        assert geometry["overlap_area"] <= 0.5
        assert geometry["visibility"] == "visible"
        assert abs(geometry["stage"]["width"] - width) < 1
        assert abs(geometry["stage"]["height"] - height) < 1
        assert geometry["host_bar"]["left"] >= area["left"] - 0.5
        assert geometry["host_bar"]["right"] <= width - area["right"] + 0.5
    assert covered_status_cases == expected_status_cases
    # New 9013357 drag interaction explicitly supersedes the two source/test
    # bindings of 088269c; no visual acceptance transfers automatically.
    drag_path = (
        SCHAUBILD_SINGLE_WORKSPACE_STATUS_DRAG_EVIDENCE / "acceptance-receipt.json"
    )
    drag_acceptance = json.loads(drag_path.read_text(encoding="utf-8"))
    assert drag_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-drag-status.v1"
    )
    assert drag_acceptance["functional_head"] == (
        "901335742df80f2e6169f6e921e34b24f51d78fc"
    )
    assert drag_acceptance["parent_evidence"] == {
        "path": str(status_path.relative_to(ROOT)),
        "schema_version": status_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(status_path.read_bytes()).hexdigest(),
        "evidence_digest": status_acceptance["evidence_digest"],
    }
    assert drag_acceptance["evidence_digest"] == digest_mapping(
        drag_acceptance, "evidence_digest"
    )
    assert set(drag_acceptance["source_bindings"]) == (
        single_workspace_status_drag_superseded_files
    )
    for name, sha in drag_acceptance["source_bindings"].items():
        if name in single_workspace_gesture_cancel_superseded_files:
            continue
        assert _historical_source_sha256(name) == sha
    assert all(drag_acceptance["checks"].values())
    drag_checks = drag_acceptance["check_evidence"]
    assert drag_checks["prior_local_red"]["task_id"] == "5cf36257993c46089c23a17f"
    assert drag_checks["focused_browser_green"]["passed_count"] == 3
    assert drag_checks["focused_browser_green"]["failed_count"] == 0
    assert drag_checks["visual_acceptance"]["decision"] == "accepted"
    assert set(drag_acceptance["visual_readbacks"]) == {"drag"}
    drag_meta = drag_acceptance["visual_readbacks"]["drag"]
    drag_raw = (ROOT / drag_meta["path"]).read_bytes()
    assert hashlib.sha256(drag_raw).hexdigest() == drag_meta["sha256"]
    drag_readback = json.loads(drag_raw)
    assert drag_readback["schema_version"] == drag_meta["schema_version"]
    assert drag_readback["functional_head"] == drag_acceptance["functional_head"]
    assert drag_readback["source_bindings"] == drag_acceptance["source_bindings"]
    assert drag_meta["native_css_sha256"] == native_css_sha
    assert drag_readback["native_child_styles_sha256"] == native_css_sha
    assert len(drag_readback["cases"]) == drag_meta["case_count"] == 2
    expected_drag_cases = {(390, 844, 44, 0), (390, 844, 0, 44)}
    covered_drag_cases = set()
    for case in drag_readback["cases"]:
        area = case["simulated_safe_inset"]
        width, height = case["width"], case["height"]
        key = (width, height, area["left"], area["right"])
        assert key in expected_drag_cases and key not in covered_drag_cases
        covered_drag_cases.add(key)
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_STATUS_DRAG_EVIDENCE / case["screenshot_file"]
        ).read_bytes()
        bound = drag_meta["screenshots"][case["screenshot_file"]]
        assert bound["viewport"] == [width, height]
        assert bound["safe_area"] == area
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        geom = case["geometry"]
        assert geom["status_text"] == "Position geändert · Verbindungen angepasst"
        assert geom["view_before"] == geom["view_during"] == geom["view_after"]
        assert geom["node_move_px"] >= 20
        assert geom["active_drag"] is True
        assert geom["bar_during"]["bottom"] - geom["bar_before"]["bottom"] >= 20
        assert geom["status_scroll_width"] <= geom["status_client_width"] + 1
        assert geom["status_scroll_height"] <= geom["status_client_height"] + 1
        assert geom["overlap_area"] <= 0.5 and geom["visibility"] == "visible"
        assert abs(geom["stage"]["width"] - width) < 1
        assert abs(geom["stage"]["height"] - height) < 1
        assert geom["host_bar"]["left"] >= area["left"] - 0.5
        assert geom["host_bar"]["right"] <= width - area["right"] + 0.5
    assert covered_drag_cases == expected_drag_cases
    # The 4fe085f gesture correction is a newly accepted revision, not an
    # inheritance of the previous status-drag visual acceptance.
    gesture_path = (
        SCHAUBILD_SINGLE_WORKSPACE_GESTURE_CANCEL_EVIDENCE
        / "acceptance-receipt.json"
    )
    gesture_acceptance = json.loads(gesture_path.read_text(encoding="utf-8"))
    assert gesture_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-gesture-cancel.v1"
    )
    assert gesture_acceptance["functional_head"] == (
        "4fe085ffc9f9d2e9635f62581c789b6b65a921df"
    )
    assert gesture_acceptance["parent_evidence"] == {
        "path": str(drag_path.relative_to(ROOT)),
        "schema_version": drag_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(drag_path.read_bytes()).hexdigest(),
        "evidence_digest": drag_acceptance["evidence_digest"],
    }
    assert gesture_acceptance["evidence_digest"] == digest_mapping(
        gesture_acceptance, "evidence_digest"
    )
    assert set(gesture_acceptance["source_bindings"]) == (
        single_workspace_gesture_cancel_superseded_files
    )
    for name, digest in gesture_acceptance["source_bindings"].items():
        if name in single_workspace_pointer_owner_superseded_files:
            continue
        assert _historical_source_sha256(name) == digest
    assert all(gesture_acceptance["checks"].values())
    assert gesture_acceptance["check_evidence"]["prior_local_red"]["task_id"] == (
        "157f8573df4845e99b0f859a"
    )
    assert gesture_acceptance["check_evidence"]["focused_browser_green"]["passed_count"] == 3
    assert gesture_acceptance["check_evidence"]["focused_browser_green"]["failed_count"] == 0
    assert gesture_acceptance["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    assert set(gesture_acceptance["visual_readbacks"]) == {"drag"}
    gesture_meta = gesture_acceptance["visual_readbacks"]["drag"]
    gesture_raw = (ROOT / gesture_meta["path"]).read_bytes()
    assert hashlib.sha256(gesture_raw).hexdigest() == gesture_meta["sha256"]
    gesture_readback = json.loads(gesture_raw)
    assert gesture_readback["schema_version"] == gesture_meta["schema_version"]
    assert gesture_readback["functional_head"] == gesture_acceptance["functional_head"]
    assert gesture_readback["source_bindings"] == gesture_acceptance["source_bindings"]
    assert gesture_meta["native_css_sha256"] == native_css_sha
    assert gesture_readback["native_child_styles_sha256"] == native_css_sha
    assert len(gesture_readback["cases"]) == gesture_meta["case_count"] == 2
    gesture_seen = set()
    for case in gesture_readback["cases"]:
        area = case["simulated_safe_inset"]
        width, height = case["width"], case["height"]
        key = (width, height, area["left"], area["right"])
        assert key in {(390, 844, 44, 0), (390, 844, 0, 44)}
        assert key not in gesture_seen
        gesture_seen.add(key)
        bound = gesture_meta["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_GESTURE_CANCEL_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert bound["viewport"] == [width, height]
        assert bound["safe_area"] == area
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        geom = case["geometry"]
        assert geom["status_text"] == "Position geändert · Verbindungen angepasst"
        assert geom["view_before"] == geom["view_during"] == geom["view_after"]
        assert geom["node_move_px"] >= 20 and geom["active_drag"] is True
        assert geom["bar_during"]["bottom"] - geom["bar_before"]["bottom"] >= 20
        assert geom["status_scroll_width"] <= geom["status_client_width"] + 1
        assert geom["status_scroll_height"] <= geom["status_client_height"] + 1
        assert geom["overlap_area"] <= 0.5 and geom["visibility"] == "visible"
        assert abs(geom["stage"]["width"] - width) < 1
        assert abs(geom["stage"]["height"] - height) < 1
        assert geom["host_bar"]["left"] >= area["left"] - 0.5
        assert geom["host_bar"]["right"] <= width - area["right"] + 0.5
    assert gesture_seen == {(390, 844, 44, 0), (390, 844, 0, 44)}
    # The 50dc336 pointer-owner invariant requires independent new visual
    # acceptance; the previous gesture-cancel revision remains immutable.
    owner_path = (
        SCHAUBILD_SINGLE_WORKSPACE_POINTER_OWNER_EVIDENCE
        / "acceptance-receipt.json"
    )
    owner_acceptance = json.loads(owner_path.read_text(encoding="utf-8"))
    assert owner_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-pointer-owner.v1"
    )
    assert owner_acceptance["functional_head"] == (
        "50dc336282efbbfd3f8d86522b59c70946b28f13"
    )
    assert owner_acceptance["parent_evidence"] == {
        "path": str(gesture_path.relative_to(ROOT)),
        "schema_version": gesture_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(gesture_path.read_bytes()).hexdigest(),
        "evidence_digest": gesture_acceptance["evidence_digest"],
    }
    assert owner_acceptance["evidence_digest"] == digest_mapping(
        owner_acceptance, "evidence_digest"
    )
    assert set(owner_acceptance["source_bindings"]) == (
        single_workspace_pointer_owner_superseded_files
    )
    for name, sha in owner_acceptance["source_bindings"].items():
        if name in (single_workspace_tap_autofit_superseded_files
                    | single_workspace_embedded_host_superseded_files):
            continue
        assert _historical_source_sha256(name) == sha
    assert all(owner_acceptance["checks"].values())
    assert owner_acceptance["check_evidence"]["prior_local_red"]["task_id"] == (
        "f8f11e18f2b94371a4f2b8c5"
    )
    assert owner_acceptance["check_evidence"]["focused_browser_green"]["passed_count"] == 3
    assert owner_acceptance["check_evidence"]["focused_browser_green"]["failed_count"] == 0
    assert owner_acceptance["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    assert set(owner_acceptance["visual_readbacks"]) == {"drag"}
    owner_meta = owner_acceptance["visual_readbacks"]["drag"]
    owner_raw = (ROOT / owner_meta["path"]).read_bytes()
    assert hashlib.sha256(owner_raw).hexdigest() == owner_meta["sha256"]
    owner_readback = json.loads(owner_raw)
    assert owner_readback["schema_version"] == owner_meta["schema_version"]
    assert owner_readback["functional_head"] == owner_acceptance["functional_head"]
    assert owner_readback["source_bindings"] == owner_acceptance["source_bindings"]
    assert owner_meta["native_css_sha256"] == native_css_sha
    assert owner_readback["native_child_styles_sha256"] == native_css_sha
    assert len(owner_readback["cases"]) == owner_meta["case_count"] == 2
    owner_cases = set()
    for case in owner_readback["cases"]:
        area = case["simulated_safe_inset"]
        width, height = case["width"], case["height"]
        key = (width, height, area["left"], area["right"])
        assert key in {(390, 844, 44, 0), (390, 844, 0, 44)}
        assert key not in owner_cases
        owner_cases.add(key)
        bound = owner_meta["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_POINTER_OWNER_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert bound["viewport"] == [width, height]
        assert bound["safe_area"] == area
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        geom = case["geometry"]
        assert geom["status_text"] == "Position geändert · Verbindungen angepasst"
        assert geom["view_before"] == geom["view_during"] == geom["view_after"]
        assert geom["node_move_px"] >= 20 and geom["active_drag"] is True
        assert geom["bar_during"]["bottom"] - geom["bar_before"]["bottom"] >= 20
        assert geom["status_scroll_width"] <= geom["status_client_width"] + 1
        assert geom["status_scroll_height"] <= geom["status_client_height"] + 1
        assert geom["overlap_area"] <= 0.5 and geom["visibility"] == "visible"
        assert abs(geom["stage"]["width"] - width) < 1
        assert abs(geom["stage"]["height"] - height) < 1
        assert geom["host_bar"]["left"] >= area["left"] - 0.5
        assert geom["host_bar"]["right"] <= width - area["right"] + 0.5
    assert owner_cases == {(390, 844, 44, 0), (390, 844, 0, 44)}
    # The Tap-only / fully-canceled-drag revision has its own visual
    # acceptance. Historical source hashes remain exact for prior revisions.
    tap_path = (
        SCHAUBILD_SINGLE_WORKSPACE_TAP_AUTOFIT_ROLLBACK_EVIDENCE
        / "acceptance-receipt.json"
    )
    tap_acceptance = json.loads(tap_path.read_text(encoding="utf-8"))
    assert tap_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-tap-autofit-rollback.v1"
    )
    assert tap_acceptance["functional_head"] == (
        "25ac38668cfa049489dc5f5715de01c2b9d7192a"
    )
    assert tap_acceptance["parent_evidence"] == {
        "path": str(owner_path.relative_to(ROOT)),
        "schema_version": owner_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(owner_path.read_bytes()).hexdigest(),
        "evidence_digest": owner_acceptance["evidence_digest"],
    }
    assert tap_acceptance["evidence_digest"] == digest_mapping(
        tap_acceptance, "evidence_digest"
    )
    assert set(tap_acceptance["source_bindings"]) == (
        single_workspace_tap_autofit_superseded_files
    )
    for name, sha in tap_acceptance["source_bindings"].items():
        if name in (single_workspace_embedded_host_superseded_files
                    | single_workspace_review_p2_superseded_files):
            continue
        assert _historical_source_sha256(name) == sha
    assert all(tap_acceptance["checks"].values())
    evidence = tap_acceptance["check_evidence"]
    assert evidence["tap_only_red"]["job_id"] == "9832d98768bf"
    assert evidence["canceled_drag_red"]["job_id"] == "2357a906c423"
    assert evidence["focused_green"]["passed_count"] == 1
    assert evidence["focused_green"]["failed_count"] == 0
    assert evidence["browser_smoke_green"]["passed_count"] == 28
    assert evidence["browser_smoke_green"]["failed_count"] == 0
    assert evidence["visual_acceptance"]["decision"] == "accepted"
    assert set(tap_acceptance["visual_readbacks"]) == {"tap_resize"}
    tap_meta = tap_acceptance["visual_readbacks"]["tap_resize"]
    tap_raw = (ROOT / tap_meta["path"]).read_bytes()
    assert hashlib.sha256(tap_raw).hexdigest() == tap_meta["sha256"]
    tap_readback = json.loads(tap_raw)
    assert tap_readback["schema_version"] == tap_meta["schema_version"]
    assert tap_readback["functional_head"] == tap_acceptance["functional_head"]
    assert tap_readback["source_bindings"] == tap_acceptance["source_bindings"]
    assert len(tap_readback["cases"]) == tap_meta["case_count"] == 2
    tap_seen = set()
    for case in tap_readback["cases"]:
        safe = case["simulated_safe_inset"]
        width, height = case["viewport"]
        key = (width, height, safe["left"], safe["right"])
        assert key in {(390, 844, 44, 0), (390, 844, 0, 44)}
        assert key not in tap_seen
        tap_seen.add(key)
        binding = tap_meta["screenshots"][case["screenshot_file"]]
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_TAP_AUTOFIT_ROLLBACK_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png.startswith(bytes([137, 80, 78, 71, 13, 10, 26, 10]))
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == binding["bytes"] == case["screenshot_bytes"]
        assert hashlib.sha256(png).hexdigest() == binding["sha256"] == case["screenshot_sha256"]
        assert binding["viewport"] == [width, height]
        assert binding["safe_area"] == safe
        geom = case["geometry"]
        assert (geom["width"], geom["height"]) == (width, height)
        assert geom["selected"] == "true" and not geom["documentOverflow"]
        assert geom["view"] == case["view_before"]
        assert case["view_after_tap_resize_320"] != case["view_before"]
        assert geom["topMarker"]["top"] >= geom["bar"]["bottom"] + 7.5
        assert geom["node"]["top"] >= geom["bar"]["bottom"] + 7.5
        assert not geom["statusOverflow"] or geom["statusEllipsis"]
        for control in geom["controls"]:
            bounds = control["bounds"]
            assert bounds["left"] >= safe["left"] - 0.5
            assert bounds["right"] <= width - safe["right"] + 0.5
    assert tap_seen == {(390, 844, 44, 0), (390, 844, 0, 44)}

    # New visual acceptance for embedded-host geometry; no old approval inherited.
    host_path = (SCHAUBILD_SINGLE_WORKSPACE_EMBEDDED_HOST_SAFEAREA_EVIDENCE
                 / "acceptance-receipt.json")
    host_acceptance = json.loads(host_path.read_text(encoding="utf-8"))
    assert host_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-embedded-host-safearea.v1"
    )
    assert host_acceptance["functional_head"] == (
        "271b0c988a82d23158c18721a8fb84441f25f3b4"
    )
    assert host_acceptance["parent_evidence"] == {
        "path": str(tap_path.relative_to(ROOT)),
        "schema_version": tap_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(tap_path.read_bytes()).hexdigest(),
        "evidence_digest": tap_acceptance["evidence_digest"],
    }
    assert host_acceptance["evidence_digest"] == digest_mapping(
        host_acceptance, "evidence_digest"
    )
    assert set(host_acceptance["source_bindings"]) == (
        single_workspace_embedded_host_superseded_files
    )
    for name, expected in host_acceptance["source_bindings"].items():
        if name in single_workspace_review_p2_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(host_acceptance["checks"].values())
    assert host_acceptance["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    assert host_acceptance["check_evidence"]["browser_smoke_green"]["passed_count"] == 28
    assert host_acceptance["check_evidence"]["focused_green"]["passed_count"] == 5
    assert host_acceptance["check_evidence"]["capture_green"]["passed_count"] == 2
    assert set(host_acceptance["visual_readbacks"]) == {"host_safearea"}
    host_meta = host_acceptance["visual_readbacks"]["host_safearea"]
    raw_host_readback = (ROOT / host_meta["path"]).read_bytes()
    assert hashlib.sha256(raw_host_readback).hexdigest() == host_meta["sha256"]
    host_readback = json.loads(raw_host_readback)
    assert host_readback["schema_version"] == host_meta["schema_version"]
    assert host_readback["functional_head"] == host_acceptance["functional_head"]
    assert host_readback["source_bindings"] == host_acceptance["source_bindings"]
    assert len(host_readback["cases"]) == host_meta["case_count"] == 2
    host_seen = set()
    for case in host_readback["cases"]:
        area = case["safe_area"]
        width, height = case["viewport"]
        key = (width, height, area["left"], area["right"])
        assert key in {(390, 844, 44, 0), (390, 844, 0, 44)}
        assert key not in host_seen
        host_seen.add(key)
        bound = host_meta["screenshots"][case["screenshot_file"]]
        png = (SCHAUBILD_SINGLE_WORKSPACE_EMBEDDED_HOST_SAFEAREA_EVIDENCE
               / case["screenshot_file"]).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (hashlib.sha256(png).hexdigest()
                == bound["sha256"] == case["screenshot_sha256"])
        readback_file = (SCHAUBILD_SINGLE_WORKSPACE_EMBEDDED_HOST_SAFEAREA_EVIDENCE
                         / case["geometry_readback_file"])
        assert hashlib.sha256(readback_file.read_bytes()).hexdigest() == (
            case["geometry_readback_sha256"]
        )
        assert json.loads(readback_file.read_text(encoding="utf-8"))["geometry"] == case["geometry"]
        g = case["geometry"]["native"]
        assert g["bar"]["left"] >= area["left"] - 0.5
        assert g["bar"]["right"] <= width - area["right"] + 0.5
        assert g["footer"]["left"] >= area["left"] - 0.5
        assert g["footer"]["right"] <= width - area["right"] + 0.5
        assert case["native_footer_host_action_overlap_area"] <= 0.5
        for control in g["controls"]:
            assert control["rect"]["left"] >= area["left"] - 0.5
            assert control["rect"]["right"] <= width - area["right"] + 0.5
    assert host_seen == {(390, 844, 44, 0), (390, 844, 0, 44)}

    # Exact successor after the independent review's three P2 remediations:
    # old visual evidence remains bound to its own unchanged source revision.
    review_p2_path = (
        SCHAUBILD_SINGLE_WORKSPACE_REVIEW_P2_EVIDENCE
        / "acceptance-receipt.json"
    )
    review_p2_acceptance = json.loads(review_p2_path.read_text(encoding="utf-8"))
    assert review_p2_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-review-p2.v1"
    )
    assert review_p2_acceptance["functional_head"] == (
        "cb6dcc148a4f2ff3a49f2052456b94765a07598a"
    )
    assert review_p2_acceptance["parent_evidence"] == {
        "path": str(host_path.relative_to(ROOT)),
        "schema_version": host_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(host_path.read_bytes()).hexdigest(),
        "evidence_digest": host_acceptance["evidence_digest"],
    }
    assert review_p2_acceptance["evidence_digest"] == digest_mapping(
        review_p2_acceptance, "evidence_digest"
    )
    assert set(review_p2_acceptance["source_bindings"]) == (
        single_workspace_review_p2_superseded_files
    )
    for name, expected in review_p2_acceptance["source_bindings"].items():
        if name in (single_workspace_pinch_save_superseded_files
                    | single_workspace_host_retry_superseded_files
                    | single_workspace_ci_save_font_superseded_files
                    | single_workspace_legacy_tools_superseded_files
                    | native_history_harness_superseded_files
                    | native_png_export_test_superseded_files):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(review_p2_acceptance["checks"].values())
    review_evidence = review_p2_acceptance["check_evidence"]
    assert review_evidence["reviewer_p2"]["finding_count"] == 3
    assert review_evidence["focused_green"]["passed_count"] == 7
    assert review_evidence["focused_green"]["failed_count"] == 0
    assert review_evidence["chrome_smoke_green"]["passed_count"] == 28
    assert review_evidence["chrome_smoke_green"]["failed_count"] == 0
    assert review_evidence["visual_acceptance"]["decision"] == "accepted"
    assert set(review_p2_acceptance["visual_readbacks"]) == {"review_p2"}
    review_meta = review_p2_acceptance["visual_readbacks"]["review_p2"]
    review_raw = (ROOT / review_meta["path"]).read_bytes()
    assert hashlib.sha256(review_raw).hexdigest() == review_meta["sha256"]
    review_readback = json.loads(review_raw)
    assert review_readback["schema_version"] == review_meta["schema_version"]
    assert review_readback["functional_head"] == review_p2_acceptance["functional_head"]
    assert review_readback["source_bindings"] == review_p2_acceptance["source_bindings"]
    assert len(review_readback["cases"]) == review_meta["case_count"] == 4
    seen_review_cases = set()
    for case in review_readback["cases"]:
        area = case["safe_area"]
        width, height = case["viewport"]
        stage = case["stage"]
        key = (stage, width, height, area["left"], area["right"])
        assert key in {
            ("native", 390, 844, 44, 0), ("native", 390, 844, 0, 44),
            ("tools", 390, 844, 44, 0), ("tools", 390, 844, 0, 44),
        }
        assert key not in seen_review_cases
        seen_review_cases.add(key)
        bound = review_meta["screenshots"][case["screenshot_file"]]
        assert bound["stage"] == stage
        assert bound["safe_area"] == area
        assert bound["viewport"] == [width, height]
        png = (SCHAUBILD_SINGLE_WORKSPACE_REVIEW_P2_EVIDENCE
               / case["screenshot_file"]).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == case["screenshot_bytes"] == bound["bytes"]
        assert (hashlib.sha256(png).hexdigest()
                == case["screenshot_sha256"] == bound["sha256"])
        geo = (SCHAUBILD_SINGLE_WORKSPACE_REVIEW_P2_EVIDENCE
               / case["geometry_file"]).read_bytes()
        assert hashlib.sha256(geo).hexdigest() == case["geometry_sha256"]
        assert json.loads(geo)["geometry"] == case["geometry"]
        geometry = case["geometry"]
        host = geometry["host"]
        assert host["actionBar"]["left"] >= area["left"] - 0.5
        assert host["actionBar"]["right"] <= width - area["right"] + 0.5
        assert host["stage"]["width"] == width
        assert host["stage"]["height"] == height
        back = next(item for item in host["actions"]
                    if item["selector"] == "#workspaceCloseButton")
        assert back["text"] == "Zurück" and back["accessible"].startswith("Zurück")
        if stage == "tools":
            assert geometry["native"]["active"] is False
            tools = next(item for item in host["actions"]
                         if item["selector"] == ".workspace-tools-menu > summary")
            assert tools["text"] == "Tools" and tools["accessible"].startswith("Tools")
            assert tools["fontPx"] >= 12
            assert tools["textWidth"] <= tools["availableWidth"]
            for item in host["actions"]:
                if item["hidden"]:
                    continue
                rect = item["box"]
                assert rect["left"] >= area["left"] - 0.5
                assert rect["right"] <= width - area["right"] + 0.5
        else:
            native = geometry["native"]
            assert native["active"] is True
            assert len(native["controls"]) == 5
            footer = native["footer"]
            assert footer["left"] >= area["left"] - 0.5
            assert footer["right"] <= width - area["right"] + 0.5
            for item in native["controls"]:
                rect = item["box"]
                assert rect["left"] >= area["left"] - 0.5
                assert rect["right"] <= width - area["right"] + 0.5
            bar = host["actionBar"]
            overlap_width = max(0, min(footer["right"], bar["right"])
                                - max(footer["left"], bar["left"]))
            overlap_height = max(0, min(footer["bottom"], bar["bottom"])
                                 - max(footer["top"], bar["top"]))
            assert overlap_width * overlap_height <= 0.5
    assert len(seen_review_cases) == 4

    # New visually inspected source revision for pinch-jitter and save labeling.
    # Previous PNGs and their original revision bindings remain immutable.
    pinch_save_path = (
        SCHAUBILD_SINGLE_WORKSPACE_PINCH_SAVE_EVIDENCE / "acceptance-receipt.json"
    )
    pinch_save_acceptance = json.loads(
        pinch_save_path.read_text(encoding="utf-8")
    )
    assert pinch_save_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-pinch-save.v1"
    )
    assert pinch_save_acceptance["functional_head"] == (
        "7d906571d24cd73d788251ff529b140fa238604f"
    )
    assert pinch_save_acceptance["parent_evidence"] == {
        "path": str(review_p2_path.relative_to(ROOT)),
        "schema_version": review_p2_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(review_p2_path.read_bytes()).hexdigest(),
        "evidence_digest": review_p2_acceptance["evidence_digest"],
    }
    assert pinch_save_acceptance["evidence_digest"] == digest_mapping(
        pinch_save_acceptance, "evidence_digest"
    )
    assert set(pinch_save_acceptance["source_bindings"]) == (
        single_workspace_pinch_save_superseded_files
    )
    for path, expected in pinch_save_acceptance["source_bindings"].items():
        if path in (single_workspace_host_retry_superseded_files
                    | single_workspace_ci_save_font_superseded_files
                    | single_workspace_legacy_tools_superseded_files
                    | set(_smart_edge_source_proof()["source_bindings"])
                    | set(_edge_first_pinch_source_successor_proof()["source_bindings"])):
            continue
        assert _historical_source_sha256(path) == expected
    assert all(pinch_save_acceptance["checks"].values())
    p2_checks = pinch_save_acceptance["check_evidence"]
    assert p2_checks["independent_prior_p2"]["finding_count"] == 3
    assert p2_checks["focused_green"]["passed_count"] == 5
    assert p2_checks["focused_green"]["failed_count"] == 0
    assert p2_checks["full_chromium_green"]["passed_count"] == 28
    assert p2_checks["full_chromium_green"]["failed_count"] == 0
    assert p2_checks["visual_capture_green"]["passed_count"] == 4
    assert p2_checks["visual_acceptance"]["decision"] == "accepted"
    assert set(pinch_save_acceptance["visual_readbacks"]) == {"pinch_save"}
    pinch_meta = pinch_save_acceptance["visual_readbacks"]["pinch_save"]
    pinch_raw = (ROOT / pinch_meta["path"]).read_bytes()
    assert hashlib.sha256(pinch_raw).hexdigest() == pinch_meta["sha256"]
    pinch_readback = json.loads(pinch_raw)
    assert pinch_readback["schema_version"] == pinch_meta["schema_version"]
    assert pinch_readback["functional_head"] == pinch_save_acceptance["functional_head"]
    assert pinch_readback["source_bindings"] == pinch_save_acceptance["source_bindings"]
    assert len(pinch_readback["cases"]) == pinch_meta["case_count"] == 8
    seen_pinch_cases = set()
    for case in pinch_readback["cases"]:
        stage = case["stage"]
        width, height = case["viewport"]
        safe = case["safe_area"]
        key = (stage, width, height, safe["left"], safe["right"])
        assert key in {
            (kind, w, h, inset_left, inset_right)
            for kind in ("tools", "native")
            for w, h in ((320, 700), (390, 844))
            for inset_left, inset_right in ((44, 0), (0, 44))
        }
        assert key not in seen_pinch_cases
        seen_pinch_cases.add(key)
        binding = pinch_meta["screenshots"][case["screenshot_file"]]
        assert binding["stage"] == stage
        assert binding["viewport"] == [width, height]
        assert binding["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_PINCH_SAVE_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == case["screenshot_bytes"] == binding["bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == case["screenshot_sha256"] == binding["sha256"]
        )
        sidecar = (
            SCHAUBILD_SINGLE_WORKSPACE_PINCH_SAVE_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(sidecar).hexdigest() == case["geometry_sha256"]
        assert json.loads(sidecar)["geometry"] == case["geometry"]
        geom = case["geometry"]
        host = geom["host"]
        assert geom["window"] == {"width": width, "height": height}
        assert host["actionBar"]["left"] >= safe["left"] - 0.5
        assert host["actionBar"]["right"] <= width - safe["right"] + 0.5
        assert abs(host["stage"]["width"] - width) <= 1
        assert abs(host["stage"]["height"] - height) <= 1
        back = next(
            item for item in host["actions"]
            if item["selector"] == "#workspaceCloseButton"
        )
        assert back["text"] == "Zurück" and back["accessible"].startswith("Zurück")
        if stage == "tools":
            assert geom["native"]["active"] is False
            tools = next(
                item for item in host["actions"]
                if item["selector"] == ".workspace-tools-menu > summary"
            )
            save = next(
                item for item in host["actions"]
                if item["selector"] == "#downloadLink"
            )
            assert tools["text"] == "Tools"
            assert tools["accessible"].startswith("Tools")
            assert tools["spanWidth"] + 1 >= tools["textScrollWidth"]
            assert tools["fontPx"] >= 12
            assert save["text"] == "Speichern"
            assert save["accessible"].startswith("Speichern")
            assert save["spanWidth"] + 1 >= save["textScrollWidth"]
            assert not save["hidden"]
            for item in host["actions"]:
                if item["hidden"]:
                    continue
                bounds = item["box"]
                assert bounds["width"] >= 38 and bounds["height"] >= 40
                assert bounds["left"] >= safe["left"] - 0.5
                assert bounds["right"] <= width - safe["right"] + 0.5
        else:
            native = geom["native"]
            assert native["active"] is True
            assert len(native["controls"]) == 5
            footer = native["footer"]
            assert footer["left"] >= safe["left"] - 0.5
            assert footer["right"] <= width - safe["right"] + 0.5
            for item in native["controls"]:
                bounds = item["box"]
                assert bounds["left"] >= safe["left"] - 0.5
                assert bounds["right"] <= width - safe["right"] + 0.5
            bar = host["actionBar"]
            overlap_x = max(
                0, min(footer["right"], bar["right"])
                - max(footer["left"], bar["left"])
            )
            overlap_y = max(
                0, min(footer["bottom"], bar["bottom"])
                - max(footer["top"], bar["top"])
            )
            assert overlap_x * overlap_y <= 0.5
    assert len(seen_pinch_cases) == 8

    # Exact successor for 621px host-safe Native menu and 320/390px host retry.
    # Parent bytes remain immutable; the latest receipt binds three changed files.
    host_retry_path = (
        SCHAUBILD_SINGLE_WORKSPACE_HOST_RETRY_EVIDENCE / "acceptance-receipt.json"
    )
    host_retry_acceptance = json.loads(
        host_retry_path.read_text(encoding="utf-8")
    )
    assert host_retry_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-host-retry.v1"
    )
    assert host_retry_acceptance["functional_head"] == (
        "6fa626d6fc073d622131339fa97f2e7d65d390dd"
    )
    assert host_retry_acceptance["parent_evidence"] == {
        "path": str(pinch_save_path.relative_to(ROOT)),
        "schema_version": pinch_save_acceptance["schema_version"],
        "file_sha256": hashlib.sha256(pinch_save_path.read_bytes()).hexdigest(),
        "evidence_digest": pinch_save_acceptance["evidence_digest"],
    }
    assert host_retry_acceptance["evidence_digest"] == digest_mapping(
        host_retry_acceptance, "evidence_digest"
    )
    assert set(host_retry_acceptance["source_bindings"]) == (
        single_workspace_host_retry_superseded_files
    )
    for path, sha in host_retry_acceptance["source_bindings"].items():
        if path in (single_workspace_ci_save_font_superseded_files
                    | observation_mode_superseded_files):
            continue
        assert _historical_source_sha256(path) == sha
    assert all(host_retry_acceptance["checks"].values())
    assert host_retry_acceptance["check_evidence"]["visual_acceptance"]["decision"] == "accepted"
    assert host_retry_acceptance["check_evidence"]["full_chromium_green"]["passed_count"] == 29
    assert host_retry_acceptance["check_evidence"]["visual_capture_green"]["case_count"] == 3
    assert set(host_retry_acceptance["visual_readbacks"]) == {"host_retry"}
    host_retry_meta = host_retry_acceptance["visual_readbacks"]["host_retry"]
    assert host_retry_meta["case_count"] == 3
    host_retry_raw = (ROOT / host_retry_meta["path"]).read_bytes()
    assert hashlib.sha256(host_retry_raw).hexdigest() == host_retry_meta["sha256"]
    host_retry_readback = json.loads(host_retry_raw)
    assert host_retry_readback["schema_version"] == host_retry_meta["schema_version"]
    assert host_retry_readback["functional_head"] == host_retry_acceptance["functional_head"]
    assert host_retry_readback["source_bindings"] == host_retry_acceptance["source_bindings"]
    assert len(host_retry_readback["cases"]) == 3
    seen_host_retry = set()
    for case in host_retry_readback["cases"]:
        width, height = case["viewport"]
        safe = case["simulated_safe_area"]
        kind = case["kind"]
        key = (kind, width, height, safe["left"], safe["right"])
        assert key in {
            ("desktop-menu", 621, 720, 80, 80),
            ("embedded-retry", 390, 844, 44, 0),
            ("embedded-retry", 320, 700, 0, 44),
        }
        assert key not in seen_host_retry
        seen_host_retry.add(key)
        shot = host_retry_meta["screenshots"][case["screenshot_file"]]
        assert shot["kind"] == kind and shot["viewport"] == [width, height]
        assert shot["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_HOST_RETRY_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == shot["bytes"] == case["screenshot_bytes"]
        assert hashlib.sha256(png).hexdigest() == shot["sha256"] == case["screenshot_sha256"]
        sidecar = (
            SCHAUBILD_SINGLE_WORKSPACE_HOST_RETRY_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(sidecar).hexdigest() == case["geometry_sha256"]
        assert shot["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(sidecar) == case["geometry"]
        geom = case["geometry"]
        assert geom["pass"] is True
        if kind == "desktop-menu":
            assert geom["childEnvironment"] == {"left": 0, "right": 0}
            assert geom["hostSafe"] == {"left": 80, "right": 80}
            assert geom["menu"]["left"] >= 80
            assert geom["menu"]["right"] <= width - 80
        else:
            assert geom["retry"]["width"] > 0
            assert geom["retryClearance"] >= 8
            assert geom["retry"]["top"] - geom["fittedContentBottom"] == geom["retryClearance"]
    assert len(seen_host_retry) == 3

    # The new mobile visible Save caption revision supersedes exactly two files.
    # Do not mutate the parent or the historical image acceptance.
    ci_save_path = (
        SCHAUBILD_SINGLE_WORKSPACE_CI_SAVE_FONT_EVIDENCE / "acceptance-receipt.json"
    )
    ci_save_acceptance = json.loads(ci_save_path.read_text(encoding="utf-8"))
    assert ci_save_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-ci-save-font.v1"
    )
    assert ci_save_acceptance["functional_head"] == (
        "25c1b8cbdf9879f68593fbcf808579a5f34bd6f5"
    )
    assert ci_save_acceptance["parent_evidence"] == {
        "path": str(host_retry_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(host_retry_path.read_bytes()).hexdigest(),
        "evidence_digest": host_retry_acceptance["evidence_digest"],
        "schema_version": host_retry_acceptance["schema_version"],
    }
    assert ci_save_acceptance["evidence_digest"] == digest_mapping(
        ci_save_acceptance, "evidence_digest"
    )
    assert set(ci_save_acceptance["source_bindings"]) == (
        single_workspace_ci_save_font_superseded_files
    )
    for name, expected in ci_save_acceptance["source_bindings"].items():
        if name in (single_workspace_dual_notch_superseded_files
                    | single_workspace_legacy_tools_superseded_files):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(ci_save_acceptance["checks"].values())
    accept_evidence = ci_save_acceptance["check_evidence"]
    assert accept_evidence["prior_ci_fail"]["failed_cases"] == 5
    assert accept_evidence["focused_browser_green"]["passed_count"] == 5
    assert accept_evidence["full_chromium_green"]["passed_count"] == 29
    assert accept_evidence["visual_acceptance"]["decision"] == "accepted"
    assert set(ci_save_acceptance["visual_readbacks"]) == {"ci_save_font"}
    ci_save_meta = ci_save_acceptance["visual_readbacks"]["ci_save_font"]
    assert ci_save_meta["case_count"] == 4
    raw_ci_save = (ROOT / ci_save_meta["path"]).read_bytes()
    assert hashlib.sha256(raw_ci_save).hexdigest() == ci_save_meta["sha256"]
    ci_save_readback = json.loads(raw_ci_save)
    assert ci_save_readback["schema_version"] == ci_save_meta["schema_version"]
    assert ci_save_readback["functional_head"] == ci_save_acceptance["functional_head"]
    assert ci_save_readback["source_bindings"] == ci_save_acceptance["source_bindings"]
    assert len(ci_save_readback["cases"]) == 4
    seen_ci_save = set()
    for case in ci_save_readback["cases"]:
        width, height = case["viewport"]
        safe = case["safe_area"]
        key = (width, height, safe["left"], safe["right"])
        assert key in {
            (320, 700, 44, 0), (320, 700, 0, 44),
            (390, 844, 44, 0), (390, 844, 0, 44),
        }
        assert key not in seen_ci_save
        seen_ci_save.add(key)
        bound = ci_save_meta["screenshots"][case["screenshot_file"]]
        assert bound["viewport"] == [width, height] and bound["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_CI_SAVE_FONT_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        raw_geo = (
            SCHAUBILD_SINGLE_WORKSPACE_CI_SAVE_FONT_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(raw_geo).hexdigest() == case["geometry_sha256"]
        assert bound["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(raw_geo) == {"geometry": case["geometry"]}
        geo = case["geometry"]
        assert geo["pass"] and geo["shortText"] == "Speichern"
        assert geo["accessible"] == "Speichern: Originalprojekt"
        assert geo["textRoom"] >= 66 and geo["stressWidth"] >= 64
        assert geo["stressPass"] and geo["noTruncation"]
        assert geo["toolbarSafe"] and geo["controlValid"]
        assert geo["hasCanvasFullWidth"]
    assert len(seen_ci_save) == 4

    # New immutable successor: the two updated source/test revisions only.
    dual_notch_path = (
        SCHAUBILD_SINGLE_WORKSPACE_DUAL_NOTCH_EVIDENCE / "acceptance-receipt.json"
    )
    dual_notch_acceptance = json.loads(
        dual_notch_path.read_text(encoding="utf-8")
    )
    assert dual_notch_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-dual-notch.v1"
    )
    assert dual_notch_acceptance["functional_head"] == (
        "789d1ad3a7c559f2565c0b5a483fd4601bb5a4ee"
    )
    assert dual_notch_acceptance["parent_evidence"] == {
        "path": str(ci_save_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(ci_save_path.read_bytes()).hexdigest(),
        "schema_version": ci_save_acceptance["schema_version"],
        "evidence_digest": ci_save_acceptance["evidence_digest"],
    }
    assert dual_notch_acceptance["evidence_digest"] == digest_mapping(
        dual_notch_acceptance, "evidence_digest"
    )
    assert set(dual_notch_acceptance["source_bindings"]) == (
        single_workspace_dual_notch_superseded_files
    )
    for name, expected in dual_notch_acceptance["source_bindings"].items():
        if name in (single_workspace_no_observer_superseded_files
                    | single_workspace_legacy_tools_superseded_files):
            continue
        assert _historical_source_sha256(name) == expected
    assert all(dual_notch_acceptance["checks"].values())
    dual_evidence = dual_notch_acceptance["check_evidence"]
    assert dual_evidence["focused_green"]["passed_count"] == 6
    assert dual_evidence["full_chromium_green"]["passed_count"] == 30
    assert dual_evidence["visual_acceptance"]["decision"] == "accepted"
    assert set(dual_notch_acceptance["visual_readbacks"]) == {"dual_notch"}
    dual_meta = dual_notch_acceptance["visual_readbacks"]["dual_notch"]
    assert dual_meta["case_count"] == 5
    dual_raw = (ROOT / dual_meta["path"]).read_bytes()
    assert hashlib.sha256(dual_raw).hexdigest() == dual_meta["sha256"]
    dual_readback = json.loads(dual_raw)
    assert dual_readback["schema_version"] == dual_meta["schema_version"]
    assert dual_readback["functional_head"] == dual_notch_acceptance["functional_head"]
    assert dual_readback["source_bindings"] == dual_notch_acceptance["source_bindings"]
    assert len(dual_readback["cases"]) == 5
    seen_dual = set()
    for case in dual_readback["cases"]:
        width, height = case["viewport"]
        safe = case["safe_area"]
        key = (width, height, safe["left"], safe["right"])
        assert key in {
            (320, 700, 64, 80),
            (320, 700, 44, 0),
            (320, 700, 0, 44),
            (390, 844, 44, 0),
            (390, 844, 0, 44),
        }
        assert key not in seen_dual
        seen_dual.add(key)
        shot = dual_meta["screenshots"][case["screenshot_file"]]
        assert shot["viewport"] == [width, height]
        assert shot["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_DUAL_NOTCH_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == shot["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == shot["sha256"] == case["screenshot_sha256"]
        )
        raw_geometry = (
            SCHAUBILD_SINGLE_WORKSPACE_DUAL_NOTCH_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(raw_geometry).hexdigest() == case["geometry_sha256"]
        assert shot["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(raw_geometry) == {"geometry": case["geometry"]}
        g = case["geometry"]
        assert g["pass"] is True
        assert g["shortText"] == "Speichern"
        assert g["accessible"] == "Speichern: Originalprojekt"
        assert g["textRoom"] >= 66 and g["stressWidth"] >= 64
        assert g["noTruncation"] and g["stressPass"]
        assert g["controlValid"] and g["toolbarSafe"] and g["layoutPass"]
        assert g["popoverPass"] and g["hasCanvasFullWidth"]
        assert 6 <= g["popoverGap"] <= 14
        assert abs(g["barMeasured"] - g["bar"]["height"]) <= 1
        if key == (320, 700, 64, 80):
            assert g["narrow"] is True
            assert 80 <= g["bar"]["height"] <= 108
        else:
            assert g["narrow"] is False and g["bar"]["height"] <= 54
    assert len(seen_dual) == 5

    # New visual successor for event-based host-bar clearance; old evidence stays immutable.
    no_observer_path = (
        SCHAUBILD_SINGLE_WORKSPACE_NO_OBSERVER_EVIDENCE / "acceptance-receipt.json"
    )
    no_observer_acceptance = json.loads(
        no_observer_path.read_text(encoding="utf-8")
    )
    assert no_observer_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-no-observer.v1"
    )
    assert no_observer_acceptance["functional_head"] == (
        "bb5fe730a731271ef5fe1a0f26fb93f3af0fc465"
    )
    assert no_observer_acceptance["parent_evidence"] == {
        "path": str(dual_notch_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(dual_notch_path.read_bytes()).hexdigest(),
        "schema_version": dual_notch_acceptance["schema_version"],
        "evidence_digest": dual_notch_acceptance["evidence_digest"],
    }
    assert no_observer_acceptance["evidence_digest"] == digest_mapping(
        no_observer_acceptance, "evidence_digest"
    )
    assert set(no_observer_acceptance["source_bindings"]) == (
        single_workspace_no_observer_superseded_files
    )
    for name, expected in no_observer_acceptance["source_bindings"].items():
        if name in single_workspace_legacy_tools_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert set(no_observer_acceptance["test_bindings"]) == {
        "tests/visual/test_standalone_editor_single_workspace.py"
    }
    for name, expected in no_observer_acceptance["test_bindings"].items():
        if name in single_workspace_legacy_tools_superseded_files:
            continue
        assert _historical_source_sha256(name) == expected
    assert all(no_observer_acceptance["checks"].values())
    no_observer_checks = no_observer_acceptance["check_evidence"]
    assert no_observer_checks["mobile_green"]["passed_count"] == 6
    assert no_observer_checks["full_browser_green"]["passed_count"] == 30
    assert no_observer_checks["visual_capture_green"]["case_count"] == 5
    assert no_observer_checks["visual_acceptance"]["decision"] == "accepted"
    assert set(no_observer_acceptance["visual_readbacks"]) == {"no_observer"}
    no_observer_meta = no_observer_acceptance["visual_readbacks"]["no_observer"]
    assert no_observer_meta["case_count"] == 5
    raw_no_observer = (ROOT / no_observer_meta["path"]).read_bytes()
    assert hashlib.sha256(raw_no_observer).hexdigest() == no_observer_meta["sha256"]
    no_observer_readback = json.loads(raw_no_observer)
    assert no_observer_readback["schema_version"] == no_observer_meta["schema_version"]
    assert no_observer_readback["functional_head"] == no_observer_acceptance["functional_head"]
    assert no_observer_readback["source_bindings"] == no_observer_acceptance["source_bindings"]
    assert len(no_observer_readback["cases"]) == 5
    expected_no_observer = {
        (320, 700, 64, 80), (320, 700, 44, 0), (320, 700, 0, 44),
        (390, 844, 44, 0), (390, 844, 0, 44),
    }
    seen_no_observer = set()
    for case in no_observer_readback["cases"]:
        w, h = case["viewport"]
        safe = case["safe_area"]
        key = (w, h, safe["left"], safe["right"])
        assert key in expected_no_observer and key not in seen_no_observer
        seen_no_observer.add(key)
        bound = no_observer_meta["screenshots"][case["screenshot_file"]]
        assert bound["viewport"] == [w, h]
        assert bound["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_NO_OBSERVER_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == w
        assert int.from_bytes(png[20:24], "big") == h
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        raw_geo = (
            SCHAUBILD_SINGLE_WORKSPACE_NO_OBSERVER_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(raw_geo).hexdigest() == case["geometry_sha256"]
        assert bound["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(raw_geo) == {"geometry": case["geometry"]}
        g = case["geometry"]
        assert g["pass"] is True
        assert g["shortText"] == "Speichern"
        assert g["accessible"] == "Speichern: Originalprojekt"
        assert g["textRoom"] >= 66 and g["stressWidth"] >= 64
        assert g["noTruncation"] and g["stressPass"]
        assert g["controlValid"] and g["toolbarSafe"] and g["layoutPass"]
        assert g["popoverPass"] and g["hasCanvasFullWidth"]
        assert 6 <= g["popoverGap"] <= 14
        assert abs(g["barMeasured"] - g["bar"]["height"]) <= 1
        if key == (320, 700, 64, 80):
            assert g["narrow"] is True
            assert 80 <= g["bar"]["height"] <= 108
        else:
            assert g["narrow"] is False and g["bar"]["height"] <= 54
    assert seen_no_observer == expected_no_observer
    assert b"ResizeObserver" not in (
        ROOT / "src/schauwerk/resources/standalone_editor/assets.py"
    ).read_bytes()

    # Exact successor for enabling legacy font/layout actions without widening SHA exemptions.
    legacy_tools_path = (
        SCHAUBILD_SINGLE_WORKSPACE_LEGACY_TOOLS_EVIDENCE / "acceptance-receipt.json"
    )
    legacy_tools_acceptance = json.loads(
        legacy_tools_path.read_text(encoding="utf-8")
    )
    assert legacy_tools_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-legacy-tools.v1"
    )
    assert legacy_tools_acceptance["functional_head"] == (
        "ed4a70309c7952527fce6883b774ee905bf6d860"
    )
    assert legacy_tools_acceptance["parent_evidence"] == {
        "path": str(no_observer_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(no_observer_path.read_bytes()).hexdigest(),
        "schema_version": no_observer_acceptance["schema_version"],
        "evidence_digest": no_observer_acceptance["evidence_digest"],
    }
    assert legacy_tools_acceptance["evidence_digest"] == digest_mapping(
        legacy_tools_acceptance, "evidence_digest"
    )
    assert set(legacy_tools_acceptance["source_bindings"]) == (
        single_workspace_legacy_tools_superseded_files
    )
    for name, sha in legacy_tools_acceptance["source_bindings"].items():
        if name in single_workspace_status_refit_superseded_files or name == (
            "tests/visual/test_standalone_editor_product_ui.py"
        ):
            # The current native history UI updates this test's source contract.
            # Keep historical receipt bytes immutable; test the new revision directly.
            continue
        assert _historical_source_sha256(name) == sha
    assert all(legacy_tools_acceptance["checks"].values())
    legacy_checks = legacy_tools_acceptance["check_evidence"]
    assert legacy_checks["mobile_green"]["passed_count"] == 6
    assert legacy_checks["desktop_green"]["passed_count"] == 8
    assert legacy_checks["static_green"]["passed_count"] == 3
    assert legacy_checks["full_browser_green"]["passed_count"] == 30
    assert legacy_checks["visual_capture_green"]["case_count"] == 5
    assert legacy_checks["visual_acceptance"]["decision"] == "accepted"
    assert set(legacy_tools_acceptance["visual_readbacks"]) == {"legacy_tools"}
    legacy_meta = legacy_tools_acceptance["visual_readbacks"]["legacy_tools"]
    assert legacy_meta["case_count"] == 5
    raw_legacy = (ROOT / legacy_meta["path"]).read_bytes()
    assert hashlib.sha256(raw_legacy).hexdigest() == legacy_meta["sha256"]
    legacy_readback = json.loads(raw_legacy)
    assert legacy_readback["schema_version"] == legacy_meta["schema_version"]
    assert legacy_readback["functional_head"] == legacy_tools_acceptance["functional_head"]
    assert legacy_readback["source_bindings"] == legacy_tools_acceptance["source_bindings"]
    assert len(legacy_readback["cases"]) == 5
    expected_legacy = {
        (320, 700, 64, 80), (320, 700, 0, 44),
        (390, 844, 44, 0), (390, 844, 0, 44),
        (1366, 900, 0, 0),
    }
    action_ids = {
        "fontDecreaseButton", "fontPanelButton", "fontIncreaseButton",
        "fontAllButton", "layoutButton",
    }
    seen_legacy = set()
    for case in legacy_readback["cases"]:
        width, height = case["viewport"]
        safe = case["safe_area"]
        key = (width, height, safe["left"], safe["right"])
        assert key in expected_legacy and key not in seen_legacy
        seen_legacy.add(key)
        binding = legacy_meta["screenshots"][case["screenshot_file"]]
        assert binding["viewport"] == [width, height]
        assert binding["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_LEGACY_TOOLS_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == width
        assert int.from_bytes(png[20:24], "big") == height
        assert len(png) == binding["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == binding["sha256"] == case["screenshot_sha256"]
        )
        geometry_file = (
            SCHAUBILD_SINGLE_WORKSPACE_LEGACY_TOOLS_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(geometry_file).hexdigest() == case["geometry_sha256"]
        assert binding["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(geometry_file) == {"geometry": case["geometry"]}
        g = case["geometry"]
        assert g["pass"] and g["sourceMode"] and g["legacyToolsVisible"]
        assert g["safeMenu"] and g["safeBar"] and g["fullyFitted"] and g["textVisible"]
        assert {x["id"] for x in g["actions"]} == action_ids
        assert all(x["hit"] and not x["hidden"] and not x["disabled"]
                   for x in g["actions"])
        assert 0 <= g["popoverGap"] <= 14
        if width <= 760:
            assert g["popoverGap"] >= 6
        if key == (320, 700, 64, 80):
            assert g["flexWrap"] == "wrap"
        assert abs(g["bar"]["height"] - g["measuredBar"]) <= 1
    assert seen_legacy == expected_legacy

    # Exact visual successor for dual-notch host status and embedded native refit.
    status_refit_path = (
        SCHAUBILD_SINGLE_WORKSPACE_STATUS_REFIT_EVIDENCE / "acceptance-receipt.json"
    )
    status_refit_acceptance = json.loads(
        status_refit_path.read_text(encoding="utf-8")
    )
    assert status_refit_acceptance["schema_version"] == (
        "schauwerk-schaubild-single-workspace-status-refit.v1"
    )
    assert status_refit_acceptance["functional_head"] == (
        "eea656cd7b4f0a2c5ca78f225df24e422cc21330"
    )
    assert status_refit_acceptance["parent_evidence"] == {
        "path": str(legacy_tools_path.relative_to(ROOT)),
        "file_sha256": hashlib.sha256(legacy_tools_path.read_bytes()).hexdigest(),
        "schema_version": legacy_tools_acceptance["schema_version"],
        "evidence_digest": legacy_tools_acceptance["evidence_digest"],
    }
    assert status_refit_acceptance["evidence_digest"] == digest_mapping(
        status_refit_acceptance, "evidence_digest"
    )
    assert set(status_refit_acceptance["source_bindings"]) == (
        single_workspace_status_refit_superseded_files
    )
    for name, expected in status_refit_acceptance["source_bindings"].items():
        if name in {
            "src/schauwerk/resources/standalone_editor/assets.py",
            "tests/visual/test_standalone_editor_single_workspace.py",
        }:
            # PDF export and native-first blank editing supersede these source
            # revisions. The historical visual receipt remains unchanged;
            # current behavior is checked by the native-blank regression tests.
            continue
        assert _historical_source_sha256(name) == expected
    assert all(status_refit_acceptance["checks"].values())
    status_checks = status_refit_acceptance["check_evidence"]
    assert status_checks["focused_green"]["passed_count"] == 6
    assert status_checks["full_browser_green"]["passed_count"] == 30
    assert status_checks["visual_capture_green"]["case_count"] == 6
    assert status_checks["visual_acceptance"]["decision"] == "accepted"
    assert set(status_refit_acceptance["visual_readbacks"]) == {"status_refit"}
    status_meta = status_refit_acceptance["visual_readbacks"]["status_refit"]
    assert status_meta["case_count"] == 6
    raw_status = (ROOT / status_meta["path"]).read_bytes()
    assert hashlib.sha256(raw_status).hexdigest() == status_meta["sha256"]
    status_readback = json.loads(raw_status)
    assert status_readback["schema_version"] == status_meta["schema_version"]
    assert status_readback["functional_head"] == status_refit_acceptance["functional_head"]
    assert status_readback["source_bindings"] == status_refit_acceptance["source_bindings"]
    assert len(status_readback["cases"]) == 6
    expected_status = {
        (320, 700, 64, 80), (320, 700, 44, 0), (320, 700, 0, 44),
        (390, 844, 44, 0), (390, 844, 0, 44),
    }
    kinds = {"host_status": set(), "native_refit": set()}
    for case in status_readback["cases"]:
        w, h = case["viewport"]
        safe = case["safe_area"]
        key = (w, h, safe["left"], safe["right"])
        kind = case["kind"]
        assert kind in kinds and key in expected_status
        assert key not in kinds[kind]
        kinds[kind].add(key)
        bound = status_meta["screenshots"][case["screenshot_file"]]
        assert bound["kind"] == kind
        assert bound["viewport"] == [w, h] and bound["safe_area"] == safe
        png = (
            SCHAUBILD_SINGLE_WORKSPACE_STATUS_REFIT_EVIDENCE
            / case["screenshot_file"]
        ).read_bytes()
        assert png[:8] == bytes([137, 80, 78, 71, 13, 10, 26, 10])
        assert int.from_bytes(png[16:20], "big") == w
        assert int.from_bytes(png[20:24], "big") == h
        assert len(png) == bound["bytes"] == case["screenshot_bytes"]
        assert (
            hashlib.sha256(png).hexdigest()
            == bound["sha256"] == case["screenshot_sha256"]
        )
        side = (
            SCHAUBILD_SINGLE_WORKSPACE_STATUS_REFIT_EVIDENCE
            / case["geometry_file"]
        ).read_bytes()
        assert hashlib.sha256(side).hexdigest() == case["geometry_sha256"]
        assert bound["geometry_sha256"] == case["geometry_sha256"]
        assert json.loads(side) == {"geometry": case["geometry"]}
        geom = case["geometry"]
        assert geom["pass"] is True
        if kind == "host_status":
            assert geom["statusSafe"] is True
            assert geom["statusPill"]["left"] >= safe["left"] - 0.5
            assert geom["statusPill"]["right"] <= w - safe["right"] + 0.5
            assert geom["controlValid"] and geom["layoutPass"]
            assert geom["popoverPass"] and geom["noTruncation"]
            assert geom["hasCanvasFullWidth"] and geom["textRoom"] >= 66
        else:
            assert geom["oldBar"] <= 54 and geom["newBar"] >= 80
            assert geom["newFoot"] > geom["oldFoot"] + 30
            assert geom["fitClearance"] >= 8
            assert geom["hostPill"]["right"] <= w - safe["right"] + 0.5
    assert kinds["host_status"] == expected_status
    assert kinds["native_refit"] == {(320, 700, 64, 80)}

    process_feedback_routing = json.loads(
        (SCHAUBILD_PROCESS_FEEDBACK_ROUTING_EVIDENCE / "acceptance-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert process_feedback_routing["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing.v1"
    )
    assert process_feedback_routing["functional_head"] == (
        "6fc31855eb300a654428981e955cefb9e2a5b248"
    )
    assert process_feedback_routing["parent_evidence"] == {
        "evidence_digest": single_workspace_dark_status["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_SINGLE_WORKSPACE_DARK_STATUS_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-single-workspace-dark-status-20261004/"
            "acceptance-receipt.json"
        ),
        "schema_version": single_workspace_dark_status["schema_version"],
    }
    assert process_feedback_routing["evidence_digest"] == digest_mapping(
        process_feedback_routing, "evidence_digest"
    )
    assert set(process_feedback_routing["source_bindings"]) == (
        process_feedback_routing_superseded_files
    )
    for name, expected in process_feedback_routing["source_bindings"].items():
        if name not in process_feedback_routing_review_fix_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert process_feedback_routing["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "global_process_detours_localized": True,
        "true_long_and_risk_outer_gutters_preserved": True,
        "process_feedback_path_stays_local": True,
        "collision_free_process_feedback_label_stays_local": True,
        "node_collision_free_feedback_label": True,
        "edge_label_collision_free_feedback_label": True,
        "collision_footer_fallback_preserved": True,
        "exact_head_real_18_node_regression_passed": True,
        "complete_native_diagram_suite_passed": True,
        "ruff_compile_registry_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "exact_head_browser_pixel_readback_accepted": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    visual = process_feedback_routing["check_evidence"]["visual_readback"]
    assert visual["result"] == "accepted"
    assert visual["source_svg_sha256"] == (
        "a97a0b900da36c653e81ac568f8e34eb4cd47434ce84305a1958d843c86a2f6f"
    )
    assert visual["browser_png_sha256"] == (
        "4c4ea60eaa7e4455e850502555a7c07ae26a8c8cca7b5cb936f31208879b1a91"
    )
    assert visual["canvas"] == {"width": 2588.0, "height": 1118.0}
    assert visual["node_count"] == 18
    assert visual["max_node_right"] == 2436.0
    assert visual["right_canvas_reserve_px"] == 152.0
    assert visual["feedback"] == {
        "edge_id": "e_revision_planung",
        "label": "neue Planung",
        "route": "feedback-return",
        "label_box": [1565.5, 399.5, 118.0, 29.0],
        "label_center_y": 414.0,
        "label_bottom": 428.5,
        "path_max_x": 2146.0,
        "revision_right": 2134.0,
        "qualitaet_left": 2186.0,
        "node_collision": False,
        "overlapping_edge_labels": [],
    }
    assert (
        "five-pass self-review on the later successor-evidence head"
        in process_feedback_routing["does_not_establish"]
    )

    process_feedback_routing_review_fix = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_FIX_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert process_feedback_routing_review_fix["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-review-fix.v1"
    )
    assert process_feedback_routing_review_fix["functional_head"] == (
        "4f2a37835612aa3ca699d6b823737f74054a295b"
    )
    assert process_feedback_routing_review_fix["review_source_head"] == (
        "a325b0be6a8634418f93cb07c8991d088190ecfb"
    )
    assert process_feedback_routing_review_fix["parent_evidence"] == {
        "evidence_digest": process_feedback_routing["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-20261005/acceptance-receipt.json"
        ),
        "schema_version": process_feedback_routing["schema_version"],
    }
    assert process_feedback_routing_review_fix["evidence_digest"] == digest_mapping(
        process_feedback_routing_review_fix, "evidence_digest"
    )
    assert (
        set(process_feedback_routing_review_fix["source_bindings"])
        == process_feedback_routing_review_fix_superseded_files
    )
    for name, expected in process_feedback_routing_review_fix["source_bindings"].items():
        if name not in process_feedback_routing_review_collision_fix_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert process_feedback_routing_review_fix["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "codex_p2_reproduced": True,
        "horizontal_pack_binds_safe_corridor_y": True,
        "oversize_horizontal_pack_rejected": True,
        "grouped_two_line_labels_inside_corridor": True,
        "grouped_two_line_labels_clear_nodes": True,
        "grouped_two_line_labels_do_not_overlap": True,
        "exact_head_native_diagram_suite_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "product_visual_output_byte_identical_to_parent": True,
        "exact_head_product_browser_output_verified": True,
        "exact_head_p2_browser_pixel_readback_accepted": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    review_fix_finding = process_feedback_routing_review_fix["check_evidence"][
        "advisory_review_finding"
    ]
    assert review_fix_finding["review_id"] == 5423746019
    assert review_fix_finding["comment_id"] == 4191491831
    assert review_fix_finding["severity"] == "P2"
    assert review_fix_finding["result"] == "reproduced_and_addressed"
    review_fix_validate = process_feedback_routing_review_fix["check_evidence"][
        "pre_successor_full_validate"
    ]
    assert review_fix_validate["passed_count"] == 1657
    assert review_fix_validate["failed_count"] == 1
    assert review_fix_validate["failure_class"] == "expected_successor_binding_gate"
    review_fix_visual = process_feedback_routing_review_fix["check_evidence"][
        "visual_readback"
    ]
    assert review_fix_visual["product"]["browser_png_sha256"] == (
        "4c4ea60eaa7e4455e850502555a7c07ae26a8c8cca7b5cb936f31208879b1a91"
    )
    assert review_fix_visual["product"]["byte_identical_to_parent_accepted_png"] is True
    assert review_fix_visual["product"]["result"] == "accepted"
    p2_visual = review_fix_visual["review_fix_p2"]
    assert p2_visual["browser_png_sha256"] == (
        "e3a27ee6dab6c75920f5a92cf6007e17bd2a8b9f4edbcd1406510824eb61137d"
    )
    assert p2_visual["inside_corridor"] == {
        "cross_down": True,
        "cross_up": True,
    }
    assert p2_visual["node_collision"] == {
        "cross_down": False,
        "cross_up": False,
    }
    assert p2_visual["labels_overlap"] is False
    assert p2_visual["result"] == "accepted"
    review_fix_diff = process_feedback_routing_review_fix["check_evidence"][
        "git_diff_check"
    ]
    assert review_fix_diff["diff_sha256"] == (
        "d2b6a0bd52004710dee5621ae4ddedefcd5858d262ab81efe3eb08bb982db7cd"
    )
    assert review_fix_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer PASS on the later successor-evidence head"
        in process_feedback_routing_review_fix["does_not_establish"]
    )

    process_feedback_routing_review_collision_fix = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_COLLISION_FIX_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert process_feedback_routing_review_collision_fix["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-review-collision-fix.v1"
    )
    assert process_feedback_routing_review_collision_fix["functional_head"] == (
        "70354608040281d4a6e4a24c92f889a59325f66f"
    )
    assert process_feedback_routing_review_collision_fix["parent_evidence"] == {
        "evidence_digest": process_feedback_routing_review_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_FIX_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-review-fix-20261006/"
            "acceptance-receipt.json"
        ),
        "schema_version": process_feedback_routing_review_fix["schema_version"],
    }
    assert process_feedback_routing_review_collision_fix[
        "evidence_digest"
    ] == digest_mapping(
        process_feedback_routing_review_collision_fix,
        "evidence_digest",
    )
    assert (
        set(process_feedback_routing_review_collision_fix["source_bindings"])
        == process_feedback_routing_review_collision_fix_superseded_files
    )
    for name, expected in process_feedback_routing_review_collision_fix[
        "source_bindings"
    ].items():
        if name not in process_feedback_routing_review_closure_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert process_feedback_routing_review_collision_fix["checks"] == {
        "historical_parent_acceptance_left_immutable": True,
        "codex_feedback_path_p2_reproduced_and_addressed": True,
        "codex_local_gutter_label_footprint_p2_reproduced_and_addressed": True,
        "codex_target_corridor_path_p2_reproduced_and_addressed": True,
        "feedback_path_clears_corridor_labels": True,
        "local_long_branch_label_footprint_node_clear": True,
        "target_corridor_path_clears_label": True,
        "target_corridor_regression_order_independent": True,
        "exact_head_native_diagram_suite_passed": True,
        "pre_successor_full_validate_failed_only_on_binding_gate": True,
        "exact_head_product_browser_pixel_readback_accepted": True,
        "exact_head_review_fixtures_browser_pixel_readback_accepted": True,
        "independent_observer_readback_passed": True,
        "git_diff_check_passed": True,
        "publication_successor_binding_added": True,
    }
    collision_findings = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["advisory_review_findings"]
    assert [finding["comment_id"] for finding in collision_findings] == [
        4191590053,
        4191590057,
        4191730584,
    ]
    assert all(
        finding["result"] == "reproduced_and_addressed"
        for finding in collision_findings
    )
    collision_native = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["native_diagram_suite"]
    assert collision_native["passed_count"] == 151
    assert collision_native["result"] == "passed"
    collision_validate = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["pre_successor_full_validate"]
    assert collision_validate["passed_count"] == 1660
    assert collision_validate["failed_count"] == 1
    assert collision_validate["failure_class"] == "expected_successor_binding_gate"
    collision_visual = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["visual_readback"]
    assert collision_visual["product"]["browser_png_sha256"] == (
        "b20714e821173ab4200dce711d2022c55dbf7a965d9101cbfe3f339fb74a1142"
    )
    assert collision_visual["product"]["output_changed_from_parent"] is True
    assert collision_visual["product"]["feedback_node_collision"] is False
    assert collision_visual["product"]["feedback_label_overlaps"] == []
    assert collision_visual["product"]["result"] == "accepted"
    assert collision_visual["crossing"]["inside_corridor"] == {
        "cross_down": True,
        "cross_up": True,
    }
    assert collision_visual["crossing"]["labels_overlap"] is False
    assert collision_visual["long_label"]["uses_outer_gutter"] is True
    assert collision_visual["feedback_path"]["feedback_path_hits_branch_label"] is False
    assert collision_visual["target_corridor"]["long_path_hits_short_label"] is False
    assert collision_visual["result"] == "accepted"
    collision_observer = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["independent_observer_readback"]
    assert collision_observer["functional_head"] == (
        process_feedback_routing_review_collision_fix["functional_head"]
    )
    assert collision_observer["worktree_clean"] is True
    assert collision_observer["untracked_present"] is False
    collision_diff = process_feedback_routing_review_collision_fix[
        "check_evidence"
    ]["git_diff_check"]
    assert collision_diff["diff_sha256"] == (
        "8ae73ab28168d456ff627284a797f790c30e12a36bcc60aa3f0574190e4b6e7e"
    )
    assert collision_diff["result"] == "passed"
    assert (
        "decision-bound independent reviewer PASS on the later successor-evidence head"
        in process_feedback_routing_review_collision_fix["does_not_establish"]
    )

    process_feedback_routing_review_closure = json.loads(
        (SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_CLOSURE_EVIDENCE
         / "acceptance-receipt.json").read_text(encoding="utf-8")
    )
    assert process_feedback_routing_review_closure["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-review-closure.v1"
    )
    assert process_feedback_routing_review_closure["status"] == (
        "source_revision_verified_visual_and_decision_review_pending"
    )
    assert process_feedback_routing_review_closure["functional_head"] == (
        "45d2f02105c42125fa64888be4cf6d31c30ba21d"
    )
    assert process_feedback_routing_review_closure["parent_evidence"] == {
        "evidence_digest": process_feedback_routing_review_collision_fix["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_COLLISION_FIX_EVIDENCE
             / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-review-collision-fix-20261006/"
            "acceptance-receipt.json"
        ),
        "schema_version": process_feedback_routing_review_collision_fix["schema_version"],
    }
    assert process_feedback_routing_review_closure["evidence_digest"] == digest_mapping(
        process_feedback_routing_review_closure, "evidence_digest"
    )
    assert set(process_feedback_routing_review_closure["source_bindings"]) == (
        process_feedback_routing_review_closure_superseded_files
    )
    for name, expected in process_feedback_routing_review_closure["source_bindings"].items():
        if name not in process_feedback_routing_outer_path_superseded_files:
            assert _historical_source_sha256(name) == expected
    checks = process_feedback_routing_review_closure["checks"]
    assert checks["historical_parent_immutable"]
    assert checks["fail_first_feedback_collision_reproduced"]
    assert checks["five_targeted_tests_passed"]
    assert checks["full_renderer_tests_passed"]
    assert checks["full_validate_failed_only_historical_sha_gate"]
    assert checks["fresh_browser_visual_accepted"] is False
    assert checks["independent_reviewer_pass"] is False
    assert checks["captain_merge_authorized"] is False

    process_feedback_routing_outer_path = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
            / "acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert process_feedback_routing_outer_path["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-outer-path.v1"
    )
    assert process_feedback_routing_outer_path["functional_head"] == (
        "cef1e5af3f2c374ad911ee520b9b60994c83e84d"
    )
    assert process_feedback_routing_outer_path["parent_evidence"] == {
        "evidence_digest": process_feedback_routing_review_closure["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (SCHAUBILD_PROCESS_FEEDBACK_ROUTING_REVIEW_CLOSURE_EVIDENCE
             / "acceptance-receipt.json").read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-review-closure-20261010/"
            "acceptance-receipt.json"
        ),
        "schema_version": process_feedback_routing_review_closure["schema_version"],
    }
    assert process_feedback_routing_outer_path["evidence_digest"] == digest_mapping(
        process_feedback_routing_outer_path, "evidence_digest"
    )
    assert set(process_feedback_routing_outer_path["source_bindings"]) == (
        process_feedback_routing_outer_path_superseded_files
    )
    for name, expected in process_feedback_routing_outer_path["source_bindings"].items():
        if name not in process_feedback_routing_parallel_long_superseded_files:
            assert _historical_source_sha256(name) == expected
    outer_checks = process_feedback_routing_outer_path["checks"]
    assert outer_checks["parent_receipt_immutable"]
    assert outer_checks["outer_long_branch_crossing_failed_before_fix"]
    assert outer_checks["outer_long_branch_crossing_passed_after_fix"]
    assert outer_checks["complete_native_diagram_suite_passed"]
    assert outer_checks["fresh_visual_browser_acceptance"] is False
    assert outer_checks["independent_exact_head_review_pass"] is False
    assert outer_checks["captain_merge_authorized"] is False

    parallel_long = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
            / "parallel-long-acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert parallel_long["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-parallel-long.v1"
    )
    assert parallel_long["functional_head"] == (
        "1d017675da5e1834d6b4118ded7b7a820dcaac91"
    )
    assert parallel_long["parent_evidence"] == {
        "evidence_digest": process_feedback_routing_outer_path["evidence_digest"],
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
                / "acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "acceptance-receipt.json"
        ),
        "schema_version": process_feedback_routing_outer_path["schema_version"],
    }
    assert parallel_long["evidence_digest"] == digest_mapping(
        parallel_long, "evidence_digest"
    )
    assert set(parallel_long["source_bindings"]) == (
        process_feedback_routing_parallel_long_superseded_files
    )
    for name, expected in parallel_long["source_bindings"].items():
        if name not in process_feedback_routing_anchor_cluster_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert parallel_long["checks"]["historical_parent_immutable"] is True
    assert parallel_long["checks"]["parallel_long_branch_collision_failed_before_fix"] is True
    assert parallel_long["checks"]["parallel_long_branch_collision_passed_after_fix"] is True
    assert parallel_long["checks"]["nine_targeted_tests_passed"] is True
    assert parallel_long["checks"]["full_exact_head_ci_passed"] is False
    assert parallel_long["checks"]["captain_merge_authorized"] is False

    anchor_cluster = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
            / "anchor-cluster-acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert anchor_cluster["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-anchor-cluster.v1"
    )
    assert anchor_cluster["functional_head"] == (
        "6d85cf0b523149431947cf590bd29307ab05488e"
    )
    assert anchor_cluster["parent_evidence"] == {
        "schema_version": parallel_long["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "parallel-long-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
                / "parallel-long-acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "evidence_digest": parallel_long["evidence_digest"],
    }
    assert anchor_cluster["evidence_digest"] == digest_mapping(
        anchor_cluster, "evidence_digest"
    )
    assert set(anchor_cluster["source_bindings"]) == (
        process_feedback_routing_anchor_cluster_superseded_files
    )
    for name, expected in anchor_cluster["source_bindings"].items():
        if name not in process_feedback_routing_feedback_fullpath_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert anchor_cluster["checks"]["historical_parent_immutable"] is True
    assert anchor_cluster["checks"]["two_p2_fail_first_regressions_reproduced"] is True
    assert anchor_cluster["checks"]["two_p2_regressions_pass_after_fix"] is True
    assert anchor_cluster["checks"]["full_native_diagram_suite_passed"] is True
    assert anchor_cluster["checks"]["native_diagram_passed_count"] == 159
    assert anchor_cluster["checks"]["full_exact_head_ci_passed"] is False
    assert anchor_cluster["checks"]["captain_merge_authorized"] is False

    feedback_fullpath = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
            / "feedback-fullpath-acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert feedback_fullpath["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-feedback-fullpath.v1"
    )
    assert feedback_fullpath["functional_head"] == (
        "321f7e3e19d4e3922c68982af94367aeeb41733b"
    )
    assert feedback_fullpath["parent_evidence"] == {
        "schema_version": anchor_cluster["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "anchor-cluster-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
                / "anchor-cluster-acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "evidence_digest": anchor_cluster["evidence_digest"],
    }
    assert feedback_fullpath["evidence_digest"] == digest_mapping(
        feedback_fullpath, "evidence_digest"
    )
    assert set(feedback_fullpath["source_bindings"]) == (
        process_feedback_routing_feedback_fullpath_superseded_files
    )
    for name, expected in feedback_fullpath["source_bindings"].items():
        if name not in process_feedback_routing_long_leg_superseded_files:
            assert _historical_source_sha256(name) == expected
    feedback_checks = feedback_fullpath["checks"]
    assert feedback_checks["historical_parent_immutable"] is True
    assert feedback_checks["horizontal_feedback_path_collision_fail_first_reproduced"] is True
    assert feedback_checks["source_and_target_feedback_legs_collision_free_after_fix"] is True
    assert feedback_checks["full_native_diagram_suite_passed"] is True
    assert feedback_checks["native_diagram_passed_count"] == 160
    assert feedback_checks["full_exact_head_ci_passed"] is False
    assert feedback_checks["captain_merge_authorized"] is False

    long_leg = json.loads(
        (
            SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
            / "long-leg-acceptance-receipt.json"
        ).read_text(encoding="utf-8")
    )
    assert long_leg["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-long-leg.v1"
    )
    assert long_leg["functional_head"] == (
        "23a1cdfb8a7131431decf47923910deff8780380"
    )
    assert long_leg["parent_evidence"] == {
        "schema_version": feedback_fullpath["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-fullpath-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
                / "feedback-fullpath-acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "evidence_digest": feedback_fullpath["evidence_digest"],
    }
    assert long_leg["evidence_digest"] == digest_mapping(
        long_leg, "evidence_digest"
    )
    assert set(long_leg["source_bindings"]) == (
        process_feedback_routing_long_leg_superseded_files
    )
    for name, expected in long_leg["source_bindings"].items():
        if name not in process_feedback_routing_cluster_occupancy_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert long_leg["checks"]["historical_parent_immutable"] is True
    assert long_leg["checks"]["long_column_label_collision_fail_first_reproduced"] is True
    assert long_leg["checks"]["grouped_local_feedback_label_avoids_long_route_leg"] is True
    assert long_leg["checks"]["existing_ungrouped_feedback_layout_preserved"] is True
    assert long_leg["checks"]["full_native_diagram_suite_passed"] is True
    assert long_leg["checks"]["native_diagram_passed_count"] == 161
    assert long_leg["checks"]["full_exact_head_ci_passed"] is False
    assert long_leg["checks"]["captain_merge_authorized"] is False

    # The old long-leg receipt remains immutable. Only this explicit,
    # hash-linked successor may bind the latest grouped-corridor source files.
    cluster_occupancy_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "cluster-occupancy-acceptance-receipt.json"
    )
    cluster_occupancy = json.loads(
        cluster_occupancy_path.read_text(encoding="utf-8")
    )
    assert cluster_occupancy["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-cluster-occupancy.v1"
    )
    assert cluster_occupancy["based_on_pr_head"] == (
        "dbe9fb534929ecbd94fbf0dcfb69adb81dc37539"
    )
    assert cluster_occupancy["parent_evidence"] == {
        "schema_version": long_leg["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "long-leg-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            (
                SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
                / "long-leg-acceptance-receipt.json"
            ).read_bytes()
        ).hexdigest(),
        "evidence_digest": long_leg["evidence_digest"],
    }
    assert cluster_occupancy["evidence_digest"] == digest_mapping(
        cluster_occupancy, "evidence_digest"
    )
    assert set(cluster_occupancy["source_bindings"]) == (
        process_feedback_routing_cluster_occupancy_superseded_files
    )
    for name, expected in cluster_occupancy["source_bindings"].items():
        if name not in process_feedback_routing_feedback_path_clearance_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert cluster_occupancy["checks"]["historical_parent_immutable"] is True
    assert cluster_occupancy["checks"]["three_p2_fail_first_regressions_reproduced"] is True
    assert cluster_occupancy["checks"]["three_p2_regressions_pass_after_fix"] is True
    assert cluster_occupancy["checks"]["eighteen_node_process_width_preserved"] is True
    assert cluster_occupancy["checks"]["native_diagram_passed_count"] == 164
    assert cluster_occupancy["checks"]["full_exact_head_ci_passed"] is False
    assert cluster_occupancy["checks"]["independent_exact_head_review_pass"] is False
    assert cluster_occupancy["checks"]["captain_merge_authorized"] is False

    # A second actual grouped-feedback P2 supersedes only the two source file
    # bindings. The prior cluster and long-leg acceptance JSON stay immutable.
    feedback_path_evidence = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-path-clearance-acceptance-receipt.json"
    )
    feedback_path = json.loads(
        feedback_path_evidence.read_text(encoding="utf-8")
    )
    assert feedback_path["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-feedback-path-clearance.v1"
    )
    assert feedback_path["based_on_pr_head"] == (
        "ecae22f41f20e306bf15e8bbd21d2723e8ffa470"
    )
    assert feedback_path["parent_evidence"] == {
        "schema_version": cluster_occupancy["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "cluster-occupancy-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(
            cluster_occupancy_path.read_bytes()
        ).hexdigest(),
        "evidence_digest": cluster_occupancy["evidence_digest"],
    }
    assert feedback_path["evidence_digest"] == digest_mapping(
        feedback_path, "evidence_digest"
    )
    assert set(feedback_path["source_bindings"]) == (
        process_feedback_routing_feedback_path_clearance_superseded_files
    )
    for name, expected in feedback_path["source_bindings"].items():
        if name not in process_feedback_routing_feedback_route_envelope_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert feedback_path["checks"]["historical_parent_immutable"] is True
    assert feedback_path["checks"]["new_codex_p2_fail_first_reproduced"] is True
    assert (
        feedback_path["checks"]["grouped_feedback_target_and_source_path_leg_regression_passes"]
        is True
    )
    assert feedback_path["checks"]["native_diagram_passed_count"] == 165
    assert feedback_path["checks"]["full_exact_head_ci_passed"] is False
    assert feedback_path["checks"]["independent_exact_head_review_pass"] is False
    assert feedback_path["checks"]["captain_merge_authorized"] is False

    # The preceding feedback-path and cluster receipts retain their exact
    # bytes. The whole-route remedy binds only the two current source files.
    feedback_route_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-route-envelope-acceptance-receipt.json"
    )
    feedback_route = json.loads(
        feedback_route_path.read_text(encoding="utf-8")
    )
    assert feedback_route["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-feedback-route-envelope.v1"
    )
    assert feedback_route["based_on_pr_head"] == (
        "a29f7b42115c8b434f56c9ca4c0cb1b0d54d5277"
    )
    assert feedback_route["parent_evidence"] == {
        "schema_version": feedback_path["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-path-clearance-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(feedback_path_evidence.read_bytes()).hexdigest(),
        "evidence_digest": feedback_path["evidence_digest"],
    }
    assert feedback_route["evidence_digest"] == digest_mapping(
        feedback_route, "evidence_digest"
    )
    assert set(feedback_route["source_bindings"]) == (
        process_feedback_routing_feedback_route_envelope_superseded_files
    )
    for name, expected in feedback_route["source_bindings"].items():
        if name not in feedback_five_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert feedback_route["checks"]["historical_parent_immutable"] is True
    assert feedback_route["checks"]["two_full_route_label_collisions_fail_first_reproduced"] is True
    assert feedback_route["checks"]["two_feedback_full_route_p2_regressions_pass"] is True
    assert feedback_route["checks"]["native_diagram_passed_count"] == 167
    assert feedback_route["checks"]["full_exact_head_ci_passed"] is False
    assert feedback_route["checks"]["independent_exact_head_review_pass"] is False
    assert feedback_route["checks"]["captain_merge_authorized"] is False

    # The original 167-test feedback envelope stays byte-identical.
    # Its two source bindings are superseded by this new hash-linked receipt,
    # not silently overwritten or reinterpreted as a later GitHub/CI PASS.
    five_p2_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-five-p2-successor-acceptance-receipt.json"
    )
    five_p2 = json.loads(five_p2_path.read_text(encoding="utf-8"))
    assert five_p2["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-feedback-five-p2-successor.v1"
    )
    assert five_p2["based_on_pr_head"] == (
        "f759abbfd0f2be47302627aa12b17f20b84512e6"
    )
    assert five_p2["parent_evidence"] == {
        "schema_version": feedback_route["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-route-envelope-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(feedback_route_path.read_bytes()).hexdigest(),
        "evidence_digest": feedback_route["evidence_digest"],
    }
    assert five_p2["evidence_digest"] == digest_mapping(
        five_p2, "evidence_digest"
    )
    assert set(five_p2["source_bindings"]) == feedback_five_p2_superseded_files
    for name, expected in five_p2["source_bindings"].items():
        if name not in feedback_postreview_two_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert len(five_p2["regression_tests"]) == 5
    checks = five_p2["checks"]
    assert checks["historical_parent_immutable"] is True
    assert checks["five_distinct_codex_p2_fail_first_cases_reproduced"] is True
    assert checks["five_regression_tests_passed_on_current_worktree"] is True
    assert checks["native_diagram_passed_count"] == 172
    assert checks["ruff_check_passed"] is True
    assert checks["git_diff_check_passed"] is True
    assert checks["full_local_validation_first_failure_only_historical_receipt_binding"] is True
    assert checks["full_exact_head_github_ci_passed"] is False
    assert checks["independent_exact_head_review_pass"] is False
    assert checks["fresh_browser_visual_acceptance"] is False
    assert checks["captain_merge_authorized"] is False

    # Codex found two new concrete collisions after publication of eea1dbf.
    # Keep the five-P2 predecessor immutable and bind the currently corrected
    # renderer and visual tests through their own create-only successor.
    postreview_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-two-postreview-p2-successor-acceptance-receipt.json"
    )
    postreview = json.loads(postreview_path.read_text(encoding="utf-8"))
    assert postreview["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "feedback-two-postreview-p2-successor.v1"
    )
    assert postreview["based_on_pr_head"] == (
        "eea1dbf61e4e151ccbd824b0b879c334fb6fff01"
    )
    assert postreview["parent_evidence"] == {
        "schema_version": five_p2["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-five-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(five_p2_path.read_bytes()).hexdigest(),
        "evidence_digest": five_p2["evidence_digest"],
    }
    assert postreview["evidence_digest"] == digest_mapping(
        postreview, "evidence_digest"
    )
    assert set(postreview["source_bindings"]) == (
        feedback_postreview_two_p2_superseded_files
    )
    for name, expected in postreview["source_bindings"].items():
        if name not in feedback_forward_shared_source_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert postreview["regression_tests"] == [
        "test_pr204_postreview_p2_footer_clears_crossgroup_long_label",
        "test_pr204_postreview_p2_feedback_label_clears_crossgroup_long_leg",
    ]
    new_checks = postreview["checks"]
    assert new_checks["historical_parent_immutable"] is True
    assert new_checks["both_codex_postreview_p2_fail_first_cases_reproduced"] is True
    assert new_checks["seven_original_and_postreview_p2_regression_tests_passed"] is True
    assert new_checks["native_diagram_passed_count"] == 174
    assert new_checks["ruff_check_passed"] is True
    assert new_checks["git_diff_check_passed"] is True
    assert new_checks["full_local_validate_passed"] is False
    assert new_checks["full_exact_head_github_ci_passed"] is False
    assert new_checks["independent_exact_head_review_pass"] is False
    assert new_checks["fresh_browser_visual_acceptance"] is False
    assert new_checks["captain_merge_authorized"] is False
    assert postreview["test_receipts"]["two_fail_first_task"] == (
        "ced25f56987c4270a4b6af23"
    )
    assert postreview["test_receipts"]["seven_green_task"] == (
        "ff8177fbe35541f0827e3752"
    )

    # Another immutable successor records the actual source-gap repair and
    # first failing then passing tests. The former two receipts stay untouched.
    forward_p2_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-forward-shared-source-p2-successor-acceptance-receipt.json"
    )
    forward_p2 = json.loads(forward_p2_path.read_text(encoding="utf-8"))
    assert forward_p2["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "forward-shared-source-p2-successor.v1"
    )
    assert forward_p2["based_on_pr_head"] == (
        "cec5787c9a521e5c30b1e0700218f66a30497832"
    )
    assert forward_p2["parent_evidence"] == {
        "schema_version": postreview["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-two-postreview-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(postreview_path.read_bytes()).hexdigest(),
        "evidence_digest": postreview["evidence_digest"],
    }
    assert forward_p2["evidence_digest"] == digest_mapping(
        forward_p2, "evidence_digest"
    )
    assert set(forward_p2["source_bindings"]) == (
        feedback_forward_shared_source_p2_superseded_files
    )
    for name, expected in forward_p2["source_bindings"].items():
        if name not in feedback_intermediate_local_branch_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert len(forward_p2["regression_tests"]) == 2
    check = forward_p2["checks"]
    assert check["historical_parent_immutable"] is True
    assert check["two_forward_shared_source_p2_fail_first_reproduced"] is True
    assert check["two_forward_shared_source_p2_variants_green"] is True
    assert check["accepted_noncolliding_preimage_layouts_preserved"] is True
    assert check["full_renderer_test_passed_count"] == 176
    assert check["ruff_check_passed"] is True
    assert check["git_diff_check_passed"] is True
    assert check["full_exact_head_local_validation_passed"] is False
    assert check["full_exact_head_github_ci_passed"] is False
    assert check["independent_exact_head_review_pass"] is False
    assert check["fresh_browser_pixel_acceptance"] is False
    assert check["captain_merge_authorized"] is False
    assert forward_p2["test_receipts"]["fail_first_task"] == (
        "a9023c8744124ab3b6bcc4b9"
    )
    assert forward_p2["test_receipts"]["full_renderer_suite_task"] == (
        "0223b05246d14192b0e61942"
    )

    # The immutable ninth-P2 receipt is hash-linked to the eight-P2 parent;
    # historical receipts remain unchanged and are not final merge authority.
    intermediate_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-intermediate-local-branch-p2-successor-acceptance-receipt.json"
    )
    intermediate = json.loads(intermediate_path.read_text(encoding="utf-8"))
    assert intermediate["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "intermediate-local-branch-p2-successor.v1"
    )
    assert intermediate["based_on_pr_head"] == (
        "21271c1024e86d215e028af15b5c1af3cc743ad9"
    )
    assert intermediate["parent_evidence"] == {
        "schema_version": forward_p2["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-forward-shared-source-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(forward_p2_path.read_bytes()).hexdigest(),
        "evidence_digest": forward_p2["evidence_digest"],
    }
    assert intermediate["evidence_digest"] == digest_mapping(
        intermediate, "evidence_digest"
    )
    assert set(intermediate["source_bindings"]) == (
        feedback_intermediate_local_branch_p2_superseded_files
    )
    for name, expected in intermediate["source_bindings"].items():
        if name not in feedback_transactional_peer_move_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert len(intermediate["regression_tests"]) == 2
    assert intermediate["test_receipts"]["two_fail_first_task"] == (
        "6f27569b616a49859c59f288"
    )
    assert intermediate["test_receipts"]["complete_native_suite_task"] == (
        "f2bd4c03f0ae4857851271a4"
    )
    checks = intermediate["checks"]
    assert checks["historical_parent_immutable"] is True
    assert checks["two_intermediate_label_failfirst_cases_reproduced"] is True
    assert checks["two_intermediate_label_cases_green"] is True
    assert checks["accepted_18_node_process_canvas_width_preserved"] is True
    assert checks["native_diagram_passed_count"] == 178
    assert checks["ruff_check_passed"] is True
    assert checks["git_diff_check_passed"] is True
    assert checks["full_local_validate_passed"] is False
    assert checks["full_exact_head_github_ci_passed"] is False
    assert checks["independent_exact_head_review_pass"] is False
    assert checks["fresh_browser_pixel_acceptance"] is False
    assert checks["captain_merge_authorized"] is False

    # This create-only receipt follows the ninth-P2 SHA chain. It prevents
    # speculative label repositioning from surviving a later outer fallback.
    transactional_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-transactional-peer-move-p2-successor-acceptance-receipt.json"
    )
    transactional = json.loads(transactional_path.read_text(encoding="utf-8"))
    assert transactional["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "transactional-peer-move-p2-successor.v1"
    )
    assert transactional["based_on_pr_head"] == (
        "4ed7150efee622ee05c59493ac8260a1bf52ccbe"
    )
    assert transactional["parent_evidence"] == {
        "schema_version": intermediate["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-intermediate-local-branch-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(intermediate_path.read_bytes()).hexdigest(),
        "evidence_digest": intermediate["evidence_digest"],
    }
    assert transactional["evidence_digest"] == digest_mapping(
        transactional, "evidence_digest"
    )
    assert set(transactional["source_bindings"]) == (
        feedback_transactional_peer_move_p2_superseded_files
    )
    for name, expected in transactional["source_bindings"].items():
        if name not in feedback_safe_sideports_p2_superseded_files:
            assert _historical_source_sha256(name) == expected
    assert len(transactional["regression_tests"]) == 2
    assert transactional["test_receipts"]["two_fail_first_task"] == (
        "dc753a6b46bd447b81d89dea"
    )
    assert transactional["test_receipts"]["complete_native_suite_task"] == (
        "4a65085bc2e04804bfae8a77"
    )
    check = transactional["checks"]
    assert check["historical_parent_immutable"] is True
    assert check["two_nondeterministic_label_failfirst_cases_reproduced"] is True
    assert check["two_label_order_reversal_regressions_green"] is True
    assert check["accepted_intermediate_label_collision_remedy_retained"] is True
    assert check["accepted_18_node_process_canvas_width_preserved"] is True
    assert check["native_diagram_passed_count"] == 180
    assert check["ruff_check_passed"] is True
    assert check["git_diff_check_passed"] is True
    assert check["full_local_validate_passed"] is False
    assert check["full_exact_head_github_ci_passed"] is False
    assert check["independent_exact_head_review_pass"] is False
    assert check["fresh_browser_pixel_acceptance"] is False
    assert check["captain_merge_authorized"] is False

    # The independent security objection and Codex's shared-target P2 are
    # linked to the final source without rewriting historical acceptance.
    sideports_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-shared-target-safe-sideports-p2-successor-acceptance-receipt.json"
    )
    sideports = json.loads(sideports_path.read_text(encoding="utf-8"))
    assert sideports["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "shared-target-safe-sideports-p2-successor.v1"
    )
    assert sideports["based_on_pr_head"] == (
        "9fb46d4959f608bd42943d685bdf77775aafd2a7"
    )
    assert sideports["parent_evidence"] == {
        "schema_version": transactional["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-transactional-peer-move-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(transactional_path.read_bytes()).hexdigest(),
        "evidence_digest": transactional["evidence_digest"],
    }
    assert sideports["evidence_digest"] == digest_mapping(
        sideports, "evidence_digest"
    )
    assert set(sideports["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # Preserve the eleventh/twelfth P2 receipt as an immutable historical
    # byte sequence; its source bindings are to the former accepted local
    # successor, not to this new, independently reproduced P2 patch.
    assert hashlib.sha256(sideports_path.read_bytes()).hexdigest() == (
        "8f1621b256a4305f85c9fe0e7f70fc56176b9330d78c166bb2c850e44d8a5f73"
    )
    assert sideports["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "98df22004dde2c7765a59a7dc71411211bccc5f3992779f52380b9eee4137978"
        ),
        "tests/visual/test_native_diagram.py": (
            "3a7813a8e6cd6c10b33d1648c7b93e9c66b2972be9e15d914d2976009588dbf6"
        ),
    }
    assert len(sideports["regression_tests"]) == 4
    assert sideports["test_receipts"]["codex_shared_target_failfirst_task"] == (
        "4a16da57595945799fc92aef"
    )
    assert sideports["test_receipts"]["independent_claude_role_verdict"] == (
        "NEEDS_CHANGE"
    )
    assert sideports["test_receipts"]["independent_sideport_failfirst_task"] == (
        "e682d50366094c018b7e1660"
    )
    assert sideports["test_receipts"]["full_native_suite_task"] == (
        "00276893a6c2459e8ba0dfaa"
    )
    checks = sideports["checks"]
    assert checks["historical_parent_immutable"] is True
    assert checks["both_codex_shared_target_failfirst_cases_reproduced"] is True
    assert checks["both_independent_sideport_failfirst_cases_reproduced"] is True
    assert checks["all_four_new_p2_cases_green"] is True
    assert checks["native_diagram_passed_count"] == 184
    assert checks["bounded_1746_model_sweep_zero_label_card_intersections"] is True
    assert checks["bounded_sweep_outer_routes_checked"] == 403
    assert checks["bounded_sweep_render_exceptions"] == 0
    assert checks["accepted_18_node_canvas_width_preserved"] is True
    assert checks["ruff_check_passed"] is True
    assert checks["git_diff_check_passed"] is True
    assert checks["full_local_validate_passed"] is False
    assert checks["full_exact_head_github_ci_passed"] is False
    assert checks["independent_exact_head_review_pass"] is False
    assert checks["fresh_browser_pixel_acceptance"] is False
    assert checks["captain_merge_authorized"] is False

    # A new create-only successor binds all current code/test bytes, while
    # preserving the complete SHA and digest chain of the prior P2 fix.
    peer_labels_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-peer-label-collision-p2-successor-acceptance-receipt.json"
    )
    peer_labels = json.loads(peer_labels_path.read_text(encoding="utf-8"))
    assert peer_labels["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "peer-feedback-label-p2-successor.v1"
    )
    assert peer_labels["based_on_pr_head"] == (
        "9fb46d4959f608bd42943d685bdf77775aafd2a7"
    )
    assert peer_labels["parent_evidence"] == {
        "schema_version": sideports["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-shared-target-safe-sideports-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(sideports_path.read_bytes()).hexdigest(),
        "evidence_digest": sideports["evidence_digest"],
    }
    assert peer_labels["evidence_digest"] == digest_mapping(
        peer_labels, "evidence_digest"
    )
    assert set(peer_labels["source_bindings"]) == (
        feedback_safe_sideports_p2_superseded_files
        | {"tests/publication/test_publication_fixtures.py"}
    )
    # The peer-label receipt is historical and immutable. New fixes must
    # never silently rewrite its source bindings or claim its older source
    # hashes are still current.
    assert hashlib.sha256(peer_labels_path.read_bytes()).hexdigest() == (
        "be1b694c2f34079463d44961ff067621ea41309ba4d601d2c9ebe9035b5a05ee"
    )
    assert peer_labels["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "bc1ab323f4a3dcf351365b229f2480f7a8dd8f22302770cfb676155e1a6fd352"
        ),
        "tests/visual/test_native_diagram.py": (
            "6c295f78e5d922a6c6883f93c8309bfebbfa4e65d4faa2aac6d1a2d5fad32a20"
        ),
        "tests/publication/test_publication_fixtures.py": (
            "5ac5fdb0fb9c07e17101854124474800cf6f9c54e9a0b698c230819f185fda96"
        ),
    }
    assert len(peer_labels["regression_tests"]) == 3
    assert peer_labels["test_receipts"]["first_red_task"] == (
        "100725bcd5524c189905cb6f"
    )
    assert peer_labels["test_receipts"]["first_green_task"] == (
        "3117a7b5fb054a5aaf7622c4"
    )
    assert peer_labels["test_receipts"]["outer_peer_collision_task"] == (
        "3375dad552de4e1b80f858c9"
    )
    assert peer_labels["test_receipts"]["bounded_fuzz_green_task"] == (
        "301d4c4eca1444f4971b562b"
    )
    peer_checks = peer_labels["checks"]
    assert peer_checks["historical_parent_immutable"] is True
    assert peer_checks["three_peer_feedback_regressions_green"] is True
    assert peer_checks["bounded_fuzz_model_count"] == 1500
    assert peer_checks["bounded_fuzz_outer_routes"] == 171
    assert peer_checks["bounded_fuzz_failures"] == 0
    assert peer_checks["full_local_validate_passed"] is False
    assert peer_checks["full_exact_head_github_ci_passed"] is False
    assert peer_checks["independent_exact_head_review_pass"] is False
    assert peer_checks["captain_merge_authorized"] is False

    # The next create-only P2 successor reflects the actual five-feedback
    # offset ports and separate path-only footer rails, leaving every earlier
    # acceptance statement byte-for-byte intact.
    parallel_lanes_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-parallel-sideport-lanes-p2-successor-acceptance-receipt.json"
    )
    parallel_lanes = json.loads(parallel_lanes_path.read_text(encoding="utf-8"))
    assert parallel_lanes["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "parallel-outer-sideport-lanes-p2-successor.v1"
    )
    assert parallel_lanes["based_on_pr_head"] == (
        "3553d3d1ba68d89f3679adba00b62bd3fa266c22"
    )
    assert parallel_lanes["parent_evidence"] == {
        "schema_version": peer_labels["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-peer-label-collision-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(peer_labels_path.read_bytes()).hexdigest(),
        "evidence_digest": peer_labels["evidence_digest"],
    }
    assert parallel_lanes["evidence_digest"] == digest_mapping(
        parallel_lanes, "evidence_digest"
    )
    assert set(parallel_lanes["source_bindings"]) == (
        feedback_safe_sideports_p2_superseded_files
    )
    # Historical receipt is immutable; its former source hashes must remain
    # recorded exactly, even when a later P2 successor changes the renderer.
    assert parallel_lanes["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "6d64e5104a6cc3cf40dcbe2d23abc916f90bc3c458277169d4f3d83067b5467d"
        ),
        "tests/visual/test_native_diagram.py": (
            "c816d6c3bcc6ba8116c65b4cf8fbedbab270b147fa52564708de32dd34deac1e"
        ),
    }
    assert parallel_lanes["regression_tests"] == [
        "test_pr204_p2_parallel_outer_feedbacks_have_distinct_routes",
        "test_pr204_p2_five_parallel_feedbacks_have_distinct_visible_routes",
    ]
    assert parallel_lanes["test_receipts"]["parallel_duplicate_red_task"] == (
        "d83c145cad0b40378191b817"
    )
    assert parallel_lanes["test_receipts"]["five_peer_adversarial_red_task"] == (
        "71c174f5885440d78f651eb9"
    )
    assert parallel_lanes["test_receipts"]["bounded_parallel_fuzz_green_task"] == (
        "2189dff13a134e0887dc3048"
    )
    assert parallel_lanes["test_receipts"]["full_native_visual_green_task"] == (
        "3a9a792b5c2f46eb8a17a31a"
    )
    lane_checks = parallel_lanes["checks"]
    assert lane_checks["immutable_peer_label_parent_retained"] is True
    assert lane_checks["parallel_duplicate_fail_first_reproduced"] is True
    assert lane_checks["five_parallel_semantic_feedback_fuzz_fail_first_reproduced"] is True
    assert lane_checks["same_endpoint_parallel_route_regressions_green"] is True
    assert lane_checks["bounded_model_count"] == 300
    assert lane_checks["bounded_models_with_parallel_outer_feedback"] == 32
    assert lane_checks["bounded_fuzz_failures"] == 0
    assert lane_checks["native_visual_suite_green"] is True
    assert lane_checks["full_local_validate_passed"] is False
    assert lane_checks["full_exact_head_github_ci_passed"] is False
    assert lane_checks["independent_exact_head_review_pass"] is False
    assert lane_checks["captain_merge_authorized"] is False

    # Create-only successor binds the current seven-feedback P2 candidate.
    # An earlier accepted receipt remains a historical fact, not a live SHA.
    global_rails_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-global-outer-rails-p2-successor-acceptance-receipt.json"
    )
    global_rails = json.loads(global_rails_path.read_text(encoding="utf-8"))
    assert global_rails["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-global-outer-rails-p2-successor.v1"
    )
    assert global_rails["based_on_pr_head"] == (
        "08c1706c10eb9de7d327df4ee5fd38ccec200d0b"
    )
    assert global_rails["parent_evidence"] == {
        "schema_version": parallel_lanes["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-parallel-sideport-lanes-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(parallel_lanes_path.read_bytes()).hexdigest(),
        "evidence_digest": parallel_lanes["evidence_digest"],
    }
    assert global_rails["evidence_digest"] == digest_mapping(
        global_rails, "evidence_digest"
    )
    assert set(global_rails["source_bindings"]) == (
        feedback_safe_sideports_p2_superseded_files
    )
    # Frozen global-rails evidence describes an older exact source revision.
    # A new candidate must never make that parent claim to bind current files.
    assert hashlib.sha256(global_rails_path.read_bytes()).hexdigest() == (
        "6e1764899da65300dd84e11f64b74fe2b6c79cf298dca3bc3918df1d49e7dfb1"
    )
    assert global_rails["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "b896284b4bee1715fc3628552270cfdab41dd900c277c49a6610a67817e90904"
        ),
        "tests/visual/test_native_diagram.py": (
            "1bbb79b23df367694e8a9e74ba5bfdc426b3b8415f7a57f55c7f694cb97f61a5"
        ),
    }
    assert global_rails["regression_tests"] == [
        "test_pr204_p2_outer_peer_label_solver_converges_for_three_feedbacks",
        "test_pr204_p2_seven_parallel_feedbacks_do_not_exhaust_safe_outer_routes",
    ]
    assert global_rails["test_receipts"]["local_make_validate_task"] == (
        "7b6af10e1e1a45bb923084e1"
    )
    global_checks = global_rails["checks"]
    assert global_checks["historical_parent_receipt_unmodified"] is True
    assert global_checks["new_geometry_regressions_passed_in_local_suite"] is True
    assert global_checks["full_local_validate_passed"] is False
    assert global_checks["full_exact_head_github_ci_passed"] is False
    assert global_checks["independent_exact_head_review_pass"] is False
    assert global_checks["captain_merge_authorized"] is False

    # A create-only descendant binds the new local path geometry and RED/GREEN
    # evidence without overwriting the accepted parent or implying merge rights.
    footer_label_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-local-footer-label-p2-successor-acceptance-receipt.json"
    )
    footer_label = json.loads(footer_label_path.read_text(encoding="utf-8"))
    assert footer_label["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-"
        "local-footer-label-p2-successor.v1"
    )
    assert footer_label["based_on_pr_head"] == (
        "239d30128c23383357412dfb9ff74cc14d5bc828"
    )
    assert footer_label["parent_evidence"] == {
        "schema_version": global_rails["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-global-outer-rails-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(global_rails_path.read_bytes()).hexdigest(),
        "evidence_digest": global_rails["evidence_digest"],
    }
    assert footer_label["evidence_digest"] == digest_mapping(
        footer_label, "evidence_digest"
    )
    assert set(footer_label["source_bindings"]) == (
        feedback_safe_sideports_p2_superseded_files
    )
    # The footer-label receipt is immutable and belongs to a prior renderer.
    # Its published bindings must never be silently rewritten to match a new
    # candidate: the create-only descendant below owns the current source.
    assert hashlib.sha256(footer_label_path.read_bytes()).hexdigest() == (
        "e499b43c46c2cb98f5007f29394cbf85bf1fef83416e3fae064f8ca34d56cd35"
    )
    assert footer_label["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "e72ff87cbee8a56d5979f8d0229ffaf60ccbd0e21fd737be21ed2ba3c8451fc8"
        ),
        "tests/visual/test_native_diagram.py": (
            "fe55f8e75a408ac738c166558a7a81b94ca788acf8ffcd32fe0de0cec2274799"
        ),
    }
    relayout_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-post-footer-relayout-p2-successor-acceptance-receipt.json"
    )
    relayout = json.loads(relayout_path.read_text(encoding="utf-8"))
    assert relayout["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-post-footer-relayout-p2-successor.v1"
    )
    assert relayout["based_on_pr_head"] == "f6059f99a8fe050931692f82ffb2bb53e1f4784b"
    assert relayout["parent_evidence"] == {
        "schema_version": footer_label["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-local-footer-label-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(footer_label_path.read_bytes()).hexdigest(),
        "evidence_digest": footer_label["evidence_digest"],
    }
    assert relayout["evidence_digest"] == digest_mapping(relayout, "evidence_digest")
    assert set(relayout["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # Keep this exact, already published renderer/test binding immutable.
    assert hashlib.sha256(relayout_path.read_bytes()).hexdigest() == (
        "08710afcb154ef4f2e6d6afbbbc9aa51a67991d1cc043eb1c72cbb81c07b1038"
    )
    assert relayout["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "eba85758385ef78d9105d9964bd32aedea05668acdbbb2b84cee4443ff4aae1e"
        ),
        "tests/visual/test_native_diagram.py": (
            "4ca84e08aee1c1615e79f891a90727d36fcdcb24ae01535e4ad1ff2a2df9d02c"
        ),
    }
    long_leg_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-long-vertical-leg-p2-successor-acceptance-receipt.json"
    )
    long_leg = json.loads(long_leg_path.read_text(encoding="utf-8"))
    assert long_leg["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-long-vertical-leg-p2-successor.v1"
    )
    assert long_leg["based_on_pr_head"] == "ee8958c219bd369511a102f9a0cad613ebbd42b7"
    assert long_leg["parent_evidence"] == {
        "schema_version": relayout["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-post-footer-relayout-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(relayout_path.read_bytes()).hexdigest(),
        "evidence_digest": relayout["evidence_digest"],
    }
    assert long_leg["evidence_digest"] == digest_mapping(long_leg, "evidence_digest")
    assert set(long_leg["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # Historical published acceptance is immutable; subsequent source changes
    # are attested by a distinct chained successor, never by rewriting parent.
    assert long_leg["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "c32f28d5b06cf6ee632e1e4636ebdabf82a6a1eadb4238ac021f204383be01b6"
        ),
        "tests/visual/test_native_diagram.py": (
            "6c7dfcca3dfb27746083d034a91399a1ff3aa784cad32f92f49d66df92c3011f"
        ),
    }
    source_leg_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-outer-forward-source-leg-p2-successor-acceptance-receipt.json"
    )
    source_leg = json.loads(source_leg_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(source_leg_path.read_bytes()).hexdigest() == (
        "e29b960d5496a9439c638d8d3d1039a4247c986eb9129678fa9bb59433353339"
    )
    assert source_leg["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-outer-source-leg-p2-successor.v1"
    )
    assert source_leg["based_on_pr_head"] == "1c31233d1e622e5f6da2dbf3af8f62b3a8917732"
    assert source_leg["parent_evidence"] == {
        "schema_version": long_leg["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-long-vertical-leg-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(long_leg_path.read_bytes()).hexdigest(),
        "evidence_digest": long_leg["evidence_digest"],
    }
    assert source_leg["evidence_digest"] == digest_mapping(source_leg, "evidence_digest")
    assert set(source_leg["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # The prior acceptance is immutable: its historical source revision
    # must not be conflated with a later unaccepted code change.
    assert source_leg["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "8cc4ae8925e9f9595ad19fd728d6914eef01297f3ea6721a7c0c97538b149fe4"
        ),
        "tests/visual/test_native_diagram.py": (
            "acf63e46ca040b51e390578e97b78392d9ac1065cca2c24869d481f22c773612"
        ),
    }
    group_gap_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-sideport-group-gap-p2-successor-acceptance-receipt.json"
    )
    group_gap = json.loads(group_gap_path.read_text(encoding="utf-8"))
    assert group_gap["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-sideport-group-gap-p2-successor.v1"
    )
    assert group_gap["based_on_pr_head"] == "1ad5a9ad0bcd0ae2332e7220904aa5aeb8708487"
    assert group_gap["parent_evidence"] == {
        "schema_version": source_leg["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-outer-forward-source-leg-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(source_leg_path.read_bytes()).hexdigest(),
        "evidence_digest": source_leg["evidence_digest"],
    }
    assert group_gap["evidence_digest"] == digest_mapping(group_gap, "evidence_digest")
    assert set(group_gap["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # Bind the parent as historical source truth. The next successor, not
    # these earlier bytes, owns the revised renderer and test digests.
    assert group_gap["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "bc077ac1d4b80ed408f759d296f84a0f9043bc82c98c55dbaa353f4b028f5fb6"
        ),
        "tests/visual/test_native_diagram.py": (
            "3fba5dc0a7825d22b712670f3f81f905ae605bb7da99569e1e4a1f2e7b8bfed3"
        ),
    }
    parallel_paint_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-parallel-paint-p2-successor-acceptance-receipt.json"
    )
    parallel_paint = json.loads(parallel_paint_path.read_text(encoding="utf-8"))
    assert parallel_paint["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-parallel-paint-p2-successor.v1"
    )
    assert parallel_paint["based_on_pr_head"] == (
        "3b29dc122d6e387039d300cfa060c5ff6d0d08ad"
    )
    assert parallel_paint["parent_evidence"] == {
        "schema_version": group_gap["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-sideport-group-gap-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(group_gap_path.read_bytes()).hexdigest(),
        "evidence_digest": group_gap["evidence_digest"],
    }
    assert parallel_paint["evidence_digest"] == digest_mapping(
        parallel_paint, "evidence_digest"
    )
    assert set(parallel_paint["source_bindings"]) == (
        feedback_safe_sideports_p2_superseded_files
    )
    # The parent contains the exact previously reviewed bytes. The
    # self-loop-specific successor owns the new source/test revision.
    assert parallel_paint["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "0c0db341c5f11a40ce33f3ec0e1ac2450690d0d886c8c452398988077cfa4455"
        ),
        "tests/visual/test_native_diagram.py": (
            "7847aed8b030bb29a6b87fb0f70ce5c62b62ad79e3b218762ad9d158ebb956e2"
        ),
    }
    selfloop_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-selfloop-peers-p2-successor-acceptance-receipt.json"
    )
    selfloop = json.loads(selfloop_path.read_text(encoding="utf-8"))
    assert selfloop["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-selfloop-peers-p2-successor.v1"
    )
    assert selfloop["based_on_pr_head"] == (
        "3a52131171b3dac95096a764ccb7d93a55ef8997"
    )
    assert selfloop["parent_evidence"] == {
        "schema_version": parallel_paint["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-parallel-paint-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(parallel_paint_path.read_bytes()).hexdigest(),
        "evidence_digest": parallel_paint["evidence_digest"],
    }
    assert selfloop["evidence_digest"] == digest_mapping(selfloop, "evidence_digest")
    assert set(selfloop["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # Historical selfloop source revision remains immutable. Its successor
    # alone may bind the newly corrected painter source/test bytes.
    assert selfloop["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "b1652f804707ebeaaf9e99c8bc5e01c1b78931d5f63cb5a5a577b77eaa741c2d"
        ),
        "tests/visual/test_native_diagram.py": (
            "2df245490497924981063b2a59a379370f6d287a057025c221b1c6b139438ae4"
        ),
    }
    selfloop_paint_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-selfloop-peer-paint-order-p2-successor-acceptance-receipt.json"
    )
    selfloop_paint = json.loads(selfloop_paint_path.read_text(encoding="utf-8"))
    assert selfloop_paint["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-selfloop-peer-paint-order-p2-successor.v1"
    )
    assert selfloop_paint["based_on_pr_head"] == (
        "a1a3d9f3ce4c80410f0b2e34a63995a302bafb3e"
    )
    assert selfloop_paint["parent_evidence"] == {
        "schema_version": selfloop["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-selfloop-peers-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(selfloop_path.read_bytes()).hexdigest(),
        "evidence_digest": selfloop["evidence_digest"],
    }
    assert selfloop_paint["evidence_digest"] == digest_mapping(
        selfloop_paint, "evidence_digest"
    )
    assert set(selfloop_paint["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    # The painter predecessor is immutable historical evidence. A new,
    # digest-linked technical successor alone owns the current renderer bytes.
    assert selfloop_paint["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "2744cbef0313d0964bae0a181670942d3fa5488f17e19e4247e9810ba4c1da9e"
        ),
        "tests/visual/test_native_diagram.py": (
            "562836f09dd802262feb76578f30dfd9b0c1b571baafe26d6ade5b257bf8b6f8"
        ),
    }
    collision_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-collision-p2-successor-acceptance-receipt.json"
    )
    collision = json.loads(collision_path.read_text(encoding="utf-8"))
    assert collision["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-collision-p2-successor.v1"
    )
    assert collision["based_on_pr_head"] == (
        "1199ed66d35349cc8abfb6dc2066933db4886ebc"
    )
    assert collision["parent_evidence"] == {
        "schema_version": selfloop_paint["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-selfloop-peer-paint-order-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(selfloop_paint_path.read_bytes()).hexdigest(),
        "evidence_digest": selfloop_paint["evidence_digest"],
    }
    assert collision["evidence_digest"] == digest_mapping(
        collision, "evidence_digest"
    )
    assert set(collision["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert collision["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "8b86c63217c0b42efaa0a03d26eb4e208f1985a76ff81edd714973484da2e4c1"
        ),
        "tests/visual/test_native_diagram.py": (
            "48032e370b48a894ca7af76d17eab80912ce4c151ba4b22e99f9f6907aa4d5a5"
        ),
    }
    # Old candidate bytes remain an immutable predecessor, not the revised
    # accepted source. Only the new digest-bound successor owns current files.
    rank_gap_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-rank-gap-p2-successor-acceptance-receipt.json"
    )
    rank_gap = json.loads(rank_gap_path.read_text(encoding="utf-8"))
    assert rank_gap["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-rank-gap-p2-successor.v1"
    )
    assert rank_gap["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert rank_gap["parent_evidence"] == {
        "schema_version": collision["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-collision-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(collision_path.read_bytes()).hexdigest(),
        "evidence_digest": collision["evidence_digest"],
    }
    assert rank_gap["evidence_digest"] == digest_mapping(
        rank_gap, "evidence_digest"
    )
    assert set(rank_gap["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert rank_gap["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "2fe743c8ae5f99914b3047643f2ab21eda6193b541054d2df66209272c93e895"
        ),
        "tests/visual/test_native_diagram.py": (
            "117d1633c6625e9c1f65884b9b1379a86b78c9450daf37ac6c195fb5c7929e2a"
        ),
    }
    # This rank-gap candidate is now an immutable historical parent. Only
    # its digest-linked successor is allowed to bind the current source bytes.
    cubic_target_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-cubic-target-clearance-p2-successor-acceptance-receipt.json"
    )
    cubic_target = json.loads(cubic_target_path.read_text(encoding="utf-8"))
    assert cubic_target["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-cubic-target-clearance-p2-successor.v1"
    )
    assert cubic_target["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert cubic_target["parent_evidence"] == {
        "schema_version": rank_gap["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-rank-gap-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(rank_gap_path.read_bytes()).hexdigest(),
        "evidence_digest": rank_gap["evidence_digest"],
    }
    assert cubic_target["evidence_digest"] == digest_mapping(
        cubic_target, "evidence_digest"
    )
    assert set(cubic_target["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert cubic_target["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "c81efcb281ed1dfc3bc11cf7eaa817e008b29faa4957d5e2c8b119190e3f31f0"
        ),
        "tests/visual/test_native_diagram.py": (
            "22321e0a3a7df16f464ab34ad83ae4e66f140c6cc653f90edb0adb6b5598ae1d"
        ),
    }
    # One current technical successor supersedes the immutable cubic-target
    # Candidate. Its explicitly unaccepted visual status is a separate gate.
    stroke_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-nonouter-stroke-p2-successor-acceptance-receipt.json"
    )
    nonouter_stroke = json.loads(stroke_path.read_text(encoding="utf-8"))
    assert nonouter_stroke["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-nonouter-stroke-p2-successor.v1"
    )
    assert nonouter_stroke["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert nonouter_stroke["parent_evidence"] == {
        "schema_version": cubic_target["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-cubic-target-clearance-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(cubic_target_path.read_bytes()).hexdigest(),
        "evidence_digest": cubic_target["evidence_digest"],
    }
    assert nonouter_stroke["evidence_digest"] == digest_mapping(
        nonouter_stroke, "evidence_digest"
    )
    assert set(nonouter_stroke["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert nonouter_stroke["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "9398dd74ef572311315609ed33052c8f86f44da80b8a654d99c4260c31cf80c1"
        ),
        "tests/visual/test_native_diagram.py": (
            "9a82dc886bcfd1bfce2aca6ab6727b5adc6ea1382cc860d1e824fcd12b65500e"
        ),
    }
    # The former nonouter-stroke candidate remains an immutable predecessor.
    # Only its new digest-linked technical successor owns current source bytes.
    label_only_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-label-only-strokes-p2-successor-acceptance-receipt.json"
    )
    label_only = json.loads(label_only_path.read_text(encoding="utf-8"))
    assert label_only["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-label-only-strokes-p2-successor.v1"
    )
    assert label_only["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert label_only["parent_evidence"] == {
        "schema_version": nonouter_stroke["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-nonouter-stroke-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(stroke_path.read_bytes()).hexdigest(),
        "evidence_digest": nonouter_stroke["evidence_digest"],
    }
    assert label_only["evidence_digest"] == digest_mapping(
        label_only, "evidence_digest"
    )
    assert set(label_only["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert label_only["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "07d890ea836f02e7585c3dfe573ce6c9e1796c644b7d513bf53e5370a61c313c"
        ),
        "tests/visual/test_native_diagram.py": (
            "a95118bdf648ffeced8ab051ff3a19eb023e3b72e894f25bccab4a630470b76a"
        ),
    }
    # The previous label-only revision is immutable; it no longer owns live bytes.
    final_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-actual-label-position-p2-successor-acceptance-receipt.json"
    )
    final_successor = json.loads(final_path.read_text(encoding="utf-8"))
    assert final_successor["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-actual-label-position-p2-successor.v1"
    )
    assert final_successor["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert final_successor["parent_evidence"] == {
        "schema_version": label_only["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-label-only-strokes-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(label_only_path.read_bytes()).hexdigest(),
        "evidence_digest": label_only["evidence_digest"],
    }
    assert final_successor["evidence_digest"] == digest_mapping(
        final_successor, "evidence_digest"
    )
    assert set(final_successor["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert final_successor["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "72e8dc58c8f7f29c414fa105d144c8d35532968b8c70fce20b86c689e1031d42"
        ),
        "tests/visual/test_native_diagram.py": (
            "f765e894a4f3dbbe7e0bccfe4017aa48ce43aab128163f8e7abcd25031f1452a"
        ),
    }
    # Historical acceptances bind their own exact revisions, not live files.
    # The new create-only successor owns the current renderer/test bytes.
    card_aware_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-card-aware-outer-label-p2-successor-acceptance-receipt.json"
    )
    card_aware = json.loads(card_aware_path.read_text(encoding="utf-8"))
    assert card_aware["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-card-aware-outer-label-p2-successor.v1"
    )
    assert card_aware["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert card_aware["parent_evidence"] == {
        "schema_version": final_successor["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-actual-label-position-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(final_path.read_bytes()).hexdigest(),
        "evidence_digest": final_successor["evidence_digest"],
    }
    assert card_aware["evidence_digest"] == digest_mapping(
        card_aware, "evidence_digest"
    )
    assert set(card_aware["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert card_aware["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "04eb5eb1a05cbf0617c807ebbc109345a407a5835825f2f72cf5a2d89ab5812b"
        ),
        "tests/visual/test_native_diagram.py": (
            "aa7306609a588fe6e5a9011886b913fd5bf4cc26a8771e37435223585b6794e7"
        ),
    }
    # The card-aware candidate is immutable historical evidence; do not
    # compare its old source bytes to a newer routing revision.
    same_row_card_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-same-row-card-topport-p2-successor-acceptance-receipt.json"
    )
    same_row_card = json.loads(same_row_card_path.read_text(encoding="utf-8"))
    assert same_row_card["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-same-row-card-topport-p2-successor.v1"
    )
    assert same_row_card["based_on_pr_head"] == (
        "b6d4fd105bee2180c2499eb16a75cb91c845acca"
    )
    assert same_row_card["parent_evidence"] == {
        "schema_version": card_aware["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-card-aware-outer-label-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(card_aware_path.read_bytes()).hexdigest(),
        "evidence_digest": card_aware["evidence_digest"],
    }
    assert same_row_card["evidence_digest"] == digest_mapping(
        same_row_card, "evidence_digest"
    )
    assert set(same_row_card["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert same_row_card["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "3bcd68653253df610b571ea02aa23a61635b4bc192a3b468429e4a19fb73f5ce"
        ),
        "tests/visual/test_native_diagram.py": (
            "20de6acf3f30a6015e4b339057a6b115a4535b487f9f47e59e9dca5121f71c8b"
        ),
    }
    # Historical topport bindings are validated against recorded revision
    # digests above; only first_row_p2 below owns current working bytes.
    assert "test_pr205_p2_failclosed_same_row_card_routes" in (
        same_row_card["regression_tests"]
    )
    assert same_row_card["test_receipts"]["four_render_aborts_red"][
        "failed_cases"
    ] == 4
    assert same_row_card["test_receipts"]["four_render_aborts_green"][
        "passed_cases"
    ] == 4
    for key in (
        "deterministic_differential_seed21",
        "deterministic_differential_seed22",
    ):
        assert same_row_card["test_receipts"][key]["compared_models"] == 5000
        assert same_row_card["test_receipts"][key]["new_render_exceptions"] == 0
        assert same_row_card["test_receipts"][key]["new_card_intersections"] == 0
        assert same_row_card["test_receipts"][key]["new_foreign_label_intersections"] == 0
    assert same_row_card["local_checks"]["visual_acceptance_pass"] is False
    assert same_row_card["local_checks"]["captain_merge_authorized"] is False

    # Every predecessor remains byte-immutable, even when a new Codex review
    # requires a corrected first-row plan and deterministic detour paint order.
    first_row_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-first-row-paint-order-p2-successor-acceptance-receipt.json"
    )
    first_row_p2 = json.loads(first_row_path.read_text(encoding="utf-8"))
    assert first_row_p2["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-first-row-paint-order-p2-successor.v1"
    )
    assert first_row_p2["based_on_pr_head"] == (
        "6a3bc3f8ba614b19b59895cb23a3415656471938"
    )
    assert first_row_p2["parent_evidence"] == {
        "schema_version": same_row_card["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-same-row-card-topport-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(same_row_card_path.read_bytes()).hexdigest(),
        "evidence_digest": same_row_card["evidence_digest"],
    }
    assert first_row_p2["evidence_digest"] == digest_mapping(
        first_row_p2, "evidence_digest"
    )
    assert set(first_row_p2["source_bindings"]) == feedback_safe_sideports_p2_superseded_files
    assert first_row_p2["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "c3a96bdcfd626e6f3ab22f6f33d442f11cd2ef1b6e3d665857f26c709d515e9e"
        ),
        "tests/visual/test_native_diagram.py": (
            "295f96c3e593664b298ac88834eb75e3b90f5c379398508748d384c54369dff4"
        ),
    }
    # Historical first-row source bindings are immutable, not current bytes.
    assert set(first_row_p2["regression_tests"]) == {
        "test_pr205_codex_first_row_cross_card_uses_safe_detour",
        "test_pr205_codex_same_row_card_detour_stabilizes_paint_order",
        "test_pr205_codex_first_row_differential_failures",
        "test_pr205_codex_first_row_differential_label_clearance",
    }
    assert first_row_p2["test_receipts"]["codex_two_p2_red"]["failed_tests"] == 2
    assert first_row_p2["test_receipts"]["codex_two_p2_green"]["passed_tests"] == 2
    assert first_row_p2["test_receipts"]["first_row_differential_red"]["failed_cases"] == 5
    assert first_row_p2["test_receipts"]["first_row_focused_green"]["passed_cases"] == 6
    fuzz_receipts = first_row_p2["test_receipts"]["deterministic_head_differential_fuzz"]
    assert len(fuzz_receipts) == 6
    assert {entry["seed"] for entry in fuzz_receipts} == set(range(20520261021, 20520261027))
    assert all(
        entry["cases"] == 5000
        and entry["new_render_exceptions"] == 0
        and entry["new_card_intersections"] == 0
        and entry["new_foreign_label_intersections"] == 0
        for entry in fuzz_receipts
    )
    assert first_row_p2["local_checks"]["visual_acceptance_pass"] is False
    assert first_row_p2["local_checks"]["captain_merge_authorized"] is False
    # Final technical candidate, with immutable historical parent digest.
    first_row_terminal_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-first-row-intergroup-label-terminal-p2-successor-acceptance-receipt.json"
    )
    first_row_terminal = json.loads(first_row_terminal_path.read_text(encoding="utf-8"))
    assert first_row_terminal["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-first-row-intergroup-label-terminal-p2-successor.v1"
    )
    assert first_row_terminal["based_on_pr_head"] == (
        "6a3bc3f8ba614b19b59895cb23a3415656471938"
    )
    assert first_row_terminal["parent_evidence"] == {
        "schema_version": first_row_p2["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-first-row-paint-order-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(first_row_path.read_bytes()).hexdigest(),
        "evidence_digest": first_row_p2["evidence_digest"],
    }
    assert first_row_terminal["evidence_digest"] == digest_mapping(
        first_row_terminal, "evidence_digest"
    )
    assert first_row_terminal["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "48f41e4ac8569bab492fe20f278603e5b64c436b9b152f8c4afc120a2949c9b6"
        ),
        "tests/visual/test_native_diagram.py": (
            "68ce6ca1dc23c106051e7eb3f569eb160403c2ab1db8c3b91867f7aeca7740d7"
        ),
    }
    # Earlier terminal source bindings are historical, not current revision bytes.
    assert set(first_row_terminal["regression_tests"]) == {
        "test_pr205_p2_failclosed_same_row_card_routes",
        "test_pr205_codex_first_row_cross_card_uses_safe_detour",
        "test_pr205_codex_same_row_card_detour_stabilizes_paint_order",
        "test_pr205_codex_first_row_differential_failures",
        "test_pr205_codex_first_row_differential_label_clearance",
        "test_pr205_first_row_label_stays_in_intergroup_gap",
    }
    assert first_row_terminal["test_receipts"]["native_diagram_suite"]["exit_code"] == 0
    assert first_row_terminal["test_receipts"]["chromium_browser_smoke"] == {
        "task_id": "54e9d26d78824635ab5f5c51",
        "passed_cases": 30,
        "exit_code": 0,
    }
    terminal_fuzz = first_row_terminal["test_receipts"]["deterministic_head_differential_fuzz"]
    assert len(terminal_fuzz) == 4
    assert {entry["seed"] for entry in terminal_fuzz} == set(range(20520261021, 20520261025))
    assert all(
        entry["compared_models"] == 5000
        and entry["head_render_exceptions"] == 0
        and entry["new_render_exceptions"] == 0
        and entry["new_card_intersections"] == 0
        and entry["new_foreign_label_intersections"] == 0
        and entry["renderer_sha256"] == first_row_terminal["source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ]
        for entry in terminal_fuzz
    )
    assert first_row_terminal["local_checks"]["visual_acceptance_pass"] is False
    assert first_row_terminal["local_checks"]["captain_merge_authorized"] is False

    # Exact revision successor: the previous intergroup label candidate stays
    # immutable; current bytes belong only to this create-once peer-rail revision.
    first_row_peer_rail_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-first-row-peer-rail-p2-successor-acceptance-receipt.json"
    )
    first_row_peer_rail = json.loads(
        first_row_peer_rail_path.read_text(encoding="utf-8")
    )
    assert first_row_peer_rail["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-first-row-peer-rail-p2-successor.v1"
    )
    assert first_row_peer_rail["based_on_pr_head"] == (
        "4e5ead19055164e1b8b649fab8005b5b4e4a4e3d"
    )
    assert first_row_peer_rail["parent_evidence"] == {
        "schema_version": first_row_terminal["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-first-row-intergroup-label-terminal-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(first_row_terminal_path.read_bytes()).hexdigest(),
        "evidence_digest": first_row_terminal["evidence_digest"],
    }
    assert first_row_peer_rail["evidence_digest"] == digest_mapping(
        first_row_peer_rail, "evidence_digest"
    )
    assert first_row_peer_rail["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "8f39afd40283e20f60f8f814873929580c608b017136fb8485809b9fe581db2c"
        ),
        "tests/visual/test_native_diagram.py": (
            "e10b33bfda2f8351a2a708139be04101a75ef80b0bf60fb84d5e6c7cbc4989a8"
        ),
    }
    # This immutable peer-rail candidate is a historical source revision.
    assert first_row_peer_rail["regression_tests"] == [
        "test_pr205_codex_first_row_detours_reserve_distinct_rails"
    ]
    assert first_row_peer_rail["test_receipts"]["peer_rail_red"]["failed_tests"] == 1
    assert first_row_peer_rail["test_receipts"]["peer_rail_green"]["exit_code"] == 0
    assert first_row_peer_rail["test_receipts"]["native_diagram_suite"]["exit_code"] == 0
    assert first_row_peer_rail["test_receipts"]["chromium_browser_smoke"] == {
        "task_id": "d0ed5820372b407982a3e6ee",
        "passed_cases": 30, "exit_code": 0,
    }
    peer_fuzz = first_row_peer_rail["test_receipts"]["deterministic_differential_fuzz"]
    assert len(peer_fuzz) == 4
    assert {item["seed"] for item in peer_fuzz} == set(range(20520261021, 20520261025))
    assert all(
        item["models_compared"] == 5000
        and item["head_render_exceptions"] == 0
        and item["new_render_exceptions"] == 0
        and item["new_foreign_card_intersections"] == 0
        and item["new_foreign_label_intersections"] == 0
        and item["renderer_sha256"] == first_row_peer_rail["source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ]
        for item in peer_fuzz
    )
    focused_stress = first_row_peer_rail["test_receipts"]["focused_first_row_peer_stress"]
    assert focused_stress["evaluated_models"] == 1200
    assert focused_stress["new_render_exceptions"] == 0
    assert focused_stress["overlapping_peer_rails"] == 0
    assert focused_stress["reverse_edge_path_mismatches"] == 0
    assert first_row_peer_rail["local_checks"]["independent_exact_head_review_pass"] is False
    assert first_row_peer_rail["local_checks"]["visual_acceptance_pass"] is False
    assert first_row_peer_rail["local_checks"]["captain_merge_authorized"] is False

    # New create-only revision: reserve already planned gutter strokes before
    # accepting a card-detour rail, without altering historical predecessors.
    preplanned_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-preplanned-rail-clearance-p2-successor-acceptance-receipt.json"
    )
    preplanned_rail_successor = json.loads(
        preplanned_path.read_text(encoding="utf-8")
    )
    assert preplanned_rail_successor["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-preplanned-rail-clearance-p2-successor.v1"
    )
    assert preplanned_rail_successor["based_on_pr_head"] == (
        "9c37348049c24e6efdc63cc01528d0e9fee40130"
    )
    assert preplanned_rail_successor["parent_evidence"] == {
        "schema_version": first_row_peer_rail["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-first-row-peer-rail-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(first_row_peer_rail_path.read_bytes()).hexdigest(),
        "evidence_digest": first_row_peer_rail["evidence_digest"],
    }
    assert preplanned_rail_successor["evidence_digest"] == digest_mapping(
        preplanned_rail_successor, "evidence_digest"
    )
    assert preplanned_rail_successor["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "7e6a2c292efdbd0e1b105e39169f2c05cb0336d88d9d240a731e269946ed6689"
        ),
        "tests/visual/test_native_diagram.py": (
            "888f52f53cc2c7c6017971af9295f53aaf071798bb1407bc9ee1f283bd841d3e"
        ),
    }
    # Previous source bindings are historical; never compare to latest worktree bytes.
    assert preplanned_rail_successor["regression_tests"] == [
        "test_pr205_codex_card_detour_does_not_cover_preplanned_gutter_rail"
    ]
    assert preplanned_rail_successor["test_receipts"]["gutter_rail_red"]["failed_tests"] == 1
    assert preplanned_rail_successor["test_receipts"]["gutter_rail_green"]["exit_code"] == 0
    assert preplanned_rail_successor["test_receipts"]["native_diagram_suite"]["exit_code"] == 0
    assert preplanned_rail_successor["test_receipts"]["chromium_browser_smoke"] == {
        "task_id": "72766b2e03e04ad19cb3490f",
        "passed_cases": 30, "exit_code": 0,
    }
    fuzz = preplanned_rail_successor["test_receipts"]["head_differential_fuzz"]
    assert len(fuzz) == 4
    assert {entry["seed"] for entry in fuzz} == set(range(20520261021, 20520261025))
    assert all(
        entry["models_compared"] == 5000
        and entry["baseline_render_exceptions"] == 0
        and entry["new_render_exceptions"] == 0
        and entry["new_foreign_card_intersections"] == 0
        and entry["new_foreign_label_intersections"] == 0
        and entry["renderer_sha256"] == preplanned_rail_successor["source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ]
        for entry in fuzz
    )
    stress = preplanned_rail_successor["test_receipts"]["detour_vs_static_stress"]
    assert stress["models_checked"] == 900
    assert stress["new_render_exceptions"] == 0
    assert stress["detour_static_rail_overlaps"] == 0
    assert stress["reverse_path_mismatches"] == 0
    assert preplanned_rail_successor["local_checks"]["independent_exact_head_review_pass"] is False
    assert preplanned_rail_successor["local_checks"]["visual_acceptance_pass"] is False
    assert preplanned_rail_successor["local_checks"]["captain_merge_authorized"] is False

    # Last create-only local grouped-feedback peer revision. Its predecessor
    # remains byte-immutable despite the physical-stroke and painter-order fix.
    grouped_peer_visible_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-grouped-peer-visible-rail-p2-successor-acceptance-receipt.json"
    )
    grouped_peer_visible = json.loads(
        grouped_peer_visible_path.read_text(encoding="utf-8")
    )
    assert grouped_peer_visible["schema_version"] == (
        "schauwerk-schaubild-process-feedback-routing-grouped-peer-visible-rail-p2-successor.v1"
    )
    assert grouped_peer_visible["based_on_pr_head"] == (
        "20084a99829ff777d385299224b5407c63b6b511"
    )
    assert grouped_peer_visible["parent_evidence"] == {
        "schema_version": preplanned_rail_successor["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-preplanned-rail-clearance-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(preplanned_path.read_bytes()).hexdigest(),
        "evidence_digest": preplanned_rail_successor["evidence_digest"],
    }
    assert grouped_peer_visible["evidence_digest"] == digest_mapping(
        grouped_peer_visible, "evidence_digest"
    )
    assert grouped_peer_visible["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "71280777d79a1baf30f8a45a95e46ada3f8a30662a01733f4b53ed7f38e347e1"
        ),
        "tests/visual/test_native_diagram.py": (
            "561ba67492e6aa7a062ee16b69e1d8a821ce8dfb67c7cd053d8111d1a2c64efb"
        ),
    }
    assert grouped_peer_visible["regression_tests"] == [
        "test_pr204_p2_distinct_local_feedback_pairs_keep_separate_physical_rails"
    ]
    assert grouped_peer_visible["test_receipts"]["peer_overlap_red"]["failed_tests"] == 1
    assert grouped_peer_visible["test_receipts"]["paint_order_red"]["failed_tests"] == 1
    assert grouped_peer_visible["test_receipts"]["peer_visible_green"]["exit_code"] == 0
    assert grouped_peer_visible["test_receipts"]["native_diagram_suite"]["exit_code"] == 0
    assert grouped_peer_visible["test_receipts"]["chromium_browser_smoke"] == {
        "task_id": "de6bc5085f7a49be95ac78dc", "passed_cases": 30,
        "exit_code": 0,
    }
    grouped_fuzz = grouped_peer_visible["test_receipts"]["grouped_feedback_differential"]
    assert grouped_fuzz["evaluated_models"] == 1600
    assert grouped_fuzz["new_render_exceptions"] == 0
    assert grouped_fuzz["new_card_or_label_hits"] == 0
    assert grouped_fuzz["baseline_physical_overlaps"] == 3135
    assert grouped_fuzz["current_physical_overlaps"] == 837
    assert grouped_fuzz["remaining_overlaps_untriaged"] is True
    fuzz = grouped_peer_visible["test_receipts"]["head_differential_fuzz"]
    assert len(fuzz) == 4
    assert {item["seed"] for item in fuzz} == set(range(20520261021, 20520261025))
    assert all(
        item["models_compared"] == 5000
        and item["head_render_exceptions"] == 0
        and item["new_render_exceptions"] == 0
        and item["new_foreign_card_intersections"] == 0
        and item["new_foreign_label_intersections"] == 0
        and item["renderer_sha256"] == grouped_peer_visible["source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ]
        for item in fuzz
    )
    assert grouped_peer_visible["local_checks"]["visual_acceptance_pass"] is False
    assert grouped_peer_visible["local_checks"]["independent_exact_head_review_pass"] is False
    assert grouped_peer_visible["local_checks"]["captain_merge_authorized"] is False

    # The preceding grouped-peer receipt is an immutable historical revision.
    # Only this new create-once terminal successor binds the current source.
    reserved_feedback_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-reserved-same-row-rail-exhaustion-p2-successor-acceptance-receipt.json"
    )
    reserved_feedback = json.loads(reserved_feedback_path.read_text(encoding="utf-8"))
    assert reserved_feedback["schema_version"] == (
        "schauwerk-schaubild-feedback-reserved-same-row-rail-exhaustion-p2-successor.v1"
    )
    assert reserved_feedback["scope"] == "technical-candidate-only"
    assert reserved_feedback["based_on_pr_head"] == (
        "bbc7dafc0f7ca50daf1d6074cc353c2f6ec7dcf3"
    )
    assert reserved_feedback["parent_evidence"] == {
        "schema_version": grouped_peer_visible["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-grouped-peer-visible-rail-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(grouped_peer_visible_path.read_bytes()).hexdigest(),
        "evidence_digest": grouped_peer_visible["evidence_digest"],
    }
    assert reserved_feedback["evidence_digest"] == digest_mapping(
        reserved_feedback, "evidence_digest"
    )
    assert set(reserved_feedback["source_bindings"]) == set(
        grouped_peer_visible["source_bindings"]
    )
    assert {item["comment_id"] for item in reserved_feedback["codex_review_findings"]} == {
        4318358308, 4318358321,
    }
    assert len(reserved_feedback["regression_tests"]) == 5
    evidence_tests = reserved_feedback["test_receipts"]
    assert evidence_tests["original_exact_head_red"]["reproduced_failing_cases"] == 4
    assert evidence_tests["fixed_same_row_peer_red"]["exit_code"] == 1
    assert evidence_tests["targeted_green"]["exit_code"] == 0
    assert evidence_tests["native_diagram_suite"]["exit_code"] == 0
    assert evidence_tests["chromium_browser_smoke"]["passed_cases"] == 30
    assert evidence_tests["chromium_browser_smoke"]["exit_code"] == 0
    grouped_resolved = evidence_tests["grouped_feedback_differential"]
    assert grouped_resolved["fixed_seed"] == 20520261031
    assert grouped_resolved["models_compared"] == 1600
    assert grouped_resolved["baseline_physical_overlap_pairs"] == 837
    assert grouped_resolved["current_physical_overlap_pairs"] == 0
    assert grouped_resolved["new_render_exceptions"] == 0
    assert grouped_resolved["new_card_or_label_hits"] == 0
    assert grouped_resolved["renderer_sha256"] == reserved_feedback[
        "source_bindings"
    ]["src/schauwerk/visual/native_diagram.py"]
    saturated = evidence_tests["saturated_feedback_stress"]
    assert saturated["fixed_seed"] == 20520261050
    assert saturated["models_compared"] == 600
    assert saturated["baseline_physical_overlap_pairs"] == 2052
    assert saturated["current_physical_overlap_pairs"] == 0
    assert saturated["new_render_exceptions"] == 0
    assert saturated["new_card_or_label_hits"] == 0
    fuzz = evidence_tests["head_differential_fuzz"]
    assert len(fuzz) == 4
    assert {entry["seed"] for entry in fuzz} == set(range(20520261021, 20520261025))
    assert all(
        entry["models_compared"] == 5000
        and entry["baseline_render_exceptions"] == 0
        and entry["new_render_exceptions"] == 0
        and entry["new_card_or_label_hits"] == 0
        for entry in fuzz
    )
    assert evidence_tests["pre_successor_make_validate"]["failed_count"] == 1
    assert reserved_feedback["local_checks"]["historical_parent_receipts_byte_unchanged"]
    assert reserved_feedback["local_checks"]["visual_acceptance_pass"] is False
    assert reserved_feedback["local_checks"]["independent_exact_head_review_pass"] is False
    assert reserved_feedback["local_checks"]["captain_merge_authorized"] is False

    # The preceding source-bound receipt is historical, not automatically
    # reaccepted after the new Codex vertical-gutter P2. Verify its immutable
    # parent digest, then bind ONLY this create-once revision to current bytes.
    vertical_gutter_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-vertical-gutter-reservation-p2-successor-acceptance-receipt.json"
    )
    vertical_gutter = json.loads(vertical_gutter_path.read_text(encoding="utf-8"))
    assert vertical_gutter["schema_version"] == (
        "schauwerk-schaubild-feedback-vertical-gutter-reservation-p2-successor.v1"
    )
    assert vertical_gutter["scope"] == "technical-candidate-only"
    assert vertical_gutter["based_on_pr_head"] == (
        "0a544f981f9968ed605ad27dcb6c259581e58792"
    )
    assert vertical_gutter["parent_evidence"] == {
        "schema_version": reserved_feedback["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-reserved-same-row-rail-exhaustion-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(reserved_feedback_path.read_bytes()).hexdigest(),
        "evidence_digest": reserved_feedback["evidence_digest"],
    }
    assert vertical_gutter["evidence_digest"] == digest_mapping(
        vertical_gutter, "evidence_digest"
    )
    assert set(vertical_gutter["source_bindings"]) == set(
        reserved_feedback["source_bindings"]
    )
    # Immutable historical source bindings: only the terminal successor
    # below may bind this worktree's edited renderer and regression tests.
    assert vertical_gutter["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "4fa69acbbb468b0816596b24c6334e421b525587d2da6fdc4bad1e61b6c27e52"
        ),
        "tests/visual/test_native_diagram.py": (
            "0c7068f60ba59a8167c94ffbaf291e15a4f7508683a84199c4a0275d406e65a6"
        ),
    }
    assert vertical_gutter["codex_review_findings"] == [
        {
            "comment_id": 4321575695,
            "severity": "P2",
            "reviewed_head": "0a544f981f9968ed605ad27dcb6c259581e58792",
            "disposition": "reproduced-and-remediated",
            "summary": (
                "vertical feedback gutter stroke collinearity after horizontal rail shifts"
            ),
        }
    ]
    assert vertical_gutter["regression_tests"] == [
        "test_pr205_codex_new_vertical_gutter_overlaps_are_reserved"
    ]
    vertical_evidence = vertical_gutter["test_receipts"]
    assert vertical_evidence["vertical_gutter_red"]["failed_tests"] == 6
    assert vertical_evidence["targeted_green"]["exit_code"] == 0
    assert vertical_evidence["native_diagram_suite"]["exit_code"] == 0
    assert vertical_evidence["chromium_browser_smoke"]["passed_cases"] == 30
    assert vertical_evidence["chromium_browser_smoke"]["exit_code"] == 0
    vertical_fuzz = vertical_evidence["vertical_gutter_differential"]
    assert vertical_fuzz["fixed_seed"] == 20520261051
    assert vertical_fuzz["models_compared"] == 1000
    assert vertical_fuzz["baseline_vertical_overlap_pairs"] == 2271
    assert vertical_fuzz["current_vertical_overlap_pairs"] == 0
    assert vertical_fuzz["new_vertical_overlap_pairs"] == 0
    grouped_fuzz = vertical_evidence["grouped_feedback_differential"]
    assert grouped_fuzz["fixed_seed"] == 20520261031
    assert grouped_fuzz["models_compared"] == 1600
    assert grouped_fuzz["baseline_horizontal_overlap_pairs"] == 837
    assert grouped_fuzz["current_horizontal_overlap_pairs"] == 0
    assert grouped_fuzz["new_card_or_label_hits"] == 0
    assert grouped_fuzz["new_render_exceptions"] == 0
    assert grouped_fuzz["renderer_sha256"] == vertical_gutter[
        "source_bindings"
    ]["src/schauwerk/visual/native_diagram.py"]
    stress = vertical_evidence["saturated_feedback_differential"]
    assert stress["fixed_seed"] == 20520261050
    assert stress["models_compared"] == 600
    assert stress["baseline_horizontal_overlap_pairs"] == 2052
    assert stress["current_horizontal_overlap_pairs"] == 0
    assert stress["new_card_or_label_hits"] == 0
    assert stress["new_render_exceptions"] == 0
    fuzz = vertical_evidence["head_differential_fuzz"]
    assert len(fuzz) == 4
    assert {entry["seed"] for entry in fuzz} == set(range(20520261021, 20520261025))
    assert all(
        entry["models_compared"] == 5000
        and entry["baseline_render_exceptions"] == 0
        and entry["new_render_exceptions"] == 0
        and entry["new_card_or_label_hits"] == 0
        for entry in fuzz
    )
    assert vertical_evidence["pre_successor_make_validate"] == {
        "task_id": "36778ff4fe374dd2b15b7570",
        "passed_count": 1824,
        "failed_count": 1,
        "exit_code": 2,
        "result": "expected_previous_terminal_source_binding_failure",
    }
    assert vertical_gutter["local_checks"]["historical_parent_receipt_byte_unchanged"]
    assert vertical_gutter["local_checks"]["visual_acceptance_pass"] is False
    assert vertical_gutter["local_checks"]["independent_exact_head_review_pass"] is False
    assert vertical_gutter["local_checks"]["captain_merge_authorized"] is False
    # Outer-vs-local feedback P2 is a distinct create-only technical revision.
    outer_local_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-outer-local-vertical-reservation-p2-successor-acceptance-receipt.json"
    )
    outer_local = json.loads(outer_local_path.read_text(encoding="utf-8"))
    assert outer_local["schema_version"] == (
        "schauwerk-schaubild-feedback-outer-local-vertical-reservation-p2-successor.v1"
    )
    assert outer_local["scope"] == "technical-candidate-only"
    assert outer_local["based_on_pr_head"] == (
        "80f733454e2ec1db24e49a19e359ef03dba4480b"
    )
    assert outer_local["parent_evidence"] == {
        "schema_version": vertical_gutter["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-vertical-gutter-reservation-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(vertical_gutter_path.read_bytes()).hexdigest(),
        "evidence_digest": vertical_gutter["evidence_digest"],
    }
    assert outer_local["evidence_digest"] == digest_mapping(
        outer_local, "evidence_digest"
    )
    # The outer/local receipt stays bound to the historical 80f733 revision.
    # Only the create-once successor may claim the currently edited bytes.
    assert outer_local["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "b2b0a9c01801b62f507ced19319c7c45d16644eb1c3b24ddfea668ecc7e06733"
        ),
        "tests/visual/test_native_diagram.py": (
            "36cabf0c4393dab9da8f8676554d03f743696a3f462de2e6ec1209803f846d68"
        ),
    }
    shared_target_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-shared-target-final-label-clearance-p2-successor-acceptance-receipt.json"
    )
    shared_target_label_successor = json.loads(
        shared_target_path.read_text(encoding="utf-8")
    )
    assert shared_target_label_successor["schema_version"] == (
        "schauwerk-schaubild-feedback-shared-target-final-label-clearance-p2-successor.v1"
    )
    assert shared_target_label_successor["scope"] == "technical-candidate-only"
    assert shared_target_label_successor["based_on_pr_head"] == (
        "bf7b36a924551547e81f8ed767ebe47b1ea439be"
    )
    assert shared_target_label_successor["parent_evidence"] == {
        "schema_version": outer_local["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-outer-local-vertical-reservation-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(outer_local_path.read_bytes()).hexdigest(),
        "evidence_digest": outer_local["evidence_digest"],
    }
    assert shared_target_label_successor["evidence_digest"] == digest_mapping(
        shared_target_label_successor, "evidence_digest"
    )
    # Historical receipts are bound to their original revisions, not the
    # currently edited successor checkout.
    assert shared_target_label_successor["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "32ec3f597b733e963a79e9e5c0f63bed15d86e8c240df23289c805ce84f12d2f"
        ),
        "tests/visual/test_native_diagram.py": (
            "a7fd80ff3b49f357abfe8f88a963dfa84112d3e0decbebfbfbdb3d9a7e52e39c"
        ),
    }
    shared_target_tests = shared_target_label_successor["test_receipts"]
    assert shared_target_tests["six_variant_red"]["failed_variants"] == 6
    assert shared_target_tests["six_variant_green"]["passed_variants"] == 6
    assert shared_target_tests["native_renderer_suite"]["passed_tests"] == 315
    assert shared_target_tests["real_chromium_smoke"]["passed_tests"] == 30
    assert shared_target_tests["exact_head_differential"]["models_compared"] == 20000
    assert shared_target_tests["exact_head_differential"]["new_card_or_label_hits"] == 0
    assert (
        shared_target_tests["shared_target_physical_stroke_differential"]
        ["new_physical_overlap_pairs"]
        == 0
    )
    assert shared_target_label_successor["local_checks"]["visual_acceptance_pass"] is False
    assert (
        shared_target_label_successor["local_checks"]["independent_exact_head_review_pass"]
        is False
    )
    assert shared_target_label_successor["local_checks"]["captain_merge_authorized"] is False
    # New fixed-source P2 revision is create-once and independently bound.
    fixed_source_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-fixed-source-stem-detour-p2-successor-acceptance-receipt.json"
    )
    fixed_source = json.loads(fixed_source_path.read_text(encoding="utf-8"))
    assert fixed_source["schema_version"] == (
        "schauwerk-schaubild-feedback-fixed-source-stem-detour-p2-successor.v1"
    )
    assert fixed_source["scope"] == "technical-candidate-only"
    assert fixed_source["based_on_pr_head"] == (
        "ab12d82343b3f29a4237a4786b7081d86bb6be6e"
    )
    assert fixed_source["parent_evidence"] == {
        "schema_version": shared_target_label_successor["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-shared-target-final-label-clearance-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(shared_target_path.read_bytes()).hexdigest(),
        "evidence_digest": shared_target_label_successor["evidence_digest"],
    }
    assert fixed_source["evidence_digest"] == digest_mapping(
        fixed_source, "evidence_digest"
    )
    assert fixed_source["predecessor_source_bindings"] == (
        shared_target_label_successor["source_bindings"]
    )
    assert set(fixed_source["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Historical revision is immutable; only its new successor binds current bytes.
    assert fixed_source["codex_review_finding"]["comment_id"] == 4326401418
    assert fixed_source["regression_tests"] == [
        "test_pr206_codex_fixed_source_stem_remains_renderable",
        "test_pr206_codex_fixed_source_stem_prefers_overlap_free_detour",
    ]
    new_checks = fixed_source["test_receipts"]
    assert new_checks["reviewer_red"]["new_render_exceptions"] == 379
    assert new_checks["reviewer_green"]["models_attempted"] == 12000
    assert new_checks["reviewer_green"]["new_render_exceptions"] == 0
    assert new_checks["targeted_red"]["failed_variants"] == 2
    assert new_checks["targeted_green"]["passed_variants"] == 4
    assert new_checks["native_renderer_suite"]["passed_tests"] == 319
    assert new_checks["exact_head_differential"]["models_compared"] == 20000
    assert new_checks["exact_head_differential"]["new_render_exceptions"] == 0
    assert new_checks["exact_head_differential"]["new_card_or_label_hits"] == 0
    assert new_checks["shared_target_physical_stroke_differential"][
        "new_physical_overlap_pairs"
    ] == 0
    assert new_checks["shared_target_physical_stroke_differential"][
        "new_label_hits"
    ] == 0
    assert new_checks["rejected_unsafe_intermediate"][
        "new_physical_overlap_pairs"
    ] == 10
    assert new_checks["chromium_browser_smoke"]["passed_tests"] == 30
    assert fixed_source["local_checks"]["visual_acceptance_pass"] is False
    assert fixed_source["local_checks"]["independent_exact_head_review_pass"] is False
    assert fixed_source["local_checks"]["captain_merge_authorized"] is False
    # Last exact-Source-Port P2 candidate binds its immutable direct parent.
    saturated_source_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-saturated-same-row-source-port-p2-successor-acceptance-receipt.json"
    )
    saturated_source = json.loads(
        saturated_source_path.read_text(encoding="utf-8")
    )
    assert saturated_source["schema_version"] == (
        "schauwerk-schaubild-feedback-saturated-same-row-source-port-p2-successor.v1"
    )
    assert saturated_source["scope"] == "technical-candidate-only"
    assert saturated_source["based_on_pr_head"] == (
        "0b164129425ae757ac826bcfa45330e408ddc843"
    )
    assert saturated_source["parent_evidence"] == {
        "schema_version": fixed_source["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-fixed-source-stem-detour-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(fixed_source_path.read_bytes()).hexdigest(),
        "evidence_digest": fixed_source["evidence_digest"],
    }
    assert saturated_source["evidence_digest"] == digest_mapping(
        saturated_source, "evidence_digest"
    )
    assert saturated_source["predecessor_source_bindings"] == (
        fixed_source["source_bindings"]
    )
    assert set(saturated_source["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Historical source bytes stay immutable; the following terminal successor binds current files.
    assert saturated_source["codex_review_finding"]["comment_id"] == 4327968056
    assert saturated_source["regression_tests"] == [
        "test_pr206_codex_saturated_same_row_card_can_shift_source_port"
    ]
    verified = saturated_source["test_receipts"]
    assert verified["targeted_red"]["failed_variants"] == 2
    assert verified["codex_p2_differential"]["models_attempted"] == 12000
    assert verified["codex_p2_differential"]["new_render_exceptions"] == 0
    assert verified["exact_source_20k_differential"]["models_compared"] == 20000
    assert verified["exact_source_20k_differential"]["new_card_or_label_hits"] == 0
    assert verified["physical_stroke_2600_differential"][
        "new_physical_overlap_pairs"
    ] == 0
    for gate in (
        "visual_acceptance_pass",
        "independent_exact_head_review_pass",
        "captain_merge_authorized",
        "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert saturated_source["local_checks"][gate] is False


    # Create-only final local R3/Codex revision with the exact terminal parent.
    sideport_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-three-group-sideport-r3-tuple-successor-acceptance-receipt.json"
    )
    sideport = json.loads(sideport_path.read_text(encoding="utf-8"))
    assert sideport["schema_version"] == (
        "schauwerk-schaubild-feedback-three-group-sideport-r3-tuple-successor.v1"
    )
    assert sideport["scope"] == "technical-candidate-only"
    assert sideport["based_on_pr_head"] == (
        "0f93ac50eb27f3b3c9d71e52a8ff553b28e80da0"
    )
    assert sideport["parent_evidence"] == {
        "schema_version": saturated_source["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-saturated-same-row-source-port-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(saturated_source_path.read_bytes()).hexdigest(),
        "evidence_digest": saturated_source["evidence_digest"],
    }
    assert sideport["evidence_digest"] == digest_mapping(
        sideport, "evidence_digest"
    )
    assert sideport["predecessor_source_bindings"] == (
        saturated_source["source_bindings"]
    )
    assert set(sideport["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # This historical source revision is retained but does not bind the terminal build.
    assert sideport["review_findings"][0]["comment_id"] == 4328507158
    assert sideport["review_findings"][1]["unit"] == "grabowski-job-4fc79a066b6a"
    assert sideport["test_receipts"]["targeted_red"]["failed_variants"] == 5
    assert sideport["test_receipts"]["targeted_green"]["passed_variants"] == 11
    assert sideport["test_receipts"]["codex_p2_differential"]["new_render_exceptions"] == 0
    assert sideport["test_receipts"]["generic_geometry_differential"]["models_compared"] == 20000
    assert sideport["test_receipts"]["physical_stroke_differential"][
        "new_physical_overlap_pairs"
    ] == 0
    for gate in (
        "visual_acceptance_pass", "independent_exact_head_review_pass",
        "captain_merge_authorized", "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert sideport["local_checks"][gate] is False

    # Exact terminal four-group / anchored-selfloop Source+Test successor.
    final_sideport_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-four-group-sideport-anchored-selfloop-p2-successor-acceptance-receipt.json"
    )
    final_sideport = json.loads(
        final_sideport_path.read_text(encoding="utf-8")
    )
    assert final_sideport["schema_version"] == (
        "schauwerk-schaubild-feedback-four-group-sideport-anchored-selfloop-p2-successor.v1"
    )
    assert final_sideport["scope"] == "technical-candidate-only"
    assert final_sideport["based_on_pr_head"] == (
        "eff6bb90f4c0c5c1ae7eec62c309b884b49e832b"
    )
    assert final_sideport["parent_evidence"] == {
        "schema_version": sideport["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-three-group-sideport-r3-tuple-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(sideport_path.read_bytes()).hexdigest(),
        "evidence_digest": sideport["evidence_digest"],
    }
    assert final_sideport["evidence_digest"] == digest_mapping(
        final_sideport, "evidence_digest"
    )
    assert final_sideport["predecessor_source_bindings"] == (
        sideport["source_bindings"]
    )
    assert set(final_sideport["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Historical four-group bytes remain immutable. Only the new terminal
    # reverse-cubic successor binds the current candidate Source/Test bytes.
    reverse_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-reverse-anchored-cubic-p2-successor-acceptance-receipt.json"
    )
    reverse = json.loads(reverse_path.read_text(encoding="utf-8"))
    assert reverse["schema_version"] == (
        "schauwerk-schaubild-feedback-reverse-anchored-cubic-p2-successor.v1"
    )
    assert reverse["scope"] == "technical-candidate-only"
    assert reverse["based_on_pr_head"] == (
        "a9d8a2e26d7d99fef6bec3e04d4490021c852a71"
    )
    assert reverse["parent_evidence"] == {
        "schema_version": final_sideport["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-four-group-sideport-anchored-selfloop-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(final_sideport_path.read_bytes()).hexdigest(),
        "evidence_digest": final_sideport["evidence_digest"],
    }
    assert reverse["predecessor_source_bindings"] == final_sideport["source_bindings"]
    assert reverse["evidence_digest"] == digest_mapping(reverse, "evidence_digest")
    assert set(reverse["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Immutable predecessor binds its historic Source/Test bytes, not HEAD.
    sidegap_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-selfloop-sidegap-saturation-p2-successor-acceptance-receipt.json"
    )
    sidegap = json.loads(sidegap_path.read_text(encoding="utf-8"))
    assert sidegap["schema_version"] == (
        "schauwerk-schaubild-feedback-selfloop-sidegap-saturation-p2-successor.v1"
    )
    assert sidegap["scope"] == "technical-candidate-only"
    assert sidegap["based_on_pr_head"] == (
        "3bf454584f96136096d1d09f535b83507381693f"
    )
    assert sidegap["parent_evidence"] == {
        "schema_version": reverse["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-reverse-anchored-cubic-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(reverse_path.read_bytes()).hexdigest(),
        "evidence_digest": reverse["evidence_digest"],
    }
    assert sidegap["predecessor_source_bindings"] == reverse["source_bindings"]
    assert sidegap["evidence_digest"] == digest_mapping(sidegap, "evidence_digest")
    assert set(sidegap["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Historic Codex side-gap successor remains immutable; only the new
    # R3 successor binds the exact current committed candidate bytes.
    r3_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-r3-sidegap-wide-label-cubic-clearance-successor-acceptance-receipt.json"
    )
    r3_sidegap = json.loads(r3_path.read_text(encoding="utf-8"))
    assert r3_sidegap["schema_version"] == (
        "schauwerk-schaubild-feedback-r3-sidegap-wide-label-cubic-clearance-successor.v1"
    )
    assert r3_sidegap["scope"] == "technical-candidate-only"
    assert r3_sidegap["based_on_pr_head"] == (
        "f177b849251f2be96e89931f1476814f3c568463"
    )
    assert r3_sidegap["parent_evidence"] == {
        "schema_version": sidegap["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-selfloop-sidegap-saturation-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(sidegap_path.read_bytes()).hexdigest(),
        "evidence_digest": sidegap["evidence_digest"],
    }
    assert r3_sidegap["predecessor_source_bindings"] == sidegap["source_bindings"]
    assert r3_sidegap["evidence_digest"] == digest_mapping(
        r3_sidegap, "evidence_digest"
    )
    assert set(r3_sidegap["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Historical R3 successor keeps its original revision binding;
    # the terminal Codex fixed-stem successor alone binds live Source/Test.
    fixed_peer_stem_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-fixed-long-source-stem-label-p2-successor-acceptance-receipt.json"
    )
    fixed_peer_stem_successor = json.loads(
        fixed_peer_stem_path.read_text(encoding="utf-8")
    )
    assert fixed_peer_stem_successor["schema_version"] == (
        "schauwerk-schaubild-feedback-fixed-long-source-stem-label-p2-successor.v1"
    )
    assert fixed_peer_stem_successor["scope"] == "technical-candidate-only"
    assert fixed_peer_stem_successor["based_on_pr_head"] == (
        "1fc02aa59eddbc98347f82347543a343b64e077b"
    )
    assert fixed_peer_stem_successor["parent_evidence"] == {
        "schema_version": r3_sidegap["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-r3-sidegap-wide-label-cubic-clearance-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(r3_path.read_bytes()).hexdigest(),
        "evidence_digest": r3_sidegap["evidence_digest"],
    }
    assert fixed_peer_stem_successor["predecessor_source_bindings"] == (
        r3_sidegap["source_bindings"]
    )
    assert fixed_peer_stem_successor["evidence_digest"] == digest_mapping(
        fixed_peer_stem_successor, "evidence_digest"
    )
    assert set(fixed_peer_stem_successor["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Every historical successor retains its own fixed source revision. The
    # next create-only successor, not its predecessor, binds current code.
    assert hashlib.sha256(fixed_peer_stem_path.read_bytes()).hexdigest() == (
        "7883fa4b4de1d85a9d0e3b11d0217e50819c5aa35ec2ddf09801686275b1ac4c"
    )
    pr206_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-final-label-clearance-successor-acceptance-receipt.json"
    )
    pr206_final = json.loads(pr206_path.read_text(encoding="utf-8"))
    assert pr206_final["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-final-label-clearance-successor.v1"
    )
    assert pr206_final["scope"] == "technical-candidate-only"
    assert pr206_final["based_on_pr_head"] == (
        "ef683491764f3c75c7bafb5852cf852a9021d78d"
    )
    assert pr206_final["compared_against_main_head"] == (
        "cea2ca6364bcb9564ee30bc21af6194c3b4401f4"
    )
    assert pr206_final["parent_evidence"] == {
        "schema_version": fixed_peer_stem_successor["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-fixed-long-source-stem-label-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(fixed_peer_stem_path.read_bytes()).hexdigest(),
        "evidence_digest": fixed_peer_stem_successor["evidence_digest"],
    }
    assert pr206_final["predecessor_source_bindings"] == (
        fixed_peer_stem_successor["source_bindings"]
    )
    assert pr206_final["evidence_digest"] == digest_mapping(
        pr206_final, "evidence_digest"
    )
    assert set(pr206_final["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # The exact published predecessor must stay byte-identical; only this
    # next create-only SHA-bound R3 technical successor binds current source.
    assert hashlib.sha256(pr206_path.read_bytes()).hexdigest() == (
        "3004126f5adf1edc4891ea1f6a062891833a3aae4b2e57063f9e575a07c6531a"
    )
    pr206_r3_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-r3-physical-semantic-clearance-successor-acceptance-receipt.json"
    )
    pr206_r3 = json.loads(pr206_r3_path.read_text(encoding="utf-8"))
    assert pr206_r3["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-r3-physical-semantic-clearance-successor.v1"
    )
    assert pr206_r3["scope"] == "technical-candidate-only"
    assert pr206_r3["based_on_published_pr_head"] == (
        "deca5f9bb3e1421493b11415be3abeb6dbd57b4c"
    )
    assert pr206_r3["parent_evidence"] == {
        "schema_version": pr206_final["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-final-label-clearance-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(pr206_path.read_bytes()).hexdigest(),
        "evidence_digest": pr206_final["evidence_digest"],
    }
    assert pr206_r3["predecessor_source_bindings"] == (
        pr206_final["source_bindings"]
    )
    assert pr206_r3["evidence_digest"] == digest_mapping(
        pr206_r3, "evidence_digest"
    )
    assert set(pr206_r3["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # The R3 predecessor is a fixed published historical revision.
    # Only the subsequent create-only Codex physical-rail P2 successor binds
    # the current renderer and native regression suite.
    assert hashlib.sha256(pr206_r3_path.read_bytes()).hexdigest() == (
        "debc2015721578a5915e78c29d353790e0a650a602d5dbb8522c3cef79d1ce2b"
    )
    codex_rail_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-codex-process-rail-p2-successor-acceptance-receipt.json"
    )
    codex_rail = json.loads(codex_rail_path.read_text(encoding="utf-8"))
    assert codex_rail["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-codex-process-rail-p2-successor.v1"
    )
    assert codex_rail["scope"] == "technical-candidate-only"
    assert codex_rail["based_on_published_pr_head"] == (
        "b43908bc110de33b8f8660935a1df5686c49082c"
    )
    assert codex_rail["parent_evidence"] == {
        "schema_version": pr206_r3["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-r3-physical-semantic-clearance-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(pr206_r3_path.read_bytes()).hexdigest(),
        "evidence_digest": pr206_r3["evidence_digest"],
    }
    assert codex_rail["predecessor_source_bindings"] == (
        pr206_r3["source_bindings"]
    )
    assert codex_rail["evidence_digest"] == digest_mapping(
        codex_rail, "evidence_digest"
    )
    assert set(codex_rail["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Published Codex P2 is a fixed predecessor. Only the new create-only
    # R3 final-SVG technical successor binds the current renderer/test bytes.
    assert hashlib.sha256(codex_rail_path.read_bytes()).hexdigest() == (
        "de453dba72d5460656eabb5ca2f41ff4f1a7228c15b2be7d4abfebc78e1ea215"
    )
    r3_final_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-r3-final-svg-axis-clearance-successor-acceptance-receipt.json"
    )
    r3_final = json.loads(r3_final_path.read_text(encoding="utf-8"))
    assert r3_final["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-r3-final-svg-axis-clearance-successor.v1"
    )
    assert r3_final["scope"] == "technical-candidate-only"
    assert r3_final["based_on_published_pr_head"] == (
        "70d9c9154505205f920ff70f8e9ca8c68e0bbd0c"
    )
    assert r3_final["parent_evidence"] == {
        "schema_version": codex_rail["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-codex-process-rail-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(codex_rail_path.read_bytes()).hexdigest(),
        "evidence_digest": codex_rail["evidence_digest"],
    }
    assert r3_final["predecessor_source_bindings"] == (
        codex_rail["source_bindings"]
    )
    assert r3_final["evidence_digest"] == digest_mapping(
        r3_final, "evidence_digest"
    )
    assert set(r3_final["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # The R3 final receipt remains an immutable historical source binding.
    assert hashlib.sha256(r3_final_path.read_bytes()).hexdigest() == (
        "3642b27f0f6779c6148a3893cb8c6688c4aaa319a9bca54805d0a9ec70f5082e"
    )
    assert r3_final["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "5671d355a3d9c57b3c24adafbc0618033781429c78bec4da1b0ecad536ca6b5e"
        ),
        "tests/visual/test_native_diagram.py": (
            "78f83101586b384fd4094988788a9638ea3964210480bcffc0a7c611e5c472ea"
        ),
    }
    dense_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-dense-single-group-feedback-reorder-p2-successor-acceptance-receipt.json"
    )
    dense = json.loads(dense_path.read_text(encoding="utf-8"))
    assert dense["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-dense-single-group-reorder-p2-successor.v1"
    )
    assert dense["scope"] == "technical-candidate-only"
    assert dense["parent_evidence"] == {
        "schema_version": r3_final["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-r3-final-svg-axis-clearance-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(r3_final_path.read_bytes()).hexdigest(),
        "evidence_digest": r3_final["evidence_digest"],
    }
    assert dense["predecessor_source_bindings"] == r3_final["source_bindings"]
    assert dense["evidence_digest"] == digest_mapping(dense, "evidence_digest")
    assert set(dense["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Both published technical receipts are immutable, historical revisions.
    assert hashlib.sha256(dense_path.read_bytes()).hexdigest() == (
        "e75758fb94fa12aa094bb6d0213132949491badc6c219ea317c013d419e4341f"
    )
    assert dense["source_bindings"] == {
        "src/schauwerk/visual/native_diagram.py": (
            "29a1a64c7aa457d9d656ca9d3ad39e27b78599e29d32ec64fd54a9fbab68acf1"
        ),
        "tests/visual/test_native_diagram.py": (
            "aa7988d014b01a01b8e535ea38353eb4fba9c930c25c23c97442971e6ef4faf4"
        ),
    }
    dense_finalization_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / (
            "feedback-pr206-dense-single-group-validation-"
            "finalization-successor-acceptance-receipt.json"
        )
    )
    dense_finalization = json.loads(
        dense_finalization_path.read_text(encoding="utf-8")
    )
    assert hashlib.sha256(dense_finalization_path.read_bytes()).hexdigest() == (
        "0fe7150a85b36f8d0258e0a679b26af07e441a8735121be5b9a63939e3c34b93"
    )
    assert dense_finalization["parent_evidence"] == {
        "schema_version": dense["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-dense-single-group-feedback-reorder-p2-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(dense_path.read_bytes()).hexdigest(),
        "evidence_digest": dense["evidence_digest"],
    }
    assert dense_finalization["predecessor_source_bindings"] == dense["source_bindings"]
    assert dense_finalization["source_bindings"] == dense["source_bindings"]
    assert dense_finalization["evidence_digest"] == digest_mapping(
        dense_finalization, "evidence_digest"
    )
    assert dense_finalization["local_checks"]["full_make_validate_pass"] is True
    r3_physical_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / (
            "feedback-pr206-r3-physical-semantic-finalization-"
            "successor-acceptance-receipt.json"
        )
    )
    r3_physical = json.loads(r3_physical_path.read_text(encoding="utf-8"))
    assert r3_physical["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-r3-physical-semantic-finalization-successor.v1"
    )
    assert r3_physical["scope"] == "technical-candidate-only"
    assert hashlib.sha256(r3_physical_path.read_bytes()).hexdigest() == (
        "bcf449f187896bdb3176016d02964fdc959350952230fcad1186ad19bf644050"
    )
    assert r3_physical["parent_evidence"] == {
        "schema_version": dense_finalization["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-dense-single-group-validation-finalization-"
            "successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(dense_finalization_path.read_bytes()).hexdigest(),
        "evidence_digest": dense_finalization["evidence_digest"],
    }
    assert r3_physical["predecessor_source_bindings"] == dense["source_bindings"]
    assert r3_physical["evidence_digest"] == digest_mapping(
        r3_physical, "evidence_digest"
    )
    # Historical source hashes are immutable proof of prior revisions, not
    # assertions against later renderer bytes. Bind only the terminal
    # source/test successor to this checkout's exact current files.
    review_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / "feedback-pr206-review-comments-20261022-successor-acceptance-receipt.json"
    )
    review = json.loads(review_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(review_path.read_bytes()).hexdigest() == (
        "34fd2827298e3ed4637c6021f7bf97d6f22074912b50bfa441cf4d0d4ba2d413"
    )
    assert review["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-review-comments-20261022-successor.v1"
    )
    assert review["scope"] == "technical-candidate-only"
    assert review["based_on_published_pr_head"] == (
        "89be9f0f8936a022410533d16bbaf89eb2f75059"
    )
    assert review["parent_evidence"] == {
        "schema_version": r3_physical["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-r3-physical-semantic-finalization-"
            "successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(r3_physical_path.read_bytes()).hexdigest(),
        "evidence_digest": r3_physical["evidence_digest"],
    }
    assert review["predecessor_source_bindings"] == r3_physical["source_bindings"]
    assert review["evidence_digest"] == digest_mapping(review, "evidence_digest")
    assert set(review["source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram.py",
    }
    # Earlier source bindings remain verifiable as immutable revisions.
    # Only the new terminal successor binds the exact renderer/test bytes.
    physical_final_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / (
            "feedback-pr206-review-comments-20261022-physical-differential-"
            "finalization-successor-acceptance-receipt.json"
        )
    )
    physical_final = json.loads(
        physical_final_path.read_text(encoding="utf-8")
    )
    assert hashlib.sha256(physical_final_path.read_bytes()).hexdigest() == (
        "40d9925138652928c01a3296c2cbbc6eaf31b34a3d1dcdcbf06a24f9db842d45"
    )
    assert physical_final["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-review-physical-differential-finalization.v1"
    )
    assert physical_final["scope"] == "technical-candidate-only"
    assert physical_final["based_on_published_pr_head"] == (
        "89be9f0f8936a022410533d16bbaf89eb2f75059"
    )
    assert physical_final["parent_evidence"] == {
        "schema_version": review["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-review-comments-20261022-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(review_path.read_bytes()).hexdigest(),
        "evidence_digest": review["evidence_digest"],
    }
    assert physical_final["predecessor_source_bindings"] == review["source_bindings"]
    assert physical_final["evidence_digest"] == digest_mapping(
        physical_final, "evidence_digest"
    )
    assert set(physical_final["source_bindings"]) == set(review["source_bindings"])
    # The first two immutable review successors are historical revisions.
    # Only this final technical successor binds the current source/test bytes.
    local_final_path = (
        SCHAUBILD_PROCESS_FEEDBACK_ROUTING_OUTER_PATH_EVIDENCE
        / (
            "feedback-pr206-review-comments-20261022-internal-gap-"
            "finalization-successor-acceptance-receipt.json"
        )
    )
    local_final = json.loads(local_final_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(local_final_path.read_bytes()).hexdigest() == (
        "da5d37c0597bcefca01e1adb999faa259681d7ef1cc632a9fedb0b4a7d9e5aa4"
    )
    assert local_final["schema_version"] == (
        "schauwerk-schaubild-feedback-pr206-internal-gap-finalization.v1"
    )
    assert local_final["scope"] == "technical-candidate-only"
    assert local_final["based_on_published_pr_head"] == (
        "89be9f0f8936a022410533d16bbaf89eb2f75059"
    )
    assert local_final["parent_evidence"] == {
        "schema_version": physical_final["schema_version"],
        "path": (
            "docs/operators/evidence/"
            "schaubild-process-feedback-routing-outer-path-20261010/"
            "feedback-pr206-review-comments-20261022-physical-differential-"
            "finalization-successor-acceptance-receipt.json"
        ),
        "file_sha256": hashlib.sha256(physical_final_path.read_bytes()).hexdigest(),
        "evidence_digest": physical_final["evidence_digest"],
    }
    assert local_final["predecessor_source_bindings"] == physical_final[
        "source_bindings"
    ]
    assert local_final["evidence_digest"] == digest_mapping(
        local_final, "evidence_digest"
    )
    assert set(local_final["source_bindings"]) == set(physical_final["source_bindings"])
    # An immutable acceptance for the previous route implementation does not
    # attest newly changed source bytes. Prove the exact predecessor first,
    # then bind only this one superseded source to a new technical candidate.
    knowledge_map_successor_path = (
        ROOT / "docs/operators/evidence/schaubild-knowledge-map-detour-20261105"
        / "technical-proof.json"
    )
    knowledge_map_successor = json.loads(knowledge_map_successor_path.read_text(encoding="utf-8"))
    assert knowledge_map_successor["schema_version"] == (
        "schauwerk-knowledge-map-routing-technical-successor.v1"
    )
    assert knowledge_map_successor["scope"] == "technical-candidate-only"
    assert knowledge_map_successor["predecessor_receipt"] == {
        "path": str(local_final_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(local_final_path.read_bytes()).hexdigest(),
        "predecessor_source_sha256": local_final["source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ],
    }
    assert set(knowledge_map_successor["current_source_bindings"]) == {
        "src/schauwerk/visual/native_diagram.py",
        "tests/visual/test_native_diagram_gate1_proof.py",
    }
    # The historical knowledge-map proof remains immutable. A new Canvas-only
    # label-clearance revision supersedes its source hash without inheriting
    # the earlier visual acceptance or changing that proof's recorded bytes.
    clearance_proof_path = (
        ROOT / "docs/operators/evidence/schaubild-canvas-edge-label-clearance-20261107"
        / "technical-proof.json"
    )
    clearance = json.loads(clearance_proof_path.read_text(encoding="utf-8"))
    assert clearance["schema_version"] == (
        "schauwerk-canvas-edge-label-clearance-technical-proof.v1"
    )
    assert clearance["scope"] == "technical-candidate-only"
    assert clearance["predecessor_technical_proof"] == {
        "path": str(knowledge_map_successor_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(knowledge_map_successor_path.read_bytes()).hexdigest(),
    }
    assert clearance["predecessor_source_sha256"] == (
        knowledge_map_successor["current_source_bindings"][
            "src/schauwerk/visual/native_diagram.py"
        ]
    )
    # Previous accepted label revision keeps its immutable source hash;
    # only the new independently bound smart-edge technical candidate owns
    # current native_diagram.py bytes.
    smart_proof = _smart_edge_source_proof()
    native_diagram_path = "src/schauwerk/visual/native_diagram.py"
    assert smart_proof["base_source_bindings"][native_diagram_path] == (
        clearance["source_bindings"][native_diagram_path]
    )
    assert clearance["source_bindings"] == {
        name: (
            smart_proof["base_source_bindings"][name]
            if name == native_diagram_path
            else _historical_source_sha256(name)
        )
        for name in (
            native_diagram_path,
            "tests/visual/test_native_canvas_label_clearance.py",
        )
    }
    assert clearance["evidence_digest"] == digest_mapping(clearance, "evidence_digest")
    assert clearance["visual_acceptance"] == "pending"
    for name, expected in knowledge_map_successor["current_source_bindings"].items():
        if name == "src/schauwerk/visual/native_diagram.py":
            assert expected == clearance["predecessor_source_sha256"]
            continue
        assert _historical_source_sha256(name) == expected
    assert knowledge_map_successor["checks"]["visual_acceptance"] == "pending"
    for name, expected in local_final["source_bindings"].items():
        if name == "src/schauwerk/visual/native_diagram.py":
            assert expected == knowledge_map_successor["predecessor_receipt"][
                "predecessor_source_sha256"
            ]
            continue
        assert _historical_source_sha256(name) == expected
    assert local_final["measured_differentials"]["published_head_900"][
        "new_render_exceptions"
    ] == 0
    assert local_final["measured_differentials"]["published_head_900"][
        "new_physical_stroke_overlaps"
    ] == 0
    assert local_final["measured_differentials"]["local_gutter_17211"][
        "invalid_assigned_lanes"
    ] == 0
    assert all(
        record["status"] == "succeeded"
        and len(record["argv_sha256"]) == 64
        and len(record["finalization_receipt_sha256"]) == 64
        for record in local_final["test_receipts"].values()
    )
    for gate in (
        "full_make_validate_pass", "independent_exact_head_review_pass",
        "visual_acceptance_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert local_final["local_checks"][gate] is False
    assert physical_final["resolution"]["physical_peer_overlap_recheck"][
        "new_render_exceptions"
    ] == 0
    assert physical_final["resolution"]["physical_peer_overlap_recheck"][
        "new_semantic_physical_overlaps"
    ] == 0
    assert physical_final["resolution"]["new_permanent_pair_regressions"][
        "passed"
    ] == 10
    assert physical_final["resolution"]["new_chrome_browser_smoke"][
        "checks"
    ] == 30
    for successor_receipt in (review, physical_final):
        assert all(
            record["status"] == "succeeded"
            and len(record["argv_sha256"]) == 64
            and len(record["finalization_receipt_sha256"]) == 64
            for record in successor_receipt["test_receipts"].values()
        )
    for gate in (
        "full_make_validate_pass", "independent_exact_head_review_pass",
        "visual_acceptance_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_production_verified",
    ):
        assert physical_final["local_checks"][gate] is False
    for gate in (
        "full_make_validate_pass", "new_differential_cohort_complete",
        "independent_exact_head_review_pass", "visual_acceptance_pass",
        "captain_merge_authorized", "oci_registry_published",
        "commonthing_production_verified",
    ):
        assert review["checks"][gate] is False
    assert r3_physical["measured_differentials"]["actual_main_12000"][
        "new_render_exceptions_vs_actual_main"
    ] == 0
    assert r3_physical["measured_differentials"]["physical_strokes_against_70d_2600"][
        "new_physical_stroke_overlaps"
    ] == 0
    assert r3_physical["measured_differentials"]["semantic_ownership_2200"][
        "newly_ambiguous"
    ] == 0
    assert all(
        record["status"] == "succeeded"
        and len(record["argv_sha256"]) == 64
        and len(record["finalization_receipt_sha256"]) == 64
        for record in r3_physical["test_receipts"].values()
    )
    assert r3_physical["local_checks"]["full_make_validate_pass"] is True
    for gate in (
        "independent_exact_head_review_pass", "visual_acceptance_pass",
        "captain_merge_authorized", "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert r3_physical["local_checks"][gate] is False
    assert dense["codex_confirmed_p2"]["comment_id"] == 4341811267
    assert dense["codex_confirmed_p2"]["local_green_variants_on_candidate"] == 2
    assert dense["measured_differentials"]["actual_main_12k"][
        "new_candidate_render_errors_vs_actual_main"
    ] == 0
    assert dense["measured_differentials"]["geometry_20k"][
        "new_card_label_hits"
    ] == 0
    assert dense["measured_differentials"]["physical_2600"][
        "new_physical_overlap_pairs"
    ] == 0
    assert dense["measured_differentials"]["semantic_proximity_2200"][
        "newly_far_labels"
    ] == 0
    assert all(
        record["status"] == "succeeded"
        and len(record["finalization_receipt_sha256"]) == 64
        for record in dense["test_receipts"].values()
    )
    for gate in (
        "full_make_validate_pass", "independent_exact_head_review_pass",
        "visual_acceptance_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert dense["local_checks"][gate] is False
    assert r3_final["differential_published_to_candidate_2200"][
        "new_semantically_far_labels"
    ] == 0
    assert r3_final["differential_published_to_candidate_2200"][
        "height_grew_models"
    ] == 0
    assert r3_final["differential_published_to_candidate_2200"][
        "new_width_expansion_models"
    ] == 0
    assert r3_final["differential_published_to_candidate_2200"][
        "new_semantically_near_labels"
    ] == 348
    for scope, minimum in (
        ("historical_actual_main_12k", 12000),
        ("geometry_actual_main_20k", 20000),
        ("physical_strokes_2600", 2600),
        ("saturated_groups_2200", 2200),
        ("semantic_published_delta_2200", 2200),
        ("chrome_browser_smoke", 30),
    ):
        assert r3_final["test_receipts"][scope]["models_or_cases"] == minimum
    assert all(
        record["status"] == "succeeded"
        and len(record["finalization_receipt_sha256"]) == 64
        for record in r3_final["test_receipts"].values()
    )
    for gate in (
        "independent_exact_head_review_pass", "visual_acceptance_pass",
        "captain_merge_authorized", "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert r3_final["local_checks"][gate] is False
    assert codex_rail["review_finding"]["comment_id"] == 4341341832
    assert codex_rail["test_receipts"]["codex_exact_published_red"][
        "models_or_variants"
    ] == 2
    for name, total in (
        ("historical_actual_main_12k", 12000),
        ("geometry_actual_main_20k", 20000),
        ("physical_strokes_2600", 2600),
        ("saturated_groups_2200", 2200),
        ("semantic_proximity_2200", 2200),
        ("chrome_smokes", 30),
    ):
        assert codex_rail["test_receipts"][name]["models_or_variants"] == total
    assert all(
        record["status"] == "succeeded"
        and len(record["finalization_receipt_sha256"]) == 64
        for record in codex_rail["test_receipts"].values()
    )
    assert [variant["new_physical_overlap_pairs"]
            for variant in codex_rail["rejected_approaches"]] == [14, 3]
    assert codex_rail["measured_semantic_label_proximity"][
        "candidate_newly_far_labels"
    ] == 0
    assert codex_rail["measured_semantic_label_proximity"][
        "candidate_increased_canvas_width_cases"
    ] == 0
    for gate in (
        "full_make_validate_pass", "independent_exact_head_review_pass",
        "visual_acceptance_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert codex_rail["local_checks"][gate] is False
    assert pr206_r3["measured_2200_semantic_label_proximity"][
        "candidate_newly_far_labels"
    ] == 0
    assert pr206_r3["measured_2200_semantic_label_proximity"][
        "candidate_increased_canvas_width_cases"
    ] == 0
    assert all(
        item["status"] == "succeeded"
        and len(item["finalization_receipt_sha256"]) == 64
        for item in pr206_r3["test_receipts"].values()
    )
    assert pr206_r3["local_checks"]["full_native_and_editor_suite_pass"] is True
    assert pr206_r3["local_checks"]["chromium_smoke_30_pass"] is True
    for gate in (
        "full_make_validate_pass", "independent_exact_head_review_pass",
        "visual_acceptance_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert pr206_r3["local_checks"][gate] is False
    assert [f["comment_id"] for f in pr206_final["codex_review_findings"]] == [
        4336118369, 4336118379,
    ]
    final_receipts = pr206_final["test_receipts"]
    assert final_receipts["codex_two_p2_red"]["failed_variants"] == 4
    assert final_receipts["main_diff_three_saturated_red"]["failed_variants"] == 6
    assert final_receipts["targeted_green"]["passed_variants"] == 18
    assert final_receipts["historical_actual_main_12k"]["models_attempted"] == 12000
    assert final_receipts["historical_actual_main_12k"]["historical_bf7_errors"] == 23
    assert (
        final_receipts["historical_actual_main_12k"][
            "new_main_vs_candidate_render_exceptions"
        ]
        == 0
    )
    assert final_receipts["geometry_actual_main_20k"]["models_compared"] == 20000
    assert final_receipts["geometry_actual_main_20k"]["new_card_or_label_hits"] == 0
    assert final_receipts["physical_strokes_2600"]["new_physical_overlap_pairs"] == 0
    assert final_receipts["physical_strokes_2600"]["new_label_hits"] == 0
    assert final_receipts["saturated_groups_2200"]["models_attempted"] == 2200
    assert final_receipts["chrome_browser_smoke"]["passed_cases"] == 30
    for gate in (
        "visual_acceptance_pass", "independent_exact_head_review_pass",
        "captain_merge_authorized", "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert pr206_final["local_checks"][gate] is False
    assert [f["comment_id"] for f in fixed_peer_stem_successor["codex_review_findings"]] == [
        4335683017,
    ]
    assert fixed_peer_stem_successor["regression_tests"] == [
        "test_pr206_codex_packed_label_clears_fixed_long_peer_source_stem",
        "test_pr205_codex_same_row_card_detour_stabilizes_paint_order",
    ]
    fixed_peer_stem_checks = fixed_peer_stem_successor["test_receipts"]
    assert fixed_peer_stem_checks["original_red"]["failed_variants"] == 2
    assert fixed_peer_stem_checks["targeted_green"]["passed_tests"] == 3
    assert fixed_peer_stem_checks["rejected_broad_label_pack"][
        "new_physical_overlap_pairs"
    ] == 368
    assert fixed_peer_stem_checks["codex_p2_differential"][
        "new_render_exceptions"
    ] == 0
    assert fixed_peer_stem_checks["generic_geometry_differential"][
        "models_compared"
    ] == 20000
    assert fixed_peer_stem_checks["generic_geometry_differential"][
        "new_card_or_label_hits"
    ] == 0
    assert fixed_peer_stem_checks["physical_stroke_differential"][
        "new_physical_overlap_pairs"
    ] == 0
    assert fixed_peer_stem_checks["physical_stroke_differential"][
        "new_label_hits"
    ] == 0
    assert fixed_peer_stem_checks["saturated_group_differential"][
        "models_attempted"
    ] == 2200
    assert fixed_peer_stem_checks["chromium_browser_smoke"]["passed_cases"] == 30
    for gate in (
        "full_make_validate_pass", "visual_acceptance_pass",
        "independent_exact_head_review_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert fixed_peer_stem_successor["local_checks"][gate] is False
    assert [f["severity"] for f in r3_sidegap["independent_review_findings"]] == [
        "P2", "P2",
    ]
    assert all(
        finding["disposition"] == "locally-addressed-exact-head-review-pending"
        for finding in r3_sidegap["independent_review_findings"]
    )
    assert r3_sidegap["regression_tests"][:2] == [
        "test_pr206_r3_wide_sidegap_label_does_not_exhaust_card_detours",
        "test_pr206_codex_saturated_loop_label_uses_clear_intergroup_detour",
    ]
    r3_checks = r3_sidegap["test_receipts"]
    assert r3_checks["review_rejection"]["verdict"] == "NEEDS_CHANGE"
    assert r3_checks["review_rejection"]["material_findings"] == 2
    assert r3_checks["targeted_current_green"]["passed_variants"] == 26
    assert r3_checks["main_vs_candidate_label_matrix"]["new_card_or_label_hits"] == 0
    assert r3_checks["p2_differential"]["new_render_exceptions"] == 0
    assert r3_checks["geometry_differential"]["models_compared"] == 20000
    assert r3_checks["geometry_differential"]["new_card_or_label_hits"] == 0
    assert r3_checks["physical_stroke_differential"]["new_physical_overlap_pairs"] == 0
    assert r3_checks["physical_stroke_differential"]["new_label_hits"] == 0
    assert r3_checks["saturated_group_differential"]["models_attempted"] == 2200
    assert r3_checks["chrome_browser_smoke"]["passed_cases"] == 30
    for gate in (
        "full_make_validate_pass", "visual_acceptance_pass",
        "independent_exact_head_review_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert r3_sidegap["local_checks"][gate] is False
    assert [f["comment_id"] for f in sidegap["codex_review_findings"]] == [
        4333987894,
    ]
    assert sidegap["regression_tests"] == [
        "test_pr206_codex_saturated_loop_label_uses_clear_intergroup_detour",
    ]
    sidegap_checks = sidegap["test_receipts"]
    assert sidegap_checks["targeted_red"]["failed_variants"] == 2
    assert sidegap_checks["targeted_green"]["passed_variants"] == 6
    assert sidegap_checks["main_vs_candidate_label_matrix"]["models_compared"] == 64
    assert sidegap_checks["main_vs_candidate_label_matrix"]["new_render_exceptions"] == 0
    assert sidegap_checks["main_vs_candidate_label_matrix"]["new_card_or_label_hits"] == 0
    assert sidegap_checks["p2_12000"]["new_render_exceptions"] == 0
    assert sidegap_checks["generic_geometry_20000"]["new_card_or_label_hits"] == 0
    assert sidegap_checks["physical_stroke_2600"]["new_physical_overlap_pairs"] == 0
    assert sidegap_checks["physical_stroke_2600"]["new_label_hits"] == 0
    assert sidegap_checks["saturated_groups_2200"]["models_attempted"] == 2200
    assert sidegap_checks["chromium_browser_smoke"]["passed_cases"] == 30
    for gate in (
        "full_make_validate_pass", "visual_acceptance_pass",
        "independent_exact_head_review_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert sidegap["local_checks"][gate] is False
    assert [f["comment_id"] for f in reverse["codex_review_findings"]] == [
        4333332488,
    ]
    assert reverse["regression_tests"] == [
        "test_pr206_codex_reverse_adjacent_cubic_clears_anchored_loop_label",
        "test_pr206_adjacent_cubic_repack_clears_one_line_selfloop_label",
        "test_pr206_anchored_cubic_reroute_preserves_long_vertical_endpoint_stem",
    ]
    current_checks = reverse["test_receipts"]
    assert current_checks["label_matrix_red"]["failed_variants"] == 8
    assert current_checks["physical_stem_red"]["failed_variants"] == 2
    assert current_checks["targeted_green"]["passed_variants"] == 22
    assert current_checks["main_parent_label_matrix"]["new_hits_vs_main"] == 0
    assert current_checks["main_parent_label_matrix"]["order_mismatches"] == 0
    assert current_checks["codex_p2_differential"]["new_render_exceptions"] == 0
    assert current_checks["generic_geometry_differential"]["models_compared"] == 20000
    assert current_checks["generic_geometry_differential"]["new_card_or_label_hits"] == 0
    assert current_checks["physical_stroke_differential"]["new_physical_overlap_pairs"] == 0
    assert current_checks["physical_stroke_differential"]["new_label_hits"] == 0
    assert current_checks["saturated_groups_differential"]["models_attempted"] == 2200
    assert current_checks["chromium_browser_smoke"]["passed_cases"] == 30
    for gate in (
        "full_make_validate_pass", "visual_acceptance_pass",
        "independent_exact_head_review_pass", "captain_merge_authorized",
        "oci_registry_published", "commonthing_serving_verified",
    ):
        assert reverse["local_checks"][gate] is False
    assert [f["comment_id"] for f in final_sideport["codex_review_findings"]] == [
        4329563532, 4329563542
    ]
    verified_final = final_sideport["test_receipts"]
    assert verified_final["targeted_red"]["failed_variants"] == 4
    assert verified_final["codex_p2_differential"]["new_render_exceptions"] == 0
    assert verified_final["generic_geometry_differential"]["models_compared"] == 20000
    assert verified_final["generic_geometry_differential"]["new_card_or_label_hits"] == 0
    assert verified_final["physical_stroke_differential"]["new_physical_overlap_pairs"] == 0
    assert verified_final["physical_stroke_differential"]["new_label_hits"] == 0
    for gate in (
        "visual_acceptance_pass",
        "independent_exact_head_review_pass",
        "captain_merge_authorized",
        "oci_registry_published",
        "commonthing_serving_verified",
    ):
        assert final_sideport["local_checks"][gate] is False

    assert outer_local["codex_review_findings"][0]["comment_id"] == 4321776076
    assert outer_local["regression_tests"] == [
        "test_pr205_codex_outer_footer_reserves_preplanned_local_vertical_feedback"
    ]
    outer_tests = outer_local["test_receipts"]
    assert outer_tests["outer_local_red"]["failed_variants"] == 2
    assert outer_tests["outer_local_red"]["physical_overlap_pixels"] == 545
    assert outer_tests["targeted_green"]["passed_tests"] == 11
    assert outer_tests["native_diagram_suite"]["exit_code"] == 0
    assert outer_tests["chromium_browser_smoke"]["passed_cases"] == 30
    assert outer_tests["chromium_browser_smoke"]["exit_code"] == 0
    assert len(outer_tests["head_differential_fuzz"]) == 4
    assert {
        entry["seed"] for entry in outer_tests["head_differential_fuzz"]
    } == set(range(20520261021, 20520261025))
    assert all(
        entry["models_compared"] == 5000
        and entry["baseline_render_exceptions"] == 0
        and entry["new_render_exceptions"] == 0
        and entry["new_card_or_label_hits"] == 0
        for entry in outer_tests["head_differential_fuzz"]
    )
    assert outer_tests["grouped_feedback_differential"]["models_compared"] == 1600
    assert outer_tests["grouped_feedback_differential"]["new_horizontal_overlap_pairs"] == 0
    assert outer_tests["saturated_feedback_differential"]["models_compared"] == 600
    assert outer_tests["saturated_feedback_differential"]["new_horizontal_overlap_pairs"] == 0
    assert outer_tests["vertical_gutter_differential"]["models_compared"] == 1000
    assert outer_tests["vertical_gutter_differential"]["new_vertical_overlap_pairs"] == 0
    assert outer_local["local_checks"]["historical_parent_receipts_byte_unchanged"]
    assert outer_local["local_checks"]["source_revision_exactly_bound"]
    assert outer_local["local_checks"]["visual_acceptance_pass"] is False
    assert outer_local["local_checks"]["independent_exact_head_review_pass"] is False
    assert outer_local["local_checks"]["captain_merge_authorized"] is False
    assert card_aware["test_receipts"]["deterministic_head_differential_fuzz"] == {
        "task_id": "116082c4fc7042e39ff2ffec",
        "fixed_seed": 20520261019,
        "compared_models": 2500,
        "new_card_intersections": 0,
        "new_foreign_label_intersections": 0,
        "comparison_head": "b6d4fd105bee2180c2499eb16a75cb91c845acca",
    }
    assert card_aware["local_checks"]["visual_acceptance_pass"] is False
    assert card_aware["local_checks"]["captain_merge_authorized"] is False
    assert final_successor["regression_tests"][:2] == [
        "test_pr205_p2_diagonal_source_count_preserves_vertical_peer_label",
        "test_pr205_p2_long_return_respects_actual_same_row_label",
    ]
    assert final_successor["test_receipts"]["focused_red"] == {
        "task_id": "dd5f9c2f40644ca4bb914e80",
        "failed_tests": 2, "exit_code": 1,
    }
    assert final_successor["test_receipts"]["focused_green"] == {
        "task_id": "69b376f414a94c34ab12ab69",
        "passed_tests": 2, "exit_code": 0,
    }
    assert final_successor["local_checks"]["visual_acceptance_pass"] is False
    assert final_successor["local_checks"]["captain_merge_authorized"] is False
    assert label_only["regression_tests"] == [
        "test_pr205_p2_stroke_obstacles_do_not_exhaust_safe_outer_routes",
        "test_pr205_p2_stem_pack_preserves_safe_peer_lane",
        "test_pr205_p2_forced_footer_clears_local_selfloop_stroke",
        "test_pr205_p2_packed_stem_does_not_force_peer_label_crossing",
        "test_pr205_p2_source_leg_clears_packed_long_branch_label",
    ]
    assert label_only["test_receipts"]["last_two_red"] == {
        "task_id": "c5e5524efe144b35a0ebadee",
        "failed_tests": 2,
        "exit_code": 1,
    }
    assert label_only["test_receipts"]["current_browser_suite"] == {
        "task_id": "9c2980556d224a7bba09921d",
        "passed_cases": 30,
        "exit_code": 0,
    }
    assert label_only["local_checks"]["immutable_parent_preserved"] is True
    assert label_only["local_checks"]["visual_acceptance_pass"] is False
    assert label_only["local_checks"]["captain_merge_authorized"] is False
    assert nonouter_stroke["regression_tests"] == [
        "test_pr205_p2_forced_footer_clears_local_selfloop_stroke",
        "test_pr205_p2_parallel_feedback_self_loops_do_not_coincide",
        "test_pr204_p2_two_outer_feedback_returns_clear_each_others_footer_labels",
        "test_pr204_p2_saturated_side_ports_expand_only_needed_group_gap",
    ]
    assert nonouter_stroke["test_receipts"]["focused_pre_fix_red"] == {
        "task_id": "030bb2b14df64102a9ed4b51",
        "failed_tests": 1,
        "exit_code": 1,
    }
    assert nonouter_stroke["test_receipts"]["current_browser_smoke"] == {
        "task_id": "128ecdc1ca3b48ce9a8dc796",
        "passed_cases": 30,
        "exit_code": 0,
    }
    assert nonouter_stroke["local_checks"]["actual_pre_fix_p2_reproduced"] is True
    assert nonouter_stroke["local_checks"]["chrome_smoke_green"] is True
    assert nonouter_stroke["local_checks"]["visual_acceptance_pass"] is False
    assert nonouter_stroke["local_checks"]["captain_merge_authorized"] is False
    assert cubic_target["regression_tests"] == [
        "test_pr205_p2_dont_block_clear_diagonal_stems_in_label_pack",
        "test_pr205_p2_target_leg_clears_packed_long_branch_peer_label",
        "test_pr205_p2_packed_label_clears_noncandidate_endpoint_stem",
        "test_pr205_p2_natural_process_anchor_label_clears_feedback_and_outer_leg",
        "test_pr204_p2_two_outer_feedback_returns_clear_each_others_footer_labels",
    ]
    assert cubic_target["test_receipts"]["newly_reproduced_red"] == {
        "task_id": "2918f048ce6a436392e464d3",
        "failed_tests": 2,
        "exit_code": 1,
    }
    assert cubic_target["test_receipts"]["current_native_diagram_suite"]["exit_code"] == 0
    assert cubic_target["test_receipts"]["current_chromium_browser_smoke"] == {
        "task_id": "44cd3c608e0e47708835545f",
        "passed_cases": 30,
        "exit_code": 0,
    }
    assert cubic_target["local_checks"]["prior_immutable_receipts_unchanged"] is True
    assert cubic_target["local_checks"]["visual_acceptance_pass"] is False
    assert cubic_target["local_checks"]["independent_exact_successor_diff_review_pass"] is False
    assert cubic_target["local_checks"]["captain_merge_authorized"] is False
    assert rank_gap["regression_tests"] == [
        "test_pr205_p2_single_group_rank_space_recovers_sideport_exhaustion",
        "test_pr205_p2_outgoing_shared_target_label_clears_local_long_leg",
        "test_pr205_p2_packed_label_clears_noncandidate_endpoint_stem",
        "test_pr205_p2_natural_process_anchor_label_clears_feedback_and_outer_leg",
        "test_process_feedback_return_stays_local_to_its_cycle_block",
        "test_pr204_p2_two_outer_feedback_returns_clear_each_others_footer_labels",
    ]
    assert rank_gap["test_receipts"]["newly_confirmed_red"] == {
        "task_id": "e1998d8b210f4393bac7f454", "failed_tests": 4, "exit_code": 1
    }
    assert rank_gap["test_receipts"]["four_new_focused_green"] == {
        "task_id": "8c2e7baf81734a13a2661494",
        "passed_tests": 4, "exit_code": 0
    }
    assert rank_gap["test_receipts"]["chromium_browser_smoke"] == {
        "task_id": "2eceb8f254fe4d9598bb2cd3",
        "passed_cases": 30, "exit_code": 0
    }
    assert rank_gap["local_checks"]["native_renderer_regressions_passed"] is True
    assert rank_gap["local_checks"]["visual_acceptance_pass"] is False
    assert rank_gap["local_checks"]["captain_merge_authorized"] is False
    assert collision["regression_tests"] == [
        "test_pr204_p2_late_shifted_feedback_gutter_avoids_foreign_cards",
        "test_pr204_p2_packed_adjacent_label_clears_outer_risk_target_leg",
    ]
    assert collision["test_receipts"]["pre_fix_red"] == {
        "task_id": "45d8a0c286d748c386d77ce4",
        "failed_tests": 2,
        "exit_code": 1,
    }
    assert collision["test_receipts"]["post_fix_focused_green"] == {
        "task_id": "f824adce2067496a8eb99951",
        "passed_tests": 2,
        "exit_code": 0,
    }
    assert collision["local_checks"]["pre_fix_red_reproduced"] is True
    assert collision["local_checks"]["post_fix_focused_green"] is True
    assert collision["local_checks"]["historical_parent_receipt_preserved"] is True
    assert collision["local_checks"]["visual_acceptance_pass"] is False
    assert collision["local_checks"]["captain_merge_authorized"] is False
    assert selfloop_paint["regression_tests"] == [
        "test_pr205_p2_selfloop_peer_crossings_have_stable_paint_order"
    ]
    assert selfloop_paint["local_checks"]["exact_parent_head_red_reproduced"] is True
    assert selfloop_paint["local_checks"]["focused_green"] is True
    assert selfloop_paint["local_checks"]["full_native_suite_green"] is True
    assert selfloop_paint["local_checks"]["full_make_validate_passed"] is True
    assert selfloop_paint["local_checks"]["browser_smoke_passed"] is True
    assert selfloop_paint["test_receipts"]["full_make_validate"]["passed_tests"] == 1736
    assert selfloop_paint["test_receipts"]["browser_smoke"]["passed_cases"] == 30
    assert selfloop_paint["local_checks"]["historical_parent_receipt_preserved"] is True
    assert selfloop_paint["local_checks"]["visual_acceptance_pass"] is False
    assert selfloop_paint["local_checks"]["independent_exact_head_review_pass"] is False
    assert selfloop_paint["local_checks"]["captain_merge_authorized"] is False
    assert selfloop["regression_tests"] == [
        "test_pr205_p2_parallel_feedback_self_loops_do_not_coincide"
    ]
    assert selfloop["local_checks"]["exact_parent_head_red_reproduced"] is True
    assert selfloop["local_checks"]["focused_green"] is True
    assert selfloop["local_checks"]["full_make_validate_passed"] is True
    assert selfloop["local_checks"]["browser_smoke_passed"] is True
    assert selfloop["test_receipts"]["full_make_validate"]["passed_tests"] == 1735
    assert selfloop["test_receipts"]["browser_smoke"]["passed_cases"] == 30
    assert selfloop["local_checks"]["historical_parent_receipt_preserved"] is True
    assert selfloop["local_checks"]["visual_acceptance_pass"] is False
    assert selfloop["local_checks"]["independent_exact_head_review_pass"] is False
    assert selfloop["local_checks"]["captain_merge_authorized"] is False
    assert parallel_paint["regression_tests"] == [
        "test_pr204_p2_parallel_same_endpoints_have_separate_visible_routes",
        "test_pr204_p2_saturated_side_ports_expand_only_needed_group_gap",
    ]
    assert parallel_paint["local_checks"]["exact_parent_head_red_reproduced"] is True
    assert parallel_paint["local_checks"]["both_focused_green"] is True
    assert parallel_paint["local_checks"]["full_make_validate_passed"] is True
    assert parallel_paint["local_checks"]["browser_smoke_passed"] is True
    assert parallel_paint["test_receipts"]["full_make_validate"]["passed_tests"] == 1734
    assert parallel_paint["test_receipts"]["browser_smoke"]["passed_cases"] == 30
    assert parallel_paint["local_checks"]["historical_parent_receipt_preserved"] is True
    assert parallel_paint["local_checks"]["visual_acceptance_pass"] is False
    assert parallel_paint["local_checks"]["independent_exact_head_review_pass"] is False
    assert parallel_paint["local_checks"]["captain_merge_authorized"] is False
    assert group_gap["regression_tests"] == [
        "test_pr204_p2_saturated_side_ports_expand_only_needed_group_gap"
    ]
    assert group_gap["local_checks"]["exact_parent_head_red_reproduced"] is True
    assert group_gap["local_checks"]["focused_green"] is True
    assert group_gap["local_checks"]["full_native_suite_green"] is True
    assert group_gap["local_checks"]["full_make_validate_passed"] is True
    assert group_gap["local_checks"]["browser_smoke_passed"] is True
    assert group_gap["test_receipts"]["full_make_validate"]["passed_tests"] == 1733
    assert group_gap["test_receipts"]["browser_smoke"]["passed_cases"] == 30
    assert group_gap["local_checks"]["historical_parent_receipt_preserved"] is True
    assert group_gap["local_checks"]["visual_acceptance_pass"] is False
    assert group_gap["local_checks"]["independent_exact_head_review_pass"] is False
    assert group_gap["local_checks"]["captain_merge_authorized"] is False
    assert source_leg["regression_tests"] == [
        "test_pr204_p2_outer_forward_source_leg_clears_local_long_label"
    ]
    assert source_leg["local_checks"]["red_reproduced"] is True
    assert source_leg["local_checks"]["focused_green"] is True
    assert source_leg["local_checks"]["full_native_suite_green"] is True
    assert source_leg["local_checks"]["historical_parent_receipt_preserved"] is True
    assert source_leg["local_checks"]["full_make_validate_passed"] is False
    assert source_leg["local_checks"]["independent_exact_head_review_pass"] is False
    assert source_leg["local_checks"]["captain_merge_authorized"] is False
    assert long_leg["regression_tests"] == [
        "test_pr204_p2_long_vertical_gutter_clears_feedback_label"
    ]
    assert long_leg["local_checks"]["red_reproduced"] is True
    assert long_leg["local_checks"]["focused_green"] is True
    assert long_leg["local_checks"]["full_native_suite_green"] is True
    assert long_leg["local_checks"]["historical_parent_receipt_preserved"] is True
    assert long_leg["local_checks"]["independent_exact_head_review_pass"] is False
    assert long_leg["local_checks"]["captain_merge_authorized"] is False
    assert relayout["local_checks"]["parent_receipt_preserved"] is True
    assert relayout["local_checks"]["native_diagram_suite_passed"] is True
    assert relayout["local_checks"]["ruff_passed"] is True
    assert relayout["local_checks"]["independent_exact_head_review_pass"] is False
    assert relayout["local_checks"]["captain_merge_authorized"] is False
    assert footer_label["regression_tests"] == [
        "test_pr204_p2_grouped_side_ports_survive_dense_intercolumn_labels",
        "test_pr204_p2_five_parallel_feedbacks_have_distinct_visible_routes",
        "test_pr204_p2_seven_parallel_feedbacks_do_not_exhaust_safe_outer_routes",
    ]
    assert footer_label["test_receipts"]["red_job"] == "a745b5797d9b"
    assert footer_label["test_receipts"]["focused_green_job"] == "d443b65d2cbb"
    assert footer_label["test_receipts"]["native_diagram_suite_green_job"] == (
        "fe457f30a6e4"
    )
    assert footer_label["test_receipts"]["configured_make_validate_passed_count"] == 1695
    assert footer_label["test_receipts"]["configured_make_validate_failed_count"] == 1
    assert footer_label["checks"]["historical_parent_receipt_preserved"] is True
    assert footer_label["checks"]["local_footer_peer_label_red_reproduced"] is True
    assert footer_label["checks"]["native_diagram_suite_passed"] is True
    assert footer_label["checks"]["complete_local_validate_passed"] is False
    assert footer_label["checks"]["exact_published_head_ci_passed"] is False
    assert footer_label["checks"]["independent_exact_head_review_pass"] is False
    assert footer_label["checks"]["captain_merge_authorized"] is False

    oauth_successor = json.loads(
        (MIRO_OAUTH_EVIDENCE / "acceptance-receipt.json").read_text(encoding="utf-8")
    )
    assert oauth_successor["schema_version"] == "schauwerk-miro-oauth-refresh-hardening.v1"
    assert oauth_successor["parent_evidence"] == {
        "file_sha256": hashlib.sha256(
            (CODEQL_TRIAGE_EVIDENCE / "triage.json").read_bytes()
        ).hexdigest(),
        "path": "docs/operators/evidence/codeql-residual-triage-20260904/triage.json",
        "schema_version": successor["schema_version"],
        "triage_digest": successor["triage_digest"],
    }
    assert oauth_successor["evidence_digest"] == digest_mapping(
        oauth_successor, "evidence_digest"
    )
    for name, expected in oauth_successor["source_bindings"].items():
        assert _historical_source_sha256(name) == expected

    codeql_superseded_files = {
        "src/schauwerk/runner.py",
        "tests/test_runner_output_security.py",
    }
    oauth_superseded_files = {
        "src/schauwerk/surfaces/miro/credentials.py",
        "tests/miro/test_credentials.py",
    }
    # Renderer/test revisions are bound by their terminal immutable successor,
    # not by this older infrastructure receipt or unreachable branch aliases.
    assert set(receipt["implementation_file_sha256"]).isdisjoint(
        feedback_safe_sideports_p2_superseded_files
    )
    for name, expected in receipt["implementation_file_sha256"].items():
        current = _historical_source_sha256(name)
        if name in (native_history_harness_superseded_files | {
            "src/schauwerk/resources/standalone_editor/assets.py",
            "tests/visual/test_standalone_editor_single_workspace.py",
        }):
            # These current source revisions are outside the earlier immutable
            # status-refit visual acceptance; do not inherit that acceptance.
            continue
        elif name in single_workspace_status_refit_superseded_files:
            assert status_refit_acceptance["source_bindings"][name] == current
        elif name in single_workspace_legacy_tools_superseded_files:
            assert legacy_tools_acceptance["source_bindings"][name] == current
        elif name in single_workspace_no_observer_superseded_files:
            assert no_observer_acceptance["source_bindings"][name] == current
        elif name in single_workspace_dual_notch_superseded_files:
            assert dual_notch_acceptance["source_bindings"][name] == current
        elif name in single_workspace_ci_save_font_superseded_files:
            assert ci_save_acceptance["source_bindings"][name] == current
        elif name in single_workspace_host_retry_superseded_files:
            assert host_retry_acceptance["source_bindings"][name] == current
        elif name in single_workspace_pinch_save_superseded_files:
            assert pinch_save_acceptance["source_bindings"][name] == current
        elif name in single_workspace_review_p2_superseded_files:
            assert review_p2_acceptance["source_bindings"][name] == current
        elif name in single_workspace_embedded_host_superseded_files:
            assert host_acceptance["source_bindings"][name] == current
        elif name in single_workspace_tap_autofit_superseded_files:
            assert tap_acceptance["source_bindings"][name] == current
        elif name in single_workspace_pointer_owner_superseded_files:
            assert owner_acceptance["source_bindings"][name] == current
        elif name in single_workspace_gesture_cancel_superseded_files:
            assert gesture_acceptance["source_bindings"][name] == current
        elif name in single_workspace_status_drag_superseded_files:
            assert drag_acceptance["source_bindings"][name] == current
        elif name in single_workspace_status_autofit_superseded_files:
            assert status_acceptance["source_bindings"][name] == current
        elif name in single_workspace_mobile_prompt_width_superseded_files:
            assert prompt_acceptance["source_bindings"][name] == current
        elif name in single_workspace_ci_caption_safearea_superseded_files:
            assert final["source_bindings"][name] == current
        elif name in single_workspace_ci_download_superseded_files:
            assert ci_download["source_bindings"][name] == current
        elif name in single_workspace_late_review_menus_superseded_files:
            assert late_menus["source_bindings"][name] == current
        elif name in single_workspace_independent_remediation_superseded_files:
            assert independent_remediation["source_bindings"][name] == current
        elif name in single_workspace_ci_font_legacy_superseded_files:
            assert ci_font_legacy["source_bindings"][name] == current
        elif name in single_workspace_side_safearea_superseded_files:
            assert side_safearea["source_bindings"][name] == current
        elif name in single_workspace_mobile_320_superseded_files:
            assert mobile["source_bindings"][name] == current
        elif name in single_workspace_safe_area_test_contract_superseded_files:
            assert test_contract["source_bindings"][name] == current
        elif name in single_workspace_safe_area_fit_superseded_files:
            assert safe_area_receipt["source_bindings"][name] == current
        elif name in single_workspace_final_review_superseded_files:
            assert final_review["source_bindings"][name] == current
        elif name in single_workspace_popover_anchoring_superseded_files:
            assert popover_anchor["source_bindings"][name] == current
        elif name in single_workspace_fit_retry_superseded_files:
            assert fit_retry["source_bindings"][name] == current
        elif name in single_workspace_zoom_continuity_superseded_files:
            assert zoom_continuity["source_bindings"][name] == current
        elif name in single_workspace_review_hardening_superseded_files:
            assert review_hardening["source_bindings"][name] == current
        elif name in single_workspace_review_closure_superseded_files:
            assert review_closure["source_bindings"][name] == current
        elif name in single_workspace_fit_clearance_superseded_files:
            assert single_workspace_fit_clearance["source_bindings"][name] == current
        elif name in single_workspace_max_canvas_superseded_files:
            assert single_workspace_max_canvas["source_bindings"][name] == current
        elif name in single_workspace_dark_status_superseded_files:
            assert single_workspace_dark_status["source_bindings"][name] == current
        elif name in single_workspace_wrapped_dock_superseded_files:
            assert single_workspace_wrapped_dock["source_bindings"][name] == current
        elif name in single_workspace_mobile_status_superseded_files:
            assert single_workspace_mobile_status["source_bindings"][name] == current
        elif name in single_workspace_review_fix_superseded_files:
            assert single_workspace_review_fix["source_bindings"][name] == current
        elif name in single_workspace_exports_superseded_files:
            assert single_workspace_exports["source_bindings"][name] == current
        elif name in focus_default_review_fix_superseded_files:
            assert focus_default_review_fix["source_bindings"][name] == current
        elif name in focus_default_superseded_files:
            assert focus_default["source_bindings"][name] == current
        elif name in codeql_superseded_files:
            assert successor["source_bindings"][name] == current
        elif name in oauth_superseded_files:
            assert oauth_successor["source_bindings"][name] == current
        elif name in content_editing_recovery_save_hardening_superseded_files:
            assert content_editing_recovery_save_hardening["source_bindings"][name] == current
        elif name in content_editing_save_feedback_superseded_files:
            assert content_editing_save_feedback["source_bindings"][name] == current
        elif name in content_editing_recovery_layout_reload_superseded_files:
            assert content_editing_recovery_layout_reload["source_bindings"][name] == current
        elif name in content_editing_valid_draft_recovery_superseded_files:
            assert content_editing_valid_draft_recovery["source_bindings"][name] == current
        elif name in content_editing_form_submit_superseded_files:
            assert content_editing_form_submit["source_bindings"][name] == current
        elif name in content_editing_recovery_superseded_files:
            assert content_editing_recovery["source_bindings"][name] == current
        elif name in content_editing_superseded_files:
            assert content_editing["source_bindings"][name] == current
        elif name in smoke_pipefail_superseded_files:
            assert smoke_pipefail["source_bindings"][name] == current
        elif name in ui_controls_resize_superseded_files:
            assert ui_controls_resize["source_bindings"][name] == current
        elif name in ui_controls_superseded_files:
            assert ui_controls["source_bindings"][name] == current
        elif name in edge_label_width_superseded_files:
            assert edge_label_width["source_bindings"][name] == current
        elif name in json_canvas_text_fit_private_use_superseded_files:
            assert json_canvas_text_fit_private_use["source_bindings"][name] == current
        elif name in json_canvas_text_fit_supplementary_symbols_superseded_files:
            assert (
                json_canvas_text_fit_supplementary_symbols["source_bindings"][name]
                == current
            )
        elif name in json_canvas_text_fit_vertical_marker_superseded_files:
            assert json_canvas_text_fit_vertical_marker["source_bindings"][name] == current
        elif name in json_canvas_text_fit_markdown_linear_superseded_files:
            assert json_canvas_text_fit_markdown_linear["source_bindings"][name] == current
        elif name in json_canvas_text_fit_emoji_presentation_superseded_files:
            assert json_canvas_text_fit_emoji_presentation["source_bindings"][name] == current
        elif name in json_canvas_text_fit_final_invariants_superseded_files:
            assert json_canvas_text_fit_final_invariants["source_bindings"][name] == current
        elif name in json_canvas_text_fit_indic_zwj_floor_superseded_files:
            assert json_canvas_text_fit_indic_zwj_floor["source_bindings"][name] == current
        elif name in json_canvas_text_fit_ellipsis_width_superseded_files:
            assert json_canvas_text_fit_ellipsis_width["source_bindings"][name] == current
        elif name in json_canvas_text_fit_geometry_cap_superseded_files:
            assert json_canvas_text_fit_geometry_cap["source_bindings"][name] == current
        elif name in json_canvas_text_fit_svg_whitespace_superseded_files:
            assert json_canvas_text_fit_svg_whitespace["source_bindings"][name] == current
        elif name in json_canvas_text_fit_numeric_fallback_superseded_files:
            assert json_canvas_text_fit_numeric_fallback["source_bindings"][name] == current
        elif name in json_canvas_text_fit_ascii_fallback_superseded_files:
            assert json_canvas_text_fit_ascii_fallback["source_bindings"][name] == current
        elif name in json_canvas_text_fit_review_hardening_superseded_files:
            assert json_canvas_text_fit_review_hardening["source_bindings"][name] == current
        elif name in json_canvas_text_fit_unicode_remediation_superseded_files:
            assert json_canvas_text_fit_unicode_remediation["source_bindings"][name] == current
        elif name in json_canvas_text_fit_review_remediation_superseded_files:
            assert json_canvas_text_fit_review_remediation["source_bindings"][name] == current
        elif name in json_canvas_text_fit_wide_letters_superseded_files:
            assert json_canvas_text_fit_wide_letters["source_bindings"][name] == current
        elif name in json_canvas_text_fit_independent_review_superseded_files:
            assert json_canvas_text_fit_independent_review["source_bindings"][name] == current
        elif name in json_canvas_text_fit_fallback_carry_superseded_files:
            assert json_canvas_text_fit_fallback_carry["source_bindings"][name] == current
        elif name in json_canvas_text_fit_combining_space_superseded_files:
            assert json_canvas_text_fit_combining_space["source_bindings"][name] == current
        elif name in json_canvas_text_fit_zero_advance_superseded_files:
            assert json_canvas_text_fit_zero_advance["source_bindings"][name] == current
        elif name in json_canvas_text_fit_final_superseded_files:
            assert json_canvas_text_fit_final["source_bindings"][name] == current
        elif name in json_canvas_text_fit_superseded_files:
            assert json_canvas_text_fit["source_bindings"][name] == current
        elif name in json_canvas_text_fit_viewer_startup_status_superseded_files:
            assert (
                json_canvas_text_fit_viewer_startup_status["source_bindings"][name]
                == current
            )
        elif name in json_canvas_text_fit_viewer_startup_superseded_files:
            assert json_canvas_text_fit_viewer_startup["source_bindings"][name] == current
        elif name in final_ui_fix_superseded_files:
            assert final_ui_fix["source_bindings"][name] == current
        elif name in product_ui_review_fix_superseded_files:
            assert product_ui_review_fix["source_bindings"][name] == current
        elif name in product_ui_superseded_files:
            assert product_ui_successor["source_bindings"][name] == current
        elif name in draft_restore_superseded_files:
            assert draft_restore_successor["source_bindings"][name] == current
        elif name in editor_superseded_files:
            assert editor_successor["source_bindings"][name] == current
        else:
            assert current == expected
    assert receipt["checks"] == {
        "action_refs_sha_pinned": True,
        "credential_reads_are_observational": True,
        "dynamic_http_headers_reject_controls": True,
        "focused_security_regressions_passed": True,
        "headless_browser_smoke_preflights_runnable_runtime": True,
        "local_path_fields_reject_urls": True,
        "miro_provider_hosts_are_parsed": True,
        "productive_publication_attempted": False,
        "provider_mutation_attempted": False,
        "publication_delivery_uses_descriptor_relative_nofollow": True,
        "user_visible_cli_output_redacts_secret_keys": True,
    }
    assert "Miro live authorization" in receipt["does_not_establish"]
    assert "GitHub repository security settings" in receipt["does_not_establish"]



def test_schaubild_full_editing_source_supersession_is_technically_bound() -> None:
    """New bundle source has exact technical evidence; old acceptance stays unchanged."""
    technical = json.loads(
        (ROOT / "docs/operators/evidence/schaubild-full-editing-20261102/technical-proof.json")
        .read_text(encoding="utf-8")
    )
    assert technical["schema_version"] == "schauwerk-schaubild-full-editing-technical-proof.v1"
    assert technical["supersedes_source_bindings"] == ["src/schauwerk/visual/standalone_editor.py"]
    assert technical["validation"]["browser_chromium_edit_save_reload_export"] is True
    assert technical["validation"]["headless_browser_viewports"] == [
        [390, 844], [768, 1024], [1280, 900]
    ]
    assert technical["validation"]["native_image_build"] is True
    assert technical["validation"]["container_import_runtime"] is True
    assert technical["validation"]["native_http_render_api"] is True
    assert technical["validation"]["renamed_node_layout_offsets_preserved"] is True
    assert technical["validation"]["renamed_node_layout_offsets_preserved_on_retry"] is True
    assert technical["validation"]["renamed_node_layout_offsets_preserved_after_reopen"] is True
    assert technical["validation"]["renamed_node_layout_offsets_preserved_on_resubmit"] is True
    for proof_key in (
        "renamed_node_layout_offsets_preserved_after_repeated_failed_reopen",
        "renamed_node_layout_offsets_preserved_on_recovery_draft_reload",
    ):
        assert technical["validation"][proof_key] is True
    assert technical["validation"]["chromium_native_iframe_ready_observed"] is True
    assert (
        technical["validation"]["renamed_node_layout_offsets_preserved_after_draft_quota"] is True
    )
    assert technical["does_not_establish"] == [
        "visual_user_acceptance",
        "production_deployment",
        "commonthing_live_function",
    ]
    assert technical["evidence_digest"] == digest_mapping(technical, "evidence_digest")
    successor_path = (
        ROOT / "docs/operators/evidence/schaubild-d2-preview-20261105/technical-proof.json"
    )
    successor = json.loads(successor_path.read_text(encoding="utf-8"))
    assert successor["schema_version"] == "schauwerk-d2-readonly-preview-technical-proof.v1"
    assert successor["status"] == "technical_proof_only"
    historical = successor["historical_technical_proof"]
    assert historical["changed"] is False
    assert historical["path"] == (
        "docs/operators/evidence/schaubild-full-editing-20261102/technical-proof.json"
    )
    assert historical["sha256"] == hashlib.sha256(
        (ROOT / historical["path"]).read_bytes()
    ).hexdigest()
    assert successor["evidence_digest"] == digest_mapping(successor, "evidence_digest")
    assert successor["external_d2"]["shipped_in_product_image"] is False
    assert successor["validation"]["focused_pytest_passed"] >= 26
    assert successor["validation"]["real_chromium_d2_preview_and_return"] is True
    assert successor["validation"]["native_frame_draft_and_undo_preserved"] is True
    assert "historical_acceptance_inherited" in successor["does_not_establish"]
    # The OCI update changes only Dockerfile and runtime smoke. Prior source
    # evidence is immutable; use a precisely bound technical successor instead.
    oci_path = (
        ROOT / "docs/operators/evidence/schaubild-d2-oci-20261105/technical-proof.json"
    )
    oci = json.loads(oci_path.read_text(encoding="utf-8"))
    assert oci["historic_evidence_unchanged"]["d2_preview"] == {
        "path": str(successor_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(successor_path.read_bytes()).hexdigest(),
    }
    assert set(oci["source_bindings"]) == {
        "Dockerfile",
        "scripts/ci/smoke-native-schaubild-runtime.sh",
    }
    # A vector-PDF print option supersedes precisely the editor asset source.
    # It does not re-authorize historic D2/OCI acceptances or replace image PDF.
    vector_path = (
        ROOT / "docs/operators/evidence/schaubild-vector-pdf-print-20261106/technical-proof.json"
    )
    vector = json.loads(vector_path.read_text(encoding="utf-8"))
    assert vector["schema_version"] == "schauwerk-vector-pdf-print-technical-proof.v1"
    assert vector["status"] == "technical_candidate_only"
    assert vector["predecessor_technical_proof"] == {
        "path": str(successor_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(successor_path.read_bytes()).hexdigest(),
    }
    editor_path = "src/schauwerk/resources/standalone_editor/assets.py"
    assert vector["predecessor_source_binding"] == {
        "path": editor_path,
        "sha256": successor["source_bindings"][editor_path],
    }
    assert set(vector["source_bindings"]) == {
        editor_path, "tests/visual/test_standalone_editor_vector_pdf.py"
    }
    assert vector["evidence_digest"] == digest_mapping(vector, "evidence_digest")
    assert vector["validation"]["popup_real_browser_vector_pdf"] is True
    assert vector["validation"]["popup_pdf_raster_image_objects"] == 0
    assert vector["validation"]["popup_pdf_vector_operator_count"] >= 100
    assert vector["validation"]["native_state_preserved"] is True
    assert vector["product_behavior"]["raster_pdf"] == (
        "Existing JPEG-backed PDF export preserved as a separate option"
    )
    assert "historical_visual_acceptance_inherited" in vector["does_not_establish"]
    # The historical vector-PDF proof is immutable. Its old editor binding
    # must be superseded by the new, independently bound history proof below.
    for name, digest in vector["source_bindings"].items():
        if name != editor_path:
            assert _historical_source_sha256(name) == (
                _current_source_digest(name, digest)
            )

    history_path = (
        ROOT / "docs/operators/evidence"
        / "schaubild-native-canvas-first-edit-history-20261107/technical-proof.json"
    )
    history = json.loads(history_path.read_text(encoding="utf-8"))
    assert history["schema_version"] == (
        "schauwerk-native-canvas-first-edit-history-technical-proof.v1"
    )
    assert history["status"] == "technical_candidate_only"
    assert history["predecessor_technical_proof"] == {
        "path": str(vector_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(vector_path.read_bytes()).hexdigest(),
    }
    assert history["predecessor_source_binding"] == {
        "path": editor_path,
        "sha256": vector["source_bindings"][editor_path],
    }
    assert set(history["source_bindings"]) == {
        editor_path,
        "tests/visual/test_native_history_contract.py",
        "tests/visual/test_standalone_editor.py",
    }
    assert history["evidence_digest"] == digest_mapping(history, "evidence_digest")
    assert history["validation"][
        "local_webkitgtk_fixed_source_first_edit_without_arbitrary_sleep_passed"
    ] is True
    assert history["validation"]["local_chromium_browser_history_suite_passed"] is True
    assert history["validation"][
        "local_combined_product_ui_history_and_representation_pytest_passed"
    ] == 25
    assert "historical_visual_acceptance_inherited" in history["does_not_establish"]
    assert "physical_ipad_safari_acceptance" in history["does_not_establish"]
    # The immutable history receipt predates smart routing. Both modified
    # files retain their old digest in the candidate proof's base bindings;
    # the same test below verifies each *current* file against its successor.
    current_proof = _smart_edge_source_proof()
    for name, digest in history["source_bindings"].items():
        if name in current_proof["source_bindings"]:
            assert digest == current_proof["base_source_bindings"][name]
        else:
            # Only the newly bound test successor may supersede old bytes.
            current = (
                _current_source_digest(name, digest)
                if name in _edge_budget_source_successor_proof()["source_bindings"]
                else digest
            )
            assert _historical_source_sha256(name) == current

    # This revision changes the SVG parser; preserve the historical D2 proof
    # and explicitly bind only the two new source/test artifacts.
    css_path = (
        ROOT / "docs/operators/evidence/schaubild-d2-svg-css-passive-20261106/technical-proof.json"
    )
    css = json.loads(css_path.read_text(encoding="utf-8"))
    assert css["schema_version"] == "schauwerk-d2-svg-passive-source-supersession.v1"
    assert css["status"] == "technical_candidate_only"
    assert css["predecessor_technical_proof"] == {
        "path": str(successor_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(successor_path.read_bytes()).hexdigest(),
    }
    css_source = "src/schauwerk/visual/d2_preview.py"
    assert css["predecessor_source_binding"] == {
        "path": css_source,
        "sha256": successor["source_bindings"][css_source],
    }
    assert set(css["source_bindings"]) == {
        css_source, "tests/visual/test_d2_preview.py",
    }
    assert css["evidence_digest"] == digest_mapping(css, "evidence_digest")
    assert "historical_visual_acceptance_inherited" in css["does_not_establish"]
    for name, digest in css["source_bindings"].items():
        assert _historical_source_sha256(name) == digest

    # Native structured knowledge maps supersede only the new editor and
    # admission sources. Older D2, full-editing and vector-PDF receipts remain
    # immutable and cannot silently transfer aesthetic acceptance.
    knowledge_map_path = (
        ROOT / "docs/operators/evidence"
        / "schaubild-knowledge-map-native-cutover-20261106/technical-proof.json"
    )
    knowledge_map = json.loads(knowledge_map_path.read_text(encoding="utf-8"))
    assert knowledge_map["schema_version"] == (
        "schauwerk-knowledge-map-native-cutover-technical-proof.v1"
    )
    assert knowledge_map["status"] == "technical_candidate_only"
    assert knowledge_map["evidence_digest"] == digest_mapping(
        knowledge_map, "evidence_digest"
    )
    assert set(knowledge_map["source_bindings"]) == {
        "src/schauwerk/visual/standalone_editor.py",
        "src/schauwerk/resources/standalone_editor/representation_editor.py",
        "tests/visual/test_standalone_editor.py",
        "tests/visual/test_representation_editor_model.py",
        "tests/visual/test_standalone_editor_ai_handoff.py",
    }
    for predecessor in knowledge_map["historical_evidence_unchanged"].values():
        assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
            predecessor["sha256"]
        )
    assert knowledge_map["checks"]["backend_native_api_knowledge_map_http_200_svg"] is True
    assert knowledge_map["checks"]["chromium_mobile_emulation_edit_save_svg_export_reload"] is True
    assert knowledge_map["checks"]["real_knowledge_map_vector_pdf_image_objects"] == 0
    assert knowledge_map["checks"]["real_knowledge_map_vector_pdf_vector_operators"] >= 100
    assert "native_representation_undo_redo" in knowledge_map["does_not_establish"]
    # Browser retry now respects startup-ACK, so the old Knowledge-Map test
    # source binding is preserved as a predecessor, not silently rewritten.
    assert history["additional_predecessor_technical_proof"] == {
        "path": str(knowledge_map_path.relative_to(ROOT)),
        "sha256": hashlib.sha256(knowledge_map_path.read_bytes()).hexdigest(),
    }
    retry_test = "tests/visual/test_standalone_editor.py"
    assert history["additional_predecessor_source_binding"] == {
        "path": retry_test,
        "sha256": knowledge_map["source_bindings"][retry_test],
    }
    assert history["validation"][
        "local_chromium_rebuild_retry_after_native_startup_ack_two_viewports_passed"
    ] is True
    # The keyboard focus repair supersedes the two active form files only.
    # Historical knowledge-map evidence remains immutable and is not deployed.
    focus_proof_path = (
        ROOT / "docs/operators/evidence"
        / "schaubild-representation-keyboard-focus-20261110/technical-proof.json"
    )
    focus_proof = json.loads(focus_proof_path.read_text(encoding="utf-8"))
    assert focus_proof["schema_version"] == (
        "schauwerk-schaubild-representation-keyboard-focus-source-successor.v1"
    )
    assert focus_proof["source_repository"] == "heimgewebe/schauwerk"
    assert focus_proof["base_revision"] == "db4f7ccf59ee87ce81359d8607958d7e2afe4509"
    assert focus_proof["source_pr"] == 242
    assert focus_proof["status"] == "technical_candidate_only"
    assert focus_proof["evidence_digest"] == digest_mapping(focus_proof, "evidence_digest")
    focus_paths = {
        "src/schauwerk/resources/standalone_editor/representation_editor.py",
        "tests/visual/test_representation_editor_model.py",
    }
    assert set(focus_proof["base_source_bindings"]) == focus_paths
    assert set(focus_proof["source_bindings"]) == focus_paths
    for name, digest in focus_proof["source_bindings"].items():
        assert focus_proof["base_source_bindings"][name] == knowledge_map["source_bindings"][name]
        assert _historical_source_sha256(name) == (
            _after_browser_readiness_source(name, digest)
        )
    assert focus_proof["validation"]["focused_pytest_passed"] == 21
    assert "production_deployment" in focus_proof["does_not_establish"]
    for name, sha in knowledge_map["source_bindings"].items():
        if name == retry_test or name == "tests/visual/test_standalone_editor_ai_handoff.py":
            continue
        # The historic knowledge-map digest is an immutable predecessor for
        # any source changed in the later smart-edge candidate. The candidate
        # binds current bytes independently in its dedicated exact-source test.
        if name in current_proof["source_bindings"]:
            assert sha == current_proof["base_source_bindings"][name]
        elif name in focus_proof["source_bindings"]:
            assert sha == focus_proof["base_source_bindings"][name]
        else:
            assert _historical_source_sha256(name) == sha

    pinch_successor = _edge_first_pinch_source_successor_proof()
    latest_bindings = {
        **successor["source_bindings"],
        **oci["source_bindings"],
        **vector["source_bindings"],
        **css["source_bindings"],

        **knowledge_map["source_bindings"],
        **history["source_bindings"],
        **_smart_edge_source_proof()["source_bindings"],
        **_hybrid_preview_proof()["source_bindings"],
        **_hybrid_preview_followup_proof()["source_bindings"],
        **_offline_html_proof()["source_bindings"],
        **_offline_html_followup_proof()["source_bindings"],
        **_hybrid_offline_integration_proof()["source_bindings"],
        **_offline_html_mobile_help_proof()["source_bindings"],
        **_d2_oci_reuse_proof()["source_bindings"],
        **pinch_successor["source_bindings"],
        pinch_successor["ci_readiness_successor"]["path"]: (
            pinch_successor["ci_readiness_successor"]["source_sha256"]
        ),
        **focus_proof["source_bindings"],
        **_crossing_source_successor_proof()["source_bindings"],
        **_edge_budget_source_successor_proof()["source_bindings"],
        # New A3 print UI and PDF-test bytes supersede only these two paths.
        **_a3_readable_print_source_successor_proof()["source_bindings"],
        # Current source-only candidate; old evidence remains immutable.
        **_freeform_smooth_successor_proof()["source_bindings"],
        # Later view-only UX revision; neither earlier acceptance nor release is inherited.
        **_find_focus_source_successor_proof()["source_bindings"],
        # Actual production rotation defect, patched view-only.
        **_responsive_manual_center_source_successor_proof()["source_bindings"],
        **_vector_pdf_focus_source_successor_proof()["source_bindings"],
        **_relevance_filter_source_successor_proof()["source_bindings"],
        **_focus_fit_source_successor_proof()["source_bindings"],
        **_focus_fit_edge_source_successor_proof()["source_bindings"],
        **_edge_label_visibility_successor_proof()["source_bindings"],
        **_readable_router_source_proof()["source_bindings"],
        **_dynamic_label_clip_source_successor_proof()["source_bindings"],
        **_tablet_focus_source_successor_proof()["source_bindings"],
    }
    for name, old_digest in technical["source_bindings"].items():
        if name in _CURRENT_AI_HANDOFF_SOURCES:
            continue
        current = _historical_source_sha256(name)
        assert current == latest_bindings.get(name, old_digest)
    for name in successor["source_bindings"]:
        if name in _CURRENT_AI_HANDOFF_SOURCES:
            continue
        assert (
            _historical_source_sha256(name)
            == latest_bindings[name]
        )


def test_schaubild_d2_oci_supersession_binds_exact_changed_sources() -> None:
    """OCI successor binds changed bytes, never rewrites historical acceptances."""
    proof = json.loads(
        (
            ROOT / "docs/operators/evidence/schaubild-d2-oci-20261105/technical-proof.json"
        ).read_text(encoding="utf-8")
    )
    assert proof["schema_version"] == "schauwerk-d2-oci-source-supersession.v1"
    assert proof["status"] == "technical_proof_only"
    assert proof["evidence_digest"] == digest_mapping(proof, "evidence_digest")
    for predecessor in proof["historic_evidence_unchanged"].values():
        assert hashlib.sha256((ROOT / predecessor["path"]).read_bytes()).hexdigest() == (
            predecessor["sha256"]
        )
    assert set(proof["source_bindings"]) == {
        "Dockerfile",
        "scripts/ci/smoke-native-schaubild-runtime.sh",
    }
    for name, expected in proof["source_bindings"].items():
        if name == "Dockerfile":
            assert expected == _smart_edge_source_proof()["base_source_bindings"][name]
        else:
            assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected
    assert proof["external_d2"]["version"] == "v0.9.0"
    assert (
        proof["external_d2"]["archive_sha256"]
        == "5669ddc46b99e942cc96078f4a4e36d5e62103348f4c05179ede27802fdd87a9"
    )
    assert proof["external_d2"]["read_only"] is True
    assert proof["validation"]["github_pr_exact_head_build_smoke_passed"] is True
    assert "production_browser_acceptance" in proof["does_not_establish"]



def test_schaubild_smart_edge_source_successor_is_technically_bound() -> None:
    """Every new runtime, renderer and viewer byte is bound to one candidate revision."""
    proof = _smart_edge_source_proof()
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    assert proof["base_revision"] == "84bd753a10f00895793ab1544da1a2ce5a0c161b"
    expected_paths = {
        "Dockerfile",
        "src/schauwerk/visual/native_canvas_smart_router.py",
        "src/schauwerk/visual/native_diagram.py",
        "src/schauwerk/visual/native_document.py",
        "src/schauwerk/visual/native_viewer.py",
        "src/schauwerk/resources/native_viewer/assets.py",
        "src/schauwerk/resources/native_viewer/smart_router.py",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "tests/visual/test_native_canvas_smart_router.py",
        "tests/visual/test_native_canvas_smart_integration.py",
        "tests/visual/test_native_viewer.py",
        "tests/visual/test_native_canvas_smart_browser.py",
        "tests/visual/test_native_history_contract.py",
        "src/schauwerk/visual/standalone_editor.py",
    }
    assert set(proof["source_bindings"]) == expected_paths
    assert set(proof["base_source_bindings"]) == expected_paths
    predecessor = proof["predecessor_technical_proof"]
    prior_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(prior_bytes).hexdigest() == predecessor["sha256"]
    assert json.loads(prior_bytes)["evidence_digest"] == predecessor["evidence_digest"]
    assert proof["visual_acceptance"] == "pending"
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "historical_visual_acceptance_inherited" in proof["does_not_establish"]
    # The latest label source bytes supersede only the paths changed by this PR.
    label_successor = _schaubild_label_readability_proof()
    hybrid = _hybrid_preview_proof()
    hybrid_followup = _hybrid_preview_followup_proof()
    offline = _offline_html_proof()
    offline_followup = _offline_html_followup_proof()
    combined = _hybrid_offline_integration_proof()
    for path, expected in proof["source_bindings"].items():
        if path in hybrid["source_bindings"]:
            assert hybrid["base_source_bindings"][path] == expected, path
            expected = hybrid_followup["source_bindings"].get(
                path, hybrid["source_bindings"][path]
            )
        if path in offline["source_bindings"]:
            assert offline["base_source_bindings"][path] == proof["source_bindings"][path]
            expected = offline_followup["source_bindings"].get(
                path, offline["source_bindings"][path]
            )
        expected = combined["source_bindings"].get(path, expected)
        expected = label_successor["source_bindings"].get(path, expected)
        expected = _d2_oci_reuse_proof()["source_bindings"].get(path, expected)
        expected = _edge_first_pinch_source_successor_proof()["source_bindings"].get(path, expected)
        expected = _reciprocal_rails_source_successor_proof()["source_bindings"].get(path, expected)
        # Validate the historical successor chain, never compare its older
        # source digests to the mutable current checkout.
        historical_successor = _current_source_digest(path, expected)
        assert isinstance(historical_successor, str)
        assert len(historical_successor) == 64
        assert all(character in "0123456789abcdef" for character in historical_successor)
    for predecessor in proof["historical_proofs_unchanged"]:
        path = ROOT / predecessor["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == predecessor["sha256"]
        actual = json.loads(path.read_text(encoding="utf-8"))
        assert actual["evidence_digest"] == predecessor["evidence_digest"]
        assert actual["schema_version"] == predecessor["schema_version"]
        assert actual["evidence_digest"] == digest_mapping(actual, "evidence_digest")
    clearance = proof["historical_proofs_unchanged"][0]
    assert "schaubild-canvas-edge-label-clearance" in clearance["path"]
    history = proof["historical_proofs_unchanged"][1]
    assert "schaubild-native-canvas-first-edit-history" in history["path"]
    oci = proof["historical_proofs_unchanged"][2]
    assert "schaubild-d2-oci" in oci["path"]


def test_schaubild_html_svg_hybrid_preview_source_is_technically_bound() -> None:
    """The opt-in preview binds its exact bytes and claims no live or visual acceptance."""
    proof = _hybrid_preview_proof()
    followup = _hybrid_preview_followup_proof()
    combined = _hybrid_offline_integration_proof()
    smart = _smart_edge_source_proof()
    assert proof["base_revision"] == "9fd2363c262bb122597f273ebc21ce341455cd4a"
    predecessor = proof["predecessor_technical_proof"]
    prior_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(prior_bytes).hexdigest() == predecessor["sha256"]
    assert json.loads(prior_bytes)["evidence_digest"] == predecessor["evidence_digest"]
    assert set(proof["source_bindings"]) == set(proof["base_source_bindings"])
    for name, current in proof["source_bindings"].items():
        effective = followup["source_bindings"].get(name, current)
        effective = combined["source_bindings"].get(name, effective)
        effective = _d2_oci_reuse_proof()["source_bindings"].get(name, effective)
        effective = _edge_first_pinch_source_successor_proof()["source_bindings"].get(
            name, effective
        )
        effective = _current_source_digest(name, effective)
        if name not in _CURRENT_AI_HANDOFF_SOURCES:
            assert _historical_source_sha256(name) == effective, name
        # Existing files continue exactly from the smart-edge candidate; new files start empty.
        assert proof["base_source_bindings"][name] == smart["source_bindings"].get(name), name
    assert {
        name for name, base in proof["base_source_bindings"].items() if base is None
    } == {
        "src/schauwerk/resources/native_viewer/hybrid_preview.py",
        "tests/visual/test_native_hybrid_preview.py",
    }
    assert proof["features"]["default_stays_native_svg"] is True
    assert proof["features"]["existing_smart_edge_router_output_reused_no_new_routing"] is True
    assert proof["visual_acceptance"] == "pending"
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    for claim in (
        "runtime_deployed",
        "browser_e2e_complete",
        "html_text_wrapping_identical_to_native_svg",
        "clipboard_transport_verified",
        "html_vector_or_pdf_export",
    ):
        assert claim in proof["does_not_establish"]


def test_schaubild_offline_html_source_successor_is_technically_bound() -> None:
    """Offline HTML supersedes exact sources, without changing historical proofs."""
    proof = _offline_html_proof()
    followup = _offline_html_followup_proof()
    combined = _hybrid_offline_integration_proof()
    mobile = _offline_html_mobile_help_proof()
    smart = _smart_edge_source_proof()
    readiness = _edge_first_pinch_source_successor_proof()["ci_readiness_successor"]
    assert proof["base_revision"] == "9fd2363c262bb122597f273ebc21ce341455cd4a"
    assert proof["source_repository"] == "heimgewebe/schauwerk"
    predecessor = proof["predecessor_technical_proof"]
    prior_bytes = (ROOT / predecessor["path"]).read_bytes()
    assert hashlib.sha256(prior_bytes).hexdigest() == predecessor["sha256"]
    assert json.loads(prior_bytes)["evidence_digest"] == predecessor["evidence_digest"]
    expected_paths = {
        "Dockerfile",
        "src/schauwerk/resources/standalone_editor/assets.py",
        "src/schauwerk/visual/standalone_editor.py",
        "src/schauwerk/visual/native_offline_html.py",
        "src/schauwerk/resources/native_offline_html/assets.py",
        "src/schauwerk/resources/native_offline_html/__init__.py",
        "tests/visual/test_native_offline_html.py",
    }
    assert set(proof["source_bindings"]) == expected_paths
    assert set(proof["base_source_bindings"]) == expected_paths
    for path, actual in proof["source_bindings"].items():
        effective = followup["source_bindings"].get(path, actual)
        effective = combined["source_bindings"].get(path, effective)
        effective = mobile["source_bindings"].get(path, effective)
        effective = _d2_oci_reuse_proof()["source_bindings"].get(path, effective)
        if path == readiness["path"]:
            effective = readiness["source_sha256"]
        effective = _current_source_digest(path, effective)
        if path not in _CURRENT_AI_HANDOFF_SOURCES:
            assert _historical_source_sha256(path) == effective, path
        assert proof["base_source_bindings"][path] == smart["source_bindings"].get(path)
    assert proof["visual_acceptance"] == "pending"
    assert proof["validation"]["full_ci"] == "pending_exact_head"
    assert proof["validation"]["consumer_runtime"] == "not_integrated"
    assert "runtime_deployed" in proof["does_not_establish"]