# Deploying on the Ubuntu VPS

This sets up animate-studio on the server that runs the newsTTS_Sol pipeline, so it can turn a column
transcript into a video unattended. Wiring it into that pipeline is a separate step; newsTTS_Sol itself is
not changed by anything here.

## 1. System packages

```
sudo apt update
sudo apt install python3.12-venv python3.12-dev build-essential pkg-config libcairo2-dev libpango1.0-dev fontconfig
```

FFmpeg and LaTeX are not needed (Manim writes video through PyAV).

## 2. Code and virtual environment

```
git clone https://github.com/Jukowsky/animate-studio.git ~/animate-studio
cd ~/animate-studio
python3.12 -m venv .venv
.venv/bin/pip install -U pip
.venv/bin/pip install -e ".[llm]"          # [llm] adds the anthropic package for Claude planning and image choice
```

## 3. Fonts

Install Montserrat for the user that runs the job. Without this the font is registered on every run, which
makes text layout slower.

```
mkdir -p ~/.local/share/fonts
cp src/animate_studio/assets/fonts/*.ttf ~/.local/share/fonts/
fc-cache -f
fc-list | grep -i montserrat                  # four styles should be listed
```

## 4. Credentials

Keep both outside the repository, readable only by the job's user.

- **Google Cloud Text-to-Speech (required).** A service account key file with the role "Cloud
  Text-to-Speech User"; Cloud TTS does not accept API keys. The newsTTS_Sol server already has one.
- **Anthropic (optional, recommended).** Without it the rule-based planner and a heuristic image choice
  are used; the video is still complete, but plans are plainer and images less well matched.

An environment file for systemd, for example `~/.config/animate-studio.env` with mode 600:

```
GOOGLE_APPLICATION_CREDENTIALS=/home/<user>/secrets/tts-service-account.json
ANTHROPIC_API_KEY=...
```

## 5. Config

Only the keys you change are needed; everything else comes from the packaged defaults
(`src/animate_studio/default_config.yaml`). For example `~/animate-studio.yaml`:

```yaml
paths:
  work: /home/<user>/animate-studio-data/work
  output: /home/<user>/animate-studio-data/output
  cache: /home/<user>/animate-studio-data/cache
images:
  user_agent: "animate-studio/0.2 (you@example.org)"   # contact info lifts the Wikimedia limit from 10 to 200 requests/minute
```

## 6. Check

```
set -a; . ~/.config/animate-studio.env; set +a
.venv/bin/animate-studio check --config ~/animate-studio.yaml
```

Every line should say `ok` (a `warn` degrades a run, a `FAIL` stops it). The voice check fetches a Google
token, so it also proves the credentials work.

## 7. Producing a video

```
.venv/bin/animate-studio create /path/to/articles/txt/<column>.txt \
    --name <column-id> --output /path/to/videos/<column-id>.mp4 \
    --voice tr-TR-Chirp3-HD-Charon --config ~/animate-studio.yaml
```

- newsTTS_Sol transcripts are recognised automatically: the title and the byline are narrated over the
  opening card, and the closing card credits the author and soL.
- Exit code 0 means the video was written; its path is the last line on stdout. Exit code 1 means it was
  not, and stderr says why. Preflight checks run before anything is synthesised, so a credentials problem
  costs nothing.
- Re-running is cheap: narration is cached per beat in `cache/tts/` and image searches in `cache/images/`.
- Logs go to stderr; add `-v` for debug output.

## 8. Time budget

Rendering is single-threaded. On the development machine an 8-minute column takes about 25 minutes at the
`youtube` preset (1280x720, 25 fps) on one core, plus a few minutes of image search when the User-Agent has
no contact information. Measure once on the VPS:

```
time .venv/bin/animate-studio create <column>.txt --name timing-test
```

If it is too slow there, the options are a lower frame rate in a custom quality preset, a bigger VPS, or
rendering on another machine.

## 9. As a systemd step (sketch)

Run it as its own unit after the newsTTS_Sol job, with its own timeout, so a slow render never blocks the
podcast:

```
[Service]
Type=oneshot
User=<user>
WorkingDirectory=/home/<user>/animate-studio
EnvironmentFile=/home/<user>/.config/animate-studio.env
ExecStart=/home/<user>/animate-studio/.venv/bin/animate-studio create ... --config /home/<user>/animate-studio.yaml
TimeoutStartSec=45min
Nice=10
```
