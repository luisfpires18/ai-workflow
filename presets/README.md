# Presets

Each preset is a `.claude/settings.json` that lists every installed plugin explicitly, on or off, except the user-level mods from luisfpires18/ai-toolkits (installed per machine, see `SETUP.md`). `scripts/adopt.sh` copies it in, or merges it into an existing file (entries that are on are always forced on).

## Bundles
| Bundle | Plugins | Standalone skills and MCP servers |
|---|---|---|
| **Core** (every repo) | `ponytail` (mandatory), `caveman`, `context-mode`, `humanizer` | `code-audit`, `tech-debt-audit` (optional); RTK hook; built-in anthropic-skills; mods from luisfpires18/ai-toolkits (token-saving mods, model selector, Prompt Master; see `SETUP.md`, "Mods") |
| **Game** (every game) | `genres`, `disciplines`, `workflows`, `router` (all `@awesome-gamedev-agent-skills`) | GameDevelopmentAudit, `game-review` |
| **Assets and audio** (every game) | — | `blender-image-to-3d`, `blender` MCP and `scripts/blender.sh` (both mandatory, `modules/blender.md`), Meshy MCP, Tripo MCP, ElevenLabs `sound-effects`, `music`, `text-to-speech`; pinned audio and image toolkits (`modules/audio.md`, `modules/image.md`; no plugin, skill or MCP) |
| **Unity** | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory` (official), `unity-perf@anthropic-plugin-directory` | `unity-mcp` |
| **Godot** | `godot@awesome-gamedev-agent-skills`, `godot-agent-kit` | 7 Godot genre skills; `godot`, `godot-playtest` MCP |
| **Unreal** | `unreal@awesome-gamedev-agent-skills`, the official Unreal Engine Skills (one of two plugin IDs per machine; see `SETUP.md`) | its editor MCP |
| **RPG Maker** | `rpgmaker-mz` (includes its MCP) | — |
| **Frontend** | `taste-skill`, `impeccable`, `playwright-cli` skill (all mandatory), `frontend-design` | `web-design-guidelines`, animation pack, `awesome-design-md`, `huashu-design` |
| **Cloud** | — | Azure MCP |

Off everywhere: `gamedev` (it bundles every engine, so it would load Godot and Unreal skills in a Unity repo), `playwright` (`playwright-cli` covers it), `security-guidance`, `ebitengine`, `other-engines`, `web-engines`, `superdesign`, `ui-ux-pro-max` (overlap Taste and Impeccable). Turn one on in a repository's copy when a project needs it, for example `web-engines` for PixiJS.

## Presets and repositories
| Preset | Bundles | Repositories |
|---|---|---|
| `unity` | Core, Game, Assets and audio, Unity | woo-runeforge, woo-rts |
| `godot` | Core, Game, Assets and audio, Godot | woo-arsenal |
| `unreal` | Core, Game, Assets and audio, Unreal | woo-3d |
| `rpgmaker` | Core, Game, Assets and audio, RPG Maker | rpg_woo |
| `web` | Core, Frontend | nextvision, lp_hub, rtub, lorevolve |

rtub and lorevolve also use the **Cloud** bundle (Azure).

## What settings cannot switch
- **Standalone skills** in `~/.claude/skills/` load in every repository. Engine-specific ones (the Godot genre skills) belong in that repository's `.claude/skills/` folder.
- **MCP servers** installed for your whole account start everywhere. To limit one, remove it at user level and add it inside the repository with `claude mcp add --scope local <name> -- <command>` (local scope stays out of git because the commands contain your own paths). Candidates: `unity-mcp`, `godot`, `godot-playtest`, Azure.
