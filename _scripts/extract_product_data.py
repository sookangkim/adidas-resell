"""jarvis-browser로 ABC마트 상품의 사이즈 + 이미지 + 상세이미지 추출.

사용법:
    python3 extract_product_data.py 1010096465
    → JSON 출력: {sizes: [...], gallery: [...], detail_images: [...], price: ..., color_code: ...}
"""
import json
import subprocess
import sys
import time


def run_jarvis(cmd):
    """jarvis-browser CLI 호출."""
    result = subprocess.run(
        f"jarvis-browser {cmd} --json",
        shell=True, capture_output=True, text=True, timeout=60
    )
    output = (result.stdout + result.stderr).strip()
    # 전체를 JSON으로 파싱 시도
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        pass
    # [jarvis-browser] prefix 제거 후 시도
    lines = output.split('\n')
    json_lines = [l for l in lines if not l.startswith('[jarvis')]
    json_str = '\n'.join(json_lines).strip()
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        pass
    return {"ok": False, "error": output[:500]}


def extract_product_data(prdt_no):
    """ABC마트 상세페이지에서 사이즈/이미지/가격/색상 추출."""

    # 1. 페이지 이동
    r = run_jarvis(f'navigate "https://abcmart.a-rt.com/product?prdtNo={prdt_no}"')
    if not r.get("ok"):
        return {"error": f"Navigation failed: {r.get('error', '')}"}
    time.sleep(3)

    # 2. 사이즈 추출 (evaluate로 DOM 쿼리)
    js_sizes = """JSON.stringify(
        Array.from(document.querySelectorAll('[class*=size] button, [class*=option] button'))
            .map(b => b.textContent.trim())
            .filter(t => /^\\d{3}$/.test(t))
            .sort()
            .filter((v, i, a) => a.indexOf(v) === i)
    )"""
    r_sizes = run_jarvis(f'evaluate "{js_sizes}"')
    sizes = []
    if r_sizes.get("ok") and r_sizes.get("data"):
        try:
            sizes = json.loads(r_sizes["data"])
        except:
            pass

    # 3. 갤러리 이미지 (MAIN + SUB 1-4)
    js_imgs = """JSON.stringify((() => {
        const imgs = document.querySelectorAll('.prd-detail-main .swiper-slide img, .prd-detail-gallery img');
        if (imgs.length > 0) return Array.from(imgs).map(i => ({alt: i.alt, src: i.src.split('?')[0]}));
        const all = Array.from(document.querySelectorAll('img'));
        const gallery = all.filter(i => ['MAIN','SUB 1','SUB 2','SUB 3','SUB 4'].includes(i.alt));
        return gallery.slice(0, 5).map(i => ({alt: i.alt, src: i.src.split('?')[0]}));
    })())"""
    r_imgs = run_jarvis(f'evaluate "{js_imgs}"')
    gallery = []
    if r_imgs.get("ok") and r_imgs.get("data"):
        try:
            gallery = json.loads(r_imgs["data"])
        except:
            pass

    # 4. 상세페이지 이미지 (본문 영역 큰 이미지)
    js_detail = """JSON.stringify(
        Array.from(document.querySelectorAll('.prd-detail-info img, .product-detail-content img, #productInfo img'))
            .filter(i => i.src && i.naturalWidth > 300)
            .map(i => i.src.split('?')[0])
            .filter((v, i, a) => a.indexOf(v) === i)
            .slice(0, 10)
    )"""
    r_detail = run_jarvis(f'evaluate "{js_detail}"')
    detail_images = []
    if r_detail.get("ok") and r_detail.get("data"):
        try:
            detail_images = json.loads(r_detail["data"])
        except:
            pass

    # 5. 색상코드
    js_color = """JSON.stringify((() => {
        const items = document.querySelectorAll('li');
        for (const li of items) {
            if (li.textContent.includes('색상코드')) {
                const m = li.textContent.match(/색상코드\\s*:\\s*([A-Z0-9\\/]+)/);
                return m ? m[1] : null;
            }
        }
        return null;
    })())"""
    r_color = run_jarvis(f'evaluate "{js_color}"')
    color_code = None
    if r_color.get("ok") and r_color.get("data"):
        try:
            color_code = json.loads(r_color["data"])
        except:
            pass

    # 6. 가격 (curl + meta 태그 — evaluate보다 안정적)
    import requests as req
    import re
    price = 0
    try:
        r_html = req.get(
            f"https://abcmart.a-rt.com/product?prdtNo={prdt_no}",
            headers={"User-Agent": "Mozilla/5.0", "Accept-Language": "ko-KR"},
            timeout=15
        )
        m = re.search(r'product:price:amount.*?content="(\d+)"', r_html.text)
        if m:
            price = int(m.group(1))
    except:
        pass

    return {
        "prdtNo": prdt_no,
        "sizes": sizes,
        "gallery": gallery,
        "detail_images": detail_images,
        "color_code": color_code,
        "price": price,
        "coupang_price": round(price * 1.3 / 100) * 100 if price > 0 else 0,
    }


if __name__ == "__main__":
    prdt_no = sys.argv[1] if len(sys.argv) > 1 else "1010096465"
    data = extract_product_data(prdt_no)
    print(json.dumps(data, ensure_ascii=False, indent=2))
