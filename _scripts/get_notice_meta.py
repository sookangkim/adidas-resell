"""고시정보 템플릿 + 반품지/출고지 조회."""
import json
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

# 1. 고시정보 템플릿
print("=== 고시정보 템플릿 ===")
path1 = "/v2/providers/seller_api/apis/api/v1/marketplace/meta/product-notices"
r1 = client.get(path1)
print(f"Status: {r1.status_code}")
if r1.status_code == 200:
    data = r1.json().get("data", [])
    # "구두/신발" 찾기
    for cat in data:
        if "구두" in str(cat) or "신발" in str(cat):
            print(json.dumps(cat, ensure_ascii=False, indent=2))
            break

# 2. 반품지 조회
print("\n=== 반품지 (Return Centers) ===")
path2 = f"/v2/providers/openapi/apis/api/v1/return/shipping-centers?vendorId={client.vendor_id}"
r2 = client.get(path2)
print(f"Status: {r2.status_code}")
if r2.status_code == 200:
    data = r2.json()
    d = data.get("data", data)
    if isinstance(d, list):
        for c in d[:3]:
            print(f"  - {c.get('shippingPlaceName')}: code={c.get('returnCenterCode')}, "
                  f"address={c.get('placeAddresses', [{}])[0].get('returnAddress', 'N/A')}")
    else:
        print(json.dumps(d, ensure_ascii=False, indent=2)[:500])
else:
    print(r2.text[:300])

# 3. 출고지 조회
print("\n=== 출고지 (Outbound Centers) ===")
path3 = f"/v2/providers/openapi/apis/api/v1/outboundShippingCenters"
r3 = client.get(path3)
print(f"Status: {r3.status_code}")
if r3.status_code == 200:
    data = r3.json()
    d = data.get("data", data)
    if isinstance(d, list):
        for c in d[:3]:
            print(f"  - {c.get('shippingPlaceName')}: code={c.get('outboundShippingPlaceCode')}")
    else:
        print(json.dumps(d, ensure_ascii=False, indent=2)[:500])
else:
    print(r3.text[:300])
