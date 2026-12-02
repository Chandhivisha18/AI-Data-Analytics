
import pandas as pd
import pytest

from pandas.testing import assert_frame_equal

from app.services.data_cleaner import clean_dataset


def create_sample_dataframe():
    return pd.DataFrame({
        "product": ["Laptop", "Mouse", "Keyboard", "Mouse"],
        "quantity": [2, 3, None, 3],
        "price": [50000, 800, 1500, 800],
        "region": [" Chennai ", "Mumbai", "Chennai", "Mumbai"],
    })


def test_original_dataframe_remains_unchanged():
    df = create_sample_dataframe()
    original = df.copy(deep=True)

    clean_dataset(
        df,
        missing_strategy="fill_mean",
        remove_duplicates=True,
        trim_whitespace=True,
    )

    assert_frame_equal(df, original)


def test_drop_rows_with_missing_values():
    df = create_sample_dataframe()

    cleaned, report = clean_dataset(
        df,
        missing_strategy="drop_rows",
    )

    assert len(cleaned) == 3
    assert cleaned.isna().sum().sum() == 0
    assert report["changes"]["rows_removed"] == 1


def test_fill_missing_values_with_mean():
    df = pd.DataFrame({
        "quantity": [2, 4, None],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_mean",
    )

    assert cleaned["quantity"].iloc[2] == 3.0
    assert cleaned.isna().sum().sum() == 0
    assert report["after"]["missing_values"] == 0


def test_fill_missing_values_with_median():
    df = pd.DataFrame({
        "quantity": [2, 4, 100, None],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_median",
    )

    assert cleaned["quantity"].iloc[3] == 4.0
    assert report["after"]["missing_values"] == 0


def test_fill_missing_values_with_mode():
    df = pd.DataFrame({
        "region": ["Chennai", "Mumbai", "Chennai", None],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_mode",
    )

    assert cleaned["region"].iloc[3] == "Chennai"
    assert report["after"]["missing_values"] == 0


def test_fill_missing_values_with_constant():
    df = pd.DataFrame({
        "region": ["Chennai", None, "Mumbai"],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_value",
        fill_value="Unknown",
    )

    assert cleaned["region"].iloc[1] == "Unknown"
    assert report["after"]["missing_values"] == 0


def test_remove_duplicate_rows():
    df = create_sample_dataframe()

    cleaned, report = clean_dataset(
        df,
        remove_duplicates=True,
    )

    assert len(cleaned) == 3
    assert report["before"]["duplicate_rows"] == 1
    assert report["after"]["duplicate_rows"] == 0


def test_trim_whitespace():
    df = pd.DataFrame({
        "region": [" Chennai ", " Mumbai ", "Bangalore"],
    })

    cleaned, report = clean_dataset(
        df,
        trim_whitespace=True,
    )

    assert cleaned["region"].tolist() == [
        "Chennai",
        "Mumbai",
        "Bangalore",
    ]

    assert any(
        operation["operation"] == "trim_whitespace"
        for operation in report["operations"]
    )


def test_combined_cleaning_operations():
    df = pd.DataFrame({
        "product": [" Laptop ", "Mouse", "Mouse"],
        "quantity": [2, None, None],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_value",
        fill_value=0,
        remove_duplicates=True,
        trim_whitespace=True,
    )

    assert len(cleaned) == 2
    assert cleaned["product"].iloc[0] == "Laptop"
    assert cleaned["quantity"].isna().sum() == 0
    assert report["after"]["duplicate_rows"] == 0


def test_invalid_missing_strategy():
    df = create_sample_dataframe()

    with pytest.raises(ValueError):
        clean_dataset(
            df,
            missing_strategy="invalid_strategy",
        )


def test_fill_value_requires_a_value():
    df = create_sample_dataframe()

    with pytest.raises(ValueError):
        clean_dataset(
            df,
            missing_strategy="fill_value",
        )


def test_invalid_dataframe_input():
    with pytest.raises(TypeError):
        clean_dataset([1, 2, 3])


def test_all_missing_numeric_column_is_reported_as_skipped():
    df = pd.DataFrame({
        "quantity": [None, None, None],
    })

    cleaned, report = clean_dataset(
        df,
        missing_strategy="fill_mean",
    )

    assert cleaned["quantity"].isna().sum() == 3
    assert "quantity" in report["skipped_columns"]
