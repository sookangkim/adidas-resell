# Session Handover — 2026-04-14

## 현재 상태: **파이프라인 전면 중단**

쿠팡 Wing에서 **전체 상품 노출금지(exposureStatus=DISALLOWED)** 제재가 걸림. 100개+ 상품이 "판매중지" 라벨로 잡힘. 사용자가 **스토어 재개 신청** 접수한 상태. 재개 승인 통보 후 재개.

---

## 이번 세션에서 완료한 작업

### 1. 권한 문제 근본 해결 (TCC)
launchd가 macOS TCC로 `~/Desktop/` 접근 차단되어 매일 10시 자동 업로드가 계속 실패하던 문제 해결.

| 조치 | 변경 전 | 변경 후 |
|---|---|---|
| 프로젝트 위치 | `~/Desktop/프로젝트/아디다스리셀/` | `~/adidas-resell/` |
| jarvis-browser 소스 | `~/Desktop/프로젝트/자비스/` | `~/jarvis/` (npm link 재연결 완료) |
| 경로 하드코딩 | 16개 `.py` + 2개 plist | `sed`로 일괄 치환 |
| stdout buffering | 없음 → 로그 지연 | plist에 `PYTHONUNBUFFERED=1` 추가 |

### 2. Desktop symlink (현재 Claude 세션 유지용)
```
~/Desktop/프로젝트/아디다스리셀 → ~/adidas-resell
```
Claude Code CLI가 세션 시작 시점의 CWD 존재를 체크하는 문제 우회용. **다음 세션에서는 `cd ~/adidas-resell`로 시작하고 이 symlink는 제거해도 됨.**

### 3. 텔레그램 알림 개선
- `send_daily_report`: 쿠팡 Wing 목록 검색 URL 추가
  `.../vendor-inventory/list?searchKeywordType=SELLER_PRODUCT_ID&searchKeywords={sid}`
  (이전에는 `formV2?...`로 신규등록 폼으로 잘못 이동)
- `send_approval_alert`: 원본 ABC마트 URL 추가 파라미터
- `daily_upload.py`의 승인 모니터링 dict 구조 수정 (`{sid: {title, abc_url}}`)

### 4. 엔드투엔드 검증 성공
15:22 launchd 실행: 5건 전원 등록 성공 (sellerProductId 16153366398~16153368033). 이후 쿠팡 제재 발견.

---

## 중단된 launchd 작업

```
com.adidas-resell.daily-upload      (매일 10:00)
com.adidas-resell.sync-inventory    (3일마다)
```

plist 파일은 그대로 `~/Library/LaunchAgents/`에 남아 있음. 재개 시:
```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.adidas-resell.daily-upload.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.adidas-resell.sync-inventory.plist
```

---

## 재개 시 첫 번째로 확인할 것

1. **쿠팡 Wing 제재 해제 확인** — `exposureStatus=DISALLOWED` 필터로 0건 나오는지 체크
2. **Wing 공지/메일에서 제재 사유 확인** — 같은 원인이 재발하지 않도록
3. **추정 재발 원인 후보 (확정 전까지 정책 재검토 필요)**
   - 단기 대량 등록 (오늘만 10건을 15분 내)
   - "아디다스" 브랜드 미인증 등록
   - ABC마트 이미지 URL 직접 사용 (저작권)
   - 유사한 패턴의 상품명 반복 (`[아디다스] 색상+수식어+신발유형`)

## 재개 전 권장 조정 (재발 방지)

- `UPLOAD_COUNT` 하루 2~3건으로 축소
- 등록 간 `sleep` 시간 확대 (현재 2초 → 30초+)
- 브랜드를 "아디다스"에서 빈 문자열로 변경 검토
- 상품명 패턴 더 다양화 또는 랜덤 시드 강화

---

## 오늘 등록된 상품 (10건, 모두 제재 대상에 포함될 가능성)

### 15:07 실행
- 16153336500, 16153336704, 16153336919, 16153337229, 16153337601

### 15:22 실행
- 16153366398, 16153367008, 16153367516, 16153367802, 16153368033

관련 매핑: `_workspace/product_mapping.json`, 로그: `_workspace/logs/daily_2026041{3,4}_*.json`
