# Contributing

Thanks for helping. Bug reports, ideas, fixes and new skills are all welcome.

## Before you start

- **Bugs and ideas**: open an issue with the matching form.
- **Questions**: use [Discussions](https://github.com/jlange91/claude-skills/discussions).
- **Large changes or a new skill**: open an issue first so we agree on the approach before you write it.
- Issues labelled [`good first issue`](https://github.com/jlange91/claude-skills/labels/good%20first%20issue) are a good place to start.

## Repository layout

```
.claude-plugin/marketplace.json     lists every plugin
plugins/<name>/
  .claude-plugin/plugin.json        name, version, description
  skills/<name>/SKILL.md            what the agent reads
  skills/<name>/scripts/            code the skill runs
  tests/                            offline tests
  README.md
```

## Work on a skill locally

```bash
git clone https://github.com/<you>/claude-skills.git && cd claude-skills

# Load your working copy in Claude Code
claude --plugin-dir plugins/youtube-transcript

# Tests and lint (need uv)
uv run --with pytest --with "yt-dlp[default]" pytest plugins/youtube-transcript/tests
uvx ruff check .

# Manifests and SKILL.md frontmatter
claude plugin validate --strict .
```

Tests must not use the network or download models: test the pure functions, and keep sample data in the test file.

## Pull requests

- One topic per PR, with a short explanation of what and why.
- Add or update tests for behaviour changes.
- Update `CHANGELOG.md`. For a change that ships to users, bump the version in **both** `plugins/<name>/.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` ([SemVer](https://semver.org): fix = patch, new option = minor, breaking = major).
- CI must pass. The maintainer reviews every PR before merge.

### Changing a SKILL.md

`SKILL.md` steers what the agent does, and a diff rarely shows the effect. In the PR, give one real prompt and what the agent did before and after your change. Keep the `description` precise: it decides when the agent picks the skill.

### Things that get extra scrutiny

These scripts run on other people's machines. Say so explicitly in the PR when it:
- adds a dependency or a network call,
- reads or writes files outside the output folder, or reads browser data, keys or tokens,
- runs other programs.

## Adding a new skill

Copy the layout of `plugins/youtube-transcript`, add an entry to `.claude-plugin/marketplace.json`, and add a row to both READMEs. A skill here should work locally without paid API keys, or say clearly in its README when it does not.

## Code of conduct

By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Contributions are released under the [MIT License](LICENSE).
