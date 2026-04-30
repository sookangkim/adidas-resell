"""쿠팡 상품 등록 v2 — 사이즈 옵션 + 다중 이미지 지원.

사용법:
    python3 register_product_v2.py <prdtNo> <상품명> <색상> <성별> [카테고리코드]

예시:
    python3 register_product_v2.py 1010096465 "[아디다스] 블랙 화이트 남성용 편하고 푹신한 패션 운동화" 블랙 남성
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coupang_api import CoupangClient
from extract_product_data import extract_product_data

# 인자 파싱
prdt_no = sys.argv[1]
title = sys.argv[2]
color = sys.argv[3]
gender = sys.argv[4]
cat_code = int(sys.argv[5]) if len(sys.argv) > 5 else (67983 if gender == "남성" else 67959 if gender == "여성" else 70228)

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

# ABC마트에서 데이터 추출
print(f"[1/3] ABC마트 데이터 추출 중... ({prdt_no})")
data = extract_product_data(prdt_no)

if "error" in data:
    print(f"ERROR: {data['error']}")
    sys.exit(1)

sizes = data["sizes"]
gallery = data["gallery"]
detail_images = [img for img in data.get("detail_images", []) if "no_image" not in img]
price = data["price"]
cprice = data["coupang_price"]

print(f"  사이즈: {sizes} ({len(sizes)}개)")
print(f"  갤러리: {len(gallery)}장")
print(f"  상세이미지: {len(detail_images)}장")
print(f"  가격: ₩{price:,} → ₩{cprice:,}")

if not sizes or not gallery or cprice == 0:
    print("ERROR: 필수 데이터 부족 (sizes, gallery, price)")
    sys.exit(1)

# 갤러리 이미지 구조 (REPRESENTATION 1장 + DETAIL N장)
def build_images(gallery_list):
    images = []
    for i, img in enumerate(gallery_list):
        images.append({
            "imageOrder": 0 if i == 0 else i,
            "imageType": "REPRESENTATION" if i == 0 else "DETAIL",
            "vendorPath": img["src"]
        })
    return images

# 상세설명 contents 구조 (IMAGE_NO_SPACE)
def build_contents(gallery_list, detail_list):
    contents = []
    # 갤러리 이미지를 상세설명에도 사용
    for img in gallery_list:
        contents.append({
            "contentsType": "IMAGE_NO_SPACE",
            "contentDetails": [{"content": img["src"], "detailType": "IMAGE"}]
        })
    # 추가 상세 이미지
    for img_url in detail_list:
        if img_url not in [g["src"] for g in gallery_list]:
            contents.append({
                "contentsType": "IMAGE_NO_SPACE",
                "contentDetails": [{"content": img_url, "detailType": "IMAGE"}]
            })
    return contents[:10]  # 최대 10개

# 사이즈별 item 생성
print(f"\n[2/3] 페이로드 조립 중... ({len(sizes)}개 사이즈 × {len(gallery)}장 이미지)")
items = []
images = build_images(gallery)
contents = build_contents(gallery, detail_images)

for size in sizes:
    items.append({
        "itemName": f"{title} {size}",
        "originalPrice": cprice,
        "salePrice": cprice,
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
        "externalVendorSku": f"{prdt_no}-{size}",
        "barcode": "",
        "modelNo": "",
        "extraProperties": {},
        "certifications": [{"certificationType": "NOT_REQUIRED", "certificationCode": ""}],
        "searchTags": ["아디다스", f"{gender}운동화", f"{color}운동화", "편한신발"],
        "images": images,
        "notices": [
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제품의 주소재(운동화인 경우에는 겉감,안감을 구분하여 표시)", "content": "상세페이지 참조"},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "색상", "content": color},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "치수", "content": size},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조자(수입자)", "content": "아디다스"},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조국", "content": "상세페이지 참조"},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "취급시 주의사항", "content": "상세페이지 참조"},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "품질보증기준", "content": "공정거래위원회 고시 소비자분쟁해결기준에 의거 보상"},
            {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "A/S 책임자와 전화번호", "content": "채지원 / 010-2395-2029"},
        ],
        "attributes": [
            {"attributeTypeName": "색상", "attributeValueName": color},
            {"attributeTypeName": "신발사이즈", "attributeValueName": size},
        ],
        "contents": contents,
        "offerCondition": "NEW",
        "offerDescription": ""
    })

payload = {
    "displayCategoryCode": cat_code,
    "sellerProductName": title,
    "vendorId": client.vendor_id,
    "saleStartedAt": "2026-04-13T00:00:00",
    "saleEndedAt": "2099-01-01T23:59:59",
    "displayProductName": title,
    "brand": "아디다스",
    "generalProductName": title,
    "productGroup": "운동화",
    "deliveryMethod": "SEQUENCIAL",
    "deliveryCompanyCode": "HYUNDAI",
    "deliveryChargeType": "FREE",
    "deliveryCharge": 0,
    "freeShipOverAmount": 0,
    "deliveryChargeOnReturn": 5000,
    "remoteAreaDeliverable": "N",
    "unionDeliveryType": "NOT_UNION_DELIVERY",
    "returnCenterCode": "1002287778",
    "returnChargeName": "채지원",
    "companyContactNumber": "010-2395-2029",
    "returnZipCode": "12152",
    "returnAddress": "경기도 남양주시 호평로 118",
    "returnAddressDetail": "2203동 601호",
    "returnCharge": 5000,
    "outboundShippingPlaceCode": "23135375",
    "vendorUserId": "cbjilike",
    "requested": True,
    "items": items,
    "requiredDocuments": [],
    "extraInfoMessage": "",
    "manufacture": "아디다스"
}

# 등록
print(f"\n[3/3] 쿠팡 API 등록 중...")
path = "/v2/providers/seller_api/apis/api/v1/marketplace/seller-products"
r = client.post(path, json_body=payload)
resp = r.json()

if resp.get("code") == "SUCCESS":
    sid = resp.get("data")
    print(f"\n✅ 등록 성공!")
    print(f"  sellerProductId: {sid}")
    print(f"  상품명: {title}")
    print(f"  사이즈: {len(sizes)}개 옵션 ({sizes[0]}~{sizes[-1]})")
    print(f"  이미지: 갤러리 {len(gallery)}장 + 상세 {len(detail_images)}장")
    print(f"  가격: ₩{cprice:,}")
    print(f"  ABC마트: https://abcmart.a-rt.com/product?prdtNo={prdt_no}")
else:
    print(f"\n❌ 등록 실패")
    print(f"  {resp.get('message', '')[:300]}")
