#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["yt-dlp[default]>=2025.11.0"]
# ///
"""Transcribe a YouTube video (or any yt-dlp supported URL) to timestamped Markdown.

Strategy:
  1. Use the video's own subtitles (manual first, then auto-generated) when they are good.
  2. Otherwise download the audio and transcribe it locally with Whisper
     (mlx-whisper on Apple Silicon, faster-whisper elsewhere). Nothing is sent to an API.

Writes a Markdown file and prints its absolute path on the last line of stdout.
Progress goes to stderr.
"""
from __future__ import annotations

import argparse
import json
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yt_dlp

COOKIES_FROM_BROWSER: str | None = None


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def die(msg: str) -> None:
    log(f"✗ {msg}")
    sys.exit(1)


def ydl_opts(**extra) -> dict:
    opts = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True}
    if shutil.which("node"):
        opts["js_runtimes"] = {"node": {}}
    if COOKIES_FROM_BROWSER:
        opts["cookiesfrombrowser"] = (COOKIES_FROM_BROWSER,)
    opts.update(extra)
    return opts


def slugify(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE).strip().lower()
    return re.sub(r"[\s_-]+", "-", text)[:80] or "video"


def output_name(info: dict) -> str:
    """File name built only from safe characters: site metadata must never steer the path."""
    def safe(v):
        return re.sub(r"[^\w-]", "", str(v or ""))[:40]
    parts = [safe(info.get("upload_date")), slugify(info.get("title") or ""), safe(info.get("id"))]
    return "-".join(p for p in parts if p) + ".md"


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    h, m, s = s // 3600, (s % 3600) // 60, s % 60
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def ts_link(url: str, seconds: float) -> str:
    """Markdown timestamp, linked to that moment when the URL is a YouTube one."""
    label = fmt_ts(seconds)
    if "youtube.com" in url or "youtu.be" in url:
        sep = "&" if "?" in url else "?"
        return f"[{label}]({url}{sep}t={int(seconds)}s)"
    return f"[{label}]"


# ---------- subtitles ----------

def pick_track(info: dict, lang: str | None):
    """Return (kind, lang_code) of the best subtitle track, or None."""
    manual = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    manual = {k: v for k, v in manual.items() if k != "live_chat"}
    video_lang = (info.get("language") or "").split("-")[0] or None
    wanted = [l for l in (lang, video_lang) if l]

    def find(tracks: dict, prefixes: list[str], orig_first: bool):
        keys = list(tracks)
        for p in prefixes:
            cands = [k for k in keys if k == p or k.startswith(p + "-")]
            if orig_first:
                cands.sort(key=lambda k: (not k.endswith("-orig"), k != p))
            else:
                cands.sort(key=lambda k: k != p)
            if cands:
                return cands[0]
        return None

    if (k := find(manual, wanted, False)):
        return "manual", k
    # The "-orig" auto track is the real speech recognition; others are machine translations.
    if (k := find(auto, wanted, True)):
        return "auto", k
    if not lang:
        orig = [k for k in auto if k.endswith("-orig")]
        if orig:
            return "auto", orig[0]
        if manual:
            return "manual", next(iter(manual))
    return None


def parse_json3(path: Path) -> list[tuple[float, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    segs = []
    for ev in data.get("events", []):
        if "segs" not in ev:
            continue
        text = "".join(s.get("utf8", "") for s in ev["segs"]).replace("\n", " ").strip()
        if text:
            segs.append((ev.get("tStartMs", 0) / 1000, text))
    return segs


SOUND_TAGS = (
    r"applause|cheering|cheers|clapping|chuckles?|chuckling|cough(?:ing)?|crying|"
    r"gasps?|gasping|groans?|groaning|inaudible|laughs?|laughing|laughter|music|"
    r"screaming|sighs?|sighing|singing|silence|snickers?|snickering|sobbing|"
    r"unintelligible|whistling|booing"
)
TAG_RE = re.compile(
    rf"\[[^\]]{{1,30}}\]|\((?:[A-Za-zÀ-ÖØ-öø-ÿ]+\s+){{0,2}}(?:{SOUND_TAGS})(?:\s+[A-Za-zÀ-ÖØ-öø-ÿ]+)?\)|\(♪+\)|♪+",
    re.IGNORECASE,
)


def subtitle_quality(segs: list[tuple[float, str]]) -> tuple[bool, str]:
    """Spot bad captions: speech recognition without punctuation, or riddled with [music]-style tags."""
    text = " ".join(t for _, t in segs)
    words = len(text.split())
    if words < 150:  # too short to judge
        return True, "text too short to judge"
    # Human captions put "(Laughter)" between sentences; speech recognition drops "[music]"
    # in the middle of them ("you [music] know"). Only the latter signals bad captions.
    mid = r"\w,?\s+(?:" + TAG_RE.pattern + r")\s+[a-zà-ÿ]"
    tags = len(re.findall(mid, text))
    stops = len(re.findall(r"[.!?…]", TAG_RE.sub("", text)))
    tags_per_1k = tags * 1000 / words
    words_per_stop = words / max(stops, 1)
    detail = f"{tags_per_1k:.1f} mid-sentence tags per 1000 words, one full stop every {words_per_stop:.0f} words"
    return (tags_per_1k <= 2 and words_per_stop <= 60), detail


def clean_subs(segs: list[tuple[float, str]]) -> list[tuple[float, str]]:
    out = []
    for t, text in segs:
        text = re.sub(r"\s+", " ", TAG_RE.sub("", text)).strip()
        if text:
            out.append((t, text))
    return out


def fetch_subtitles(url: str, info: dict, lang: str | None, tmp: Path, check: bool = True):
    track = pick_track(info, lang)
    if not track:
        return None
    kind, code = track
    log(f"→ Subtitles found ({kind}, {code})")
    opts = ydl_opts(
        skip_download=True,
        writesubtitles=kind == "manual",
        writeautomaticsub=kind == "auto",
        subtitleslangs=[code],
        subtitlesformat="json3",
        outtmpl=str(tmp / "subs.%(ext)s"),
    )
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    files = list(tmp.glob("subs*.json3"))
    if not files:
        return None
    segs = parse_json3(files[0])
    if not segs:
        return None
    ok, detail = subtitle_quality(segs)
    if check and not ok:
        log(f"→ Poor subtitles ({detail}): switching to Whisper")
        return None
    log(f"→ Subtitles look good ({detail})")
    segs = clean_subs(segs)
    return segs, f"YouTube subtitles ({kind}, {code})"


# ---------- whisper ----------

def vocab_prompt(info: dict, extra: str | None) -> str:
    """Prime Whisper with the video's own vocabulary so proper nouns come out right."""
    parts = [extra or "", info.get("title") or "", ", ".join((info.get("tags") or [])[:30]),
             (info.get("channel") or "")]
    return re.sub(r"\s+", " ", ". ".join(p for p in parts if p)).strip()[:600]


def check_whisper_deps() -> None:
    missing = [tool for tool in ("ffmpeg", "uv") if not shutil.which(tool)]
    if missing:
        die("Whisper needs " + " and ".join(missing) + " on the PATH. "
            "Install with `brew install " + " ".join(missing) + "` (macOS) or your package manager.")


def whisper_transcribe(url: str, lang: str | None, model: str | None, tmp: Path, prompt: str = ""):
    check_whisper_deps()
    log("→ No usable subtitles: downloading the audio…")
    opts = ydl_opts(
        format="bestaudio/best",
        outtmpl=str(tmp / "audio.%(ext)s"),
        postprocessors=[{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "64"}],
    )
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    audio = next(tmp.glob("audio.*"))

    apple_silicon = sys.platform == "darwin" and platform.machine() == "arm64"
    if apple_silicon:
        model = model or "mlx-community/whisper-large-v3-turbo"
        log(f"→ Transcribing locally with mlx-whisper ({model})…")
        cmd = ["uvx", "--from", "mlx-whisper", "mlx_whisper", str(audio),
               "--model", model, "-f", "json", "-o", str(tmp), "--verbose", "False"]
        if lang:
            cmd += ["--language", lang]
        if prompt:
            cmd.append(f"--initial-prompt={prompt}")  # "=" form: a prompt starting with "-" stays a value
        subprocess.run(cmd, check=True, stdout=sys.stderr)
        data = json.loads((tmp / "audio.json").read_text(encoding="utf-8"))
        segs = [(s["start"], s["text"].strip()) for s in data["segments"] if s["text"].strip()]
        detected = data.get("language", lang or "?")
    else:
        model = model or "large-v3-turbo"
        log(f"→ Transcribing locally with faster-whisper ({model})…")
        code = (
            "import sys,json\nfrom faster_whisper import WhisperModel\n"
            "m=WhisperModel(sys.argv[2],compute_type='auto')\n"
            "segs,info=m.transcribe(sys.argv[1],language=(sys.argv[3] or None),"
            "initial_prompt=(sys.argv[4] or None),vad_filter=True)\n"
            "print(json.dumps({'language':info.language,'segments':[[s.start,s.text.strip()] for s in segs]}))"
        )
        out = subprocess.run(["uv", "run", "--with", "faster-whisper", "python", "-c", code,
                              str(audio), model, lang or "", prompt], check=True, capture_output=True, text=True)
        data = json.loads(out.stdout)
        segs = [tuple(s) for s in data["segments"] if s[1]]
        detected = data["language"]
    return segs, f"local Whisper ({model}, language {detected})"


# ---------- output ----------

def apply_vocab(segs: list[tuple[float, str]], vocab: str | None) -> tuple[list[tuple[float, str]], dict]:
    """Snap near-miss spellings onto the given terms (Anthropik -> Anthropic)."""
    from difflib import SequenceMatcher
    terms = [t.strip() for t in (vocab or "").split(",") if len(t.strip()) >= 5 and " " not in t.strip()]
    if not terms:
        return segs, {}
    fixes: dict[str, str] = {}

    def fix_pair(m: re.Match) -> str:  # "Open AI" -> "OpenAI"
        joined = m.group(1) + m.group(2)
        for t in terms:
            if joined.lower() == t.lower():
                fixes[m.group(0)] = t
                return t
        return m.group(0)

    def fix(m: re.Match) -> str:
        # Proper nouns only (capitalised), never lengthen a shorter word (Open -/-> OpenAI).
        w = m.group(0)
        for t in terms:
            if w == t:
                return w
            if w[0].isupper() and w[0].lower() == t[0].lower() and 0 <= len(w) - len(t) + 1 <= 3 \
                    and SequenceMatcher(None, w.lower(), t.lower()).ratio() >= 0.8:
                fixes[w] = t
                return t
        return w

    out = []
    for ts, text in segs:
        text = re.sub(r"\b([A-Z]\w*) ([A-Z]\w*)\b", fix_pair, text)
        out.append((ts, re.sub(r"\b\w{4,}\b", fix, text)))
    return out, fixes


def to_paragraphs(segs: list[tuple[float, str]], every: float) -> list[tuple[float, str]]:
    paras, start, buf, last = [], None, [], None
    for t, text in segs:
        if text == last:  # dedupe repeated caption lines
            continue
        last = text
        if start is None:
            start = t
        buf.append(text)
        joined = " ".join(buf)
        if t - start >= every and re.search(r"[.!?…]$", text) or t - start >= every * 2:
            paras.append((start, joined))
            start, buf = None, []
    if buf:
        paras.append((start, " ".join(buf)))
    return [(t, re.sub(r"\s+", " ", p).strip()) for t, p in paras]


def render_markdown(info: dict, url: str, source: str, paras: list[tuple[float, str]],
                    timestamps: bool = True) -> str:
    vid_url = info.get("webpage_url", url)
    lines = [
        f"# {info.get('title', 'video')}", "",
        f"- **Channel**: {info.get('channel') or info.get('uploader', '?')}",
        f"- **URL**: {vid_url}",
        f"- **Duration**: {fmt_ts(info.get('duration') or 0)}",
        f"- **Date**: {info.get('upload_date', '?')}",
        f"- **Transcript source**: {source}", "",
        "## Transcript", "",
    ]
    for t, p in paras:
        lines += [f"**{ts_link(vid_url, t)}** {p}" if timestamps else p, ""]
    return "\n".join(lines)


def main() -> None:
    global COOKIES_FROM_BROWSER
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("-l", "--lang", help="language code (en, fr…); default: the video's language")
    ap.add_argument("-o", "--out-dir", default="transcripts", help="output folder (default: ./transcripts)")
    ap.add_argument("--whisper", action="store_true", help="skip subtitles, always use Whisper")
    ap.add_argument("--subs", action="store_true", help="keep subtitles even if they look poor (faster)")
    ap.add_argument("--model", help="Whisper model to use")
    ap.add_argument("--vocab", help="proper nouns / jargon, comma-separated (e.g. 'Anthropic, Claude, MLX')")
    ap.add_argument("--para", type=float, default=45, help="target paragraph length in seconds (default: 45)")
    ap.add_argument("--no-timestamps", action="store_true", help="plain text without timestamps")
    ap.add_argument("--cookies-from-browser", metavar="BROWSER",
                    help="use this browser's cookies (chrome, firefox, safari…) for age-restricted or "
                         "bot-checked videos; reads your browser session, so only with your consent")
    a = ap.parse_args()
    COOKIES_FROM_BROWSER = a.cookies_from_browser

    try:
        with yt_dlp.YoutubeDL(ydl_opts(skip_download=True, extract_flat="in_playlist")) as ydl:
            info = ydl.extract_info(a.url, download=False)
    except yt_dlp.utils.DownloadError as e:
        die(f"Could not read the video: {e}. If it says to sign in, retry with --cookies-from-browser; "
            "if extraction fails, retry with `uv run --upgrade --script` to get the latest yt-dlp.")
    if info.get("_type") == "playlist":
        die("This is a playlist: run the script once per video URL.")
    title = info.get("title", "video")
    log(f"→ {title}")

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        result = None if a.whisper else fetch_subtitles(a.url, info, a.lang, tmp, check=not a.subs)
        if result is None:
            result = whisper_transcribe(a.url, a.lang or (info.get("language") or "").split("-")[0] or None,
                                        a.model, tmp, vocab_prompt(info, a.vocab))
    segs, source = result
    segs, fixes = apply_vocab(segs, a.vocab)
    if fixes:
        log("→ Corrections: " + ", ".join(f"{k}→{v}" for k, v in fixes.items()))

    paras = to_paragraphs(segs, a.para)
    out_dir = Path(a.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / output_name(info)
    out.write_text(render_markdown(info, a.url, source, paras, not a.no_timestamps), encoding="utf-8")
    log(f"→ {len(paras)} paragraphs, {sum(len(p.split()) for _, p in paras)} words")
    print(out.resolve())


if __name__ == "__main__":
    main()
