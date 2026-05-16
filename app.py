import io
import os
import re
import shutil
import threading
import time
import urllib.request
import uuid
import webbrowser
import zipfile
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_file

import yt_dlp

APP_DIR = Path(__file__).parent
DOWNLOADS = APP_DIR / "downloads"
DOWNLOADS.mkdir(exist_ok=True)
BIN_DIR = APP_DIR / "bin"
FFMPEG_BIN = BIN_DIR / "ffmpeg.exe"
FFPROBE_BIN = BIN_DIR / "ffprobe.exe"

FFMPEG_URL_PRIMARY = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
FFMPEG_URL_FALLBACK = (
    "https://github.com/GyanD/codexffmpeg/releases/latest/download/"
    "ffmpeg-release-essentials.zip"
)


def _download(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "yt-dlp-wrapper/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        return resp.read()


def ensure_ffmpeg() -> str:
    """Return the directory containing ffmpeg.exe + ffprobe.exe."""
    sys_ffmpeg = shutil.which("ffmpeg")
    sys_ffprobe = shutil.which("ffprobe")
    if sys_ffmpeg and sys_ffprobe:
        return str(Path(sys_ffmpeg).parent)

    if FFMPEG_BIN.exists() and FFPROBE_BIN.exists():
        return str(BIN_DIR)

    BIN_DIR.mkdir(exist_ok=True)
    print("ffmpeg/ffprobe not found — downloading the essentials build (~90 MB, one-time)...")
    last_err: Exception | None = None
    for url in (FFMPEG_URL_PRIMARY, FFMPEG_URL_FALLBACK):
        try:
            print(f"  fetching {url}")
            data = _download(url)
            break
        except Exception as e:  # noqa: BLE001
            print(f"  failed: {e}")
            last_err = e
    else:
        raise RuntimeError(f"Could not download ffmpeg: {last_err}")

    print("  extracting ffmpeg.exe + ffprobe.exe...")
    wanted = {"ffmpeg.exe", "ffprobe.exe"}
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        for name in zf.namelist():
            base = Path(name).name
            if base in wanted:
                target = BIN_DIR / base
                with zf.open(name) as src, open(target, "wb") as dst:
                    shutil.copyfileobj(src, dst)

    missing = [n for n in wanted if not (BIN_DIR / n).exists()]
    if missing:
        raise RuntimeError(f"Archive did not contain: {', '.join(missing)}")
    print(f"  installed to {BIN_DIR}")
    return str(BIN_DIR)


FFMPEG_DIR = ensure_ffmpeg()


app = Flask(__name__)

JOBS: dict[str, dict] = {}
LOCK = threading.Lock()

SAFE_NAME = re.compile(r"[^A-Za-z0-9 ._-]+")


def safe_filename(name: str, fallback: str = "download") -> str:
    cleaned = SAFE_NAME.sub("", name or "").strip()
    return cleaned or fallback


def make_progress_hook(job_id: str):
    def hook(d):
        status = d.get("status")
        with LOCK:
            job = JOBS.get(job_id)
            if not job:
                return
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                done = d.get("downloaded_bytes", 0)
                pct = (done / total * 100) if total else 0
                job["status"] = "downloading"
                job["progress"] = round(pct, 1)
                job["speed"] = (d.get("_speed_str") or "").strip() or None
                job["eta"] = (d.get("_eta_str") or "").strip() or None
            elif status == "finished":
                job["status"] = "processing"
                job["progress"] = 99.0
                job["speed"] = None
                job["eta"] = None
    return hook


def build_ydl_opts(job_id: str, fmt: str, quality: str) -> tuple[dict, str]:
    out_template = str(DOWNLOADS / f"{job_id}.%(ext)s")
    opts: dict = {
        "outtmpl": out_template,
        "ffmpeg_location": FFMPEG_DIR,
        "noplaylist": True,
        "progress_hooks": [make_progress_hook(job_id)],
        "quiet": True,
        "no_warnings": True,
        "retries": 10,
        "fragment_retries": 10,
        "concurrent_fragment_downloads": 4,
    }

    if fmt == "mp3":
        bitrate = quality if quality in ("128", "192", "256", "320") else "320"
        opts.update({
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": bitrate,
                },
                {"key": "FFmpegMetadata"},
            ],
        })
        return opts, "mp3"

    if quality == "best":
        fmt_str = "bestvideo*+bestaudio/best"
    else:
        h = re.sub(r"\D", "", quality) or "1080"
        fmt_str = (
            f"bestvideo[height<={h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={h}]+bestaudio/best[height<={h}]"
        )
    opts.update({
        "format": fmt_str,
        "merge_output_format": "mp4",
        "postprocessors": [{"key": "FFmpegMetadata"}],
    })
    return opts, "mp4"


def run_download(job_id: str, url: str, fmt: str, quality: str) -> None:
    opts, ext = build_ydl_opts(job_id, fmt, quality)
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get("title") or "download"

        candidates = sorted(DOWNLOADS.glob(f"{job_id}.*"))
        preferred = next((c for c in candidates if c.suffix.lower() == f".{ext}"), None)
        final = preferred or (candidates[0] if candidates else None)
        if final is None:
            raise RuntimeError("Output file was not produced")

        for c in candidates:
            if c != final:
                try:
                    c.unlink()
                except OSError:
                    pass

        with LOCK:
            job = JOBS[job_id]
            job["status"] = "done"
            job["progress"] = 100.0
            job["file"] = final.name
            job["title"] = title
            job["ext"] = ext
    except Exception as e:  # noqa: BLE001
        with LOCK:
            job = JOBS.get(job_id, {})
            job["status"] = "error"
            job["error"] = str(e).splitlines()[-1] if str(e) else "unknown error"
            JOBS[job_id] = job


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/download", methods=["POST"])
def start_download():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    fmt = (data.get("format") or "mp3").lower()
    quality = (data.get("quality") or "").strip()

    if not url:
        return jsonify({"error": "URL is required"}), 400
    if fmt not in ("mp3", "mp4"):
        return jsonify({"error": "format must be mp3 or mp4"}), 400
    if not quality:
        quality = "320" if fmt == "mp3" else "best"

    job_id = uuid.uuid4().hex
    with LOCK:
        JOBS[job_id] = {
            "status": "queued",
            "progress": 0.0,
            "format": fmt,
            "quality": quality,
        }
    threading.Thread(
        target=run_download,
        args=(job_id, url, fmt, quality),
        daemon=True,
    ).start()
    return jsonify({"job_id": job_id})


@app.route("/api/status/<job_id>")
def status(job_id):
    with LOCK:
        job = JOBS.get(job_id)
        if not job:
            return jsonify({"error": "unknown job"}), 404
        return jsonify({k: v for k, v in job.items() if k != "file"})


@app.route("/api/file/<job_id>")
def get_file(job_id):
    with LOCK:
        job = JOBS.get(job_id)
        if not job or job.get("status") != "done":
            abort(404)
        filename = job["file"]
        title = job.get("title", "download")
        ext = job.get("ext", "bin")

    path = DOWNLOADS / filename
    if not path.exists():
        abort(404)
    return send_file(
        path,
        as_attachment=True,
        download_name=f"{safe_filename(title)}.{ext}",
    )


def _open_browser_when_ready(port: int) -> None:
    import socket
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                webbrowser.open(f"http://127.0.0.1:{port}")
                return
        except OSError:
            time.sleep(0.25)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    host = os.environ.get("HOST", "127.0.0.1")
    print(f"yt-dlp web wrapper running at http://{host}:{port}")
    print(f"ffmpeg dir: {FFMPEG_DIR}")
    print(f"downloads: {DOWNLOADS}")
    if os.environ.get("NO_BROWSER") != "1":
        threading.Thread(target=_open_browser_when_ready, args=(port,), daemon=True).start()
    app.run(host=host, port=port, threaded=True, debug=False)
