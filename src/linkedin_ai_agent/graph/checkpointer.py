
import os
import psycopg

from dotenv import load_dotenv
from psycopg.rows import dict_row
from langgraph.checkpoint.postgres import PostgresSaver

load_dotenv()

DB_URI = os.getenv("DB_URI")

if not DB_URI:
    raise RuntimeError("DB_URI is missing from your .env file.")


def create_checkpointer():
    conn = psycopg.connect(
        DB_URI,
        autocommit=True,
        row_factory=dict_row
    )

    checkpointer = PostgresSaver(conn)
    checkpointer.setup()

    return conn, checkpointer
