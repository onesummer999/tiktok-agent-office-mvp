"""Hardened local-only static HTTP server for Creator Studio TikTok Agent Office MVP.
2026 KISA Web Service & Web Application baseline:
- 127.0.0.1 loopback binding only
- Directory listing disabled (403)
- Server banner hidden
- GET / HEAD methods only (405 for others)
- Strict CSP (script-src 'self', style-src 'self', connect-src 'none') and security headers
"""
import http.server
import os
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
WEBROOT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "output")

CSP_HEADER = (
    "default-src 'none'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' blob:; "
    "connect-src 'none'; "
    "font-src 'self'; "
    "media-src 'none'; "
    "object-src 'none'; "
    "worker-src 'none'; "
    "child-src 'none'; "
    "frame-src 'none'; "
    "frame-ancestors 'none'; "
    "manifest-src 'none'; "
    "base-uri 'none'; "
    "form-action 'none';"
)

BLOCKED_SUFFIXES = (".ps1", ".py", ".json", ".md", ".env", "_headers", ".bak", ".log")


class HardenedHandler(http.server.SimpleHTTPRequestHandler):
    server_version = ""
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEBROOT, **kwargs)

    def version_string(self):
        return ""

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP_HEADER)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-XSS-Protection", "0")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=(), accelerometer=(), gyroscope=(), magnetometer=()")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("X-DNS-Prefetch-Control", "off")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def list_directory(self, path):
        self.send_error(403, "Forbidden")
        return None

    def send_head(self):
        clean_path = self.path.split("?", 1)[0].lower()
        if "/." in clean_path or clean_path.endswith(BLOCKED_SUFFIXES):
            self.send_error(403, "Forbidden")
            return None
        return super().send_head()

    def do_POST(self):
        self.send_error(405, "Method Not Allowed")

    def do_PUT(self):
        self.send_error(405, "Method Not Allowed")

    def do_DELETE(self):
        self.send_error(405, "Method Not Allowed")

    def do_PATCH(self):
        self.send_error(405, "Method Not Allowed")

    def do_OPTIONS(self):
        self.send_error(405, "Method Not Allowed")

    def do_TRACE(self):
        self.send_error(405, "Method Not Allowed")


if __name__ == "__main__":
    with http.server.ThreadingHTTPServer(("127.0.0.1", PORT), HardenedHandler) as httpd:
        print(f"Serving hardened local dashboard on http://127.0.0.1:{PORT}/dashboard.html", flush=True)
        httpd.serve_forever()
