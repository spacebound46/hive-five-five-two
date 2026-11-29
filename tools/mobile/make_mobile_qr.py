"""Render a QR code for a mobile-accessible HTTPS share URL.

Install once if needed: py -m pip install qrcode[pil]
Usage: py make_mobile_qr.py https://example.invalid/share --output hive_mobile_qr.png
"""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("url", help="OneDrive, Google Drive, S3 presigned, or other mobile-accessible HTTPS URL")
parser.add_argument("--output", default="hive_mobile_qr.png")
args = parser.parse_args()

try:
    import qrcode
except ImportError as exc:
    raise SystemExit("Install the QR dependency once with: py -m pip install qrcode[pil]") from exc

image = qrcode.make(args.url)
image.save(args.output)
print(f"Wrote {Path(args.output).resolve()}")
