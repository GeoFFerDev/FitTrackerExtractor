"""FitTracker stream resolver.

Tiny service: GET /resolve?videoId=<id> returns {"url": "<audio url>", "mimeType": ...}.
Runs yt-dlp on the server so the web app (browser) can play real audio streams.
"""
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import yt_dlp

PORT = int(os.environ.get("PORT", "8000"))
ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")


def resolve(video_id: str):
    """Return (url, mime_type, title, duration) for an audio stream, or None."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
        "nocheckcertificate": True,
        "extractor_args": {"youtube": {"player_client": ["android_vr", "web_safari", "web"]}},
    }
    urls = [f"https://www.youtube.com/watch?v={video_id}"]
    with yt_dlp.YoutubeDL(opts) as ydl:
        for url in urls:
            try:
                info = ydl.extract_info(url, download=False)
            except Exception:
                continue
            if not info:
                continue
            formats = info.get("formats") or []
            audio = [f for f in formats if f.get("acodec") not in (None, "none") and f.get("url")]
            audio.sort(key=lambda f: (f.get("abr") or 0), reverse=True)
            if audio:
                best = audio[0]
                return {
                    "url": best["url"],
                    "mimeType": best.get("mime_type") or "audio/webm",
                    "title": info.get("title"),
                    "duration": best.get("duration") or info.get("duration"),
                }
            if info.get("url"):
                return {"url": info["url"], "title": info.get("title")}
    return None


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send(200, {"ok": True})
            return
        if parsed.path != "/resolve":
            self._send(404, {"error": "not found"})
            return
        video_id = (parse_qs(parsed.query).get("id") or [""])[0]
        if not re.match(ID_RE, video_id):
            self._send(400, {"error": "invalid id"})
            return
        try:
            result = resolve(video_id)
        except Exception as e:  # noqa: BLE001
            result = None
            err = str(e)[:200]
        if result:
            self._send(200, result)
        else:
            self._send(502, {"error": "could not resolve stream"})

    def log_message(self, fmt, *args):  # keep logs quiet
        return


if __name__ == "__main__":
    print(f"resolver listening on 0.0.0.0:{PORT}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
