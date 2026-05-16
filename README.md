# yt-dlp_wrapper

A tiny, friendly web UI around [yt-dlp](https://github.com/yt-dlp/yt-dlp) for
turning a YouTube (or other supported site) URL into an **MP3** or **MP4** file
on your machine. Runs locally on `127.0.0.1:5000`, no account, no upload, no
tracking.

The goal: paste a URL → pick a format → click → get a file. That's it.

```
┌──────────────────────────────────────────┐
│  YouTube → MP3 / MP4                     │
│  ┌──────────────────────────────────┐    │
│  │ https://www.youtube.com/...      │    │
│  └──────────────────────────────────┘    │
│  [ MP3 (audio) ]   [ MP4 (video) ]       │
│  Quality:  320 kbps (best)     ▼         │
│            [    Convert    ]             │
│  ━━━━━━━━━━━━━━━━━━━━━ 100%              │
│  ↓ Download file                         │
└──────────────────────────────────────────┘
```

---

## Quick start

You need **Python 3.9+** installed. Everything else (yt-dlp, Flask, ffmpeg) is
handled automatically — ffmpeg is downloaded into `bin/` on first run (~90 MB
one-time) if it's not already on your `PATH`.

### Windows

Double-click `run.bat`, or from PowerShell:

```powershell
.\run.bat
```

### macOS / Linux / Git Bash / WSL

```bash
./run.sh
```

The script creates a `venv/`, installs dependencies, starts the server, and
opens your browser to `http://127.0.0.1:5000`. Press `Ctrl+C` to stop.

---

## Make it a one-word command

If you'd like to just type `ytdlp` from anywhere to launch it:

### Windows (PowerShell)

```powershell
# 1. Edit your PowerShell profile
notepad $PROFILE   # if it doesn't exist, PowerShell will offer to create it

# 2. Add this line (adjust the path to where you cloned the repo):
function ytdlp { & "C:\path\to\yt-dlp_wrapper\run.bat" }

# 3. Reload your profile (or open a new PowerShell window)
. $PROFILE
```

Now `ytdlp` from any terminal launches the app.

### macOS / Linux (bash/zsh)

```bash
# Add to ~/.bashrc or ~/.zshrc:
alias ytdlp='~/path/to/yt-dlp_wrapper/run.sh'

# Reload:
source ~/.bashrc   # or ~/.zshrc
```

---

## What it actually does

- Spins up a Flask server on `127.0.0.1:5000` (local only, not exposed to your
  network).
- Serves a single-page UI with a URL input, format toggle, and quality picker.
- On submit, kicks off a background download via `yt-dlp` with sensible
  defaults — best audio for MP3, best video+audio merged into MP4 for video.
- Polls a status endpoint, shows progress + speed + ETA, and gives you a
  download link when the file's ready.
- Cleans up intermediate format files so you only get the final MP3/MP4.

### Format options

| Format | Quality choices                                     |
| ------ | --------------------------------------------------- |
| MP3    | 128 / 192 / 256 / **320** kbps                      |
| MP4    | up to 480p / 720p / 1080p / 1440p / 2160p / **best** |

### Files

- Downloads land in `./downloads/` (gitignored) with a UUID filename while
  in-flight; the API renames to `<video title>.mp3/mp4` when you click
  "Download file" in the browser.
- ffmpeg/ffprobe land in `./bin/` (gitignored) the first time you run.

---

## Configuration

Environment variables (all optional):

| Var          | Default     | What it does                              |
| ------------ | ----------- | ----------------------------------------- |
| `HOST`       | `127.0.0.1` | Bind address. Set to `0.0.0.0` to expose. |
| `PORT`       | `5000`      | Port to listen on.                        |
| `NO_BROWSER` | unset       | Set to `1` to suppress auto-open.         |

Example:

```bash
PORT=8080 NO_BROWSER=1 ./run.sh
```

---

## Hand it to an AI agent to set up for you

If you'd rather have Claude Code / Cursor / Aider install this for a friend,
copy the prompt at [`docs/AGENT_PROMPT.md`](docs/AGENT_PROMPT.md) into your
agent of choice. It walks the agent through cloning, checking prerequisites,
launching, and creating the `ytdlp` shortcut.

---

## Troubleshooting

**"Python not found on PATH"** — install from [python.org](https://www.python.org/downloads/)
(check "Add Python to PATH" on Windows).

**ffmpeg download fails behind a corporate proxy** — install ffmpeg yourself
([gyan.dev builds](https://www.gyan.dev/ffmpeg/builds/) on Windows,
`brew install ffmpeg` on macOS, `apt install ffmpeg` on Debian/Ubuntu) and the
app will pick it up from `PATH`.

**"HTTP 403" / "Sign in to confirm you're not a bot"** — YouTube periodically
tightens anti-bot measures and `yt-dlp` ships fixes. Update:

```bash
# inside the project dir
venv/Scripts/python -m pip install --upgrade yt-dlp   # Windows
venv/bin/python -m pip install --upgrade yt-dlp       # macOS/Linux
```

**Port 5000 already in use** — `PORT=8765 ./run.sh`.

---

## Legal

This wraps yt-dlp; please use it for content you have the right to download
(your own videos, Creative Commons material, archival, fair-use clips, etc.).
You are responsible for compliance with YouTube's Terms of Service and your
local copyright law. See [`LICENSE`](LICENSE) for the MIT license + upstream
project attributions.
