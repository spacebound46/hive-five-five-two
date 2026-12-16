"""Paper-only scan of the engine and the dashboard source."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCAN_ROOTS = (
    ROOT / "hive",
    ROOT / "dashboard" / "src",
    ROOT / "signal_generator.py",
    ROOT / "example_signals.py",
    ROOT / "tests",
)
NEEDLES = (
    "api.alpaca.markets",
    "APCA_API_KEY_ID",
    "APCA_API_SECRET_KEY",
)


def test_source_does_not_reference_live_broker_routes():
    offenders = []
    for root in SCAN_ROOTS:
        paths = [root] if root.is_file() else root.rglob("*")
        for path in paths:
            if not path.is_file():
                continue
            if path.name == "test_safety.py":
                continue
            if path.suffix.lower() not in {".py", ".ts", ".tsx", ".md", ".ps1", ".sh"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for needle in NEEDLES:
                if needle in text:
                    offenders.append(f"{path.relative_to(ROOT)} contains {needle}")
    assert offenders == []
