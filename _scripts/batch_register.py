"""ABC마트 아디다스 상품 다수 크롤링 → 쿠팡 일괄 등록."""
import json
import re
import sys
import time
from pathlib import Path

import requests as req

sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/146.0.0.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

# 아디다스 색상코드 → 한글 매핑
COLOR_MAP = {
    "CBLACK": "블랙", "CARBON": "블랙", "BLACK": "블랙",
    "CWHITE": "화이트", "FTWWHT": "화이트", "OWHITE": "화이트", "WHITE": "화이트",
    "GREFIV": "그레이", "GREFOU": "그레이", "GREONE": "그레이", "GRESIX": "그레이",
    "GRETWO": "그레이", "MGSOGR": "그레이", "SILVMT": "그레이", "GREY": "그레이",
    "CONAVY": "네이비", "LEGINK": "네이비", "DKBLUE": "네이비", "NAVY": "네이비",
    "ROYBLU": "블루", "BLUE": "블루", "SEBLBU": "블루", "LUCBLU": "블루",
    "BEIGE": "베이지", "WONBEI": "베이지", "CREWHT": "베이지", "MAGBEI": "베이지",
    "BROWN": "브라운", "PREBRO": "브라운", "CBROWN": "브라운",
    "SCARLE": "레드", "POWRED": "레드", "BETSCA": "레드", "VIVRED": "레드", "RED": "레드",
    "PINK": "핑크", "CLPINK": "핑크", "PNKFUS": "핑크", "TRUPNK": "핑크",
    "CGREEN": "그린", "COLGRN": "그린", "GREEN": "그린",
    "CORYEL": "옐로우", "YELLOW": "옐로우", "SHOYEL": "옐로우", "GOLDMT": "옐로우",
    "PURPLE": "퍼플", "GLOPRP": "퍼플",
    "CORANG": "오렌지", "ORANGE": "오렌지",
}

GENDER_MAP = {"공용": "남성", "남성": "남성", "여성": "여성", "키즈": "아동"}

# ── Step 1: ABC마트 검색 결과 크롤링 ──
print("=== Step 1: ABC마트 아디다스 검색 크롤링 ===")
search_url = (
    "https://abcmart.a-rt.com/display/search-word/result?"
    "channel=10001&searchWord=아디다스&smartSearchCheck=false"
    "&page=1&perPage=40&pageColumn=3&sort=point"
    "&tabGubun=total&searchPageGubun=product"
)
r = req.get(search_url, headers=HEADERS, timeout=15)
html = r.text

# 상품 카드 파싱: 텍스트 "아디다스 {성별} {모델명} {가격}" + prdtNo
card_pattern = re.compile(
    r'아디다스\s+(공용|남성|여성|키즈)\s+(.+?)\s+'
    r'(?:[\d,]+원\s+)?'  # 정가 (할인 시)
    r'([\d,]+)\s+원'     # 판매가
)
prdt_pattern = re.compile(r'prdtNo=(\d+)')

# HTML에서 상품 블록 추출 (listitem 단위)
blocks = re.split(r'prdtNo=', html)
products = []
seen_ids = set()

for block in blocks[1:]:  # 첫 블록은 prdtNo 앞 내용
    prdt_match = re.match(r'(\d+)', block)
    if not prdt_match:
        continue
    prdt_no = prdt_match.group(1)
    if prdt_no in seen_ids:
        continue

    # 같은 블록 근처에서 텍스트 패턴 찾기
    text_match = card_pattern.search(block[:500])
    if not text_match:
        continue

    gender_raw = text_match.group(1)
    model = text_match.group(2).strip()
    price_str = text_match.group(3).replace(",", "")
    price = int(price_str)

    # 신발만 (의류/잡화 제외) — "신발" img가 있는지 확인
    if "신발" not in block[:200] and "슈즈" not in model.lower():
        continue

    seen_ids.add(prdt_no)
    products.append({
        "prdtNo": prdt_no,
        "model": model,
        "gender_raw": gender_raw,
        "gender": GENDER_MAP.get(gender_raw, "남성"),
        "price": price,
        "coupang_price": round(price * 1.3 / 100) * 100,
    })

# 이미 등록한 1010122770 제외
products = [p for p in products if p["prdtNo"] != "1010122770"]
print(f"발견: {len(products)}개 (기등록 1건 제외)")
for p in products[:10]:
    print(f"  {p['prdtNo']} | {p['gender_raw']} | {p['model'][:25]} | ₩{p['price']:,} → ₩{p['coupang_price']:,}")

# ── Step 2: 상세페이지에서 색상코드 추출 (상위 5개) ──
print(f"\n=== Step 2: 상세페이지 색상코드 추출 (상위 5개) ===")
targets = products[:5]

for p in targets:
    url = f"https://abcmart.a-rt.com/product?prdtNo={p['prdtNo']}"
    try:
        r2 = req.get(url, headers=HEADERS, timeout=15)
        # 색상코드 추출
        color_match = re.search(r'색상코드\s*:\s*([A-Z0-9/]+)', r2.text)
        if color_match:
            color_code = color_match.group(1)
            main_code = color_code.split("/")[0]
            p["color_code"] = color_code
            p["color"] = COLOR_MAP.get(main_code, "블랙")
        else:
            p["color_code"] = "UNKNOWN"
            p["color"] = "블랙"  # 기본값

        # 이미지 URL 추출
        img_match = re.search(r'(https://image\.a-rt\.com/art/product/[^"\'\s]+\.jpg)', r2.text)
        p["image_url"] = img_match.group(1) if img_match else ""

        # 상품명 생성
        p["title"] = f"아디다스 {p['color']} 발이 편한 {p['gender']} 운동화"

        print(f"  {p['prdtNo']} | {p['color_code'][:20]} → {p['color']} | {p['title']}")
        time.sleep(0.5)  # rate limiting
    except Exception as e:
        print(f"  {p['prdtNo']} | ERROR: {e}")
        p["color"] = "블랙"
        p["title"] = f"아디다스 블랙 발이 편한 {p['gender']} 운동화"
        p["image_url"] = ""

# ── Step 3: 쿠팡 API 일괄 등록 ──
print(f"\n=== Step 3: 쿠팡 API 일괄 등록 ({len(targets)}건) ===")

results = []
for p in targets:
    if not p.get("image_url"):
        print(f"  SKIP {p['prdtNo']} — 이미지 없음")
        continue

    payload = {
        "displayCategoryCode": 67983,
        "sellerProductName": p["title"],
        "vendorId": client.vendor_id,
        "saleStartedAt": "2026-04-13T00:00:00",
        "saleEndedAt": "2099-01-01T23:59:59",
        "displayProductName": p["title"],
        "brand": "아디다스",
        "generalProductName": p["title"],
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
        "items": [
            {
                "itemName": f"{p['title']} 250",
                "originalPrice": p["coupang_price"],
                "salePrice": p["coupang_price"],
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
                "externalVendorSku": p["prdtNo"],
                "barcode": "",
                "modelNo": "",
                "extraProperties": {},
                "certifications": [
                    {"certificationType": "NOT_REQUIRED", "certificationCode": ""}
                ],
                "searchTags": ["아디다스", f"{p['gender']}운동화", f"{p['color']}운동화", "편한운동화"],
                "images": [
                    {"imageOrder": 0, "imageType": "REPRESENTATION", "vendorPath": p["image_url"]},
                    {"imageOrder": 1, "imageType": "DETAIL", "vendorPath": p["image_url"]},
                ],
                "notices": [
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제품의 주소재(운동화인 경우에는 겉감,안감을 구분하여 표시)", "content": "상세페이지 참조"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "색상", "content": p["color"]},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "치수", "content": "250"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조자(수입자)", "content": "아디다스"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "제조국", "content": "상세페이지 참조"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "취급시 주의사항", "content": "상세페이지 참조"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "품질보증기준", "content": "공정거래위원회 고시 소비자분쟁해결기준에 의거 보상"},
                    {"noticeCategoryName": "구두/신발", "noticeCategoryDetailName": "A/S 책임자와 전화번호", "content": "채지원 / 010-2395-2029"},
                ],
                "attributes": [
                    {"attributeTypeName": "색상", "attributeValueName": p["color"]},
                    {"attributeTypeName": "신발사이즈", "attributeValueName": "250"},
                ],
                "contents": [
                    {
                        "contentsType": "IMAGE",
                        "contentDetails": [
                            {"content": p["image_url"], "detailType": "IMAGE"}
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

    path = "/v2/providers/seller_api/apis/api/v1/marketplace/seller-products"
    r3 = client.post(path, json_body=payload)
    resp = r3.json()

    if resp.get("code") == "SUCCESS":
        seller_id = resp.get("data")
        print(f"  ✅ {p['prdtNo']} → sellerProductId: {seller_id} | {p['title']} | ₩{p['coupang_price']:,}")
        results.append({
            "prdtNo": p["prdtNo"],
            "sellerProductId": seller_id,
            "title": p["title"],
            "coupang_price": p["coupang_price"],
            "abc_price": p["price"],
            "abc_url": f"https://abcmart.a-rt.com/product?prdtNo={p['prdtNo']}",
            "color": p["color"],
            "gender": p["gender"],
            "status": "심사중",
        })
    else:
        print(f"  ❌ {p['prdtNo']} | ERROR: {resp.get('message', '')[:100]}")
        results.append({
            "prdtNo": p["prdtNo"],
            "sellerProductId": None,
            "title": p["title"],
            "error": resp.get("message", "")[:200],
        })

    time.sleep(1)  # rate limiting

# ── 결과 저장 ──
output_path = "/Users/a/adidas-resell/_workspace/batch_results.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\n=== 결과 요약 ===")
success = [r for r in results if r.get("sellerProductId")]
failed = [r for r in results if not r.get("sellerProductId")]
print(f"성공: {len(success)}건 / 실패: {len(failed)}건")
print(f"저장: {output_path}")
