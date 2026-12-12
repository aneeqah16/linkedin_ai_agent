
import os

import psycopg
from dotenv import load_dotenv

load_dotenv()

DB_URI = os.getenv("DB_URI")

if not DB_URI:
    raise RuntimeError("DB_URI is missing from your .env file.")


def initialize_publish_store():
    """Create the publishing records table if it doesn't exist."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS linkedin_publish_records (
                thread_id TEXT PRIMARY KEY,
                status TEXT NOT NULL
                    CHECK (status IN ('publishing', 'published', 'uncertain', 'failed')),
                post_id TEXT,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)

        # Older databases were created without the 'failed' status
        conn.execute("""
            ALTER TABLE linkedin_publish_records
            DROP CONSTRAINT IF EXISTS linkedin_publish_records_status_check
        """)
        conn.execute("""
            ALTER TABLE linkedin_publish_records
            ADD CONSTRAINT linkedin_publish_records_status_check
            CHECK (status IN ('publishing', 'published', 'uncertain', 'failed'))
        """)


def claim_publish_attempt(thread_id: str) -> bool:
    """Allow only the first publishing attempt for a workflow."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        result = conn.execute("""
            INSERT INTO linkedin_publish_records (thread_id, status)
            VALUES (%s, 'publishing')
            ON CONFLICT (thread_id) DO UPDATE
                SET status = 'publishing',
                    updated_at = NOW()
                WHERE linkedin_publish_records.status = 'failed'
            RETURNING thread_id
        """ , (thread_id,))

        return result.fetchone() is not None


def mark_published(thread_id: str, post_id: str):
    """Record successful LinkedIn publishing."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            UPDATE linkedin_publish_records
            SET status = 'published',
                post_id = %s,
                updated_at = NOW()
            WHERE thread_id = %s
        """, (post_id, thread_id))


def mark_uncertain(thread_id: str):
    """Prevent automatic retries when publishing outcome is unknown."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            UPDATE linkedin_publish_records
            SET status = 'uncertain',
                updated_at = NOW()
            WHERE thread_id = %s
        """, (thread_id,))


def mark_failed(thread_id: str):
    """Record that LinkedIn clearly refused the post, so nothing was published."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            UPDATE linkedin_publish_records
            SET status = 'failed',
                updated_at = NOW()
            WHERE thread_id = %s
        """, (thread_id,))
