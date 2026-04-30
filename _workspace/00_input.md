# Pipeline Input — Dry Run 1

## Run Metadata
- Mode: **Dry Run**
- Started At: 2026-04-10
- Pipeline: adidas-resell-pipeline

## User Configuration
- **Target Count**: 1 (단일 상품 드라이런)
- **Gender Filter**: 없음 (무엇이든 OK, 첫 번째 신발 상품)
- **Category Filter**: 신발 (ADIDAS 브랜드 필수)
- **Price Range**: 없음
- **Coupang Upload Mode**: `draft` (임시저장) — 판매 시작은 사용자 수동 확인 후

## Business Rules
- 진입 URL: `https://abcmart.a-rt.com`
- 상품명 패턴: `아디다스 {색상} 발이 편한 {성별} 운동화`
- 가격 공식: `round(ABC 판매가 × 1.3 / 100) × 100`
- 등록 경로: `https://wing.coupang.com/tenants/seller-web/vendor-inventory/formV2`

## Prerequisites Verified
- [x] jarvis-browser daemon 가동 중
- [x] ABC마트 abcmart.a-rt.com 접속 확인
- [x] 쿠팡 Wing 로그인됨 (판매자: 채지원)

## Success Criteria
1. 상품 1개의 prdtNo, 모델명, 판매가, 성별 힌트 수집 완료
2. 썸네일 + 상세 이미지 최소 1장 이상 캡쳐
3. 색상코드를 한글로 정확히 매핑 (예: CBLACK → 블랙)
4. 상품명이 패턴 `아디다스 {색상} 발이 편한 {성별} 운동화`를 정확히 준수
5. 쿠팡 Wing에 draft 저장 성공 (판매 시작 전)
6. QA reviewer가 PASS 판정
