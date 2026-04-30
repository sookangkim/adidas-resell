"""반품지/출고지 조회 — 정확한 v4 경로."""
import json
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")
V = client.vendor_id

# 반품지 v4
paths = [
    f"/v2/providers/openapi/apis/api/v4/vendors/{V}/returnShippingCenters",
    f"/v2/providers/marketplace_openapi/apis/api/v4/vendors/{V}/returnShippingCenters",
    f"/v2/providers/openapi/apis/api/v4/vendors/{V}/outboundShippingCenters",
    f"/v2/providers/marketplace_openapi/apis/api/v4/vendors/{V}/outboundShippingCenters",
]
for p in paths:
    r = client.get(p)
    label = "RETURN" if "return" in p else "OUTBOUND"
    prefix = "marketplace_openapi" if "marketplace" in p else "openapi"
    print(f"=== {label} ({prefix}) [{r.status_code}] ===")
    if r.status_code == 200:
        data = r.json().get("data", {})
        content = data.get("content", data) if isinstance(data, dict) else data
        if isinstance(content, list):
            for c in content[:5]:
                print(f"  name: {c.get('shippingPlaceName')}")
                print(f"  code: {c.get('outboundShippingPlaceCode') or c.get('returnCenterCode')}")
                addresses = c.get('placeAddresses', [])
                if addresses:
                    a = addresses[0]
                    print(f"  addr: {a.get('returnAddress') or a.get('address1', '')} {a.get('returnAddressDetail') or a.get('address2', '')}")
                    print(f"  zip:  {a.get('returnZipCode') or a.get('zipCode', '')}")
                print()
        else:
            print(json.dumps(content, ensure_ascii=False, indent=2)[:600])
    else:
        print(r.text[:300])
    print()
