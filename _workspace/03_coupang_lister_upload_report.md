# Coupang Lister — Upload Report (DRY RUN — BLOCKED)

## Run Metadata
- Target: 쿠팡 Wing (판매자 센터)
- Started At: 2026-04-10
- Status: **BLOCKED — 세션 만료**
- Mode: draft (의도)
- Total Products: 1 (의도)
- Successful: 0
- Failed: 0
- Blocked: 1

## Pending Products (준비 완료, 업로드 대기)

### [1] 1010122770
- **Title**: `아디다스 블랙 발이 편한 남성 운동화`
- **ABC Price**: 79,000원 (할인가)
- **Coupang Price**: **102,700원** (79,000 × 1.3, 100원 단위)
- **Thumbnail**: `_workspace/assets/1010122770/thumbnail.png`
- **Detail Images**: 8 files (detail_01.png ~ detail_08.png)
- **Category (제안)**: 패션의류/잡화 > 신발 > 운동화
- **Brand**: 아디다스
- **Gender**: 남성
- **Status**: pending — 쿠팡 Wing 로그인 필요

## Block Reason
`https://wing.coupang.com/tenants/seller-web/vendor-inventory/formV2` 접근 시
→ SSO 리다이렉트: `xauth.coupang.com/auth/realms/seller/...`
→ 제목: "Sign in to seller"
→ 세션이 만료되어 재로그인 필요

## Next Action Required
사용자가 쿠팡 Wing에 수동으로 재로그인한 후 "이어서 진행" 지시
