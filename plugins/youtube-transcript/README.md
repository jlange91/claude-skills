# youtube-transcript

Give your agent a video link, get a clean timestamped Markdown transcript, then ask for a summary, notes, key points or quotes.

```
> Summarise this talk: https://www.youtube.com/watch?v=…
```

- **Subtitles first.** If the video has subtitles, they are used, which takes seconds. The script checks their quality: speech-recognition captions with no punctuation, or with `[music]` tags in the middle of sentences, are rejected.
- **Local Whisper otherwise.** The audio is transcribed on your machine with [mlx-whisper](https://github.com/ml-explore/mlx-examples) on Apple Silicon or [faster-whisper](https://github.com/SYSTRAN/faster-whisper) elsewhere. No API key, nothing uploaded.
- **Proper nouns fixed.** The agent passes the names and jargon of the video (`--vocab "Anthropic, Claude"`); Whisper is primed with them, and near-miss spellings (`Anthropik`, `Open AI`) are corrected.
- **Any yt-dlp site**: YouTube, Vimeo, X, TikTok and [many more](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md). Timestamps link back to the exact moment on YouTube.

See [an example output](examples/me-at-the-zoo.md).

## Install

```
/plugin marketplace add jlange91/claude-skills
/plugin install youtube-transcript@claude-skills
```

Requirements:
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) (`brew install uv`). It installs yt-dlp and Whisper on first use.
- `ffmpeg` for the Whisper fallback (`brew install ffmpeg`, `apt install ffmpeg`…).
- Optional: Node.js, which yt-dlp uses to solve some YouTube challenges.

The first Whisper run downloads the model (~1.5 GB). On Apple Silicon, expect about 1 minute of compute per 10–15 minutes of audio; it is slower on CPU.

## Use it without an agent

```bash
uv run --script skills/youtube-transcript/scripts/transcribe.py "https://youtu.be/…" --vocab "Anthropic, Claude"
```

| Option | Effect |
|---|---|
| `--vocab "A, B"` | Proper nouns and jargon: primes Whisper and fixes near-miss spellings |
| `-l fr` | Force a language (default: the video's) |
| `--whisper` | Skip subtitles, always use Whisper |
| `--subs` | Keep subtitles even if they look poor (faster) |
| `--model NAME` | Whisper model (`whisper-small-mlx` / `small` for speed) |
| `--no-timestamps` | Plain text |
| `--cookies-from-browser chrome` | For age-restricted or bot-checked videos (reads your browser session) |
| `-o DIR` | Output folder (default `./transcripts`) |

The last line of stdout is the path of the Markdown file; progress goes to stderr.

## Limits

- One video at a time; playlists are not expanded.
- Tested on macOS (Apple Silicon) and Linux. Windows is untested: the script should run with `uv run --script`, but reports are welcome.
- YouTube sometimes asks to confirm you are not a bot. `--cookies-from-browser` usually fixes it; if extraction breaks, update yt-dlp with `uv run --upgrade --script …`.
- Transcripts are for your own use. Respect the terms of the platforms and the rights of the creators.

## Privacy

Video metadata, subtitles and audio are fetched from the video's site by yt-dlp. Transcription runs locally. Nothing is sent anywhere else. Cookies are only read when you pass `--cookies-from-browser`.
