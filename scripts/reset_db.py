"""
Script to drop all tables and reset the database schema.
"""
from db.database import Base, sync_engine


def reset_db():
    print("Dropping all tables in kisan_db...")
    Base.metadata.drop_all(bind=sync_engine)
    print("Database reset complete.")


if __name__ == "__main__":
    reset_db()
