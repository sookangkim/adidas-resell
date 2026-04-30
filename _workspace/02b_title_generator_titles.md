# Title Generator — Product Titles

## Run Metadata
- Source: sourcing-scout (_workspace/01_) + image-capturer (_workspace/02a_) 색상코드
- Generated At: 2026-04-10
- Pattern: `아디다스 {색상} 발이 편한 {성별} 운동화`
- Total Titles: 1

## Titles

### [1] 1010122770
- **Original Model**: 이클립테인 ECLYPTAIN (참고용, 업로드에는 사용 안 함)
- **Raw Color Code**: `CBLACK/CBLACK/SILVMT` (ABC마트 상세페이지)
- **Color Resolution**:
  - `codes.split("/") = ["CBLACK", "CBLACK", "SILVMT"]`
  - `codes[0] = "CBLACK"` (메인 바디 색상)
  - 사전 매핑: `CBLACK → 블랙`
- **Detected Color**: 블랙
- **Raw Gender Hint**: 공용 (검색 결과 카드 텍스트)
- **Gender Resolution**: 공용 → 남성 (스킬 규칙: 공용은 검색 볼륨 높은 남성으로 변환)
- **Detected Gender**: 남성
- **Generated Title**: `아디다스 블랙 발이 편한 남성 운동화`
- **Length**: 22자
- **Validation**:
  - [x] 패턴 일치 (`아디다스 {색상} 발이 편한 {성별} 운동화`)
  - [x] 길이 30자 이내 (22자)
  - [x] 금칙어 없음 (정품/공식/최저가 등 미포함)
  - [x] 특수문자 없음
  - [x] 브랜드 모델명 미포함 (이클립테인, ECLYPTAIN 제거됨)
  - [x] 중복 단어 없음
  - **Result**: OK

## Skipped / Warnings
- 성별 "공용" → "남성" 변환 적용 (스킬 규칙에 따른 정상 처리, 리뷰어 참고용 기록)

## Handoff
- **To coupang-lister**: Generated Title `아디다스 블랙 발이 편한 남성 운동화` 를 쿠팡 상품명 필드에 입력
