import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def env_names_used_in_code():
    names = set()
    files = [ROOT / "api.py", *(ROOT / "src").rglob("*.py")]

    for file in files:
        text = file.read_text()
        names |= set(re.findall(r'os\.getenv\(\s*"([A-Z0-9_]+)"', text))

    return names


def env_names_in_example():
    lines = (ROOT / ".env.example").read_text().splitlines()

    return {
        line.split("=")[0].strip()
        for line in lines
        if "=" in line and not line.lstrip().startswith("#")
    }


def test_env_example_lists_every_variable_the_code_reads():
    missing = env_names_used_in_code() - env_names_in_example()

    assert not missing, f"Add these to .env.example: {sorted(missing)}"