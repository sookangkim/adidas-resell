"""ABC마트 상세페이지 직접 크롤링 → 쿠팡 일괄 등록 v2.

이전 jarvis-browser 세션에서 확인된 prdtNo 목록 사용.
"""
import json
import re
import sys
import time
import requests as req

sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/146.0.0.0 Safari/537.36",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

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

# 이전 jarvis-browser 세션에서 확인된 아디다스 신발 prdtNo 목록 (1010122770 제외 — 이미 등록)
PRDT_NOS = [
    "1010121890",  # 리스폰스 러너 2
    "1010121891",  # 리스폰스 러너 2 (다른 색상)
    "1010122771",  # 이클립테인 (다른 색상)
    "1010121903",  #
    "1010125587",  #
]

def parse_detail_page(prdt_no):
    """상세페이지에서 가격, 색상코드, 이미지, 성별 추론."""
    url = f"https://abcmart.a-rt.com/product?prdtNo={prdt_no}"
    r = req.get(url, headers=HEADERS, timeout=15)
    html = r.text

    info = {"prdtNo": prdt_no, "abc_url": url}

    # 색상코드
    m = re.search(r'색상코드\s*:\s*([A-Z0-9/]+)', html)
    if m:
        info["color_code"] = m.group(1)
        main_code = m.group(1).split("/")[0]
        info["color"] = COLOR_MAP.get(main_code, "블랙")
    else:
        info["color_code"] = "UNKNOWN"
        info["color"] = "블랙"

    # 가격 (meta 태그에서 추출)
    price_m = re.search(r'product:price:amount.*?content="(\d+)"', html)
    info["price"] = int(price_m.group(1)) if price_m else 0

    # 이미지 (meta og:image 또는 art/product 패턴)
    og_img = re.search(r'og:image.*?content="(https://image\.a-rt\.com[^"]+)"', html)
    art_img = re.search(r'(https://image\.a-rt\.com/art/product/[^"\'\s]+\.jpg)', html)
    info["image_url"] = (og_img.group(1) if og_img else art_img.group(1) if art_img else "")

    # 성별 추론: 사이즈 범위로 (성인 220+, 키즈 120-210)
    sizes = re.findall(r'button "(\d{3})"', html)
    if sizes:
        int_sizes = [int(s) for s in sizes]
        max_size = max(int_sizes) if int_sizes else 0
        min_size = min(int_sizes) if int_sizes else 0
        if max_size <= 210:
            info["gender"] = "아동"
        elif min_size >= 220 and max_size <= 260:
            info["gender"] = "여성"
        else:
            info["gender"] = "남성"  # 기본값: 남성 (공용 포함)
    else:
        info["gender"] = "남성"

    # 쿠팡 가격
    info["coupang_price"] = round(info["price"] * 1.3 / 100) * 100 if info["price"] > 0 else 0

    # 상품명
    info["title"] = f"아디다스 {info['color']} 발이 편한 {info['gender']} 운동화"

    # 모델명 (참고용)
    m3 = re.search(r'스타일코드\s*:\s*([A-Z0-9]+)', html)
    info["style_code"] = m3.group(1) if m3 else ""

    return info


def register_to_coupang(p):
    """쿠팡 API로 상품 등록."""
    # 카테고리 매핑
    cat_map = {"남성": 67983, "여성": 69498, "아동": 70228}
    cat_code = cat_map.get(p["gender"], 67983)

    payload = {
        "displayCategoryCode": cat_code,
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
                "modelNo": p.get("style_code", ""),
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
    r = client.post(path, json_body=payload)
    return r.json()


# ── 실행 ──
print("=== ABC마트 상세페이지 크롤링 + 쿠팡 등록 ===\n")
results = []

for prdt_no in PRDT_NOS:
    print(f"--- {prdt_no} ---")

    # 크롤링
    try:
        info = parse_detail_page(prdt_no)
    except Exception as e:
        print(f"  ❌ 크롤링 실패: {e}")
        continue

    if not info["image_url"]:
        print(f"  ⚠️  이미지 없음 — SKIP")
        continue
    if info["price"] == 0:
        print(f"  ⚠️  가격 추출 실패 — SKIP")
        continue

    print(f"  색상: {info['color_code']} → {info['color']}")
    print(f"  성별: {info['gender']}")
    print(f"  가격: ₩{info['price']:,} → ₩{info['coupang_price']:,}")
    print(f"  상품명: {info['title']}")
    print(f"  이미지: {info['image_url'][:60]}...")

    # 쿠팡 등록
    resp = register_to_coupang(info)
    if resp.get("code") == "SUCCESS":
        sid = resp.get("data")
        print(f"  ✅ 등록 성공! sellerProductId: {sid}")
        results.append({**info, "sellerProductId": sid, "status": "심사중"})
    else:
        err = resp.get("message", "")[:150]
        print(f"  ❌ 등록 실패: {err}")
        results.append({**info, "sellerProductId": None, "error": err})

    time.sleep(1)

# 결과 저장
output = "/Users/a/adidas-resell/_workspace/batch_results.json"
with open(output, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print(f"\n=== 최종 결과 ===")
ok = [r for r in results if r.get("sellerProductId")]
ng = [r for r in results if not r.get("sellerProductId")]
print(f"성공: {len(ok)}건 / 실패: {len(ng)}건")
for r in ok:
    print(f"  ✅ {r['sellerProductId']} | {r['title']} | ₩{r['coupang_price']:,} | {r['abc_url']}")
for r in ng:
    print(f"  ❌ {r['prdtNo']} | {r.get('error', '')[:80]}")
