
import pandas as pd
import pytest

from app.services.data_quality import (
    analyze_data_quality,
    analyze_missing_values,
    analyze_duplicates,
    identify_constant_columns,
    identify_high_cardinality_columns,
    analyze_column_names,
)


def create_sample_dataframe():
    return pd.DataFrame({
        "order_id": [1001, 1002, 1003, 1003, 1005],
        "product": ["Laptop", "Mouse", "Keyboard", "Keyboard", "Monitor"],
        "region": ["Chennai", "Chennai", "Mumbai", "Mumbai", "Chennai"],
        "quantity": [2, 3, 4, 4, None],
        "status": ["Active", "Active", "Active", "Active", "Active"],
    })


def test_missing_values_detection():
    df = create_sample_dataframe()

    results = analyze_missing_values(df)

    quantity_result = next(
        item for item in results
        if item["column_name"] == "quantity"
    )

    assert quantity_result["missing_values"] == 1
    assert quantity_result["missing_percentage"] == 20.0


def test_duplicate_detection():
    df = create_sample_dataframe()

    results = analyze_duplicates(df)

    assert results["total_rows"] == 5
    assert results["duplicate_rows"] == 1
    assert results["duplicate_percentage"] == 20.0


def test_constant_column_detection():
    df = create_sample_dataframe()

    results = identify_constant_columns(df)

    column_names = [
        item["column_name"] for item in results
    ]

    assert "status" in column_names


def test_high_cardinality_detection():
    df = pd.DataFrame({
        "customer_id": [f"C{i}" for i in range(100)],
        "region": ["Chennai"] * 100,
    })

    results = identify_high_cardinality_columns(df)

    assert len(results) == 1
    assert results[0]["column_name"] == "customer_id"
    assert results[0]["unique_values"] == 100


def test_column_name_validation():
    df = pd.DataFrame({
        "order id": [1, 2],
        " region ": ["Chennai", "Mumbai"],
        "valid_name": ["A", "B"],
    })

    results = analyze_column_names(df)

    column_names = [
        item["column_name"] for item in results
    ]

    assert "order id" in column_names
    assert " region " in column_names
    assert "valid_name" not in column_names


def test_complete_data_quality_report():
    df = create_sample_dataframe()

    results = analyze_data_quality(df)

    assert results["summary"]["total_rows"] == 5
    assert results["summary"]["total_columns"] == 5
    assert results["summary"]["duplicate_rows"] == 1
    assert results["summary"]["columns_with_missing_values"] == 1
    assert results["summary"]["constant_columns"] == 1
    assert results["summary"]["total_warnings"] > 0


def test_empty_dataframe():
    df = pd.DataFrame()

    results = analyze_data_quality(df)

    assert results["summary"]["total_rows"] == 0
    assert results["summary"]["total_columns"] == 0
    assert results["warnings"] == []


def test_invalid_input():
    with pytest.raises(TypeError):
        analyze_data_quality([1, 2, 3])
