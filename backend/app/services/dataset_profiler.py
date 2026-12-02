
import pandas as pd
import numpy as np


def detect_column_type(series: pd.Series) -> str:
    """
    Identify the logical type of a dataset column.
    """

    if pd.api.types.is_bool_dtype(series):
        return "boolean"

    if pd.api.types.is_integer_dtype(series):
        return "integer"

    if pd.api.types.is_float_dtype(series):
        return "numeric"

    if pd.api.types.is_datetime64_any_dtype(series):
        return "datetime"

    non_null = series.dropna()

    if len(non_null) == 0:
        return "unknown"

    # Detect date-like text columns.
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        if len(non_null) >= 3:
            sample = non_null.head(100)

            try:
                parsed = pd.to_datetime(
                    sample,
                    errors="coerce",
                    format="mixed"
                )

                if parsed.notna().mean() >= 0.9:
                    return "datetime"

            except (ValueError, TypeError):
                pass

    return "categorical"


def make_json_safe(value):
    """
    Convert Pandas and NumPy values into JSON-compatible values.
    """

    if value is None or pd.isna(value):
        return None

    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating, float)):
        return float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()

    return str(value)


def profile_numeric_column(series: pd.Series) -> dict:
    """
    Generate statistical information for numeric columns.
    """

    numeric_values = pd.to_numeric(series, errors="coerce").dropna()

    if numeric_values.empty:
        return {
            "minimum": None,
            "maximum": None,
            "mean": None,
            "median": None,
            "standard_deviation": None,
            "sum": None
        }

    return {
        "minimum": make_json_safe(numeric_values.min()),
        "maximum": make_json_safe(numeric_values.max()),
        "mean": make_json_safe(numeric_values.mean()),
        "median": make_json_safe(numeric_values.median()),
        "standard_deviation": make_json_safe(numeric_values.std()),
        "sum": make_json_safe(numeric_values.sum())
    }


def profile_categorical_column(series: pd.Series) -> dict:
    """
    Generate frequency information for categorical columns.
    """

    non_null = series.dropna()

    value_counts = non_null.astype(str).value_counts().head(10)

    return {
        "unique_values": int(non_null.nunique()),
        "top_values": [
            {
                "value": str(value),
                "count": int(count)
            }
            for value, count in value_counts.items()
        ]
    }


def profile_datetime_column(series: pd.Series) -> dict:
    """
    Generate date range information for datetime columns.
    """

    dates = pd.to_datetime(series, errors="coerce").dropna()

    if dates.empty:
        return {
            "earliest_date": None,
            "latest_date": None
        }

    return {
        "earliest_date": dates.min().isoformat(),
        "latest_date": dates.max().isoformat()
    }


def profile_column(series: pd.Series) -> dict:
    """
    Generate a complete profile for one column.
    """

    column_type = detect_column_type(series)

    profile = {
        "column_name": str(series.name),
        "data_type": column_type,
        "total_values": int(len(series)),
        "missing_values": int(series.isna().sum()),
        "missing_percentage": round(
            float(series.isna().mean() * 100), 2
        ),
        "unique_values": int(series.nunique())
    }

    if column_type in ["integer", "numeric"]:
        profile["statistics"] = profile_numeric_column(series)

    elif column_type == "categorical":
        profile["statistics"] = profile_categorical_column(series)

    elif column_type == "datetime":
        profile["statistics"] = profile_datetime_column(series)

    else:
        profile["statistics"] = {}

    return profile


def profile_dataframe(df: pd.DataFrame) -> dict:
    """
    Generate a complete dataset profile.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot profile an empty dataset.")

    column_profiles = [
        profile_column(df[column])
        for column in df.columns
    ]

    total_cells = int(df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum())

    return {
        "dataset_summary": {
            "total_rows": int(df.shape[0]),
            "total_columns": int(df.shape[1]),
            "total_cells": total_cells,
            "missing_cells": missing_cells,
            "missing_percentage": round(
                (missing_cells / total_cells * 100)
                if total_cells else 0,
                2
            ),
            "duplicate_rows": int(df.duplicated().sum()),
            "memory_usage_bytes": int(
                df.memory_usage(deep=True).sum()
            )
        },
        "columns": column_profiles
    }
