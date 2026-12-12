
import os

import psycopg
from dotenv import load_dotenv
from cryptography.fernet import Fernet

load_dotenv()

DB_URI = os.getenv("DB_URI")
ENCRYPTION_KEY = os.getenv("LINKEDIN_TOKEN_ENCRYPTION_KEY")

if not DB_URI:
    raise RuntimeError("DB_URI is missing from your .env file.")

if not ENCRYPTION_KEY:
    raise RuntimeError(
        "LINKEDIN_TOKEN_ENCRYPTION_KEY is missing from your .env file."
    )

fernet = Fernet(ENCRYPTION_KEY.encode())


def initialize_auth_store():
    """Create the table used to store LinkedIn authentication."""

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS linkedin_auth (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                encrypted_access_token TEXT NOT NULL,
                member_id TEXT,
                expires_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)


def save_linkedin_auth(
    access_token: str,
    member_id: str | None,
    expires_at
):
    """Encrypt and persist the LinkedIn access token."""

    encrypted_token = fernet.encrypt(
        access_token.encode()
    ).decode()

    with psycopg.connect(DB_URI, autocommit=True) as conn:
        conn.execute("""
            INSERT INTO linkedin_auth (
                id,
                encrypted_access_token,
                member_id,
                expires_at,
                updated_at
            )
            VALUES (1, %s, %s, %s, NOW())
            ON CONFLICT (id)
            DO UPDATE SET
                encrypted_access_token = EXCLUDED.encrypted_access_token,
                member_id = EXCLUDED.member_id,
                expires_at = EXCLUDED.expires_at,
                updated_at = NOW()
        """, (encrypted_token, member_id, expires_at))


def get_linkedin_auth():
    """Retrieve and decrypt the stored LinkedIn authentication."""

    with psycopg.connect(DB_URI) as conn:
        result = conn.execute("""
            SELECT encrypted_access_token, member_id, expires_at
            FROM linkedin_auth
            WHERE id = 1
        """)

        record = result.fetchone()

    if not record:
        return None

    encrypted_token, member_id, expires_at = record

    access_token = fernet.decrypt(
        encrypted_token.encode()
    ).decode()

    return {
        "access_token": access_token,
        "member_id": member_id,
        "expires_at": expires_at
    }
