
from app.database.models import create_dataset_table


def initialize_database():
    create_dataset_table()
    print("Database tables created successfully!")


if __name__ == "__main__":
    initialize_database()
