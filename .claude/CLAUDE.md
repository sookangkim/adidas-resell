# Adidas Resell Pipeline Harness

ABC마트 공식 홈페이지의 아디다스 신발을 소싱하여 쿠팡에 자동 리스팅하는 5인 에이전트 팀 파이프라인. 크롤링 → 이미지 캡쳐 → 상품명 생성 → 쿠팡 등록 → QA 검증까지 한 번에 수행한다.

## Structure

```
.claude/
  agents/
    sourcing-scout.md     -- ABC마트 아디다스 신발 목록 크롤링
    image-capturer.md     -- 썸네일/상세페이지 이미지 캡쳐
    title-generator.md    -- 색상·성별 기반 한국어 상품명 생성
    coupang-lister.md     -- 쿠팡 판매자 센터에 상품 등록
    qa-reviewer.md        -- 크로스 검증 및 최종 리뷰
  skills/
    adidas-resell-pipeline/
      skill.md            -- 오케스트레이터 (5-phase workflow)
    web-scraping-playbook/
      skill.md            -- 확장 스킬: jarvis-browser 활용, DOM 전략
    korean-product-naming/
      skill.md            -- 확장 스킬: 한국어 상품명 공식, 키워드 사전
  CLAUDE.md               -- This file
```

## Usage

`/adidas-resell-pipeline` 스킬을 트리거하거나 자연어로:
- "ABC마트 아디다스 신발 10개 소싱해서 쿠팡에 올려줘"
- "아디다스 리셀 파이프라인 실행해줘"
- "ABC마트 새로 들어온 아디다스 신발들 쿠팡에 리스팅해줘"

## Deliverables

모든 산출물은 `_workspace/` 디렉토리에 저장됩니다:

- `00_input.md` — 사용자 입력 정리 (타겟 URL, 수량, 필터 조건)
- `01_sourcing_scout_product_list.md` — 크롤링한 신발 목록 (model, URL, 기본 정보)
- `02a_image_capturer_assets.md` — 캡쳐된 이미지 경로 매니페스트
- `02b_title_generator_titles.md` — 생성된 한국어 상품명
- `03_coupang_lister_upload_report.md` — 쿠팡 등록 결과
- `04_qa_reviewer_review_report.md` — 최종 리뷰 리포트

## Prerequisites

- **jarvis-browser** 데몬 실행 필요 (`jarvis-browser daemon start`)
- **쿠팡 판매자 센터** 로그인 세션 필요
- 캡쳐 이미지 저장 경로: `_workspace/assets/{product_id}/`

## Scope

이 하네스는 다음을 포함한다:
- ABC마트 아디다스 상세페이지 크롤링 (meta 태그 + og:image 활용)
- 상품 이미지 시각 분석 → 색상·소재·형태 기반 고유 상품명 생성
- 상품명 패턴: `[아디다스] {메인색상} {보조색상} {성별}용 {수식어} {신발유형}` — 매 상품 고유, 모델명 금지
- 쿠팡 Open API (HMAC 인증)를 통한 직접 상품 등록

**Out of Scope:**
- 가격 책정 전략, 마진 계산, 재고 관리
- 쿠팡 광고/프로모션 설정
- 고객 문의(CS) 응대
- 실제 상품 배송/물류 연동
- 저작권 및 상표권 법적 검토 (사용자 책임)
