# claude-skills

Des skills pratiques pour [Claude Code](https://docs.claude.com/en/docs/claude-code) et d'autres agents. Ils tournent sur ta machine, sans clé d'API, et n'envoient rien à des services d'IA tiers.

[English version](README.md)

| Plugin | Ce qu'il fait |
|---|---|
| [youtube-transcript](plugins/youtube-transcript) | Transforme un lien YouTube, Vimeo, X ou TikTok en transcription Markdown horodatée : les sous-titres de la vidéo s'ils sont bons, Whisper en local sinon. Tu peux ensuite demander un résumé, des notes ou des citations. |

## Installation

**Claude Code (recommandé, reçoit les mises à jour) :**

```
/plugin marketplace add jlange91/claude-skills
/plugin install youtube-transcript@claude-skills
```

**Un seul skill, sans le système de plugins :**

```bash
git clone https://github.com/jlange91/claude-skills.git
cp -r claude-skills/plugins/youtube-transcript/skills/youtube-transcript ~/.claude/skills/
```

**Autres agents :** chaque skill est un dossier avec un `SKILL.md` au format ouvert [Agent Skills](https://agentskills.io) ; tout agent qui lit ce format peut le charger. Les scripts marchent aussi seuls en ligne de commande.

Le README de chaque plugin indique ce qu'il faut installer (pour youtube-transcript : [`uv`](https://docs.astral.sh/uv/), et `ffmpeg` pour Whisper).

## Contribuer

Les rapports de bug, idées et pull requests sont les bienvenus, y compris de nouveaux skills. Commence par [CONTRIBUTING.md](CONTRIBUTING.md) (en anglais).

## Licence

[MIT](LICENSE). Les paquets tiers téléchargés à l'exécution sont listés dans [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
