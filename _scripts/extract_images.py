"""ABC마트 상세페이지에서 상품 이미지 URL 추출."""
import re
import requests

URL = "https://abcmart.a-rt.com/product?prdtNo=1010122770"
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "ko-KR,ko;q=0.9",
}

r = requests.get(URL, headers=headers, timeout=15)
print(f"Status: {r.status_code}, Length: {len(r.text)}")

html = r.text

# img src 패턴들 찾기
# ABC마트 이미지 CDN: image.a-rt.com 또는 abcmart.a-rt.com/...
patterns = [
    r'https?://image\.a-rt\.com/[^"\'\s]+\.(?:jpg|jpeg|png|webp)',
    r'https?://[^"\'\s]*a-rt\.com/[^"\'\s]+\.(?:jpg|jpeg|png|webp)',
    r'//image\.a-rt\.com/[^"\'\s]+\.(?:jpg|jpeg|png|webp)',
]

all_urls = set()
for p in patterns:
    for m in re.finditer(p, html):
        url = m.group()
        if url.startswith("//"):
            url = "https:" + url
        all_urls.add(url)

# 썸네일/메인/상세 분류 힌트
print(f"\n총 {len(all_urls)}개 이미지 URL 발견:")
sorted_urls = sorted(all_urls)
for i, u in enumerate(sorted_urls[:30]):
    # 상품코드가 URL에 있는지, 어떤 크기인지 힌트
    hint = ""
    if "1010122770" in u: hint += "[PRODUCT-ID]"
    if "_500" in u or "_1000" in u: hint += "[SIZED]"
    if "detail" in u.lower(): hint += "[DETAIL]"
    if "main" in u.lower() or "thumb" in u.lower(): hint += "[MAIN/THUMB]"
    print(f"  [{i}] {hint} {u}")

# 파일로 저장
with open("/Users/a/adidas-resell/_workspace/assets/1010122770/source_urls.txt", "w") as f:
    for u in sorted_urls:
        f.write(u + "\n")
print(f"\nSaved to source_urls.txt")
