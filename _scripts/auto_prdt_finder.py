"""ABC마트 자동 prdtNo 수집기.

jarvis-browser를 사용하여 ABC마트에서 아디다스 상품을 자동으로 수집합니다.

사용법:
    python3 auto_prdt_finder.py              # 10개 수집
    python3 auto_prdt_finder.py --count 5    # 5개 수집
    python3 auto_prdt_finder.py --shoes      # 신발만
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


WORKSPACE = "/Users/a/adidas-resell/_workspace"
OUTPUT_PATH = f"{WORKSPACE}/auto_prdt_list.json"


def run_jarvis(cmd):
    """jarvis-browser 명령 실행."""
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
    """로그 출력."""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}")


def check_abc_access():
    """ABC마트 접속 가능 여부 확인."""
    log("ABC마트 접속 확인 중...")

    # 메인 페이지 접속
    r = run_jarvis('navigate "https://abcmart.a-rt.com/"')
    if not r.get("ok"):
        return False, "이동 실패"

    time.sleep(3)

    # 현재 URL 확인 (리다이렉트 체크)
    r2 = run_jarvis('evaluate "window.location.href"')
    if r2.get("ok"):
        current_url = r2.get("data", "")
        if "buyma.com" in current_url:
            return False, "해외 접속 차단 (BUYMA 리다이렉트)"
        elif "abcmart.a-rt.com" in current_url:
            return True, "정상"
        else:
            return False, f"알 수 없는 리다이렉트: {current_url}"

    return False, "URL 확인 실패"


def find_prdtnos_abc():
    """ABC마트 웹사이트에서 직접 prdtNo 수집."""
    products = []

    # 1. 메인 페이지 접속
    log("ABC마트 메인 접속...")
    r = run_jarvis('navigate "https://abcmart.a-rt.com/"')
    if not r.get("ok"):
        log(f"  ❌ 메인 접속 실패")
        return products

    time.sleep(3)

    # 2. 현재 페이지 확인
    r2 = run_jarvis('evaluate "window.location.href"')
    if r2.get("ok"):
        current_url = r2.get("data", "")
        log(f"  현재 URL: {current_url}")
        if "buyma.com" in current_url:
            log("  ❌ 해외 접속 차단됨")
            return products

    # 3. 아디다스 검색 시도
    log("아디다스 검색 시도...")

    # 검색창 찾기 (다양한 selector 시도)
    search_scripts = [
        # 방법 1: input type="search"
        """(() => {
          const search = document.querySelector('input[type="search"]');
          if (search) {
            search.value = "아디다스";
            search.dispatchEvent(new Event('input', { bubbles: true }));
            search.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
            return "검색 입력 완료";
          }
          return "검색창 없음 (type=search)";
        })()""",

        # 방법 2: placeholder에 "검색"이 있는 input
        """(() => {
          const inputs = Array.from(document.querySelectorAll('input'));
          const search = inputs.find(i => i.placeholder && i.placeholder.includes('검색'));
          if (search) {
            search.value = "아디다스";
            search.dispatchEvent(new Event('input', { bubbles: true }));
            search.focus();
            return "검색 입력 완료 (placeholder)";
          }
          return "검색창 없음 (placeholder)";
        })()""",

        # 방법 3: 직접 검색 페이지 이동
        """(() => {
          window.location.href = "/display/search-word/result?searchWord=아디다스";
          return "검색 페이지로 이동";
        })()""",
    ]

    for i, script in enumerate(search_scripts):
        log(f"  검색 방법 {i+1} 시도...")
        r = run_jarvis(f'evaluate "{script}"')
        if r.get("ok"):
            result = r.get("data", "")
            log(f"    결과: {result}")
            if "완료" in result or "이동" in result:
                time.sleep(5)
                break

    # 4. prdtNo 추출
    log("상품 prdtNo 추출 중...")

    extract_script = """(() => {
      // 다양한 방법으로 prdtNo 추출
      const products = [];

      // 방법 1: a 태그의 href에서 prdtNo 추출
      const links = Array.from(document.querySelectorAll('a'));
      for (const link of links) {
        const href = link.href || '';
        const match = href.match(/prdtNo[=:]?(\\d+)/i);
        if (match) {
          products.push(match[1]);
        }
      }

      // 방법 2: data-prd-no 속성
      const dataAttrs = document.querySelectorAll('[data-prd-no], [data-prdt-no]');
      dataAttrs.forEach(el => {
        const prdNo = el.getAttribute('data-prd-no') || el.getAttribute('data-prdt-no');
        if (prdNo) products.push(prdNo);
      });

      // 중복 제거
      return [...new Set(products)].slice(0, 50);
    })()"""

    r3 = run_jarvis(f'evaluate "{extract_script}"')
    if r3.get("ok"):
        try:
            found = r3.get("data", [])
            if isinstance(found, list):
                products = found
                log(f"  ✅ {len(products)}개 발견")
            elif isinstance(found, str):
                # JSON 문자열인 경우 파싱
                try:
                    products = json.loads(found)
                    log(f"  ✅ {len(products)}개 발견")
                except:
                    products = []
        except:
            pass

    return products


def find_prdtnos_manual_hint():
    """사용자에게 prdtNo 입력 안내."""
    log("\n" + "="*50)
    log("자동 수집이 불가능합니다. 수동 입력이 필요합니다.")
    log("="*50)
    log("\n방법:")
    log("1. ABC마트 접속: https://abcmart.a-rt.com")
    log("2. '아디다스' 검색")
    log("3. 원하는 상품 클릭")
    log("4. URL에서 prdtNo 확인")
    log("   예: https://abcmart.a-rt.com/product?prdtNo=1010122770")
    log("\nprdtNo를 쉼표로 구분하여 입력하세요 (예: 1010122770,1010122771):")

    try:
        user_input = input("> ").strip()
        if user_input:
            prdt_list = [p.strip() for p in user_input.split(",") if p.strip()]
            log(f"\n입력된 prdtNo: {len(prdt_list)}개")
            return prdt_list
    except (EOFError, KeyboardInterrupt):
        log("\n입력 취소")

    return []


def save_products(products):
    """상품 목록 저장."""
    data = {
        "collected_at": datetime.now().isoformat(),
        "count": len(products),
        "products": [{"prdtNo": p} for p in products]
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    log(f"저장 완료: {OUTPUT_PATH}")


def main():
    """메인 실행."""
    print("="*60)
    print("ABC마트 자동 prdtNo 수집기")
    print("="*60)

    count = 10
    for i, arg in enumerate(sys.argv):
        if arg == "--count" and i + 1 < len(sys.argv):
            count = int(sys.argv[i + 1])

    # 1. ABC마트 접속 확인
    can_access, reason = check_abc_access()

    if not can_access:
        log(f"⚠️ ABC마트 접속 불가: {reason}")
        log("\n대안: 수동 입력 모드")
        products = find_prdtnos_manual_hint()
    else:
        # 2. 자동 수집
        products = find_prdtnos_abc()

        # 3. 결과가 없으면 수동 입력
        if len(products) < count:
            log(f"\n⚠️ 자동 수집 결과: {len(products)}개 (목표 {count}개)")
            if len(products) == 0:
                log("\n수동 입력이 필요합니다.")
                manual_products = find_prdtnos_manual_hint()
                products.extend(manual_products)

    # 4. 저장
    if products:
        products = products[:count]  # 목표 개수만큼만
        save_products(products)

        log(f"\n✅ 완료! {len(products)}개 수집")
        for p in products:
            log(f"  - {p}")
    else:
        log("\n❌ 수집된 상품이 없습니다.")


if __name__ == "__main__":
    main()
