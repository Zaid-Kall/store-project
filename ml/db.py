import os


def get_connection():
    import psycopg2  # imported here so the ML code can be tested without a database

    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=5432,
        dbname="store",
        user="admin",
        password="admin123",
    )
