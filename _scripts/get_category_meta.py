"""카테고리 필수 메타데이터 조회 (옵션/속성/고시정보 템플릿)."""
import json
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")
CATEGORY_CODE = 67983

# 1. 카테고리 상세
path1 = f"/v2/providers/seller_api/apis/api/v1/marketplace/meta/display-categories/{CATEGORY_CODE}"
r1 = client.get(path1)
print(f"=== Category Info [{r1.status_code}] ===")
if r1.status_code == 200:
    print(json.dumps(r1.json(), ensure_ascii=False, indent=2)[:800])
print()

# 2. 카테고리 관련 메타 (옵션/속성/고시정보)
path2 = f"/v2/providers/seller_api/apis/api/v1/marketplace/meta/category-related-metas/display-category-codes/{CATEGORY_CODE}"
r2 = client.get(path2)
print(f"=== Category Meta [{r2.status_code}] ===")
if r2.status_code == 200:
    data = r2.json()
    d = data.get("data", {})
    print(f"attributes (옵션): {len(d.get('attributes', []))}개")
    for a in d.get("attributes", [])[:5]:
        print(f"  - {a}")
    print(f"notices (고시정보): {len(d.get('noticeCategories', []))}개")
    for n in d.get("noticeCategories", [])[:3]:
        print(f"  - {n.get('noticeCategoryName')}")
    print(f"requiredDocumentNames: {d.get('requiredDocumentNames', [])}")
    print(f"certifications: {d.get('certifications', [])}")
else:
    print(r2.text[:500])
