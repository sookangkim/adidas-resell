"""쿠팡 Open API — 상품 등록 (draft) 테스트.

첫 시도: 최소 필수 필드로 POST → 에러로 부족한 필드 역추적.
"""
import json
import sys
from datetime import datetime
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

# 확보된 값들
CATEGORY_CODE = 67983  # 남성패션운동화
BRAND = "아디다스"
PRODUCT_NAME = "아디다스 블랙 발이 편한 남성 운동화"
SALE_PRICE = 102700
RETURN_CENTER_CODE = "1002287778"
RETURN_ADDRESS = "경기도 남양주시 호평로 118"
RETURN_ADDRESS_DETAIL = "2203동 601호"
RETURN_ZIP = "12152"
MAIN_IMAGE_URL = "https://image.a-rt.com/art/product/2026/02/25127_1771482682889.jpg"
EXTERNAL_SKU = "1010122770"
STYLE_CODE = "KH8658"

# 판매 시작/종료 시각
now = datetime.now()
sale_start = now.strftime("%Y-%m-%dT00:00:00")
sale_end = "2099-01-01T23:59:59"

payload = {
    "displayCategoryCode": CATEGORY_CODE,
    "sellerProductName": PRODUCT_NAME,
    "vendorId": client.vendor_id,
    "saleStartedAt": sale_start,
    "saleEndedAt": sale_end,
    "displayProductName": PRODUCT_NAME,
    "brand": BRAND,
    "generalProductName": PRODUCT_NAME,
    "productGroup": "운동화",
    "deliveryMethod": "SEQUENCIAL",
    "deliveryCompanyCode": "HYUNDAI",
    "deliveryChargeType": "FREE",
    "deliveryCharge": 0,
    "freeShipOverAmount": 0,
    "deliveryChargeOnReturn": 5000,
    "remoteAreaDeliverable": "N",
    "unionDeliveryType": "NOT_UNION_DELIVERY",
    "returnCenterCode": RETURN_CENTER_CODE,
    "returnChargeName": "채지원",
    "companyContactNumber": "010-2395-2029",
    "returnZipCode": RETURN_ZIP,
    "returnAddress": RETURN_ADDRESS,
    "returnAddressDetail": RETURN_ADDRESS_DETAIL,
    "returnCharge": 5000,
    "outboundShippingPlaceCode": "23135375",  # 기존 상품에서 추출
    "vendorUserId": "cbjilike",
    "requested": True,  # 판매요청 (승인 요청)
    "items": [
        {
            "itemName": f"{PRODUCT_NAME} 250",
            "originalPrice": SALE_PRICE,
            "salePrice": SALE_PRICE,
            "maximumBuyCount": 999,
            "maximumBuyForPerson": 0,
            "outboundShippingTimeDay": 1,
            "maximumBuyForPersonPeriod": 1,
            "unitCount": 1,
            "adultOnly": "EVERYONE",
            "taxType": "TAX",
            "parallelImported": "NOT_PARALLEL_IMPORTED",
            "overseasPurchased": "NOT_OVERSEAS_PURCHASED",
            "pccNeeded": False,
            "externalVendorSku": EXTERNAL_SKU,
            "barcode": "",
            "modelNo": STYLE_CODE,
            "extraProperties": {},
            "certifications": [
                {"certificationType": "NOT_REQUIRED", "certificationCode": ""}
            ],
            "searchTags": ["아디다스", "남성운동화", "블랙운동화", "편한운동화"],
            "images": [
                {
                    "imageOrder": 0,
                    "imageType": "REPRESENTATION",
                    "vendorPath": MAIN_IMAGE_URL
                },
                {
                    "imageOrder": 1,
                    "imageType": "DETAIL",
                    "vendorPath": MAIN_IMAGE_URL
                }
            ],
            "notices": [
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제품의 주소재(운동화인 경우에는 겉감,안감을 구분하여 표시)", "content": "상세페이지 참조"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "색상", "content": "블랙"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "치수", "content": "250"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조자(수입자)", "content": "아디다스"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조국", "content": "상세페이지 참조"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "취급시 주의사항", "content": "상세페이지 참조"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "품질보증기준", "content": "공정거래위원회 고시 소비자분쟁해결기준에 의거 보상"},
                {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "A/S 책임자와 전화번호", "content": "채지원 / 010-0000-0000"},
            ],
            "attributes": [
                {"attributeTypeName": "색상", "attributeValueName": "블랙"},
                {"attributeTypeName": "신발사이즈", "attributeValueName": "250"},
            ],
            "contents": [
                {
                    "contentsType": "IMAGE",
                    "contentDetails": [
                        {"content": MAIN_IMAGE_URL, "detailType": "IMAGE"}
                    ]
                }
            ],
            "offerCondition": "NEW",
            "offerDescription": ""
        }
    ],
    "requiredDocuments": [],
    "extraInfoMessage": "",
    "manufacture": "아디다스"
}

# 페이로드 저장
with open("/Users/a/adidas-resell/_workspace/03_payload.json", "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=2)

print("=== Payload Summary ===")
print(f"  Category: {CATEGORY_CODE}")
print(f"  Name: {PRODUCT_NAME}")
print(f"  Brand: {BRAND}")
print(f"  Price: {SALE_PRICE}")
print(f"  Return center: {RETURN_CENTER_CODE}")
print(f"  Images: 1 URL (main + detail use same)")
print(f"  Notices: {len(payload['items'][0]['notices'])}")
print(f"  requested: {payload['requested']} (draft)")
print()

print("=== Submitting to Coupang API ===")
path = "/v2/providers/seller_api/apis/api/v1/marketplace/seller-products"
r = client.post(path, json_body=payload)
print(f"Status: {r.status_code}")
print(f"Response:")
try:
    resp_data = r.json()
    print(json.dumps(resp_data, ensure_ascii=False, indent=2))
except Exception:
    print(r.text)
