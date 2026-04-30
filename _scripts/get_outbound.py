"""출고지 조회 - 여러 경로 시도."""
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")
V = client.vendor_id

candidates = [
    f"/v2/providers/marketplace_openapi/apis/api/v4/vendors/{V}/shipping-places",
    f"/v2/providers/openapi/apis/api/v4/vendors/{V}/shipping-places",
    f"/v2/providers/marketplace_openapi/apis/api/v1/vendor/shipping-places",
    f"/v2/providers/openapi/apis/api/v1/outboundShippingCenters?vendorId={V}&pageNum=1&pageSize=10",
    f"/v2/providers/openapi/apis/api/v4/vendors/{V}/exchangeShippingCenters",
    f"/v2/providers/marketplace_openapi/apis/api/v4/vendors/{V}/exchangeShippingCenters",
]

for p in candidates:
    r = client.get(p)
    print(f"[{r.status_code}] {p[:70]}")
    if r.status_code == 200:
        print(f"  SUCCESS: {r.text[:400]}")
        break
    else:
        print(f"  {r.text[:150]}")
