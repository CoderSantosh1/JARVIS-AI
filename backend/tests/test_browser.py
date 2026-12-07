import http.server
import socketserver
import threading
import pytest

from app.tools.browser import BrowserManager


@pytest.mark.asyncio
async def test_browser_navigation_and_screenshot():
    class QuietHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html><head><title>JARVIS Test Page</title></head><body><h1>Hello JARVIS</h1></body></html>")

        def log_message(self, format, *args):
            pass

    server = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    bm = BrowserManager()
    try:
        start_res = await bm.start(headless=True)
        assert start_res["ok"] is True
        nav_res = await bm.navigate(f"http://127.0.0.1:{port}/")
        assert nav_res["ok"] is True
        assert nav_res["verified"] is True
        assert nav_res["title"] == "JARVIS Test Page"
        assert "Hello JARVIS" in nav_res["excerpt"]

        shot_res = await bm.screenshot("test_browser_page.png")
        assert shot_res["ok"] is True
        assert shot_res["verified"] is True
    finally:
        await bm.close()
        server.shutdown()
        server.server_close()
