"""상품명으로 적합한 카테고리 코드를 쿠팡에 추천받는 스크립트."""
import json
import sys
sys.path.insert(0, "/Users/a/adidas-resell/_scripts")
from coupang_api import CoupangClient

client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")

product_name = "아디다스 블랙 발이 편한 남성 운동화"

# 카테고리 추천 API
path = "/v2/providers/openapi/apis/api/v1/categorization/predict"
body = {"productName": product_name}
resp = client.post(path, json_body=body)
print(f"[predict] Status: {resp.status_code}")
print(f"[predict] Body: {resp.text[:800]}")
print()

# 다른 경로 시도 (seller_api 계열)
path2 = "/v2/providers/seller_api/apis/api/v1/marketplace/meta/display-categories/predict"
resp2 = client.post(path2, json_body=body)
print(f"[seller_api predict] Status: {resp2.status_code}")
print(f"[seller_api predict] Body: {resp2.text[:800]}")
