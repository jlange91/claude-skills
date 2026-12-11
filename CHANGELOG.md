# Changelog

Each plugin is versioned on its own ([SemVer](https://semver.org)); releases are tagged `<plugin>--v<version>`.

## youtube-transcript

### 1.0.0 — 2026-12-11

- First public release.
- Subtitles first, with a quality check that falls back to local Whisper (mlx-whisper on Apple Silicon, faster-whisper elsewhere).
- `--vocab` primes Whisper and fixes near-miss spellings of proper nouns.
- `--cookies-from-browser` for age-restricted or bot-checked videos (opt-in).
- Clear errors when `ffmpeg` or `uv` is missing, or when a playlist URL is given.
