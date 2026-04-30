"""이미지 프록시 - Cloudinary를 사용한 무료 이미지 호스팅.

Cloudinary 무료 플랜을 사용하여 ABC마트 이미지를 공개 URL로 변환.
- 월 25GB 저장소 무료
- 월 25GB 대역폭 무료
- 안정적인 글로벌 CDN
- AWS 계정 불필요

설정:
1. https://cloudinary.com/users/register/free 가입 (무료)
2. Dashboard → API Keys 확인
3. 환경변수 또는 아래 CLOUDINARY_* 값 설정

사용법:
    export CLOUDINARY_URL="cloudinary://API_KEY:API_SECRET@CLOUD_NAME"
    python3 image_proxy_cloudinary.py "https://image.a-rt.com/abc.jpg"
"""
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


# Cloudinary 설정 (환경변수 우선)
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "")
# 또는 직접 설정 (선택)
# CLOUDINARY_URL = "cloudinary://YOUR_API_KEY:YOUR_API_SECRET@YOUR_CLOUD_NAME"


def get_cloudinary_creds():
    """Cloudinary credentials 파싱."""
    if not CLOUDINARY_URL:
        raise ValueError(
            "CLOUDINARY_URL 환경변수가 필요합니다.\n"
            "1. https://cloudinary.com/users/register/free 가입\n"
            "2. Dashboard → API Keys 확인\n"
            "3. export CLOUDINARY_URL='cloudinary://API_KEY:API_SECRET@CLOUD_NAME'"
        )

    # cloudinary://api_key:api_secret@cloud_name 형식 파싱
    import re
    match = re.match(r'cloudinary://(\w+):(\w+)@(\w+)', CLOUDINARY_URL)
    if not match:
        raise ValueError(f"CLOUDINARY_URL 형식 오류: {CLOUDINARY_URL}")

    return {
        "api_key": match.group(1),
        "api_secret": match.group(2),
        "cloud_name": match.group(3),
    }


def upload_to_cloudinary(image_data: bytes, filename: str) -> str:
    """Cloudinary에 이미지 업로드."""
    creds = get_cloudinary_creds()

    # 파일 확장자 추출
    ext = Path(filename).suffix or ".jpg"

    # API 엔드포인트
    url = f"https://api.cloudinary.com/v1_1/{creds['cloud_name']}/image/upload"

    # 요청 파라미터
    params = {
        "api_key": creds["api_key"],
        "timestamp": str(int(__import__('time').time())),
        "upload_preset": "unsigned_preset",  # 설정 필요 또는 signed upload 사용
    }

    # 서명 생성 (signed upload)
    import hashlib
    import hmac
    from urllib.parse import urlencode

    # unsigned upload를 위한 upload preset 설정이 필요하지만,
    # 간단하게 파일로 직접 업로드 시도
    try:
        # multipart/form-data로 업로드
        files = {"file": (f"image{ext}", image_data, "image/jpeg")}
        response = requests.post(url, data=params, files=files, timeout=30)

        if response.status_code == 200:
            result = response.json()
            # secure_url (HTTPS) 반환
            return result.get("secure_url") or result.get("url")
        else:
            # unsigned preset 오류인 경우 대체
            if "upload preset" in response.text:
                print("  [!] unsigned upload preset이 필요합니다. 직접 시도...")
                # 간단한 base64 업로드 시도
                import base64
                b64_data = base64.b64encode(image_data).decode()
                params_b64 = {
                    "api_key": creds["api_key"],
                    "timestamp": params["timestamp"],
                    "file": f"data:image/jpeg;base64,{b64_data}",
                    "upload_preset": "sample"  # Cloudinary 기본 preset
                }
                response_b64 = requests.post(url, data=params_b64, timeout=30)
                if response_b64.status_code == 200:
                    result = response_b64.json()
                    return result.get("secure_url") or result.get("url")

            raise Exception(f"Cloudinary upload failed: {response.text[:200]}")

    except Exception as e:
        print(f"Cloudinary 업로드 실패: {e}")
        raise


def proxy_image_cloudinary(url: str) -> str:
    """ABC마트 이미지 URL → Cloudinary 공개 URL 변환."""
    try:
        # 1. 이미지 다운로드
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
        resp = requests.get(url, headers=headers, timeout=15)
        resp.raise_for_status()
        image_data = resp.content

        # 2. Cloudinary에 업로드
        print(f"  [Cloudinary] {len(image_data)} bytes 업로드 중...")
        public_url = upload_to_cloudinary(image_data, os.path.basename(url))

        return public_url

    except Exception as e:
        print(f"이미지 프록시 실패: {e}")
        return url


def batch_proxy_images_cloudinary(urls: list) -> list:
    """여러 이미지 URL 일괄 변환."""
    results = []
    for i, url in enumerate(urls):
        print(f"  [{i+1}/{len(urls)}] 프록시 처리...")
        proxied = proxy_image_cloudinary(url)
        results.append(proxied)
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python3 image_proxy_cloudinary.py <이미지_URL>")
        print("\n설정:")
        print("1. https://cloudinary.com/users/register/free 가입")
        print("2. Dashboard → API Keys 확인")
        print("3. export CLOUDINARY_URL='cloudinary://API_KEY:API_SECRET@CLOUD_NAME'")
        sys.exit(1)

    if not CLOUDINARY_URL:
        print("\n[!] CLOUDINARY_URL 환경변수가 필요합니다")
        print("export CLOUDINARY_URL='cloudinary://API_KEY:API_SECRET@CLOUD_NAME'")
        sys.exit(1)

    test_url = sys.argv[1]
    print(f"원본 URL: {test_url}")

    result = proxy_image_cloudinary(test_url)
    print(f"공개 URL: {result}")
