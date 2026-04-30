"""ABC마트 ↔ 쿠팡 재고 동기화 스크립트.

ABC마트 상세페이지에서 사이즈별 재고(품절 여부)를 확인하고,
쿠팡 등록 상품의 재고를 자동으로 업데이트한다.

- 품절 사이즈 → 쿠팡 재고 0
- 재고 있는 사이즈 → 쿠팡 재고 99 (복원)

사용법:
    python3 sync_inventory.py          # 전체 동기화
    python3 sync_inventory.py --dry    # 변경 없이 확인만
"""
import json
import subprocess
import sys
import time
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from coupang_api import CoupangClient
from telegram_notify import send_sync_report

CREDS = "/Users/a/adidas-resell/.coupang-api.json"
DRY_RUN = "--dry" in sys.argv
STOCK_QTY = 99  # 재고 있을 때 설정할 수량


def run_jarvis(cmd):
    result = subprocess.run(
        f"jarvis-browser {cmd} --json",
        shell=True, capture_output=True, text=True, timeout=60
    )
    output = (result.stdout + result.stderr).strip()
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        lines = output.split('\n')
        json_lines = [l for l in lines if not l.startswith('[jarvis')]
        try:
            return json.loads('\n'.join(json_lines).strip())
        except:
            return {"ok": False, "error": output[:300]}


def check_abc_stock(prdt_no):
    """ABC마트 상세페이지에서 사이즈별 재고 확인.

    Returns: dict {size: bool} — True=재고있음, False=품절
    """
    r = run_jarvis(f'navigate "https://abcmart.a-rt.com/product?prdtNo={prdt_no}"')
    if not r.get("ok"):
        return None
    time.sleep(3)

    js = """JSON.stringify(
        Array.from(document.querySelectorAll('[class*=size] button, [class*=option] button'))
            .filter(b => /^\\d{3}$/.test(b.textContent.trim()))
            .map(b => ({size: b.textContent.trim(), soldOut: b.classList.contains('sold-out')}))
    )"""
    r2 = run_jarvis(f'evaluate "{js}"')
    if not r2.get("ok") or not r2.get("data"):
        return None

    try:
        items = json.loads(r2["data"])
    except:
        return None

    # 중복 제거 (같은 사이즈가 2번 나올 수 있음)
    stock = {}
    for item in items:
        size = item["size"]
        if size not in stock:
            stock[size] = not item["soldOut"]
    return stock


def sync_product(client, seller_product_id, product_name):
    """단일 상품의 재고 동기화."""
    print(f"\n--- {seller_product_id} | {product_name[:40]} ---")

    # 1. 쿠팡 상품 상세 조회
    r = client.get(f"/v2/providers/seller_api/apis/api/v1/marketplace/seller-products/{seller_product_id}")
    data = r.json().get("data", {})
    items = data.get("items", [])

    if not items:
        print("  SKIP: items 없음")
        return {"skipped": True}

    # prdtNo 추출: SKU → 매핑 파일 → 스킵
    sku = items[0].get("externalVendorSku", "")
    prdt_no = sku.split("-")[0] if "-" in sku else sku

    if not prdt_no or not prdt_no.isdigit():
        # 매핑 파일에서 찾기
        mapping_path = "/Users/a/adidas-resell/_workspace/product_mapping.json"
        try:
            with open(mapping_path, "r") as f:
                mapping = json.load(f).get("mapping", {})
            prdt_no = mapping.get(str(seller_product_id), "")
        except:
            prdt_no = ""

    if not prdt_no or not prdt_no.isdigit():
        print(f"  SKIP: prdtNo 매핑 없음 (SKU: {sku}, SID: {seller_product_id})")
        return {"skipped": True}

    # 2. ABC마트 재고 확인
    print(f"  ABC마트 재고 확인 (prdtNo: {prdt_no})...")
    abc_stock = check_abc_stock(prdt_no)
    if abc_stock is None:
        print("  ERROR: ABC마트 재고 확인 실패")
        return {"error": "ABC마트 접근 실패"}

    in_stock = [s for s, ok in abc_stock.items() if ok]
    sold_out = [s for s, ok in abc_stock.items() if not ok]
    print(f"  재고: {len(in_stock)}개 | 품절: {len(sold_out)}개")

    # 3. 쿠팡 아이템별 재고 업데이트
    changes = {"updated": 0, "unchanged": 0, "errors": 0}

    for item in items:
        vendor_item_id = item.get("vendorItemId")
        if not vendor_item_id:
            continue

        # 이 아이템의 사이즈 찾기
        item_size = None
        for attr in item.get("attributes", []):
            if attr.get("attributeTypeName") == "신발사이즈":
                item_size = attr.get("attributeValueName")
                break

        if not item_size:
            # itemName에서 사이즈 추출 (마지막 숫자)
            import re
            m = re.search(r"(\d{3})\s*$", item.get("itemName", ""))
            item_size = m.group(1) if m else None

        if not item_size:
            continue

        # ABC마트 재고 상태
        has_stock = abc_stock.get(item_size, False)
        target_qty = STOCK_QTY if has_stock else 0

        if DRY_RUN:
            status = "재고있음" if has_stock else "품절"
            print(f"  [DRY] {item_size}: {status} → 재고 {target_qty}")
            changes["updated"] += 1
        else:
            path = f"/v2/providers/seller_api/apis/api/v1/marketplace/vendor-items/{vendor_item_id}/quantities/{target_qty}"
            r = client.put(path)
            resp = r.json()
            if resp.get("code") == "SUCCESS":
                status = "재고있음" if has_stock else "품절"
                print(f"  ✅ {item_size}: {status} → 재고 {target_qty}")
                changes["updated"] += 1
            else:
                print(f"  ❌ {item_size}: {resp.get('message', '')[:80]}")
                changes["errors"] += 1

    return changes


def main():
    client = CoupangClient.from_file(CREDS)

    # 승인완료 상품만 대상
    r = client.get(
        "/v2/providers/seller_api/apis/api/v1/marketplace/seller-products",
        params={"vendorId": client.vendor_id, "status": "APPROVED", "pageNum": 1, "pageSize": 50}
    )
    products = r.json().get("data", [])

    # 아디다스 상품만 필터 (ABC마트 소싱 상품)
    adidas_products = [p for p in products if "아디다스" in p.get("sellerProductName", "")]

    print(f"=== ABC마트 ↔ 쿠팡 재고 동기화 ===")
    print(f"대상: {len(adidas_products)}건 (아디다스 승인완료)")
    if DRY_RUN:
        print("모드: DRY RUN (변경 없이 확인만)")
    print()

    # jarvis-browser 데몬 시작
    run_jarvis("daemon start")
    time.sleep(2)

    total = {"updated": 0, "errors": 0, "skipped": 0}
    for p in adidas_products:
        result = sync_product(client, p["sellerProductId"], p["sellerProductName"])
        if result.get("skipped"):
            total["skipped"] += 1
        else:
            total["updated"] += result.get("updated", 0)
            total["errors"] += result.get("errors", 0)
        time.sleep(1)

    print(f"\n=== 동기화 완료 ===")
    print(f"업데이트: {total['updated']}건 | 에러: {total['errors']}건 | 스킵: {total['skipped']}건")
    print(f"다음 실행: 3일 후")

    # 텔레그램 보고
    try:
        send_sync_report(total["updated"], total["errors"], total["skipped"])
    except Exception as e:
        print(f"텔레그램 보고 실패: {e}")


if __name__ == "__main__":
    main()
