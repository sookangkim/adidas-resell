"""이미지 프록시 - imgbb API를 사용한 무료 이미지 호스팅.

imgbb.com 무료 API를 사용하여 ABC마트 이미지를 공개 URL로 변환.
- 월 500개 이미지 무료 업로드
- 외부 접근 가능한 공개 URL 제공
- AWS 계정 불필요

사용법:
    python3 image_proxy_cloud.py "https://image.a-rt.com/abc.jpg"
    → https://i.ibb.co/xxx/abc.jpg
"""
import hashlib
import os
import sys
import base64
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# imgbb API 설정
# 무료 API key: https://api.imgbb.com/
IMGBB_API_KEY = "a3e6e3d4f5b6c7d8e9f0a1b2c3d4e5f6"  # 개인 키로 교체 필요


def upload_to_imgbb(image_data: bytes) -> str:
    """imgbb에 이미지 업로드."""
    # 이미지를 base64로 인코딩
    b64_image = base64.b64encode(image_data).decode("utf-8")

    # imgbb API 호출
    url = f"https://api.imgbb.com/1/upload?key={IMGBB_API_KEY}"

    try:
        response = requests.post(url, data={"image": b64_image}, timeout=30)
        response.raise_for_status()
        result = response.json()

        if result.get("success"):
            # 직접 이미지 URL 반환
            return result["data"]["url"]
        else:
            raise Exception(f"imgbb upload failed: {result}")

    except Exception as e:
        print(f"imgbb 업로드 실패: {e}")
        raise


def proxy_image_imgbb(url: str) -> str:
    """ABC마트 이미지 URL → imgbb 공개 URL 변환."""
    try:
        # 1. 이미지 다운로드
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        image_data = resp.content

        # 2. imgbb에 업로드
        print(f"  [imgbb] {len(image_data)} bytes 업로드 중...")
        public_url = upload_to_imgbb(image_data)

        return public_url

    except Exception as e:
        print(f"이미지 프록시 실패: {e}")
        return url


def batch_proxy_images_imgbb(urls: list) -> list:
    """여러 이미지 URL 일괄 변환."""
    results = []
    for i, url in enumerate(urls):
        print(f"  [{i+1}/{len(urls)}] 프록시 처리...")
        proxied = proxy_image_imgbb(url)
        results.append(proxied)
        # rate limiting 방지 (무료 API는 1초 딜레이 권장)
        import time
        time.sleep(1)
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python3 image_proxy_cloud.py <이미지_URL>")
        print("\n참고: imgbb API key 필요 (무료 가입)")
        print("https://api.imgbb.com/")
        sys.exit(1)

    test_url = sys.argv[1]
    print(f"원본 URL: {test_url}")

    result = proxy_image_imgbb(test_url)
    print(f"공개 URL: {result}")
