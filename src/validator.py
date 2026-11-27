
"""Deterministic validation engine for sample accessioning."""

import re
from datetime import date, datetime
from pathlib import Path
from collections import Counter

import pandas as pd
import yaml


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "config" / "validation_rules.yaml"

DATE_FIELDS = [
    "date_of_birth",
    "collection_date",
    "received_date",
]

OUTPUT_COLUMNS = [
    "row_number",
    "sample_id",
    "rule_id",
    "category",
    "field",
    "message",
    "recommended_action",
    "requires_review",
    "rule_version",
]


def load_config(config_path=CONFIG_PATH):
    """Load the validation configuration."""

    with open(config_path, encoding="utf-8") as file:
        return yaml.safe_load(file)


def load_samples(csv_path):
    """Load CSV data without converting empty values to NaN."""

    return pd.read_csv(
        csv_path,
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )


def parse_date(value):
    """Return a valid date or None for invalid input."""

    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return None

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return None


def validate_samples(df, config, reference_date=None):
    """Validate sample records without modifying the input."""

    if reference_date is None:
        reference_date = date.today()

    required_fields = config["required_fields"]
    optional_fields = config["optional_fields"]
    allowed_values = config["allowed_values"]
    compatibility = config["sample_test_compatibility"]

    # Verify that the input file contains all expected columns.
    expected_columns = required_fields + optional_fields

    missing_columns = [
        field for field in expected_columns
        if field not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing CSV columns: {', '.join(missing_columns)}"
        )

    # Normalize a separate copy to preserve the original data.
    working_df = df.copy(deep=True)

    for column in working_df.columns:
        working_df[column] = (
            working_df[column].fillna("").astype(str).str.strip()
        )

    sample_id_counts = Counter(
        value
        for value in working_df["sample_id"]
        if value
    )

    findings = []

    for row_number, (_, row) in enumerate(
        working_df.iterrows(), start=1
    ):

        sample_id = row["sample_id"]

        def add_finding(rule_id, field, message):
            category = (
                "Data Quality"
                if rule_id.startswith("DQ-")
                else "Sample Acceptability"
            )

            findings.append({
                "row_number": row_number,
                "sample_id": sample_id,
                "rule_id": rule_id,
                "category": category,
                "field": field,
                "message": message,
                "recommended_action": (
                    config["rules"][rule_id]["recommended_action"]
                ),
                "requires_review": True,
                "rule_version": config["rule_version"],
            })

        # DQ-001: Missing required values
        for field in required_fields:
            if not row[field]:
                add_finding(
                    "DQ-001",
                    field,
                    f"Required field '{field}' is missing.",
                )

        # DQ-002: Duplicate sample IDs
        if sample_id and sample_id_counts[sample_id] > 1:
            add_finding(
                "DQ-002",
                "sample_id",
                "Duplicate sample ID detected.",
            )

        # DQ-003: Date format and calendar validity
        parsed_dates = {}

        for field in DATE_FIELDS:
            value = row[field]

            if not value:
                continue

            parsed = parse_date(value)

            if parsed is None:
                add_finding(
                    "DQ-003",
                    field,
                    f"Invalid date: {value}",
                )
            else:
                parsed_dates[field] = parsed

        # DQ-007 to DQ-010: Allowed-value checks
        value_rules = {
            "sex": "DQ-007",
            "sample_type": "DQ-008",
            "test_type": "DQ-009",
            "quantity_status": "DQ-010",
            "sample_condition": "DQ-010",
        }

        valid_fields = set()

        for field, rule_id in value_rules.items():
            value = row[field]

            if not value:
                continue

            if value not in allowed_values[field]:
                add_finding(
                    rule_id,
                    field,
                    f"Undefined value for {field}: {value}",
                )
            else:
                valid_fields.add(field)

        # DQ-004: Birth and collection date order
        birth = parsed_dates.get("date_of_birth")
        collection = parsed_dates.get("collection_date")
        received = parsed_dates.get("received_date")

        if birth is not None and collection is not None:
            if collection < birth:
                add_finding(
                    "DQ-004",
                    "collection_date",
                    "Collection date is earlier than birth date.",
                )

        # DQ-005: Collection and receipt date order
        if collection is not None and received is not None:
            if received < collection:
                add_finding(
                    "DQ-005",
                    "received_date",
                    "Receipt date is earlier than collection date.",
                )

        # DQ-006: Future dates
        for field, parsed in parsed_dates.items():
            if parsed > reference_date:
                add_finding(
                    "DQ-006",
                    field,
                    "Date is later than the validation reference date.",
                )

        sample_type = row["sample_type"]
        sample_type_other = row["sample_type_other"]
        test_type = row["test_type"]

        # DQ-011 and DQ-012: Conditional sample type details
        if "sample_type" in valid_fields:

            if sample_type == "Others":
                if not sample_type_other:
                    add_finding(
                        "DQ-011",
                        "sample_type_other",
                        "Specific sample type is required for Others.",
                    )

            elif sample_type_other:
                add_finding(
                    "DQ-012",
                    "sample_type_other",
                    "Other sample type details are inconsistent "
                    "with the selected standard sample type.",
                )

        # SA-001: Sample-test compatibility
        if (
            "sample_type" in valid_fields
            and "test_type" in valid_fields
            and sample_type != "Others"
        ):
            if sample_type not in compatibility[test_type]:
                add_finding(
                    "SA-001",
                    "sample_type,test_type",
                    f"{sample_type} is not allowed for {test_type} "
                    "under the fictional SOP.",
                )

        # SA-002: Insufficient sample quantity
        if (
            "quantity_status" in valid_fields
            and row["quantity_status"] == "Insufficient"
        ):
            add_finding(
                "SA-002",
                "quantity_status",
                "Sample quantity is insufficient.",
            )

        # SA-003: Abnormal sample condition
        if (
            "sample_condition" in valid_fields
            and row["sample_condition"] == "Abnormal"
        ):
            add_finding(
                "SA-003",
                "sample_condition",
                "Abnormal sample condition reported.",
            )

        # SA-004: Non-standard sample type
        if sample_type == "Others" and sample_type_other:
            add_finding(
                "SA-004",
                "sample_type_other",
                f"Non-standard sample type: {sample_type_other}. "
                "Human review is required.",
            )

    result = pd.DataFrame(findings, columns=OUTPUT_COLUMNS)

    result.attrs["reference_date"] = reference_date.isoformat()
    result.attrs["rule_version"] = config["rule_version"]

    return result


def main():
    """Run validation using the synthetic dataset."""

    config = load_config()

    samples = load_samples(
        ROOT_DIR / "data" / "synthetic_samples.csv"
    )

    # Fixed reference date for reproducible demonstration.
    reference_date = date(2026, 11, 28)

    findings = validate_samples(
        samples,
        config,
        reference_date=reference_date,
    )

    output_dir = ROOT_DIR / "outputs"
    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "validation_findings.csv"

    findings.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig",
    )

    print("=== Sample Accessioning Validation ===")
    print(f"Rule version: {config['rule_version']}")
    print(f"Reference date: {reference_date}")
    print(f"Total records: {len(samples)}")
    print(f"Total findings: {len(findings)}")
    print(
        f"Records with findings: "
        f"{findings['row_number'].nunique()}"
    )
    print(
        f"Records without findings: "
        f"{len(samples) - findings['row_number'].nunique()}"
    )

    print("\nFindings by category:")
    print(findings["category"].value_counts().to_string())

    print("\nOutput file:")
    print(output_path)


if __name__ == "__main__":
    main()
