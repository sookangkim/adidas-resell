"""카테고리 67983의 notice 카테고리 세부 이름 조회."""
import json
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

path = "/v2/providers/seller_api/apis/api/v1/marketplace/meta/category-related-metas/display-category-codes/67983"
r = client.get(path)
data = r.json().get("data", {})

print("=== Notice Categories ===")
for nc in data.get("noticeCategories", []):
    print(f"\n카테고리명: {nc.get('noticeCategoryName')}")
    for detail in nc.get("noticeCategoryDetailNames", []):
        required = detail.get("required", "")
        name = detail.get("noticeCategoryDetailName", "")
        print(f"  - {name} (required={required})")
