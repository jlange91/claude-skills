# Third-party notices

The scripts in this repository do not bundle third-party code. At run time, `uv` downloads these packages from PyPI:

| Package | Used by | License |
|---|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | youtube-transcript | Unlicense |
| [mlx-whisper](https://github.com/ml-explore/mlx-examples) | youtube-transcript (Apple Silicon) | MIT |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | youtube-transcript (other platforms) | MIT |
| [OpenAI Whisper models](https://github.com/openai/whisper) | youtube-transcript | MIT |

`ffmpeg` is used if installed on the system; it is not distributed here.
