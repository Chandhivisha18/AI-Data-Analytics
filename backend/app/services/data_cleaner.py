
import pandas as pd


VALID_MISSING_STRATEGIES = {
    "keep",
    "drop_rows",
    "fill_mean",
    "fill_median",
    "fill_mode",
    "fill_value",
}


def clean_dataset(
    df: pd.DataFrame,
    missing_strategy: str = "keep",
    fill_value=None,
    remove_duplicates: bool = False,
    trim_whitespace: bool = False,
):
    """
    Clean a dataset without modifying the original DataFrame.

    Supported operations:
    - Keep missing values.
    - Drop rows containing missing values.
    - Fill numeric missing values using mean or median.
    - Fill missing values using the mode.
    - Fill missing values using a specified constant.
    - Remove duplicate rows.
    - Trim whitespace from string values.

    Returns:
        cleaned_df: A separately cleaned DataFrame.
        report: Details of the cleaning operations.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame")

    if missing_strategy not in VALID_MISSING_STRATEGIES:
        raise ValueError(
            f"Invalid missing-value strategy: {missing_strategy}"
        )

    if missing_strategy == "fill_value" and fill_value is None:
        raise ValueError(
            "A fill_value must be provided when using fill_value strategy."
        )

    # Work on a copy. The original dataset remains unchanged.
    cleaned_df = df.copy(deep=True)

    original_rows = len(cleaned_df)
    original_columns = len(cleaned_df.columns)

    missing_before = int(cleaned_df.isna().sum().sum())
    duplicates_before = int(cleaned_df.duplicated().sum())

    operations = []
    skipped_columns = []

    # 1. Handle missing values.
    if missing_strategy == "drop_rows":
        rows_before = len(cleaned_df)

        cleaned_df = cleaned_df.dropna().copy()

        rows_removed = rows_before - len(cleaned_df)

        operations.append({
            "operation": "drop_missing_rows",
            "rows_removed": rows_removed,
        })

    elif missing_strategy in {"fill_mean", "fill_median"}:
        filled_columns = []

        for column in cleaned_df.columns:
            if not cleaned_df[column].isna().any():
                continue

            # Detect columns containing only missing values.
            if cleaned_df[column].isna().all():
                skipped_columns.append(str(column))
                continue

            # Mean and median apply only to numeric columns.
            if pd.api.types.is_numeric_dtype(cleaned_df[column]):
                if missing_strategy == "fill_mean":
                    fill = cleaned_df[column].mean()
                else:
                    fill = cleaned_df[column].median()

                if pd.notna(fill):
                    cleaned_df[column] = cleaned_df[column].fillna(fill)
                    filled_columns.append(str(column))
                else:
                    skipped_columns.append(str(column))

        operations.append({
            "operation": missing_strategy,
            "columns_filled": filled_columns,
            "columns_skipped": skipped_columns.copy(),
        })

    elif missing_strategy == "fill_mode":
        filled_columns = []

        for column in cleaned_df.columns:
            if cleaned_df[column].isna().any():
                modes = cleaned_df[column].mode(dropna=True)

                if not modes.empty:
                    cleaned_df[column] = cleaned_df[column].fillna(
                        modes.iloc[0]
                    )
                    filled_columns.append(str(column))
                else:
                    skipped_columns.append(str(column))

        operations.append({
            "operation": "fill_mode",
            "columns_filled": filled_columns,
            "columns_skipped": skipped_columns.copy(),
        })

    elif missing_strategy == "fill_value":
        cleaned_df = cleaned_df.fillna(fill_value)

        operations.append({
            "operation": "fill_value",
            "fill_value": str(fill_value),
        })

    elif missing_strategy == "keep":
        operations.append({
            "operation": "keep_missing_values",
            "description": "Missing values were not modified.",
        })

    # 2. Remove duplicate rows.
    if remove_duplicates:
        rows_before = len(cleaned_df)

        cleaned_df = cleaned_df.drop_duplicates(
            keep="first"
        ).copy()

        duplicates_removed = rows_before - len(cleaned_df)

        operations.append({
            "operation": "remove_duplicates",
            "rows_removed": duplicates_removed,
        })

    # 3. Trim whitespace from string values.
    if trim_whitespace:
        trimmed_columns = []

        for column in cleaned_df.columns:
            if (
                pd.api.types.is_object_dtype(cleaned_df[column])
                or pd.api.types.is_string_dtype(cleaned_df[column])
            ):
                cleaned_df[column] = cleaned_df[column].map(
                    lambda value: value.strip()
                    if isinstance(value, str)
                    else value
                )

                trimmed_columns.append(str(column))

        operations.append({
            "operation": "trim_whitespace",
            "columns_processed": trimmed_columns,
        })

    # 4. Generate cleaning report.
    missing_after = int(cleaned_df.isna().sum().sum())
    duplicates_after = int(cleaned_df.duplicated().sum())

    report = {
        "before": {
            "total_rows": original_rows,
            "total_columns": original_columns,
            "missing_values": missing_before,
            "duplicate_rows": duplicates_before,
        },
        "after": {
            "total_rows": len(cleaned_df),
            "total_columns": len(cleaned_df.columns),
            "missing_values": missing_after,
            "duplicate_rows": duplicates_after,
        },
        "changes": {
            "rows_removed": original_rows - len(cleaned_df),
            "missing_values_removed_or_filled": (
                missing_before - missing_after
            ),
        },
        "skipped_columns": skipped_columns,
        "operations": operations,
    }

    return cleaned_df, report
