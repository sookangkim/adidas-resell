"""텔레그램 알림 모듈.

사용법:
    from telegram_notify import send_message, send_daily_report, send_sync_report
    send_message("테스트 메시지")
"""
import json
import urllib.request
import urllib.parse

TELEGRAM_CONFIG = "/Users/a/adidas-resell/.telegram.json"


def _load_config():
    with open(TELEGRAM_CONFIG, "r") as f:
        return json.load(f)


def send_message(text, parse_mode="HTML"):
    """텔레그램 메시지 전송."""
    cfg = _load_config()
    url = f"https://api.telegram.org/bot{cfg['botToken']}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": cfg["chatId"],
        "text": text,
        "parse_mode": parse_mode,
    }).encode()
    try:
        req = urllib.request.Request(url, data=data)
        resp = urllib.request.urlopen(req, timeout=10)
        return json.loads(resp.read())
    except Exception as e:
        print(f"[Telegram] 전송 실패: {e}")
        return None


def send_daily_report(results, total_time_sec=0):
    """일일 업로드 결과 보고."""
    success = [r for r in results if "sellerProductId" in r]
    failed = [r for r in results if "error" in r]

    lines = [
        "📦 <b>일일 상품 업로드 완료</b>",
        "",
        f"✅ 성공: <b>{len(success)}건</b> / ❌ 실패: {len(failed)}건",
        f"⏱ 소요: {total_time_sec}초",
        "",
    ]

    for r in success:
        price = f"₩{r['price']:,}" if r.get("price") else ""
        sizes = f"{r['sizes']}사이즈" if r.get("sizes") else ""
        lines.append(f"✅ {r['title'][:35]}")
        lines.append(f"   {price} | {sizes}")
        if r.get("abc_url"):
            lines.append(f"   원본: {r['abc_url']}")
        sid = r.get("sellerProductId")
        if sid and sid != "DRY_RUN":
            lines.append(f"   쿠팡: https://wing.coupang.com/tenants/seller-web/vendor-inventory/list?searchKeywordType=SELLER_PRODUCT_ID&searchKeywords={sid}")
        lines.append("")

    for r in failed:
        lines.append(f"❌ {r.get('prdtNo', '?')} — {r.get('error', '')[:50]}")

    if not success and not failed:
        lines.append("📭 업로드할 신규 상품이 없습니다.")

    send_message("\n".join(lines))


def send_sync_report(updated, errors, skipped):
    """재고 동기화 결과 보고."""
    lines = [
        "🔄 <b>재고 동기화 완료</b>",
        "",
        f"✅ 업데이트: <b>{updated}건</b>",
        f"❌ 에러: {errors}건",
        f"⏭ 스킵: {skipped}건",
    ]
    send_message("\n".join(lines))


def send_approval_alert(product_name, coupang_url, abc_url=None):
    """심사 승인 알림."""
    lines = [
        "🎉 <b>상품 승인 완료!</b>",
        "",
        f"📌 {product_name}",
        f"🔗 쿠팡: {coupang_url}",
    ]
    if abc_url:
        lines.append(f"🔗 원본: {abc_url}")
    send_message("\n".join(lines))


if __name__ == "__main__":
    # 테스트
    send_message("🔔 <b>텔레그램 알림 테스트</b>\n\n아디다스 리셀 파이프라인 알림이 정상 작동합니다.")
