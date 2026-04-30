---
name: web-scraping-playbook
description: "jarvis-browser를 사용한 이커머스 웹 크롤링 및 이미지 캡쳐 도메인 지식. ABC마트 DOM 구조, 안전한 셀렉터 전략, lazy-load 대응, 스크롤 캡쳐 패턴, rate limiting 규칙을 담은 sourcing-scout와 image-capturer의 참조 스킬. Note: 이 스킬은 도메인 지식만 제공하며 실제 워크플로우(어떤 순서로 에이전트를 실행할지)는 오케스트레이터가 담당한다."
---

# Web Scraping Playbook — jarvis-browser 기반 이커머스 크롤링

이 스킬은 sourcing-scout와 image-capturer 에이전트가 참조하는 도메인 지식 모음이다. **워크플로우는 포함하지 않는다** — 순수 기술 지식만.

## 1. jarvis-browser 기본 사용법

### 1-1. 데몬 시작 및 네비게이션
```bash
# 데몬 상태 확인
jarvis-browser daemon status

# 미실행이면 시작
jarvis-browser daemon start

# 페이지 이동
jarvis-browser navigate "<URL>" --json

# DOM 스냅샷 (ref 기반 요소 접근)
jarvis-browser snapshot --json
```

### 1-2. 상호작용
```bash
# 클릭
jarvis-browser click <ref> --json

# 입력
jarvis-browser fill <ref> "<value>" --json

# 스크롤
jarvis-browser scroll --direction down --json

# 스크린샷 (풀페이지)
jarvis-browser screenshot --full-page --output "<path>" --json
```

### 1-3. JSON 응답 검증 규칙
- 모든 명령에 `--json` 사용
- 응답의 `"ok": true` 확인 후 다음 단계 진행
- `"ok": false`인 경우 `"error"` 필드 파싱하여 분기

## 2. ABC마트 DOM 구조 가이드 (2026-04 실제 검증 기준)

### 2-1. 진입 URL
- **루트**: `https://abcmart.a-rt.com` ← **중요**: `www.abcmart.co.kr`은 인증서 오류, 반드시 `abcmart.a-rt.com` 사용
- 홈 네비게이션의 BRAND 메뉴는 `javascript:void(0)` 드롭다운이라 브라우저 자동화에 불안정
- **권장 방식**: 검색창에 "아디다스" 입력 후 Enter → 검색 결과 페이지가 안정적

### 2-2. 검색 결과 URL 패턴
```
https://abcmart.a-rt.com/display/search-word/result?channel=10001&searchWord=아디다스&smartSearchCheck=false&page={N}&perPage=30&pageColumn=3&sort=point&tabGubun=total&searchPageGubun=product&track=W0010
```
- `page=N` 으로 페이지네이션
- `perPage=30` 이 기본값
- URL 직접 구성이 가능 (검색창 입력 대신)

### 2-3. 검색 결과 필터 (실제 검증된 ref 예시 — 매 snapshot마다 재확인 필요)
- 브랜드 체크박스 "ADIDAS": 알파벳 A 섹션, checkbox 라벨 정확히 "ADIDAS"
- 성별 필터: checkbox "MEN" / "WOMEN" / "KIDS"
- 카테고리 신발: 카테고리 list 아래 "신발" 섹션의 "전체" checkbox
- 필터 체크 후 URL이 자동으로 갱신되며 리로드됨 → snapshot 재호출 필요

### 2-4. 상품 카드 구조 (검색 결과 페이지)
```
listitem:
  - img "신발"                                              ← 카테고리 아이콘 (텍스트 추출 불가)
  - text "아디다스 {성별} {모델명} {가격}원"                ← 모든 메타데이터가 한 텍스트
  - img "아이콘0", "아이콘1", "아이콘2"                     ← 배지들 (신상/무료배송 등)
  - link:
    - /url: /product?prdtNo={prdtNo}&rcmdProdYn=N          ← 상품 상세 링크
```

**텍스트 파싱 정규식** (파이썬/JS 공통):
```
^아디다스\s+(?P<gender>공용|키즈|남성|여성)\s+(?P<model>.+?)\s+(?:(?P<listPrice>[\d,]+)원\s+)?(?P<salePrice>[\d,]+)\s+원(?:\s+\[(?P<discount>\d+)%\])?$
```

**성별 키워드 매핑**:
- "공용" → 본 하네스 규칙상 "남성"으로 변환 (title-generator에서 처리)
- "키즈" → "아동"
- "남성", "여성" → 그대로

### 2-5. 상품 상세 페이지 구조 (`/product?prdtNo=...`)

| 요소 | 접근 방법 |
|------|-----------|
| 브랜드 | text "ABC-MART" 다음 link "아디다스" (ref 예: e44) |
| 모델명 | 브랜드 하단 text, 예: "이클립테인 ECLYPTAIN" |
| 상품코드 | listitem "상품코드 : 1010122770" |
| 스타일코드 | listitem "스타일코드 : KH8658" |
| **색상코드** | **listitem "색상코드 : CBLACK/CBLACK/SILVMT"** ← 아디다스 내부 코드, 별도 매핑 필요 |
| 판매가 | text "79,000원" |
| 사이즈 | row "사이즈..." 하의 button 들 (220, 225, ...) |
| 카테고리 경로 | breadcrumb: 신발 > 스니커즈 > 라이프스타일 등 |
| 메인 이미지 | `img "MAIN"` alt 텍스트, 실제 src는 snapshot으로 안 보임 → screenshot 사용 |
| 서브 이미지 | `img "SUB 1"`, `"SUB 2"`, `"SUB 3"`, `"SUB 4"` |
| 상세 이미지 | 본문 하단 `img "PC_1200_ADIDAS.png"` 및 `img "{prdtNo}"` |
| 같은 모델 다른 색상 | "스타일컬러" row의 link "MAIN" 들 — 각각 다른 prdtNo |

### 2-6. 페이지네이션
- URL 파라미터 `page=N` 직접 변경이 가장 안정적
- 검색 결과 페이지 하단 pagination UI 클릭도 가능하나 URL 조작이 더 빠름

## 3. 안전한 셀렉터 전략

1. **snapshot으로 ref 사용이 최우선** — CSS 셀렉터 하드코딩 최소화
2. 셀렉터가 필요하면 **시맨틱 속성**(aria-label, data-*, name) 먼저
3. 클래스명은 난독화 가능성 있음 → 텍스트 매칭이나 구조 매칭으로 대체
4. 페이지 리로드/AJAX 후에는 **반드시 snapshot 다시** — 이전 ref 무효

## 4. Lazy-Load 이미지 대응

많은 이커머스가 lazy-load를 사용한다. 풀페이지 캡쳐 전:

```
1. 페이지 로드 완료 (snapshot 성공)
2. 페이지 하단까지 스크롤 (document.body.scrollHeight)
3. 2초 대기 (이미지 로딩)
4. 페이지 상단으로 복귀
5. 1초 대기 (viewport 안정화)
6. 풀페이지 스크린샷
```

jarvis-browser로는 `scroll --direction down`을 여러 번 반복 → `scroll --direction top` → screenshot.

## 5. 풀페이지 캡쳐 vs 영역 캡쳐

- **풀페이지**: 상세페이지가 한 덩어리로 길 때. `screenshot --full-page`
- **영역 캡쳐**: 상세 영역만 필요할 때. 특정 ref의 `boundingBox` 기반
- ABC마트 상세페이지는 보통 한 덩어리 이미지+설명이므로 풀페이지 권장

## 6. Rate Limiting 규칙

- 연속 요청: **최소 500ms 간격**
- 페이지 전환 후 내부 동작: **최소 1초 대기**
- 500 에러 또는 429 응답: **5초 대기** 후 1회 재시도
- 동일 IP 연속 100회 초과 시 일시 중단 권장

## 7. 이미지 저장 규칙

- 포맷: PNG (투명도 보존, 쿠팡 호환)
- 파일명: `{product_id}/thumbnail.png`, `{product_id}/detail.png`
- 경로 생성: 저장 전 부모 디렉토리 존재 확인
- 최소 크기 검증: 10KB 미만이면 실패로 간주 (공백 페이지 가능성)
- 최대 크기 가이드: 쿠팡 업로드 한도 10MB. 초과 시 리사이즈 필요

## 8. 흔한 실패 패턴과 복구

| 증상 | 원인 | 복구 |
|------|------|------|
| snapshot이 빈 결과 반환 | SPA 초기 렌더 안 끝남 | 2초 대기 후 재시도 |
| 클릭 후 아무 반응 없음 | ref 만료 (DOM 변경) | snapshot 재호출 후 새 ref로 클릭 |
| 이미지가 0바이트 | lazy-load 미완료 | 하단 스크롤 후 재캡쳐 |
| 네비게이션이 로그인 페이지로 리다이렉트 | 세션 만료 / 봇 감지 | 사용자에게 수동 처리 요청 |
| 페이지 타임아웃 | 네트워크 / 서버 | 5초 대기 → 1회 재시도 |
| 셀렉터 깨짐 | 사이트 리뉴얼 | snapshot으로 새 구조 탐색 |

## 9. 쿠팡 Wing 특수 고려사항 (coupang-lister용)

- Wing URL: `https://wing.coupang.com`
- 로그인은 반드시 **사용자가 수동**으로 (2FA/캡챠 때문에 자동화 불가)
- 상품 등록 경로: "상품관리" → "상품 등록"
- 이미지 업로드 필드: `<input type="file">` — jarvis-browser의 file upload 명령 필요
- 각 단계마다 snapshot으로 현재 상태 확인 (Wing은 페이지 내 리로드가 잦음)

## Out of Scope

- 이 스킬은 기술 지식만 다룬다
- 어떤 에이전트가 언제 실행될지, 어느 파일로 데이터를 주고받을지는 **오케스트레이터 스킬** 참조
- 특정 상품의 가격/재고 판단 로직은 **title-generator / coupang-lister** 책임
