
import uuid
import psycopg

from linkedin_ai_agent.publishing_store import (
    DB_URI,
    initialize_publish_store,
    claim_publish_attempt,
    mark_published,
)


def test_publishing_store_prevents_duplicates():

    initialize_publish_store()

    # Generate a unique ID for this test
    thread_id = f"test-{uuid.uuid4().hex}"

    try:
        # First attempt should be allowed
        first_attempt = claim_publish_attempt(thread_id)
        assert first_attempt is True

        # Second attempt should be rejected
        second_attempt = claim_publish_attempt(thread_id)
        assert second_attempt is False

        # Mark the first attempt as successfully published
        mark_published(thread_id, "mock-post-123")

        # Verify the database record
        with psycopg.connect(DB_URI) as conn:
            record = conn.execute(
                """
                SELECT status, post_id
                FROM linkedin_publish_records
                WHERE thread_id = %s
                """,
                (thread_id,)
            ).fetchone()

        assert record is not None
        assert record[0] == "published"
        assert record[1] == "mock-post-123"

    finally:
        # Clean up the test record
        with psycopg.connect(DB_URI) as conn:
            conn.execute(
                "DELETE FROM linkedin_publish_records WHERE thread_id = %s",
                (thread_id,)
            )


def test_uncertain_attempt_cannot_be_retried():

    initialize_publish_store()

    thread_id = f"test-{uuid.uuid4().hex}"

    try:
        # Start the first publishing attempt
        assert claim_publish_attempt(thread_id) is True

        # Simulate an uncertain publishing outcome
        from linkedin_ai_agent.publishing_store import mark_uncertain

        mark_uncertain(thread_id)

        # Verify the database status
        with psycopg.connect(DB_URI) as conn:
            record = conn.execute(
                """
                SELECT status
                FROM linkedin_publish_records
                WHERE thread_id = %s
                """,
                (thread_id,)
            ).fetchone()

        assert record is not None
        assert record[0] == "uncertain"

        # An uncertain attempt must not be retried automatically
        assert claim_publish_attempt(thread_id) is False

    finally:
        with psycopg.connect(DB_URI) as conn:
            conn.execute(
                "DELETE FROM linkedin_publish_records WHERE thread_id = %s",
                (thread_id,)
            )


def test_failed_attempt_can_be_claimed_again():
    from linkedin_ai_agent.publishing_store import mark_failed

    initialize_publish_store()

    thread_id = f"test-{uuid.uuid4().hex}"

    try:
        assert claim_publish_attempt(thread_id) is True

        # LinkedIn clearly refused the post, so nothing was published
        mark_failed(thread_id)

        with psycopg.connect(DB_URI) as conn:
            record = conn.execute(
                """
                SELECT status
                FROM linkedin_publish_records
                WHERE thread_id = %s
                """,
                (thread_id,)
            ).fetchone()

        assert record is not None
        assert record[0] == "failed"

        # A definite failure may be claimed again, but only once at a time
        assert claim_publish_attempt(thread_id) is True
        assert claim_publish_attempt(thread_id) is False

    finally:
        with psycopg.connect(DB_URI) as conn:
            conn.execute(
                "DELETE FROM linkedin_publish_records WHERE thread_id = %s",
                (thread_id,)
            )