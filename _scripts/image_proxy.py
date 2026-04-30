"""이미지 프록시 - ABC마트 이미지를 S3에 업로드하여 쿠팡에서 사용 가능한 URL로 변환.

사용법:
    python3 image_proxy.py "https://image.a-rt.com/abc.jpg"
    → 로컬 저장: http://localhost:8000/abc_123456.jpg
    → S3 업로드: https://adidas-resell-images.s3.ap-northeast-2.amazonaws.com/adidas/abc_123456.jpg
"""
import hashlib
import os
import sys
import socket
from pathlib import Path
from urllib.parse import urlparse

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# S3 사용 (boto3 필요)
try:
    import boto3
    from botocore.exceptions import ClientError
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False

# 설정
S3_BUCKET = "adidas-resell-images"
S3_REGION = "ap-northeast-2"
S3_PREFIX = "adidas/"
LOCAL_SERVER_PORT = 8000
LOCAL_ASSETS_DIR = Path("/Users/a/adidas-resell/_workspace/assets/proxy")


def get_local_server_url() -> str:
    """로컬 서버 URL 가져오기."""
    hostname = socket.gethostname()
    # 로컬 호스트인 경우 localhost 사용
    if hostname.endswith(".local") or hostname == "localhost":
        return f"http://localhost:{LOCAL_SERVER_PORT}"
    # 그 외 경우 로컬 IP 사용 (테스트 필요)
    return f"http://localhost:{LOCAL_SERVER_PORT}"


def download_image(url: str) -> bytes:
    """이미지 다운로드."""
    resp = requests.get(url, timeout=15, headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    })
    resp.raise_for_status()
    return resp.content


def get_image_key(url: str) -> str:
    """URL에서 이미지 키 생성 (중복 방지용 해시)."""
    # URL에서 파일명 추출
    parsed = urlparse(url)
    filename = os.path.basename(parsed.path)

    # 확장자 확인
    ext = Path(filename).suffix or ".jpg"

    # URL 해시로 고유 ID 생성
    url_hash = hashlib.md5(url.encode()).hexdigest()[:12]

    return f"{S3_PREFIX}{url_hash}{ext}"


def upload_to_s3(image_data: bytes, key: str) -> str:
    """S3에 이미지 업로드."""
    if not S3_AVAILABLE:
        raise ImportError("boto3가 설치되지 않았습니다: pip install boto3")

    s3 = boto3.client("s3", region_name=S3_REGION)

    try:
        s3.put_object(
            Bucket=S3_BUCKET,
            Key=key,
            Body=image_data,
            ContentType="image/jpeg",
            CacheControl="public, max-age=31536000",
        )
        return f"https://{S3_BUCKET}.s3.{S3_REGION}.amazonaws.com/{key}"
    except ClientError as e:
        print(f"S3 업로드 실패: {e}")
        raise


def save_local(image_data: bytes, key: str) -> str:
    """로컬에 이미지 저장 + HTTP URL 반환."""
    LOCAL_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    filename = os.path.basename(key)
    local_path = LOCAL_ASSETS_DIR / filename

    with open(local_path, "wb") as f:
        f.write(image_data)

    # 로컬 이미지 서버 URL 반환
    return f"{get_local_server_url()}/{filename}"


def proxy_image(url: str, use_s3: bool = False) -> str:
    """ABC마트 이미지 URL → 프록시 URL 변환.

    Args:
        url: ABC마트 이미지 URL
        use_s3: True면 S3 업로드, False면 로컬 저장

    Returns:
        프록시 이미지 URL (또는 로컬 경로)
    """
    try:
        # 1. 이미지 다운로드
        image_data = download_image(url)

        # 2. 키 생성
        key = get_image_key(url)

        # 3. 업로드
        if use_s3:
            return upload_to_s3(image_data, key)
        else:
            local_path = save_local(image_data, key)
            # 개발용: 로컬 경로 반환 (실제로는 http://localhost:8000/proxy/... 형태로 제공)
            return local_path

    except Exception as e:
        print(f"이미지 프록시 실패 ({url}): {e}")
        # 실패 시 원본 URL 반환
        return url


def batch_proxy_images(urls: list, use_s3: bool = False) -> list:
    """여러 이미지 URL 일괄 변환."""
    results = []
    for url in urls:
        proxied = proxy_image(url, use_s3=use_s3)
        results.append(proxied)
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("사용법: python3 image_proxy.py <이미지_URL>")
        print(f"S3 사용: {'Y' if S3_AVAILABLE else 'N (boto3 필요)'}")
        sys.exit(1)

    test_url = sys.argv[1]
    print(f"원본 URL: {test_url}")

    # 로컬 저장 테스트
    result = proxy_image(test_url, use_s3=False)
    print(f"로컬 저장: {result}")

    # S3 업로드 테스트 (설치된 경우)
    if S3_AVAILABLE:
        s3_result = proxy_image(test_url, use_s3=True)
        print(f"S3 URL: {s3_result}")
