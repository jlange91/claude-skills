# claude-skills

Practical skills for [Claude Code](https://docs.claude.com/en/docs/claude-code) and other agents. They run on your machine, need no API key, and send nothing to third-party AI services.

[Version française](README.fr.md)

| Plugin | What it does |
|---|---|
| [youtube-transcript](plugins/youtube-transcript) | Turns a YouTube, Vimeo, X or TikTok link into a timestamped Markdown transcript: the video's subtitles when they are good, local Whisper otherwise. Then ask for a summary, notes or quotes. |

## Install

**Claude Code (recommended, gets updates):**

```
/plugin marketplace add jlange91/claude-skills
/plugin install youtube-transcript@claude-skills
```

**A single skill, without the plugin system:**

```bash
git clone https://github.com/jlange91/claude-skills.git
cp -r claude-skills/plugins/youtube-transcript/skills/youtube-transcript ~/.claude/skills/
```

**Other agents:** each skill is a folder with a `SKILL.md` in the open [Agent Skills](https://agentskills.io) format, so any agent that reads that format can load it. The scripts also work on their own from the command line.

Each plugin's README lists what it needs (for youtube-transcript: [`uv`](https://docs.astral.sh/uv/), and `ffmpeg` for the Whisper fallback).

## Contributing

Bug reports, ideas and pull requests are welcome, including new skills. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). Third-party packages downloaded at run time are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
