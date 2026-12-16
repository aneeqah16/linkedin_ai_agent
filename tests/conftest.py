import pytest


@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    """Retries wait a few seconds in real use; tests should not."""
    monkeypatch.setattr("time.sleep", lambda seconds: None)