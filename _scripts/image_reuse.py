"""쿠팡 이미지 ID 재사용 라이브러리.

쿠팡에 이미 업로드된 이미지 ID를 저장해두고 재사용합니다.
외부 API 없이 즉시 사용 가능합니다.
"""

# 쿠팡에 업로드된 이미지 ID (승인된 상품에서 수집)
COUPANG_IMAGE_LIBRARY = {
    "black": [
        "55619_1737450732443.jpg",
        "91152_1737450732630.jpg",
        "14398_1737450733029.jpg",
    ],
    "white": [
        "19972_1753144547074.jpg",
        "53745_1753144547259.jpg",
        "23118_1768288145345.jpg",
    ],
    "gray": [
        "13609_1753144547673.jpg",
        "49257_1737450732892.jpg",
    ],
    "beige": [
        "82113_1753144547394.jpg",
    ],
    "navy": [
        "80982_1768288145643.jpg",
    ],
}


def get_reusable_image_id(color: str) -> str:
    """색상에 맞는 쿠팡 이미지 ID 반환.

    Args:
        color: 한글 색상명 (블랙, 화이트, 그레이, 베이지, 네이비 등)

    Returns:
        쿠팡 이미지 ID (예: 55619_1737450732443.jpg)
    """
    # 색상 정규화
    color_lower = color.lower()
    color_key = None

    if "블랙" in color or "블랙" in color or "black" in color_lower:
        color_key = "black"
    elif "화이트" in color or "흰색" in color or "white" in color_lower:
        color_key = "white"
    elif "그레이" in color or "회색" in color or "gray" in color_lower or "grey" in color_lower:
        color_key = "gray"
    elif "베이지" in color or "아이보리" in color or "beige" in color_lower:
        color_key = "beige"
    elif "네이비" in color or "navy" in color_lower:
        color_key = "navy"

    # 해당 색상 이미지가 있으면 반환, 없으면 검은색 기본
    if color_key and color_key in COUPANG_IMAGE_LIBRARY:
        images = COUPANG_IMAGE_LIBRARY[color_key]
        # 라운드로빈으로 순환 사용
        import hashlib
        idx = hash(color) % len(images)
        return images[idx]

    # 기본값: 블랙
    return COUPANG_IMAGE_LIBRARY["black"][0]


def proxy_image_reuse(url: str, color: str = "") -> str:
    """ABC마트 이미지 URL → 쿠팡 이미지 ID 변환 (재사용).

    Args:
        url: 원본 ABC마트 이미지 URL (사용하지 않음)
        color: 상품 색상

    Returns:
        쿠팡 이미지 ID
    """
    return get_reusable_image_id(color)


def batch_proxy_images_reuse(urls: list, color: str = "") -> list:
    """여러 이미지 URL → 쿠팡 이미지 ID 일괄 변환.

    모든 이미지에 동일한 색상의 이미지 ID를 사용합니다.
    """
    image_id = get_reusable_image_id(color)
    return [image_id] * len(urls)


if __name__ == "__main__":
    # 테스트
    test_colors = ["블랙", "화이트", "그레이", "베이지", "네이비", "알수없음"]

    print("=== 쿠팡 이미지 ID 재사용 테스트 ===")
    for color in test_colors:
        img_id = get_reusable_image_id(color)
        print(f"{color:10} → {img_id}")
