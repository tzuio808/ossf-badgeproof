from badgeproof.catalog import CATALOG_VERSION, all_rules, rules_for_level


def test_catalog_is_pinned_and_has_64_rules():
    assert CATALOG_VERSION == "2026.08.28"
    assert len(all_rules()) == 64


def test_levels_are_cumulative():
    assert len(rules_for_level("baseline-1")) == 24
    assert len(rules_for_level("baseline-2")) == 43
    assert len(rules_for_level("baseline-3")) == 64


def test_original_ids_are_stable():
    for _key, rule in all_rules().items():
        assert rule["original_id"].startswith("OSPS-")
        assert rule["level"] in {"baseline-1", "baseline-2", "baseline-3"}
