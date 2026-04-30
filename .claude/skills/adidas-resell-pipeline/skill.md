---
name: adidas-resell-pipeline
description: "ABC마트 아디다스 신발을 크롤링·캡쳐하여 쿠팡에 자동 리스팅하는 5인 에이전트 파이프라인. '아디다스 소싱해서 쿠팡에 올려줘', 'ABC마트 신발 리스팅', '아디다스 리셀 파이프라인' 같은 요청에 이 스킬을 사용한다. Note: 가격 책정 전략, 쿠팡 광고 설정, CS 응대, 물류 연동, 저작권 법적 검토는 이 스킬의 범위가 아니다."
---

# Adidas Resell Pipeline — ABC Mart → Coupang 자동화

## Execution Mode

**Agent Team** — 5명의 전문 에이전트(4 workers + 1 reviewer)가 SendMessage로 통신하고 `_workspace/` 파일로 산출물을 교환한다.

## Business Rules (고정)

1. **진입점**: `https://abcmart.a-rt.com` (NOT `www.abcmart.co.kr` — 인증서 오류)
2. **검색 방식**: 검색창에 "아디다스" 입력 또는 검색 결과 URL 직접 이동
3. **상품명 패턴 (v2)**: `[아디다스] {메인색상} {보조색상} {성별}용 {수식어} {신발유형}` — korean-product-naming 스킬 참조
   - **모든 상품명은 반드시 고유** (중복 금지)
   - **이미지 시각 분석 필수** (색상·소재·형태 판단)
   - **브랜드 모델명 절대 금지**
4. **가격 공식**: `쿠팡가 = round(ABC마트 판매가 × 1.3 / 100) × 100` (할인가 기준, 100원 단위)
5. **쿠팡 등록**: Open API HMAC 인증 POST (Wing UI 자동화 불가)
   - Credentials: `.coupang-api.json`
   - vendorUserId: `cbjilike`
   - 출고지 코드: `23135375` / 반품지 코드: `1002287778`
   - 남성 카테고리: `67983` / 여성: `67959` / 키즈: `70228`
6. **등록 모드**: 기본 `requested: true` (판매요청). draft는 사용자 명시 시에만

## Agent Roster

| Order | Agent | File | Role | Type |
|-------|-------|------|------|------|
| 1 | sourcing-scout | `agents/sourcing-scout.md` | ABC마트 크롤링 | Worker |
| 2a | image-capturer | `agents/image-capturer.md` | 이미지 캡쳐 (병렬) | Worker |
| 2b | title-generator | `agents/title-generator.md` | 상품명 생성 (병렬) | Worker |
| 3 | coupang-lister | `agents/coupang-lister.md` | 쿠팡 업로드 | Worker |
| 4 | qa-reviewer | `agents/qa-reviewer.md` | 크로스 검증 | Reviewer |

**DAG**: `sourcing-scout → [image-capturer ∥ title-generator] → coupang-lister → qa-reviewer`

## Workflow

### Phase 1: Preparation

1. **사용자 입력 파싱**:
   - 타겟 수량 (기본 10개)
   - 성별 필터 (남/여/공용/전체, 기본 전체)
   - 가격 범위 (선택, 기본 없음)
   - 카테고리 세부 (러닝/라이프스타일/농구 등, 기본 전체)
   - 쿠팡 업로드 모드 (draft 임시저장 / submitted 바로등록, **기본 draft**)

2. **전제 조건 확인**:
   - `jarvis-browser daemon status`로 데몬 실행 중인지 확인. 미실행 시 `jarvis-browser daemon start`
   - 쿠팡 Wing 세션 쿠키 유효성 확인. 만료 시 사용자에게 수동 로그인 요청

3. **작업 공간 생성**:
   - `_workspace/` 디렉토리 존재 확인 (없으면 생성)
   - `_workspace/assets/` 이미지 저장 경로 준비
   - 사용자 입력을 `_workspace/00_input.md`에 저장

4. **기존 파일 처리**:
   - `_workspace/01_...` 등 이전 실행 산출물이 있으면 사용자에게 "이어하기 / 새로시작" 문의
   - 이어하기 선택 시 해당 단계부터 재개 (예: 01_이 있으면 02부터)

### Phase 2: Team Assembly and Execution

| Order | Task | Owner | Dependencies | Deliverable |
|-------|------|-------|--------------|-------------|
| 1 | ABC마트 크롤링 | sourcing-scout | - | `01_sourcing_scout_product_list.md` |
| 2a | 이미지 캡쳐 | image-capturer | 1 | `02a_image_capturer_assets.md` + `assets/{id}/*.png` |
| 2b | 상품명 생성 | title-generator | 1 | `02b_title_generator_titles.md` |
| 3 | 쿠팡 업로드 | coupang-lister | 2a, 2b | `03_coupang_lister_upload_report.md` |
| 4 | QA 검증 | qa-reviewer | 3 | `04_qa_reviewer_review_report.md` |

**Tasks 2a and 2b run in parallel** — 서로의 산출물에 의존하지 않으므로 동시 실행.

**비가역 액션 체크포인트**: coupang-lister가 `submitted` 모드로 실행될 때는 Phase 2 시작 전 사용자에게 최종 확인 (AskUserQuestion). 기본 `draft` 모드에서는 자동 진행.

### Phase 3: Integration

1. **산출물 검증**:
   - `_workspace/` 내 4개 리포트 파일 존재 확인
   - qa-reviewer가 FAIL 판정 시 해당 에이전트 재실행 (최대 2라운드)
2. **Must Fix 처리 확인**: reviewer가 지적한 Must Fix 이슈가 모두 해소되었는지 검증
3. **사용자 리포트**: 다음 요약을 사용자에게 제시
   - 총 N개 상품 중 M개 성공, F개 실패
   - draft 저장된 상품 수 (사용자 수동 제출 필요)
   - Pending User Actions 리스트
   - `_workspace/04_qa_reviewer_review_report.md` 경로 안내

## Scope-Based Modes

| Request Pattern | Mode | Agents |
|-----------------|------|--------|
| "전체 파이프라인 실행" / "ABC마트 아디다스 쿠팡에 올려줘" | **Full Pipeline** | 5명 전체 |
| "ABC마트 아디다스 목록만 뽑아줘" | **Scout Only** | sourcing-scout + qa-reviewer |
| "이미 크롤링했는데 캡쳐만" | **Capture Only** | image-capturer + qa-reviewer |
| "이미지는 있고 상품명만 뽑아줘" | **Title Only** | title-generator + qa-reviewer |
| "다 준비됐고 쿠팡에 올리기만" | **Upload Only** | coupang-lister + qa-reviewer |

## Data Transfer Protocol

| Strategy | Method | Purpose |
|----------|--------|---------|
| File-based | `_workspace/NN_*.md` + `_workspace/assets/` | 주 산출물 및 이미지 파일 |
| Message-based | SendMessage between agents | 완료 통지, 실시간 이슈 공유 |
| Task-based | TaskCreate/TaskUpdate | 파이프라인 진행 상태 추적 |

## Error Handling

| Error | Strategy |
|-------|----------|
| 사용자 입력 누락 (타겟 수량·필터) | 기본값 적용 (10개, 필터 없음, draft 모드) + 입력 파일에 "default" 표기 |
| jarvis-browser daemon 미실행 | `jarvis-browser daemon start` 자동 실행 → 재시도 |
| 쿠팡 Wing 세션 만료 | 사용자에게 수동 로그인 요청 → 완료 확인 후 재개 |
| 특정 에이전트 실패 | 1회 재시도 → 실패 시 해당 단계 skip하고 리뷰어에 Must Fix로 전달 |
| Must Fix in review | 재작업 (최대 2라운드) → 초과 시 FAIL로 마감 + 사용자에게 위임 |
| 이미지 캡쳐 0건 | 파이프라인 중단, orchestrator가 사용자에게 보고 |

## Test Scenarios

### Happy Path
**Prompt**: "ABC마트에서 아디다스 남성 운동화 5개 소싱해서 쿠팡에 임시저장해줘"
**Expected**:
- `00_input.md`: 수량=5, 성별=남성, 모드=draft
- `01_sourcing_scout_product_list.md`: 5개 상품
- `02a_image_capturer_assets.md`: 5개 × (thumbnail + detail)
- `02b_title_generator_titles.md`: 5개 × "아디다스 {색상} 발이 편한 남성 운동화"
- `03_coupang_lister_upload_report.md`: 5개 draft 저장
- `04_qa_reviewer_review_report.md`: PASS

### Existing File Flow
**Prompt**: "아까 뽑아둔 아디다스 목록 가지고 쿠팡에 올려줘"
**Expected**:
- `_workspace/01_...`, `02a_...`, `02b_...`가 이미 존재함을 감지
- sourcing-scout, image-capturer, title-generator skip
- coupang-lister + qa-reviewer만 실행
- 스킵된 에이전트는 review report에 "skipped (reused existing)"로 표기

### Error Flow
**Prompt**: "ABC마트 아디다스 리셀 해줘"
**Expected**:
- 모호한 입력 — orchestrator가 AskUserQuestion으로 수량/성별/모드 확인
- 사용자가 응답하지 않으면 기본값(10개, 전체, draft)으로 진행
- jarvis-browser 미실행 시 자동 start 시도, 실패하면 사용자에게 친절한 에러 메시지
