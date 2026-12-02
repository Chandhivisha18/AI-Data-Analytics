
import re

import pandas as pd


def analyze_missing_values(df: pd.DataFrame) -> list:
    """Identify missing values in each column."""

    results = []

    for column in df.columns:
        missing_count = int(df[column].isna().sum())
        total_count = len(df)

        missing_percentage = (
            (missing_count / total_count) * 100
            if total_count > 0
            else 0
        )

        results.append({
            "column_name": str(column),
            "missing_values": missing_count,
            "missing_percentage": round(missing_percentage, 2),
        })

    return results


def analyze_duplicates(df: pd.DataFrame) -> dict:
    """Identify duplicate records."""

    total_rows = len(df)
    duplicate_count = int(df.duplicated().sum())

    duplicate_percentage = (
        (duplicate_count / total_rows) * 100
        if total_rows > 0
        else 0
    )

    return {
        "total_rows": total_rows,
        "duplicate_rows": duplicate_count,
        "duplicate_percentage": round(duplicate_percentage, 2),
    }


def identify_constant_columns(df: pd.DataFrame) -> list:
    """Identify columns containing only one distinct value."""

    constant_columns = []

    for column in df.columns:
        unique_count = int(df[column].nunique(dropna=False))

        if unique_count <= 1:
            constant_columns.append({
                "column_name": str(column),
                "unique_values": unique_count,
            })

    return constant_columns


def identify_high_cardinality_columns(
    df: pd.DataFrame,
    unique_threshold: int = 50,
    unique_ratio_threshold: float = 0.5,
) -> list:
    """
    Identify categorical columns with unusually high cardinality.

    A column is flagged when:
    - It has more than the configured number of unique values.
    - Its unique-value ratio exceeds the configured threshold.
    """

    results = []

    total_rows = len(df)

    if total_rows == 0:
        return results

    for column in df.columns:
        if not (
            pd.api.types.is_object_dtype(df[column])
            or pd.api.types.is_string_dtype(df[column])
            or isinstance(df[column].dtype, pd.CategoricalDtype)
        ):
            continue

        unique_count = int(df[column].nunique(dropna=True))
        unique_ratio = unique_count / total_rows

        if (
            unique_count > unique_threshold
            and unique_ratio > unique_ratio_threshold
        ):
            results.append({
                "column_name": str(column),
                "unique_values": unique_count,
                "unique_ratio": round(unique_ratio, 2),
            })

    return results


def analyze_column_names(df: pd.DataFrame) -> list:
    """Identify non-standard column names."""

    warnings = []

    for column in df.columns:
        name = str(column)
        issues = []

        if not name:
            issues.append("Column name is empty")

        if name != name.strip():
            issues.append("Leading or trailing whitespace")

        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
            issues.append("Contains non-standard characters or formatting")

        if issues:
            warnings.append({
                "column_name": name,
                "issues": issues,
            })

    return warnings


def analyze_data_quality(df: pd.DataFrame) -> dict:
    """Run all data-quality checks and return a combined report."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")

    missing_values = analyze_missing_values(df)
    duplicates = analyze_duplicates(df)
    constant_columns = identify_constant_columns(df)
    high_cardinality_columns = identify_high_cardinality_columns(df)
    column_name_warnings = analyze_column_names(df)

    warnings = []

    for item in missing_values:
        if item["missing_values"] > 0:
            warnings.append({
                "severity": "warning",
                "category": "missing_values",
                "column_name": item["column_name"],
                "message": (
                    f'{item["missing_values"]} missing values found '
                    f'({item["missing_percentage"]}%).'
                ),
            })

    if duplicates["duplicate_rows"] > 0:
        warnings.append({
            "severity": "warning",
            "category": "duplicate_rows",
            "column_name": None,
            "message": (
                f'{duplicates["duplicate_rows"]} duplicate rows found.'
            ),
        })

    for item in constant_columns:
        warnings.append({
            "severity": "info",
            "category": "constant_column",
            "column_name": item["column_name"],
            "message": "Column contains only one distinct value.",
        })

    for item in high_cardinality_columns:
        warnings.append({
            "severity": "info",
            "category": "high_cardinality",
            "column_name": item["column_name"],
            "message": (
                f'Column has {item["unique_values"]} unique values '
                f'({item["unique_ratio"] * 100:.2f}% of rows).'
            ),
        })

    for item in column_name_warnings:
        warnings.append({
            "severity": "warning",
            "category": "column_name",
            "column_name": item["column_name"],
            "message": "; ".join(item["issues"]),
        })

    return {
        "summary": {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "columns_with_missing_values": sum(
                1 for item in missing_values
                if item["missing_values"] > 0
            ),
            "duplicate_rows": duplicates["duplicate_rows"],
            "constant_columns": len(constant_columns),
            "high_cardinality_columns": len(high_cardinality_columns),
            "column_name_warnings": len(column_name_warnings),
            "total_warnings": len(warnings),
        },
        "missing_values": missing_values,
        "duplicates": duplicates,
        "constant_columns": constant_columns,
        "high_cardinality_columns": high_cardinality_columns,
        "column_name_warnings": column_name_warnings,
        "warnings": warnings,
    }
