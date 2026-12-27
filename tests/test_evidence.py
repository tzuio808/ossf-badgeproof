from badgeproof.cli import _evidence_findings


def test_branch_ref_is_flagged_as_mutable():
    findings = _evidence_findings(
        "https://github.com/acme/demo/blob/main/README.md#L1",
        "osps_do_01_01",
        "https://github.com/acme/demo",
    )
    assert any(item["code"] == "EVIDENCE_MUTABLE_REF" for item in findings)


def test_pinned_sha_is_not_flagged_mutable():
    findings = _evidence_findings(
        "https://github.com/acme/demo/blob/" + "b" * 40 + "/README.md#L1",
        "osps_do_01_01",
        "https://github.com/acme/demo",
    )
    assert not any(item["code"] == "EVIDENCE_MUTABLE_REF" for item in findings)


def test_path_traversal_is_rejected():
    findings = _evidence_findings(
        "https://github.com/acme/demo/blob/" + "b" * 40 + "/%2e%2e/secret.txt",
        "osps_do_01_01",
        "https://github.com/acme/demo",
    )
    assert any(item["code"] == "EVIDENCE_PATH_UNSAFE" for item in findings)


def test_external_url_is_not_fetched():
    findings = _evidence_findings("https://example.com/policy", "osps_do_01_01", None)
    assert findings[0]["code"] == "EVIDENCE_EXTERNAL_UNVERIFIED"
