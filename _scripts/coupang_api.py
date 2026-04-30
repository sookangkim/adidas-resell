"""
Coupang Open API 클라이언트 — HMAC 서명 + 공통 호출 래퍼.

사용법:
    from coupang_api import CoupangClient
    client = CoupangClient.from_file("/Users/a/adidas-resell/.coupang-api.json")
    resp = client.get("/v2/providers/seller_api/apis/api/v1/marketplace/meta/display-categories/56137")
    print(resp.status_code, resp.json())
"""

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests


BASE_URL = "https://api-gateway.coupang.com"


class CoupangClient:
    def __init__(self, vendor_id: str, access_key: str, secret_key: str):
        self.vendor_id = vendor_id
        self.access_key = access_key
        self.secret_key = secret_key

    @classmethod
    def from_file(cls, path: str):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return cls(
            vendor_id=data["vendorId"],
            access_key=data["accessKey"],
            secret_key=data["secretKey"],
        )

    def _signature(self, method: str, path_with_query: str, signed_date: str) -> str:
        """쿠팡 HMAC-SHA256 서명 생성.

        message = signed_date + method + path + query(?포함X)
        signature = HMAC-SHA256(secret_key, message) 의 HEX 문자열
        """
        # path_with_query는 "/path?query" 형식
        parsed = urlparse(path_with_query)
        path = parsed.path
        query = parsed.query  # '?' 제외, empty string 가능

        message = signed_date + method.upper() + path + query
        sig = hmac.new(
            self.secret_key.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return sig

    def _auth_header(self, method: str, path_with_query: str) -> str:
        now = datetime.now(timezone.utc)
        # 쿠팡 형식: YYMMDDTHHMMSSZ (UTC)
        signed_date = now.strftime("%y%m%dT%H%M%SZ")
        signature = self._signature(method, path_with_query, signed_date)
        return (
            f"CEA algorithm=HmacSHA256, "
            f"access-key={self.access_key}, "
            f"signed-date={signed_date}, "
            f"signature={signature}"
        )

    def request(self, method: str, path: str, *, params=None, json_body=None, files=None):
        """공통 요청 메서드. path는 쿼리스트링 포함 가능 (예: '/v2/...?foo=1')."""
        # 쿼리 파라미터를 path에 직접 조합 (서명 계산용)
        if params:
            from urllib.parse import urlencode
            query = urlencode(params)
            path_with_query = f"{path}?{query}" if query else path
        else:
            path_with_query = path

        url = BASE_URL + path_with_query
        headers = {
            "Authorization": self._auth_header(method, path_with_query),
            "X-Requested-By": self.vendor_id,
        }
        if json_body is not None:
            headers["Content-Type"] = "application/json;charset=UTF-8"

        return requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            json=json_body,
            files=files,
            timeout=30,
        )

    def get(self, path: str, params=None):
        return self.request("GET", path, params=params)

    def post(self, path: str, json_body=None, files=None):
        return self.request("POST", path, json_body=json_body, files=files)

    def put(self, path: str, json_body=None):
        return self.request("PUT", path, json_body=json_body)


if __name__ == "__main__":
    # 자체 테스트: 카테고리 조회 (읽기 전용 - 안전)
    creds_path = "/Users/a/adidas-resell/.coupang-api.json"
    client = CoupangClient.from_file(creds_path)

    # 운동화 관련 카테고리 조회 API
    # 56137은 예시 카테고리 코드 - 실제 카테고리 코드는 조회 필요
    path = "/v2/providers/seller_api/apis/api/v1/marketplace/meta/display-categories/56137"
    resp = client.get(path)
    print(f"Status: {resp.status_code}")
    print(f"Response: {resp.text[:500]}")
