"""매일 오전 10시 — ABC마트 아디다스 신발 5개 자동 소싱 + 쿠팡 등록.

프로세스:
1. 쿠팡에 이미 등록된 prdtNo 목록 조회 (중복 방지)
2. ABC마트 아디다스 신발 목록 크롤링 (jarvis-browser)
3. 미등록 상품 중 5개 선정
4. 각 상품: 사이즈/이미지/색상 추출 → 고유 상품명 생성 → 쿠팡 API 등록
5. 결과 로그 저장

사용법:
    python3 daily_upload.py              # 5개 업로드
    python3 daily_upload.py --count 3    # 3개 업로드
    python3 daily_upload.py --dry        # 등록 없이 시뮬레이션
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coupang_api import CoupangClient
from extract_product_data import extract_product_data
from telegram_notify import send_daily_report, send_approval_alert
from image_reuse import proxy_image_reuse, batch_proxy_images_reuse

CREDS = "/Users/a/adidas-resell/.coupang-api.json"
WORKSPACE = "/Users/a/adidas-resell/_workspace"
LOG_DIR = f"{WORKSPACE}/logs"
MAPPING_PATH = f"{WORKSPACE}/product_mapping.json"

DRY_RUN = "--dry" in sys.argv
UPLOAD_COUNT = 5
for i, arg in enumerate(sys.argv):
    if arg == "--count" and i + 1 < len(sys.argv):
        UPLOAD_COUNT = int(sys.argv[i + 1])

# ─── 색상코드 → 한글 매핑 ───
COLOR_MAP = {
    "CBLACK": "블랙", "CARBON": "블랙", "BLACK": "블랙",
    "CWHITE": "화이트", "FTWWHT": "화이트", "OWHITE": "화이트", "WHITE": "화이트",
    "GREFIV": "그레이", "GREFOU": "그레이", "GREONE": "그레이", "GRESIX": "그레이",
    "GRETWO": "그레이", "MGSOGR": "그레이", "SILVMT": "그레이",
    "CONAVY": "네이비", "LEGINK": "네이비", "DKBLUE": "네이비",
    "ROYBLU": "블루", "BLUE": "블루", "SEBLBU": "블루",
    "BEIGE": "베이지", "WONBEI": "베이지", "CREWHT": "베이지",
    "BROWN": "브라운", "PREBRO": "브라운", "CBROWN": "브라운",
    "SCARLE": "레드", "POWRED": "레드", "BETSCA": "레드", "RED": "레드",
    "PINK": "핑크", "CLPINK": "핑크", "PNKFUS": "핑크",
    "CGREEN": "그린", "COLGRN": "그린", "GREEN": "그린",
    "CORYEL": "옐로우", "YELLOW": "옐로우", "GOLDMT": "옐로우",
    "PURPLE": "퍼플", "GLOPRP": "퍼플",
    "CORANG": "오렌지", "ORANGE": "오렌지",
}

# 보조 색상 설명 (단색일 때)
COLOR_SECONDARY = {
    "블랙": "올블랙", "화이트": "흰색", "그레이": "회색", "네이비": "어두운 블루",
    "블루": "파란색", "베이지": "아이보리", "브라운": "갈색", "레드": "빨간색",
    "핑크": "분홍", "그린": "초록", "옐로우": "노란색", "퍼플": "보라",
    "오렌지": "주황",
}

# ─── 수식어 + 신발유형 풀 ───
MODIFIER_POOL = [
    "가볍고 편한 패션", "편하고 푹신한 패션", "쿠션감 좋은 데일리",
    "스웨이드 레트로", "스웨이드 클래식", "메쉬 통기성 좋은",
    "가죽 미니멀 패션", "통굽 플랫폼 패션", "니트 착화감 좋은",
    "캔버스 빈티지", "경량 스포티", "발이 편한 패션",
    "두꺼운 밑창 데일리", "슬림핏 모던", "레트로 감성 패션",
    "발볼 넓은 편한", "가벼운 데일리", "포근하고 편한 패션",
    "심플한 캐주얼", "스타일리쉬 패션", "유행 타지않는 클래식",
    "착화감 좋은 스포티", "내구성 좋은 데일리", "깔끔한 패션",
]

SHOE_TYPES = ["운동화", "러닝화", "캐주얼화", "스니커즈", "워킹화"]

# 성별별 카테고리
GENDER_CAT = {"남성": 67983, "여성": 67959, "아동": 70228}


def generate_search_tags(color, gender, shoe_type):
    """상품별 맞춤 검색어 태그 20개 생성.

    Args:
        color: 한글 색상명
        gender: 성별 (남성, 여성, 아동)
        shoe_type: 신발 유형

    Returns:
        검색어 태그 리스트 20개
    """
    # 기본 태그
    base_tags = [
        "아디다스",
        f"{gender}운동화",
        f"{color}운동화",
    ]

    # 색상 관련 태그
    color_variants = []
    if "블랙" in color:
        color_variants = ["블랙", "올블랙", "검정", "검은색", "Black"]
    elif "화이트" in color or "흰색" in color:
        color_variants = ["화이트", "흰색", "하얀색", "White", "밝은색"]
    elif "그레이" in color or "회색" in color:
        color_variants = ["그레이", "회색", "Gray", "차콜", "중립색"]
    elif "베이지" in color:
        color_variants = ["베이지", "아이보리", "Beige", "베이지색", "연한색"]
    elif "네이비" in color:
        color_variants = ["네이비", "Navy", "남색", "어두운블루", "네이비색"]
    elif "블루" in color:
        color_variants = ["블루", "Blue", "파란색", "블루색", "파랑"]
    elif "레드" in color:
        color_variants = ["레드", "Red", "빨간색", "레드색", "빨강"]
    elif "브라운" in color:
        color_variants = ["브라운", "Brown", "갈색", "브라운색", "브라운"]
    else:
        color_variants = [color, f"{color}색", color, color, color]  # fallback

    # 성별 관련 태그
    gender_tags = []
    if gender == "남성":
        gender_tags = ["남성", "남자", " Mens", "남성용", "Men"]
    elif gender == "여성":
        gender_tags = ["여성", "여자", "Women", "여성용", "Woman"]
    else:  # 아동
        gender_tags = ["아동", "키즈", "Kids", "어린이", "유아"]

    # 신발 유형 관련 태그
    type_tags = []
    if "러닝화" in shoe_type:
        type_tags = ["러닝화", "런닝화", "러닝", "조깅화", "운동러닝"]
    elif "캔버스" in shoe_type:
        type_tags = ["캔버스화", "캔버스", "canvas", "청", "캔버스신발"]
    else:
        type_tags = ["운동화", "스니커즈", "스니커", "신발", "슈즈"]

    # 기능성 태그
    feature_tags = ["편한신발", "쿠션신발", "가벼운신발", "걷기좋은", "데일리신발"]

    # 모든 태그 합치고 중복 제거
    all_tags = base_tags + color_variants + gender_tags + type_tags + feature_tags
    unique_tags = []
    seen = set()
    for tag in all_tags:
        if tag and tag not in seen:
            unique_tags.append(tag)
            seen.add(tag)

    # 정확히 20개 반환 (부족하면 반복)
    while len(unique_tags) < 20:
        unique_tags.extend(unique_tags[:20 - len(unique_tags)])

    return unique_tags[:20]


def run_jarvis(cmd):
    result = subprocess.run(
        f"jarvis-browser {cmd} --json",
        shell=True, capture_output=True, text=True, timeout=60
    )
    output = (result.stdout + result.stderr).strip()
    try:
        return json.loads(output)
    except:
        lines = output.split('\n')
        json_lines = [l for l in lines if not l.startswith('[jarvis')]
        try:
            return json.loads('\n'.join(json_lines).strip())
        except:
            return {"ok": False, "error": output[:300]}


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def get_registered_prdtnos(client):
    """쿠팡에 등록된 모든 prdtNo 조회 (중복 방지용)."""
    registered = set()

    # API 등록 상품: SKU에서 추출
    for status in ["APPROVED", ""]:  # 승인 + 전체(심사중 포함)
        params = {"vendorId": client.vendor_id, "pageNum": 1, "pageSize": 50}
        if status:
            params["status"] = status
        r = client.get("/v2/providers/seller_api/apis/api/v1/marketplace/seller-products", params=params)
        for p in r.json().get("data", []):
            sid = p["sellerProductId"]
            r2 = client.get(f"/v2/providers/seller_api/apis/api/v1/marketplace/seller-products/{sid}")
            d = r2.json().get("data", {})
            for item in d.get("items", []):
                sku = item.get("externalVendorSku", "")
                prdt = sku.split("-")[0] if "-" in sku else sku
                if prdt and prdt.isdigit():
                    registered.add(prdt)

    # 매핑 파일에서도 추가
    try:
        with open(MAPPING_PATH, "r") as f:
            mapping = json.load(f).get("mapping", {})
        registered.update(mapping.values())
    except:
        pass

    return registered


def crawl_abc_mart_products():
    """ABC마트 아디다스 신발 prdtNo 목록 크롤링 (jarvis-browser)."""
    log("ABC마트 아디다스 검색 크롤링...")
    products = []

    # 페이지 1~3 순회
    for page in range(1, 4):
        url = (
            f"https://abcmart.a-rt.com/display/search-word/result?"
            f"channel=10001&searchWord=아디다스&page={page}&perPage=40"
            f"&sort=point&tabGubun=total&searchPageGubun=product"
        )
        r = run_jarvis(f'navigate "{url}"')
        if not r.get("ok"):
            log(f"  페이지 {page} 이동 실패")
            continue
        time.sleep(6)

        # prdtNo 추출 (JS를 파일로 저장 후 --file로 실행)
        js_path = f"/tmp/jarvis_crawl_{page}.js"
        with open(js_path, "w") as jf:
            jf.write("""JSON.stringify(
                Array.from(document.querySelectorAll('a'))
                    .filter(a => a.href && a.href.includes('prdtNo'))
                    .map(a => { const m = a.href.match(/prdtNo=(\\d+)/); return m ? m[1] : null; })
                    .filter(Boolean)
                    .filter((v, i, a) => a.indexOf(v) === i)
            )""")
        r2 = run_jarvis(f'evaluate --file {js_path}')
        if r2.get("ok") and r2.get("data"):
            try:
                prdts = json.loads(r2["data"])
                products.extend(prdts)
                log(f"  페이지 {page}: {len(prdts)}개 발견")
            except:
                pass
        time.sleep(1)

    # 중복 제거
    unique = list(dict.fromkeys(products))
    log(f"  총 {len(unique)}개 고유 상품 발견")
    return unique


def resolve_color(data):
    """색상코드 → 메인+보조 한글 색상 결정."""
    color_code = data.get("color_code", "")
    if color_code:
        codes = color_code.split("/")
        main_code = codes[0]
        secondary_code = codes[1] if len(codes) > 1 else ""

        main_color = COLOR_MAP.get(main_code, "")
        secondary_color = COLOR_MAP.get(secondary_code, "")

        if main_color and secondary_color and main_color != secondary_color:
            return main_color, secondary_color
        elif main_color:
            return main_color, COLOR_SECONDARY.get(main_color, main_color)

    return "블랙", "올블랙"  # fallback


def resolve_gender(data):
    """사이즈 범위로 성별 추론."""
    sizes = data.get("sizes", [])
    if not sizes:
        return "남성"
    int_sizes = [int(s) for s in sizes if s.isdigit()]
    if not int_sizes:
        return "남성"
    max_s = max(int_sizes)
    min_s = min(int_sizes)
    if max_s <= 210:
        return "아동"
    elif max_s <= 250 and min_s >= 220:
        return "여성"
    return "남성"


def resolve_shoe_type(sizes):
    """사이즈 범위로 신발 유형 추론 (러닝화 vs 운동화 등)."""
    # 기본은 운동화, 랜덤으로 다양화
    int_sizes = [int(s) for s in sizes if s.isdigit()]
    if not int_sizes:
        return "운동화"
    max_s = max(int_sizes)
    if max_s >= 290:
        return "러닝화"  # 큰 사이즈까지 있으면 러닝화 가능성
    return "운동화"


def generate_unique_title(main_color, sub_color, gender, modifier, shoe_type, existing_titles):
    """고유한 상품명 생성. 중복 시 수식어 변경."""
    title = f"[아디다스] {main_color} {sub_color} {gender}용 {modifier} {shoe_type}"
    if title not in existing_titles:
        return title

    # 중복 시 수식어 교체
    for alt_mod in MODIFIER_POOL:
        alt_title = f"[아디다스] {main_color} {sub_color} {gender}용 {alt_mod} {shoe_type}"
        if alt_title not in existing_titles:
            return alt_title

    # 그래도 중복이면 신발유형 변경
    for alt_type in SHOE_TYPES:
        for alt_mod in MODIFIER_POOL:
            alt_title = f"[아디다스] {main_color} {sub_color} {gender}용 {alt_mod} {alt_type}"
            if alt_title not in existing_titles:
                return alt_title

    # 최후 수단: 타임스탬프
    ts = datetime.now().strftime("%m%d")
    return f"[아디다스] {main_color} {sub_color} {gender}용 {modifier} {shoe_type} {ts}"


def register_to_coupang(client, prdt_no, title, color, gender, cat_code, data):
    """쿠팡 API로 상품 등록."""
    sizes = data["sizes"]
    gallery = data["gallery"]
    cprice = data["coupang_price"]
    detail_images = [img for img in data.get("detail_images", []) if "no_image" not in img]

    # 이미지 프록시: ABC마트 URL → 쿠팡 이미지 ID 재사용
    shoe_type = "운동화"  # 기본값
    print(f"  [이미지] 색상 '{color}' → 쿠팡 이미지 ID 재사용")
    proxied_images = batch_proxy_images_reuse([img["src"] for img in gallery], color=color)
    primary_image_id = proxied_images[0]
    print(f"    → {primary_image_id}")

    # 검색어 태그 20개 생성
    search_tags = generate_search_tags(color, gender, shoe_type)
    print(f"  [태그] {len(search_tags)}개 생성: {', '.join(search_tags[:5])}...")

    # 재사용 이미지 ID 사용
    images = [
        {"imageOrder": 0 if i == 0 else i, "imageType": "REPRESENTATION" if i == 0 else "DETAIL", "vendorPath": img_id}
        for i, img_id in enumerate(proxied_images)
    ]

    # contents도 동일 이미지 ID 사용
    contents = [
        {"contentsType": "IMAGE_NO_SPACE", "contentDetails": [{"content": primary_image_id, "detailType": "IMAGE"}]}
    ]

    contents = contents[:10]

    items = []
    for size in sizes:
        items.append({
            "itemName": f"{title} {size}",
            "originalPrice": cprice, "salePrice": cprice,
            "maximumBuyCount": 999, "maximumBuyForPerson": 0,
            "outboundShippingTimeDay": 1, "maximumBuyForPersonPeriod": 1,
            "unitCount": 1, "adultOnly": "EVERYONE", "taxType": "TAX",
            "parallelImported": "NOT_PARALLEL_IMPORTED",
            "overseasPurchased": "NOT_OVERSEAS_PURCHASED", "pccNeeded": False,
            "externalVendorSku": f"{prdt_no}-{size}",
            "barcode": "", "modelNo": "", "extraProperties": {},
            "certifications": [{"certificationType": "NOT_REQUIRED", "certificationCode": ""}],
            "searchTags": search_tags,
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
            "offerCondition": "NEW", "offerDescription": ""
        })

    payload = {
        "displayCategoryCode": cat_code,
        "sellerProductName": title, "vendorId": client.vendor_id,
        "saleStartedAt": datetime.now().strftime("%Y-%m-%dT00:00:00"),
        "saleEndedAt": "2099-01-01T23:59:59",
        "displayProductName": title, "brand": "아디다스",
        "generalProductName": title, "productGroup": "운동화",
        "deliveryMethod": "SEQUENCIAL", "deliveryCompanyCode": "HYUNDAI",
        "deliveryChargeType": "FREE", "deliveryCharge": 0,
        "freeShipOverAmount": 0, "deliveryChargeOnReturn": 5000,
        "remoteAreaDeliverable": "N", "unionDeliveryType": "NOT_UNION_DELIVERY",
        "returnCenterCode": "1002287778", "returnChargeName": "채지원",
        "companyContactNumber": "010-2395-2029", "returnZipCode": "12152",
        "returnAddress": "경기도 남양주시 호평로 118",
        "returnAddressDetail": "2203동 601호", "returnCharge": 5000,
        "outboundShippingPlaceCode": "23135375", "vendorUserId": "cbjilike",
        "requested": True, "items": items,
        "requiredDocuments": [], "extraInfoMessage": "", "manufacture": "아디다스"
    }

    if DRY_RUN:
        return {"code": "SUCCESS", "data": "DRY_RUN"}

    r = client.post("/v2/providers/seller_api/apis/api/v1/marketplace/seller-products", json_body=payload)
    return r.json()


def main():
    start_time = datetime.now()
    log(f"=== 일일 자동 업로드 시작 ({UPLOAD_COUNT}개) ===")
    if DRY_RUN:
        log("모드: DRY RUN")

    # 로그 디렉토리
    os.makedirs(LOG_DIR, exist_ok=True)

    client = CoupangClient.from_file(CREDS)

    # 1. 기등록 prdtNo 조회
    log("[1/5] 기등록 상품 조회...")
    registered = get_registered_prdtnos(client)
    log(f"  기등록: {len(registered)}개")

    # 기등록 상품명도 수집 (중복 방지)
    existing_titles = set()
    r = client.get("/v2/providers/seller_api/apis/api/v1/marketplace/seller-products",
                   params={"vendorId": client.vendor_id, "pageNum": 1, "pageSize": 50})
    for p in r.json().get("data", []):
        existing_titles.add(p.get("sellerProductName", ""))

    # 2. jarvis-browser 데몬 시작
    log("[2/5] jarvis-browser 시작...")
    run_jarvis("daemon start")
    time.sleep(3)

    # 3. ABC마트 크롤링
    log("[3/5] ABC마트 크롤링...")
    all_products = crawl_abc_mart_products()

    # 미등록 상품 필터
    new_products = [p for p in all_products if p not in registered]
    log(f"  미등록: {len(new_products)}개 (전체 {len(all_products)} - 기등록 {len(registered)})")

    if len(new_products) < UPLOAD_COUNT:
        log(f"  ⚠️ 미등록 상품이 {len(new_products)}개밖에 없음 (목표 {UPLOAD_COUNT}개)")

    targets = new_products[:UPLOAD_COUNT]

    # 4. 상품별 추출 + 등록
    log(f"[4/5] {len(targets)}개 상품 추출 + 등록...")
    results = []
    modifier_idx = hash(datetime.now().strftime("%Y%m%d")) % len(MODIFIER_POOL)

    for i, prdt_no in enumerate(targets):
        log(f"\n  --- [{i+1}/{len(targets)}] prdtNo: {prdt_no} ---")

        # 데이터 추출
        try:
            data = extract_product_data(prdt_no)
        except Exception as e:
            log(f"  ❌ 추출 실패: {e}")
            results.append({"prdtNo": prdt_no, "error": str(e)})
            continue

        if not data.get("sizes") or not data.get("gallery") or data.get("coupang_price", 0) == 0:
            log(f"  ⚠️ 데이터 부족 — SKIP")
            results.append({"prdtNo": prdt_no, "error": "데이터 부족"})
            continue

        # 색상
        main_color, sub_color = resolve_color(data)

        # 성별
        gender = resolve_gender(data)

        # 신발유형
        shoe_type = resolve_shoe_type(data.get("sizes", []))

        # 수식어 (순환)
        modifier = MODIFIER_POOL[(modifier_idx + i) % len(MODIFIER_POOL)]

        # 고유 상품명 생성
        title = generate_unique_title(main_color, sub_color, gender, modifier, shoe_type, existing_titles)
        existing_titles.add(title)

        cat_code = GENDER_CAT.get(gender, 67983)

        log(f"  상품명: {title}")
        log(f"  사이즈: {len(data['sizes'])}개 | 이미지: {len(data['gallery'])}장 | 가격: ₩{data['coupang_price']:,}")

        # 등록
        resp = register_to_coupang(client, prdt_no, title, main_color, gender, cat_code, data)

        if resp.get("code") == "SUCCESS":
            sid = resp.get("data")
            log(f"  ✅ 등록 성공! sellerProductId: {sid}")
            results.append({
                "prdtNo": prdt_no, "sellerProductId": sid, "title": title,
                "price": data["coupang_price"], "sizes": len(data["sizes"]),
                "abc_url": f"https://abcmart.a-rt.com/product?prdtNo={prdt_no}",
            })
            # 매핑 업데이트
            if sid and not DRY_RUN:
                try:
                    with open(MAPPING_PATH, "r") as f:
                        mp = json.load(f)
                    mp["mapping"][str(sid)] = prdt_no
                    with open(MAPPING_PATH, "w") as f:
                        json.dump(mp, f, ensure_ascii=False, indent=2)
                except:
                    pass
        else:
            err = resp.get("message", "")[:150]
            log(f"  ❌ 등록 실패: {err}")
            results.append({"prdtNo": prdt_no, "title": title, "error": err})

        time.sleep(2)

    # 5. 결과 리포트
    success = [r for r in results if "sellerProductId" in r]
    failed = [r for r in results if "error" in r]

    log(f"\n[5/5] === 결과 리포트 ===")
    log(f"성공: {len(success)}건 / 실패: {len(failed)}건")
    log(f"소요시간: {(datetime.now() - start_time).seconds}초")

    for r in success:
        log(f"  ✅ {r['sellerProductId']} | {r['title'][:40]} | ₩{r['price']:,} | {r['sizes']}사이즈")
    for r in failed:
        log(f"  ❌ {r['prdtNo']} | {r.get('title', 'N/A')[:30]} | {r.get('error', '')[:60]}")

    # 로그 파일 저장
    log_path = f"{LOG_DIR}/daily_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump({
            "date": datetime.now().isoformat(),
            "count": len(targets),
            "success": len(success),
            "failed": len(failed),
            "results": results
        }, f, ensure_ascii=False, indent=2)
    log(f"로그 저장: {log_path}")

    # 텔레그램 보고
    try:
        elapsed = (datetime.now() - start_time).seconds
        send_daily_report(results, elapsed)
        log("텔레그램 보고 완료")
    except Exception as e:
        log(f"텔레그램 보고 실패: {e}")

    # 승인 대기 모니터링 (등록한 상품들의 승인 여부를 10분마다 체크, 최대 6시간)
    if success and not DRY_RUN:
        log("\n[6] 승인 모니터링 시작 (10분 간격, 최대 6시간)...")
        pending_sids = {str(r["sellerProductId"]): {"title": r["title"], "abc_url": r.get("abc_url", "")} for r in success}
        max_checks = 36  # 10분 × 36 = 6시간

        for check in range(max_checks):
            time.sleep(600)  # 10분 대기
            still_pending = {}

            for sid, info in pending_sids.items():
                title = info["title"]
                abc_url = info["abc_url"]
                try:
                    r = client.get(f"/v2/providers/seller_api/apis/api/v1/marketplace/seller-products/{sid}")
                    d = r.json().get("data", {})
                    status_name = d.get("statusName", "")
                    pid = d.get("productId")

                    if pid and status_name == "승인완료":
                        item = d.get("items", [{}])[0]
                        iid = item.get("itemId", "")
                        vid = item.get("vendorItemId", "")
                        url = f"https://www.coupang.com/vp/products/{pid}?itemId={iid}&vendorItemId={vid}"
                        log(f"  🎉 승인! {title[:30]} → {url}")
                        send_approval_alert(title, url, abc_url=abc_url)
                    elif status_name == "승인반려":
                        log(f"  ❌ 반려: {title[:30]}")
                        send_approval_alert(f"❌ 반려됨: {title}", "Wing에서 반려 사유를 확인하세요.", abc_url=abc_url)
                    else:
                        still_pending[sid] = info
                except:
                    still_pending[sid] = info

            pending_sids = still_pending
            if not pending_sids:
                log("  모든 상품 승인 완료!")
                break
            log(f"  [{check+1}/{max_checks}] 아직 심사중: {len(pending_sids)}건")

        if pending_sids:
            log(f"  ⏰ 6시간 초과 — {len(pending_sids)}건 아직 심사중")


if __name__ == "__main__":
    main()
