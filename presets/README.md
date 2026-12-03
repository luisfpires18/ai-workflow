# Presets

Each preset contains `.claude/settings.json` (plugins + `claude.ai` connector scoping) and `.mcp.json` (portable project MCPs). Optional overlays in `presets/overlays/` add per-repo capabilities (`azure`, `cloudflare`, `lorevolve`, `claude-docs`, `pixijs`). `scripts/preset_apply.py` (invoked by `scripts/adopt.sh` and `scripts/sync-preset.sh`) merges the preset and overlays, then regenerates `tools_loading.md`.

User-level baseline (hooks, marketplaces, core plugins, retired ids, `github` MCP): `machine-manifest.json`, applied by `scripts/sync_machine.py` (see `SETUP.md` "Machine sync"). Its `agents` array is the AIW-088 extension point; v1 reads it only.

## Bundles
| Bundle | Plugins | Skill packs & MCPs | Connectors (`claude.ai`) |
|---|---|---|---|
| **Core** (all repos) | `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer`, `ai-toolkits` mods | Universal skills (`code-audit`, `tech-debt-audit`, `stop-slop`); role agents `wf-*` (`agents/` to `~/.claude/agents`, by `sync_machine.py apply`); `github` MCP (user scope); RTK hook | None (`disableClaudeAiConnectors: true` in `base`) |
| **Game** (all games) | `genres`, `disciplines`, `workflows`, `router` (`@awesome-gamedev-agent-skills`), `tripo-studio-mcp@tripo-studio` | `game-skills@lp-skill-packs` (14: GameDevelopmentAudit, `game-review`, `game-assets-enhancer`, `blender-image-to-3d`); `.mcp.json`: `blender`, `meshy-mcp-server`, `tripo`, `elevenlabs`; `scripts/blender.sh` | `lorevolve-woo` only |
| **Unity** | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory`, `unity-perf@anthropic-plugin-directory` | `unity-mcp` (`--scope local`) | Inherited from Game |
| **Godot** | `godot@awesome-gamedev-agent-skills`, `godot-agent-kit@godot-agent-kit` | `godot-skills@lp-skill-packs` (7 Godot genre skills); `godot`, `godot-playtest` MCP (`--scope local`) | Inherited from Game |
| **Unreal** | `unreal@awesome-gamedev-agent-skills`, `unreal-engine-skills-for-claude-code@claude-plugins-official` | `unreal-mcp` (`--scope local`) | Inherited from Game |
| **RPG Maker** | `rpgmaker-mz@rpgmaker-mz-mcp` (includes MCP) | Inherits Game (`blender`, `meshy-mcp-server`, `tripo`, `elevenlabs`, `game-skills`) | Inherited from Game |
| **Frontend** | `taste-skill@taste-skill`, `impeccable@impeccable`, `frontend-design@claude-plugins-official`, `context7@context7-marketplace` | `frontend-skills@lp-skill-packs` (17: `playwright-cli`, `web-design-guidelines`, `awesome-design-md`, `break-ui`, animation pack, `ask-sonner`) | `Figma` only |
| **Overlay: `azure`** | `microsoft-docs@claude-plugins-official` | `.mcp.json`: `azure` | — |
| **Overlay: `cloudflare`** | — | — | Allows `Cloudflare` |
| **Overlay: `lorevolve`** | — | — | Allows `lorevolve-woo` |
| **Overlay: `claude-docs`** | — | — | Allows `Claude Docs` only |
| **Overlay: `pixijs`** | `web-engines@awesome-gamedev-agent-skills` | `pixijs-skills@lp-skill-packs` (26 PixiJS v8 skills) | — |

Disabled everywhere by default (and recommended uninstalled): `gamedev`, `playwright`, `security-guidance`, `ebitengine`, `other-engines`, `superdesign`, `ui-ux-pro-max`.

## Repository mapping
| Preset | Overlays | Repositories |
|---|---|---|
| `base` | `claude-docs` | `ai-workflow`, `ai-toolkit` |
| `base` | — | `BlizzardAPI`, `RiotAPI`, `ryanair_api`, `queue-simulator`, `lp-config`, `lp-fitness`, `lp-work` |
| `unity` | — | `woo-rts`, `woo-runeforge` |
| `godot` | — | `woo-arsenal`, `woo-unwielded` |
| `unreal` | — | `woo-3d` (`UnrealSpecHelper`: Unreal plugins only) |
| `rpgmaker` | — | `rpg_woo` |
| `web` | `cloudflare,azure,lorevolve` | `lorevolve` |
| `web` | `cloudflare,azure` | `RTUB` |
| `web` | `cloudflare` | `nextvision`, `ai-rotulo-demo`, `wedding` |
| `web` | — | `wow-guide`, `lp_hub` |
| `web` | `pixijs` | `hi-lo_game` (if PixiJS v8) |

## Scope rules (2-PC sync & low base context)
- **User scope (`~/.claude/settings.json`):** keep ONLY Core plugins `true`; set every domain plugin and skill pack to `false` so nothing leaks into unrelated repos.
- **Standalone skills (`~/.claude/skills/`):** universal skills only (`code-audit`, `tech-debt-audit`, `stop-slop`). Run `python scripts/build_skill_packs.py` on VICTUS and UFO to pack domain skills into `~/.claude/skill-packs/` (`lp-skill-packs`), toggled per preset via `enabledPlugins`.
- **MCP servers:** keep only `github` in `~/.claude.json` user scope. Portable MCPs (`blender`, `meshy-mcp-server`, `tripo`, `elevenlabs`, `azure`) live in each repo's `.mcp.json` using `${ENV_VAR}` references; machine-path MCPs (`unity-mcp`, `godot`, `godot-playtest`, `unreal-mcp`) use `--scope local` inside the matching repo.
- **Visibility (`tools_loading.md`):** run `python scripts/tools_loading.py --repo <path> --write` (automatic in `preset_apply.py`, `adopt.sh`, and `sync-preset.sh`) to generate each repo's `tools_loading.md` showing active tools, unloaded tools, and any scope leaks.
