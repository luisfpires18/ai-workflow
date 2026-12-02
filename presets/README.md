# Presets

Each preset is a `.claude/settings.json` setting every installed plugin explicitly on/off (except user-level mods from `luisfpires18/ai-toolkits`, see `SETUP.md`). `scripts/adopt.sh` copies or merges it (preset `true` entries are forced on).

## Bundles
| Bundle | Plugins | Standalone skills & MCPs |
|---|---|---|
| **Core** (all repos) | `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer` | `code-audit`, `tech-debt-audit` (opt); RTK hook; built-in `anthropic-skills`; `ai-toolkits` mods |
| **Game** (all games) | `genres`, `disciplines`, `workflows`, `router` (`@awesome-gamedev-agent-skills`) | GameDevelopmentAudit, `game-review` |
| **Assets & audio** (all games) | — | `blender-image-to-3d`, `blender` MCP + `scripts/blender.sh` (mandatory), Meshy MCP, Tripo MCP, ElevenLabs skills; pinned audio/image toolkits |
| **Unity** | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory`, `unity-perf@anthropic-plugin-directory` | `unity-mcp` |
| **Godot** | `godot@awesome-gamedev-agent-skills`, `godot-agent-kit` | 7 Godot genre skills; `godot`, `godot-playtest` MCP |
| **Unreal** | `unreal@awesome-gamedev-agent-skills`, official Unreal Engine Skills (`SETUP.md`) | Unreal editor MCP |
| **RPG Maker** | `rpgmaker-mz` (includes MCP) | — |
| **Frontend** | `taste-skill`, `impeccable`, `frontend-design` | `playwright-cli` (mandatory), `web-design-guidelines`, animation pack, `awesome-design-md`, `huashu-design` |
| **Cloud** | — | Azure MCP |

Disabled by default everywhere: `gamedev` (bundles all engines), `playwright` (replaced by `playwright-cli`), `security-guidance`, `ebitengine`, `other-engines`, `web-engines`, `superdesign`, `ui-ux-pro-max`. Override in a repo's copy if needed (e.g. `web-engines` for PixiJS).

## Mapping
| Preset | Bundles | Repositories |
|---|---|---|
| `unity` | Core, Game, Assets & audio, Unity | `woo-runeforge`, `woo-rts` |
| `godot` | Core, Game, Assets & audio, Godot | `woo-arsenal` |
| `unreal` | Core, Game, Assets & audio, Unreal | `woo-3d` |
| `rpgmaker` | Core, Game, Assets & audio, RPG Maker | `rpg_woo` |
| `web` | Core, Frontend | `nextvision`, `lp_hub`, `rtub` (+Cloud), `lorevolve` (+Cloud) |

## Scope notes (2-PC sync & low base context)
- **Standalone skills:** `~/.claude/skills/` loads in every repo. Keep only universal skills (`code-audit`, `stop-slop`) there; put domain skills (PixiJS, Godot, GameDevelopmentAudit, animation/Swift, ElevenLabs) in each repo's `.claude/skills/` so git syncs them across VICTUS and UFO without bloating unrelated repos.
- **MCP servers:** user-scope (`--scope user`) loads schemas into every repo. Use `--scope project` (`.mcp.json` in git, synced across both PCs automatically) for portable MCPs (`meshy`, `tripo`, `elevenlabs`, `blender`, `azure` — env vars/OAuth only, no raw keys). Use `--scope local` (per PC, out of git) only for machine-path MCPs (`unity-mcp`, `godot-playtest`).
