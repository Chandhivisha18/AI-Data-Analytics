
import pandas as pd

from app.services.dataset_profiler import profile_dataframe


def test_dataset_profiler():

    data = {
        "orderid": [1001, 1002, 1003, 1004, 1005],
        "product": [
            "Laptop",
            "Mouse",
            "Keyboard",
            "Monitor",
            "Headphone"
        ],
        "category": [
            "Electronics",
            "Accessories",
            "Accessories",
            "Electronics",
            "Accessories"
        ],
        "quantity": [2, 5, 3, 2, 4],
        "unitprice": [55000, 800, 1500, 12000, 2500],
        "region": [
            "Chennai",
            "Bangalore",
            "Hyderabad",
            "Chennai",
            "Mumbai"
        ]
    }

    df = pd.DataFrame(data)

    result = profile_dataframe(df)

    summary = result["dataset_summary"]

    assert summary["total_rows"] == 5
    assert summary["total_columns"] == 6
    assert summary["missing_cells"] == 0
    assert summary["duplicate_rows"] == 0

    columns = {
        column["column_name"]: column
        for column in result["columns"]
    }

    assert columns["orderid"]["data_type"] == "integer"
    assert columns["product"]["data_type"] == "categorical"

    assert columns["quantity"]["statistics"]["mean"] == 3.2

    assert columns["unitprice"]["statistics"]["maximum"] == 55000

    assert columns["region"]["statistics"]["unique_values"] == 4
