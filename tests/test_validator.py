
"""Automated tests for the deterministic validation engine."""

from datetime import date

import pandas as pd
import pytest

from src.validator import (
    ROOT_DIR,
    load_config,
    load_samples,
    validate_samples,
    parse_date,
)


REFERENCE_DATE = date(2026, 11, 28)


@pytest.fixture
def config():
    return load_config()


@pytest.fixture
def samples():
    return load_samples(
        ROOT_DIR / "data" / "synthetic_samples.csv"
    )


@pytest.fixture
def findings(samples, config):
    return validate_samples(
        samples,
        config,
        reference_date=REFERENCE_DATE,
    )


def test_expected_findings(samples, findings):
    """Compare actual rule findings with predefined expectations."""

    expected = pd.read_csv(
        ROOT_DIR / "tests" / "expected_findings.csv",
        dtype=str,
        keep_default_na=False,
    )

    assert len(expected) == len(samples)
    assert expected["row_number"].astype(int).tolist() == list(
        range(1, len(samples) + 1)
    )
    assert expected["sample_id"].tolist() == samples[
        "sample_id"
    ].tolist()

    for _, row in expected.iterrows():

        row_number = int(row["row_number"])

        expected_rules = sorted(
            rule
            for rule in row["expected_rule_ids"].split(";")
            if rule
        )

        actual_rules = sorted(
            findings.loc[
                findings["row_number"] == row_number,
                "rule_id",
            ].tolist()
        )

        assert actual_rules == expected_rules, (
            f"Row {row_number}: "
            f"expected {expected_rules}, "
            f"actual {actual_rules}"
        )


def test_all_rules_covered(findings, config):
    """Confirm that every defined rule is triggered."""

    expected_rules = set(config["rules"])
    actual_rules = set(findings["rule_id"])

    assert actual_rules == expected_rules


def test_total_findings(findings):
    """Verify the total number of findings."""

    assert len(findings) == 20
    assert findings["row_number"].nunique() == 18


def test_original_data_preserved(samples, config):
    """Validation must not modify the original input."""

    original = samples.copy(deep=True)

    validate_samples(
        samples,
        config,
        reference_date=REFERENCE_DATE,
    )

    pd.testing.assert_frame_equal(samples, original)


def test_duplicate_sample_ids(findings):
    """All affected duplicate records must be flagged."""

    duplicates = findings[
        findings["rule_id"] == "DQ-002"
    ]

    assert duplicates["row_number"].tolist() == [5, 6]


def test_normal_samples(findings):
    """Normal samples must not produce deterministic findings."""

    assert not findings["row_number"].isin([1, 2, 3]).any()


def test_multiple_findings(findings):
    """Independent findings must be retained."""

    rules = findings.loc[
        findings["row_number"] == 24,
        "rule_id",
    ].tolist()

    assert sorted(rules) == [
        "SA-002",
        "SA-003",
        "SA-004",
    ]


def test_human_review_required(findings):
    """Every finding requires human review."""

    assert findings["requires_review"].eq(True).all()


def test_rule_version(findings, config):
    """Every finding must contain the rule set version."""

    assert findings["rule_version"].eq(
        config["rule_version"]
    ).all()


@pytest.mark.parametrize(
    "value, expected",
    [
        ("2024-02-29", date(2024, 2, 29)),
        ("2026-02-29", None),
        ("2026-02-30", None),
        ("2026-1-01", None),
        ("2026/01/01", None),
        ("invalid", None),
    ],
)
def test_date_parsing(value, expected):
    """Verify valid and invalid calendar dates."""

    assert parse_date(value) == expected


def test_empty_sample_id(samples, config):
    """Missing IDs must not trigger duplicate findings."""

    test_data = samples.iloc[:2].copy()
    test_data["sample_id"] = ""

    result = validate_samples(
        test_data,
        config,
        reference_date=REFERENCE_DATE,
    )

    assert result["rule_id"].tolist() == [
        "DQ-001",
        "DQ-001",
    ]


def test_missing_date_dependency(samples, config):
    """Missing dates must not trigger dependent date errors."""

    test_data = samples.iloc[:1].copy()
    test_data["collection_date"] = ""

    result = validate_samples(
        test_data,
        config,
        reference_date=REFERENCE_DATE,
    )

    assert result["rule_id"].tolist() == ["DQ-001"]


def test_same_day_dates(samples, config):
    """Same-day collection and receipt are allowed."""

    test_data = samples.iloc[:1].copy()
    test_data["received_date"] = test_data["collection_date"]

    result = validate_samples(
        test_data,
        config,
        reference_date=REFERENCE_DATE,
    )

    assert result.empty


def test_whitespace_handling(samples, config):
    """Leading and trailing whitespace must be ignored."""

    test_data = samples.iloc[:1].copy()
    test_data["sample_type"] = " EDTA Whole Blood "

    result = validate_samples(
        test_data,
        config,
        reference_date=REFERENCE_DATE,
    )

    assert result.empty


def test_case_sensitive_values(samples, config):
    """Allowed values must be matched case-sensitively."""

    test_data = samples.iloc[:1].copy()
    test_data["sample_type"] = "edta whole blood"

    result = validate_samples(
        test_data,
        config,
        reference_date=REFERENCE_DATE,
    )

    assert result["rule_id"].tolist() == ["DQ-008"]


def test_missing_column(samples, config):
    """Invalid CSV structure must raise an explicit error."""

    test_data = samples.drop(columns=["sample_id"])

    with pytest.raises(ValueError, match="Missing CSV columns"):
        validate_samples(
            test_data,
            config,
            reference_date=REFERENCE_DATE,
        )
