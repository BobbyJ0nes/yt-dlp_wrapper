# Agent setup prompt

Paste the block below into Claude Code, Cursor, Aider, or any coding agent.
It walks the agent through cloning the repo, verifying prerequisites,
launching the app, and (optionally) wiring up a `ytdlp` shell command so the
user can launch it from any terminal.

The agent should ask the user before running anything that touches their
shell profile or downloads >50 MB.

---

```text
I'd like you to set up `yt-dlp_wrapper` (a small local YouTube → MP3/MP4 web
app) on this machine for me.

Repo: https://github.com/BobbyJ0nes/yt-dlp_wrapper

Please:

1. Detect my OS (Windows / macOS / Linux) and choose the right commands for
   each step below. On Windows prefer PowerShell; on macOS/Linux use bash.

2. Check prerequisites:
   - Python 3.9 or newer is on PATH (`python --version` / `python3 --version`).
     If missing, stop and tell me where to install it from — do NOT silently
     install a system-wide Python.
   - Git is available (for cloning). If missing, tell me where to install.

3. Pick a sensible install location:
   - Default: `~/projects/yt-dlp_wrapper` on macOS/Linux, or
     `$env:USERPROFILE\projects\yt-dlp_wrapper` on Windows.
   - Confirm the path with me before cloning.

4. Clone the repo:
       git clone https://github.com/BobbyJ0nes/yt-dlp_wrapper.git <chosen-path>

5. First run — this creates the venv, installs Flask + yt-dlp, downloads
   ffmpeg into `bin/` (~90 MB), and starts the server:
       Windows:   cd <chosen-path>; .\run.bat
       Unix:      cd <chosen-path> && ./run.sh
   Then open http://127.0.0.1:5000 in my browser (the script does this
   automatically; if it doesn't, do it manually).

6. Test it end-to-end with one short, definitely-public-domain URL of your
   choice (e.g. a Creative Commons clip — NOT something arbitrary from my
   YouTube history). Confirm a file lands in `downloads/`.

7. ASK ME whether I want a global `ytdlp` shortcut. If yes:

   - Windows (PowerShell): add this function to my $PROFILE
       function ytdlp { & "<chosen-path>\run.bat" }
     Then `. $PROFILE` (or tell me to open a new shell).

   - macOS/Linux: add this alias to my shell rc file (~/.zshrc or ~/.bashrc,
     whichever I use):
       alias ytdlp='<chosen-path>/run.sh'
     Then `source` it.

   Show me the exact line you're about to add before editing the file.

8. Summarise: where it's installed, how to launch it (`ytdlp` or `./run.sh`),
   how to stop it (`Ctrl+C`), and where downloaded files end up
   (`<chosen-path>/downloads/`).

Constraints:
- Don't push, commit, or modify anything outside `<chosen-path>` except (with
  my explicit OK) the shell profile in step 7.
- Don't open ports beyond 127.0.0.1.
- If anything fails (Python missing, ffmpeg download blocked by corporate
  proxy, port 5000 busy), stop and tell me — don't paper over it.
```

---

## Why this prompt is structured this way

- **Asks first, acts second** — installing Python and editing shell profiles
  are user-confirmation worthy.
- **Small, named steps** — easy for the agent to track and for the user to
  audit.
- **Defaults but confirms** — picks a sensible install path but doesn't
  commit to it silently.
- **Doesn't auto-test on a random URL** — uses a known-safe clip so it can't
  accidentally download something it shouldn't.
- **Names failure modes explicitly** — so the agent stops on real problems
  rather than continuing into a broken state.
