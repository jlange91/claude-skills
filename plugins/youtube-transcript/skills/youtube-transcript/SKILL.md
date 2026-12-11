---
name: youtube-transcript
description: Transcribes a YouTube video (or any link yt-dlp supports: Vimeo, X, TikTok…) to timestamped Markdown. Uses the video's own subtitles when they are good, otherwise downloads the audio and transcribes it locally with Whisper (free, no API key, no audio uploaded anywhere). Use whenever the user shares a video link and asks for a transcript, the text, a summary, notes, key points or quotes from the video, in any language.
license: MIT
---

# Video → transcript

## Run

The script is `scripts/transcribe.py` in this skill's own folder. In Claude Code that is `${CLAUDE_SKILL_DIR}/scripts/`. If that variable is empty, or in other agents, use the folder this SKILL.md was loaded from.

```bash
uv run --script "${CLAUDE_SKILL_DIR}/scripts/transcribe.py" "<URL>" --vocab "Term1, Term2" -o transcripts
```

The script is self-contained: `uv` fetches yt-dlp and Whisper on first use. The last line of stdout is the absolute path of the `.md` file; progress goes to stderr. If `uv` is missing, tell the user to install it (`brew install uv`, or `curl -LsSf https://astral.sh/uv/install.sh | sh`); the Whisper fallback also needs `ffmpeg`.

The script judges subtitle quality on its own. It switches to Whisper when they lack punctuation or when tags such as "[music]" cut sentences in half, a sign of speech recognition, even when YouTube labels them as manual. Tags between sentences ("(Laughter)") are normal and do not trigger the switch.

Options:
- `--vocab "Anthropic, OpenAI, Claude"`: proper nouns and jargon from the video, comma-separated. They prime Whisper, then the script fixes near-miss spellings in the text (Anthropik → Anthropic, Open AI → OpenAI). Only capitalised words are corrected; multi-word terms are ignored, so list words separately. **Pass it almost always**: infer the terms from the title, the topic, or what the user said.
- `-l fr`: force a language (default: the video's).
- `--whisper`: skip subtitles and transcribe the audio directly.
- `--subs`: keep subtitles even if the script judges them poor (faster).
- `--model <name>`: Whisper model. Default `mlx-community/whisper-large-v3-turbo` on Apple Silicon, `large-v3-turbo` elsewhere. Faster: `mlx-community/whisper-small-mlx` / `small`.
- `--no-timestamps`: plain text without timestamps.
- `--cookies-from-browser chrome`: use the browser's cookies for age-restricted or bot-checked videos.
- `-o <folder>`: output folder (default `./transcripts`).

## Steps

1. Run the script with the URL. For a long video (> 30 min) that may need Whisper, run it in the background: count about 1 min of compute per 10–15 min of audio on Apple Silicon, more on CPU. The first Whisper run also downloads the model (~1.5 GB).
2. Read the `→` lines on stderr: they say whether subtitles were kept or rejected and which corrections were made. If proper nouns are still misspelled in the file, fix them in the file directly.
3. Read the output file. If it is long, do not paste it into the reply.
4. Answer the request in the user's language: give the file path, then what they asked for (summary, key points, quotes with their timestamped link…). Say where the transcript came from (manual subtitles, auto subtitles or Whisper), as the file header does.

## On errors

- "Sign in to confirm you're not a bot", private or age-restricted video: ask the user before retrying with `--cookies-from-browser <their browser>`, since it reads their browser session.
- YouTube extraction errors: yt-dlp may be outdated. Retry with `uv run --upgrade --script …/transcribe.py "<URL>"`.
- Playlists: the script handles one video at a time; run it once per video URL.
