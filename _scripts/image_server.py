"""로컬 이미지 서버 - 프록시 이미지를 HTTP로 제공.

쿠팡이 외부 URL을 요구하므로, 로컬 다운로드 이미지를 HTTP로 노출합니다.

사용법:
    python3 image_server.py &
    # 백그라운드로 실행, http://localhost:8000/proxy/{filename} 접근 가능
"""
import http.server
import socketserver
import os
import sys
from pathlib import Path

PORT = 8000
PROXY_DIR = Path("/Users/a/adidas-resell/_workspace/assets/proxy")


class ProxyImageHandler(http.server.SimpleHTTPRequestHandler):
    """프록시 이미지 전용 핸들러."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(PROXY_DIR), **kwargs)

    def end_headers(self):
        # CORS 헤더 추가
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET")
        self.send_header("Cache-Control", "public, max-age=31536000")
        super().end_headers()


def start_server(port=PORT, daemon=False):
    """이미지 서버 시작."""
    PROXY_DIR.mkdir(parents=True, exist_ok=True)

    if daemon:
        # 데몬 모드: stdout/stderr를 파일로 리다이렉트
        log_path = Path("/Users/a/adidas-resell/_workspace/logs/image_server.log")
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # fork를 사용한 데몬화 (macOS/linux)
        try:
            pid = os.fork()
            if pid > 0:
                # 부모 프로세스: PID 반환
                print(f"이미지 서버 시작 (PID: {pid}), 포트: {port}")
                print(f"로그: {log_path}")
                print(f"URL: http://localhost:{port}/")
                return pid
        except OSError as e:
            print(f"데몬 시작 실패: {e}")
            return None

    # 자식 프로세스 또는 일반 모드
    with socketserver.TCPServer(("", port), ProxyImageHandler) as httpd:
        print(f"이미지 서버 실행 중: http://localhost:{port}/")
        print(f"디렉토리: {PROXY_DIR}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n서버 종료")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="로컬 이미지 프록시 서버")
    parser.add_argument("--daemon", action="store_true", help="백그라운드 실행")
    parser.add_argument("--port", type=int, default=PORT, help="포트 번호")
    args = parser.parse_args()

    start_server(port=args.port, daemon=args.daemon)
