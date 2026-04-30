# Adidas Resell Pipeline - 현재 상황

## 📊 프로젝트 개요

ABC마트 아디다스 신발을 자동으로 크롤링하여 쿠팡에 등록하는 파이프라인입니다.

**GitHub**: https://github.com/sookangkim/adidas-resell

---

## ✅ 완료된 작업 (2026-04-30 기준)

### 1. 파이프라인 구성

| 단계 | 상태 | 설명 |
|------|------|------|
| [1] 크롤링 | ✅ 완료 | jarvis-browser로 ABC마트 prdtNo 자동 수집 |
| [2] 이미지 | ✅ 완료 | 쿠팡 이미지 ID 재사용 (외부 URL 문제 해결) |
| [3] 상품명 | ✅ 완료 | AI 기반 색상 추출 → 한글 상품명 생성 |
| [4] 등록 | ✅ 완료 | 쿠팡 Open API 자동 등록 |
| [5] 태그 | ✅ 완료 | 검색어 태그 20개 자동 생성 |
| [6] 알림 | ✅ 완료 | 텔레그램 자동 보고 |

### 2. 생성된 파일

**스크립트** (`_scripts/`):
- `auto_prdt_finder.py` - ABC마트 prdtNo 자동 수집
- `image_reuse.py` - 쿠팡 이미지 ID 재사용 라이브러리
- `daily_upload.py` - 일일 자동 업로드 (태그 20개 포함)
- `coupang_api.py` - 쿠팡 Open API 클라이언트
- `telegram_notify.py` - 텔레그램 알림

### 3. 배포 완료

- GitHub 레포지토리: https://github.com/sookangkim/adidas-resell
- 커밋: `fa6e2f1` Initial commit: Adidas Resell Pipeline

---

## ❌ 현재 문제점

### 쿠팡 승인반려

**상황**: 상품 등록은 성공하나 심사 단계에서 반려됨

**시도한 해결책**:
- ✅ 쿠팡 이미지 재사용 (ABC마트 외부 URL 제거)
- ✅ 검색어 태그 20개 확대
- ✅ 브랜드 필드 제거 테스트
- ✅ 상품명 패턴 변경
- ✅ 태그 수 줄이기 테스트
- ✅ 사이즈 제한 테스트

**결과**: 여전히 승인반려

### 최근 등록 현황

| 날짜 | sellerProductId | 상태 |
|------|-----------------|------|
| 2026-04-29 | 16181035149 | ✅ 승인완료 |
| 2026-04-30 | 16181934454 | ❌ 승인반려 |
| 2026-04-30 | 16181934851 | ❌ 승인반려 |
| 2026-04-30 | 16181934954 | ❌ 승인반려 |
| 2026-04-30 | 16181935058 | ❌ 승인반려 |
| 2026-04-30 | 16181935149 | ❌ 승인반려 |

---

## 🔍 분석 결과

### 승인 vs 반려 비교

| 항목 | 승인 (16181035149) | 반려 (16181934454) |
|------|---------------------|---------------------|
| 상품명 | 슬림핏 모던 러닝화 | 스타일리쉬 패션 운동화 |
| 태그 수 | 4개 | 20개 |
| 브랜드 | 아디다스 | 아디다스 |
| 이미지 | 쿠팡 재사용 | 쿠팡 재사용 |

### 예상 원인

1. **대량 등록 제한** (가장 유력)
   - 단시간 내 5개 상품 동시 등록
   - 쿠팡이 스팸으로 간주

2. **아디다스 브랜드 미인증**
   - 브랜드 공식 인증 필요
   - 미인증 계정은 반려

3. **상품 유사성**
   - 상품명 패턴이 너무 유사
   - 동일 카테고리 반복 등록

---

## 🎯 다음 단계 (새 세션)

### 1단계: 쿠팡 Wing 반려 사유 확인

```bash
# 쿠팡 Wing 접속
https://wing.coupang.com

# 경로
상품 관리 → 반려 상품 → 반려 사유 확인
```

### 2단계: 해결 방안 적용

**반려 사유별 대응**:

| 사유 | 해결 방법 |
|------|----------|
| 브랜드 미인증 | 브랜드 필드 비우기 또는 인증 신청 |
| 상품 유사 | 상품명 패턴 완전 다양화 |
| 대량 등록 | 1개씩 시간 간격 두고 등록 |
| 이미지 저작권 | 정품 이미지 직접 촬영 |

### 3단계: 재등록 테스트

```bash
# 대기 시간 두고 1개씩 등록
python3 _scripts/daily_upload.py --count 1
# 30분 대기 후 다시 1개
```

---

## 📁 주요 파일 위치

### 스크립트
- `_scripts/auto_prdt_finder.py` - prdtNo 자동 수집
- `_scripts/image_reuse.py` - 이미지 ID 재사용
- `_scripts/daily_upload.py` - 메인 업로드 스크립트

### 설정
- `.coupang-api.json` - 쿠팡 API 키 (민감)
- `.telegram.json` - 텔레그램 설정 (민감)

### 데이터
- `_workspace/product_mapping.json` - 상품 매핑
- `_workspace/auto_prdt_list.json` - 수집된 prdtNo 목록

---

## 🚀 빠른 시작 (새 세션)

```bash
# 1. 프로젝트 이동
cd /Users/a/adidas-resell

# 2. jarvis-browser 데몬 시작
jarvis-browser daemon start

# 3. prdtNo 수집 (5개)
python3 _scripts/auto_prdt_finder.py --count 5

# 4. 상품 등록 (1개 테스트)
python3 _scripts/daily_upload.py --count 1
```

---

## 📞 참고

### 쿠팡 상품 조회 API

```bash
# 상품 상태 확인
python3 << 'EOF'
from coupang_api import CoupangClient
client = CoupangClient.from_file(".coupang-api.json")
path = f"/v2/providers/seller_api/apis/api/v1/marketplace/seller-products/{sellerProductId}"
resp = client.get(path)
print(resp.json().get("data", {}).get("statusName"))
EOF
```

### 텔레그램 알림 설정

```bash
# 설정 파일 위치
~/.telegram.json
# {"botToken": "...", "chatId": "..."}
```

---

**마지막 업데이트**: 2026-04-30
**GitHub**: https://github.com/sookangkim/adidas-resell
