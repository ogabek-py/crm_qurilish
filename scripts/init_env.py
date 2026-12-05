"""Run in the project root. Secrets are generated locally and never printed."""
from pathlib import Path
from secrets import token_hex

target = Path(".env")
template = Path(__file__).resolve().parents[1] / ".env.example"
content = template.read_text(encoding="utf-8")
content = content.replace("REPLACE_WITH_RANDOM_HEX", "{}")
content = content.format(*(token_hex(32) for _ in range(4)))
try:
    with target.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    target.chmod(0o600)
except FileExistsError:
    raise SystemExit(".env already exists; kept unchanged") from None
print("Created .env; existing databases are never modified by this script.")
