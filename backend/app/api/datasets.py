
import io
import re
import uuid
from pathlib import Path
import json

from app.schemas.dataset_cleaning import DatasetCleaningRequest
from app.services.data_cleaner import clean_dataset
import pandas as pd

from fastapi import APIRouter, UploadFile, File, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database.connection import engine
from app.database.models import Dataset
from app.services.dataset_profiler import profile_dataframe
from app.services.data_quality import analyze_data_quality

router = APIRouter(prefix="/datasets", tags=["Datasets"])

MAX_FILE_SIZE = 25 * 1024 * 1024


def clean_column_names(columns):
    cleaned = []
    used = set()

    for index, column in enumerate(columns):
        name = str(column).strip().lower()
        name = re.sub(r"[^a-z0-9_]+", "_", name)
        name = re.sub(r"_+", "_", name).strip("_")

        if not name:
            name = f"column_{index + 1}"

        if name[0].isdigit():
            name = f"col_{name}"

        original_name = name
        counter = 1

        while name in used:
            name = f"{original_name}_{counter}"
            counter += 1

        used.add(name)
        cleaned.append(name)

    return cleaned


def read_dataset(filename, content):
    extension = Path(filename).suffix.lower()

    try:
        if extension == ".csv":
            try:
                df = pd.read_csv(
                    io.BytesIO(content),
                    encoding="utf-8-sig"
                )
            except UnicodeDecodeError:
                df = pd.read_csv(
                    io.BytesIO(content),
                    encoding="cp1252"
                )

        elif extension == ".xlsx":
            df = pd.read_excel(
                io.BytesIO(content),
                engine="openpyxl"
            )

        else:
            raise HTTPException(
                status_code=400,
                detail="Only CSV and XLSX files are supported."
            )

        if df.empty:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file contains no data."
            )

        if len(df.columns) > 1000:
            raise HTTPException(
                status_code=400,
                detail="Maximum allowed columns: 1000."
            )

        df.columns = clean_column_names(df.columns)

        return df

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Unable to read uploaded file: {str(error)}"
        )


def get_dataset_or_404(db, dataset_id):
    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id
    ).first()

    if not dataset:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    if not re.fullmatch(r"dataset_[a-f0-9]{32}", dataset.table_name):
        raise HTTPException(
            status_code=400,
            detail="Invalid dataset table reference."
        )

    return dataset


@router.post("/upload")
async def upload_dataset(file: UploadFile = File(...)):

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Please provide a filename."
        )

    filename = Path(file.filename).name
    extension = Path(filename).suffix.lower()

    if extension not in [".csv", ".xlsx"]:
        raise HTTPException(
            status_code=400,
            detail="Supported formats: CSV and XLSX."
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 25 MB limit."
        )

    df = read_dataset(filename, content)
    table_name = f"dataset_{uuid.uuid4().hex}"

    db = Session(engine)

    try:
        df.to_sql(
            name=table_name,
            con=engine,
            schema="public",
            if_exists="fail",
            index=False
        )

        dataset = Dataset(
            dataset_name=Path(filename).stem,
            original_filename=filename,
            table_name=table_name,
            file_type=extension.lstrip("."),
            row_count=len(df),
            column_count=len(df.columns)
        )

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        return {
            "status": "success",
            "message": "Dataset uploaded successfully.",
            "dataset": {
                "id": dataset.id,
                "dataset_name": dataset.dataset_name,
                "original_filename": dataset.original_filename,
                "table_name": dataset.table_name,
                "file_type": dataset.file_type,
                "row_count": dataset.row_count,
                "column_count": dataset.column_count,
                "columns": df.columns.tolist()
            }
        }

    except Exception as error:
        db.rollback()

        try:
            with engine.begin() as connection:
                connection.execute(
                    text(f'DROP TABLE IF EXISTS public."{table_name}"')
                )
        except Exception:
            pass

        raise HTTPException(
            status_code=500,
            detail="Dataset storage failed. Check backend logs."
        ) from error

    finally:
        db.close()
        await file.close()


@router.get("")
def list_datasets():

    db = Session(engine)

    try:
        datasets = db.query(Dataset).order_by(
            Dataset.uploaded_at.desc()
        ).all()

        return {
            "total_datasets": len(datasets),
            "datasets": [
                {
                    "id": item.id,
                    "dataset_name": item.dataset_name,
                    "original_filename": item.original_filename,
                    "file_type": item.file_type,
                    "row_count": item.row_count,
                    "column_count": item.column_count,
                    "uploaded_at": item.uploaded_at
                }
                for item in datasets
            ]
        }

    finally:
        db.close()


@router.get("/{dataset_id}")
def get_dataset(dataset_id: int):

    db = Session(engine)

    try:
        dataset = get_dataset_or_404(db, dataset_id)

        return {
            "id": dataset.id,
            "dataset_name": dataset.dataset_name,
            "original_filename": dataset.original_filename,
            "table_name": dataset.table_name,
            "file_type": dataset.file_type,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "uploaded_at": dataset.uploaded_at
        }

    finally:
        db.close()


@router.get("/{dataset_id}/preview")
def preview_dataset(dataset_id: int):

    db = Session(engine)

    try:
        dataset = get_dataset_or_404(db, dataset_id)

        query = text(
            f'SELECT * FROM public."{dataset.table_name}" LIMIT 10'
        )

        with engine.connect() as connection:
            result = connection.execute(query)

            rows = [
                dict(row._mapping)
                for row in result.fetchall()
            ]

        return {
            "dataset_id": dataset.id,
            "dataset_name": dataset.dataset_name,
            "columns": list(rows[0].keys()) if rows else [],
            "preview_rows": rows,
            "total_rows": dataset.row_count
        }

    finally:
        db.close()


@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: int):

    db = Session(engine)

    try:
        dataset = get_dataset_or_404(db, dataset_id)

        with engine.begin() as connection:
            connection.execute(
                text(
                    f'DROP TABLE public."{dataset.table_name}"'
                )
            )

        db.delete(dataset)
        db.commit()

        return {
            "status": "success",
            "message": "Dataset deleted successfully.",
            "dataset_id": dataset_id
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Dataset deletion failed."
        )

    finally:
        db.close()


@router.get("/{dataset_id}/profile")
def get_dataset_profile(dataset_id: int):
    """
    Generate a statistical profile of an uploaded PostgreSQL dataset.
    """

    db = Session(engine)

    try:
        dataset = get_dataset_or_404(db, dataset_id)

        query = text(
            f'SELECT * FROM public."{dataset.table_name}"'
        )

        with engine.connect() as connection:
            df = pd.read_sql_query(query, connection)

        profile = profile_dataframe(df)

        return {
            "status": "success",
            "dataset_id": dataset.id,
            "dataset_name": dataset.dataset_name,
            "original_filename": dataset.original_filename,
            "profile": profile
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Dataset profiling failed: {str(error)}"
        ) from error

    finally:
        db.close()


@router.get("/{dataset_id}/quality")
def get_dataset_quality(dataset_id: int):
    """
    Generate a data-quality report for an uploaded PostgreSQL dataset.
    """

    db = Session(engine)

    try:
        dataset = get_dataset_or_404(db, dataset_id)

        query = text(
            f'SELECT * FROM public."{dataset.table_name}"'
        )

        with engine.connect() as connection:
            df = pd.read_sql_query(query, connection)

        quality_report = analyze_data_quality(df)

        return {
            "status": "success",
            "dataset_id": dataset.id,
            "dataset_name": dataset.dataset_name,
            "original_filename": dataset.original_filename,
            "quality_report": quality_report
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Data quality analysis failed: {str(error)}"
        ) from error

    finally:
        db.close()
@router.post("/{dataset_id}/clean/preview")
def preview_dataset_cleaning(
    dataset_id: int,
    request: DatasetCleaningRequest,
):
    """
    Preview dataset cleaning without modifying the original dataset.
    """

    db = Session(engine)

    try:
        # 1. Retrieve dataset metadata.
        dataset = get_dataset_or_404(db, dataset_id)

        table_name = dataset.table_name
        dataset_name = dataset.dataset_name

        # 2. Load the original dataset from PostgreSQL.
        query = text(
            f'SELECT * FROM public."{table_name}"'
        )

        with engine.connect() as connection:
            df = pd.read_sql_query(query, connection)

        # 3. Apply cleaning operations.
        cleaned_df, report = clean_dataset(
            df=df,
            missing_strategy=request.missing_strategy,
            fill_value=request.fill_value,
            remove_duplicates=request.remove_duplicates,
            trim_whitespace=request.trim_whitespace,
        )

        # 4. Convert the first 10 cleaned rows into JSON-safe records.
        preview_json = cleaned_df.head(10).to_json(
            orient="records",
            date_format="iso",
        )

        preview_records = json.loads(preview_json)

        # 5. Return the cleaning preview.
        return {
            "status": "success",
            "message": "Dataset cleaning preview generated successfully.",
            "dataset_id": dataset_id,
            "dataset_name": dataset_name,
            "cleaning_options": request.model_dump(),
            "preview": {
                "total_rows": len(cleaned_df),
                "total_columns": len(cleaned_df.columns),
                "preview_rows": len(preview_records),
                "columns": cleaned_df.columns.tolist(),
                "records": preview_records,
            },
            "cleaning_report": report,
        }

    finally:
        db.close()


@router.post("/{dataset_id}/clean/save")
def save_cleaned_dataset(
    dataset_id: int,
    request: DatasetCleaningRequest,
):
    """
    Save cleaned data as a new dataset.
    The original dataset is never modified.
    """

    db = Session(engine)

    new_table_name = f"dataset_{uuid.uuid4().hex}"
    table_created = False

    try:
        # 1. Retrieve the original dataset.
        dataset = get_dataset_or_404(db, dataset_id)

        original_dataset_name = dataset.dataset_name
        original_filename = dataset.original_filename
        original_file_type = dataset.file_type

        # 2. Load original data from PostgreSQL.
        query = text(
            f'SELECT * FROM public."{dataset.table_name}"'
        )

        with engine.connect() as connection:
            df = pd.read_sql_query(query, connection)

        # 3. Apply cleaning operations.
        cleaned_df, report = clean_dataset(
            df=df,
            missing_strategy=request.missing_strategy,
            fill_value=request.fill_value,
            remove_duplicates=request.remove_duplicates,
            trim_whitespace=request.trim_whitespace,
        )

        # 4. Generate new dataset names.
        new_dataset_name = (
            f"{original_dataset_name[:245]}_cleaned"
        )

        original_path = Path(original_filename)

        new_filename = (
            f"{original_path.stem[:230]}_cleaned"
            f"{original_path.suffix}"
        )

        # 5. Save cleaned data into a new PostgreSQL table.
        cleaned_df.to_sql(
            name=new_table_name,
            con=engine,
            schema="public",
            if_exists="fail",
            index=False,
        )

        table_created = True

        # 6. Create new dataset metadata.
        new_dataset = Dataset(
            dataset_name=new_dataset_name,
            original_filename=new_filename,
            table_name=new_table_name,
            file_type=original_file_type,
            row_count=len(cleaned_df),
            column_count=len(cleaned_df.columns),
        )

        db.add(new_dataset)
        db.commit()
        db.refresh(new_dataset)

        # 7. Return the saved dataset information.
        return {
            "status": "success",
            "message": "Cleaned dataset saved successfully.",

            "original_dataset": {
                "dataset_id": dataset_id,
                "dataset_name": original_dataset_name,
            },

            "cleaned_dataset": {
                "dataset_id": new_dataset.id,
                "dataset_name": new_dataset.dataset_name,
                "original_filename": new_dataset.original_filename,
                "table_name": new_dataset.table_name,
                "file_type": new_dataset.file_type,
                "row_count": new_dataset.row_count,
                "column_count": new_dataset.column_count,
            },

            "cleaning_report": report,
        }

    except Exception as error:
        db.rollback()

        # Remove the newly created table if saving metadata fails.
        if table_created:
            try:
                with engine.begin() as connection:
                    connection.execute(
                        text(
                            f'DROP TABLE IF EXISTS public."{new_table_name}"'
                        )
                    )
            except Exception:
                pass

        raise HTTPException(
            status_code=500,
            detail=f"Saving cleaned dataset failed: {str(error)}",
        ) from error

    finally:
        db.close()
