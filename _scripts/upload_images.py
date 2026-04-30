"""쿠팡 이미지 업로드 API 호출 — multipart/form-data."""
import json
import sys
from pathlib import Path
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

ASSETS_DIR = Path("/Users/a/adidas-resell/_workspace/assets/1010122770")
IMAGES = sorted(ASSETS_DIR.glob("*.png"))
print(f"Found {len(IMAGES)} images in {ASSETS_DIR}")

# 쿠팡 이미지 업로드 API 후보 경로
candidates = [
    "/v2/providers/marketplace_openapi/apis/api/v1/image/async-upload",
    "/v2/providers/openapi/apis/api/v1/image/async-upload",
    "/v2/providers/marketplace_openapi/apis/api/v1/images",
    "/v2/providers/seller_api/apis/api/v1/marketplace/images",
]

if not IMAGES:
    print("No images found. Abort.")
    sys.exit(1)

test_image = IMAGES[0]
print(f"\nTest upload: {test_image.name}")

for path in candidates:
    print(f"\n--- {path} ---")
    with open(test_image, "rb") as f:
        files = {"file": (test_image.name, f, "image/png")}
        r = client.post(path, files=files)
    print(f"Status: {r.status_code}")
    print(f"Body: {r.text[:400]}")
    if r.status_code == 200:
        print("SUCCESS!")
        break
