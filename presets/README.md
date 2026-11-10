# Engine presets

Each preset is a `.claude/settings.json` that turns off the engine plugins a repository does not use, so their skills do not load there. `scripts/adopt.sh` copies it in.

| Preset | Keeps | Skills to list in `.ai/PROJECT.md` | MCP servers to add per repository |
|---|---|---|---|
| `unity` | `unity@awesome-gamedev-agent-skills` | Unity plugin (official), `unity-perf`, `gamedev`, `GameDevelopmentAudit` | `unity-mcp` |
| `godot` | `godot@…`, `godot-agent-kit` | Godot genre skills, `gamedev`, `GameDevelopmentAudit` | `godot`, `godot-playtest` |
| `unreal` | `unreal@…` | Unreal Engine Skills (official), `gamedev` | Unreal editor MCP from that plugin |
| `rpgmaker` | `rpgmaker-mz` | `gamedev` | provided by the `rpgmaker-mz` plugin |
| `web` | `web-engines@…`; forces on `taste-skill`, `impeccable` | Taste, Impeccable (mandatory), `playwright-cli` | None |

All presets force `ponytail` on (mandatory) and keep the general plugins (`gamedev`, Caveman, Ponytail, Humanizer, design plugins). Edit a repository's copy to turn off more.

## Moving MCP servers into a repository
Engine MCP servers are installed for your whole user account today, so they start in every repository. To limit one to a repository, remove it at user level and add it with `claude mcp add --scope local <name> -- <command>` from inside that repository (local scope is not committed, because the commands contain your own paths).

## Standalone skills
Skills in `~/.claude/skills/` load everywhere. Move an engine-specific one into the repository's `.claude/skills/` to load it only there.

Plugin IDs were read from `claude plugin list` on 2026-11-10. The official Unity, `unity-perf` and Unreal plugins are installed under other IDs; add them here once confirmed.
