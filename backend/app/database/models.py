
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    BigInteger,
    func,
)

from sqlalchemy.orm import declarative_base

from app.database.connection import engine


Base = declarative_base()


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    dataset_name = Column(
        String(255),
        nullable=False,
    )

    original_filename = Column(
        String(255),
        nullable=False,
    )

    table_name = Column(
        String(255),
        unique=True,
        nullable=False,
    )

    file_type = Column(
        String(20),
        nullable=False,
    )

    row_count = Column(
        BigInteger,
        nullable=False,
        default=0,
    )

    column_count = Column(
        Integer,
        nullable=False,
        default=0,
    )

    uploaded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


def create_dataset_table():
    Base.metadata.create_all(bind=engine)
