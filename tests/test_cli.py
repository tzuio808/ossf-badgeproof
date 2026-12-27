import json
from pathlib import Path

import pytest

from badgeproof.cli import (
    InputError,
    load_proposals,
    make_proposal_url,
    render_sarif,
    report,
    validate,
)


def test_valid_baseline_proposal_has_no_errors():
    data = {
        "osps_vm_02_01_status": "Met",
        "osps_vm_02_01_justification": "Contacts are listed at https://github.com/acme/demo/blob/" + "a" * 40 + "/SECURITY.md#L1-L5",
    }
    findings = validate(data, section="baseline-1", repo_url="https://github.com/acme/demo")
    assert not any(item["severity"] == "error" for item in findings)


def test_unknown_field_is_error():
    findings = validate({"osps_fake_01_01_status": "Met"}, section="baseline-1")
    assert any(item["code"] == "UNKNOWN_CRITERION" for item in findings)


def test_wrong_maturity_is_error():
    findings = validate({"osps_qa_06_01_status": "?"}, section="baseline-1")
    assert any(item["code"] == "CRITERION_OUTSIDE_SECTION" for item in findings)


def test_invalid_status_is_error():
    findings = validate({"osps_vm_02_01_status": "mostly"}, section="baseline-1")
    assert any(item["code"] == "INVALID_STATUS" for item in findings)


def test_missing_justification_is_warning():
    findings = validate({"osps_vm_02_01_status": "Met"}, section="baseline-1")
    assert any(item["code"] == "JUSTIFICATION_MISSING" and item["severity"] == "warning" for item in findings)


def test_strict_escalates_warnings():
    findings = validate({"osps_vm_02_01_status": "Met"}, section="baseline-1", strict=True)
    assert all(item["severity"] != "warning" for item in findings)


def test_duplicate_json_keys_are_rejected(tmp_path: Path):
    path = tmp_path / "duplicate.json"
    path.write_text('{"a": 1, "a": 2}', encoding="utf-8")
    with pytest.raises(InputError, match="duplicate JSON key"):
        load_proposals(path)


def test_non_object_json_is_rejected(tmp_path: Path):
    path = tmp_path / "array.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(InputError, match="JSON object"):
        load_proposals(path)


def test_file_size_is_bounded(tmp_path: Path):
    path = tmp_path / "huge.json"
    path.write_bytes(b" " * 1_000_001)
    with pytest.raises(InputError, match="1 MB"):
        load_proposals(path)


def test_proposal_url_is_review_only():
    data = {"osps_vm_02_01_status": "Met", "osps_vm_02_01_justification": "See SECURITY.md"}
    url = make_proposal_url(data, "https://github.com/acme/demo", "baseline-1")
    assert url.startswith("https://www.bestpractices.dev/en/projects?")
    assert "osps_vm_02_01_status=Met" in url


def test_invalid_repo_for_proposal_url_is_rejected():
    with pytest.raises(ValueError):
        make_proposal_url({}, "http://example.com/repo", "baseline-1")


def test_baseline_levels_are_validated():
    with pytest.raises(ValueError):
        validate({}, section="passing")


def test_json_non_finite_constant_is_rejected(tmp_path: Path):
    path = tmp_path / "nan.json"
    path.write_text('{"osps_vm_02_01_status": NaN}', encoding="utf-8")
    with pytest.raises(InputError, match="non-standard JSON constant"):
        load_proposals(path)


def test_sarif_output_has_expected_schema():
    document = report([], "baseline-1", Path(".bestpractices.json"))
    sarif = json.loads(render_sarif(document))
    assert sarif["version"] == "2.1.0"
    assert sarif["runs"][0]["tool"]["driver"]["name"] == "BadgeProof"
