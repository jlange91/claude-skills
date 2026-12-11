## What and why

<!-- One or two sentences. Link the issue if there is one: Fixes #123 -->

## Checklist

- [ ] Tests pass (`uv run --with pytest --with "yt-dlp[default]" pytest plugins/<name>/tests`)
- [ ] `uvx ruff check .` passes
- [ ] `CHANGELOG.md` updated, and the version bumped in both `plugin.json` and `.claude-plugin/marketplace.json` if the change ships to users
- [ ] No new network call, dependency or access to user files without saying so above

## If you changed a SKILL.md

<!-- SKILL.md changes what the agent does, which a diff does not show. Give one concrete example. -->

**Prompt:**

**Before:**

**After:**
