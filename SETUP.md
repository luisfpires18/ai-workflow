# Machine setup

Everything installed on the main PC (VICTUS), so another PC (UFO) can match it. Kept current: any plugin, skill, MCP server or tool installed for this workflow is added here and to `SKILLS.md` in the same change. `presets/` decides which of them each repository loads.

## Where things live on a PC
| What | Location | Recreate with |
|---|---|---|
| Plugins and their on/off state | `~/.claude/plugins/installed_plugins.json`, `~/.claude/settings.json` (`enabledPlugins`) | "Plugins" below |
| Plugin marketplaces | `~/.claude/plugins/known_marketplaces.json` | "Plugins" below |
| Standalone skills | `~/.claude/skills/<name>/SKILL.md`; installer lock `~/.agents/.skill-lock.json` | "Standalone skills" below |
| MCP servers (user scope) | `~/.claude.json` | "MCP servers" below |
| Per-repository settings | `<repo>/.claude/settings.json` (committed) | comes with `git clone` |
| Claude memory | `~/.claude/projects/<path-of-repo>/memory/` (per PC, per folder) | not synced; durable rules belong in this repo instead |
| Codex | `~/.codex/config.toml`, login in `~/.codex/` | "Tools" below |
| claude.ai connectors (Figma, Gmail, Drive, Calendar, Cloudflare, Notion, LorEvolve) | your claude.ai account | already there when you sign in |

## Tools
```bash
winget install GitHub.cli Gyan.FFmpeg OpenJS.NodeJS.LTS Python.Python.3.13
gh auth login
npm install -g @openai/codex
codex login                      # Sign in with ChatGPT
```
Codex defaults used here (`~/.codex/config.toml`): `model = "gpt-6-luna"`, `model_reasoning_effort = "medium"`. Reviews set their own model and effort.

## Plugins
```bash
claude plugin marketplace add JuliusBrussee/caveman
claude plugin marketplace add https://github.com/blader/humanizer.git
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin marketplace add DietrichGebert/ponytail
claude plugin marketplace add https://github.com/Redseb/rpgmaker-mz-mcp.git
claude plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
claude plugin marketplace add https://github.com/gamedev-skills/awesome-gamedev-agent-skills.git
claude plugin marketplace add kotaroyamazaki/godot-agent-kit
claude plugin marketplace add mksglu/context-mode

claude plugin install ponytail@ponytail caveman@caveman context-mode@context-mode humanizer@humanizer
claude plugin install genres@awesome-gamedev-agent-skills disciplines@awesome-gamedev-agent-skills workflows@awesome-gamedev-agent-skills router@awesome-gamedev-agent-skills
claude plugin install unity@awesome-gamedev-agent-skills godot@awesome-gamedev-agent-skills unreal@awesome-gamedev-agent-skills
claude plugin install godot-agent-kit@godot-agent-kit rpgmaker-mz@rpgmaker-mz-mcp
claude plugin install unity-perf@anthropic-plugin-directory
claude plugin install frontend-design@claude-plugins-official ui-ux-pro-max@ui-ux-pro-max-skill superdesign@claude-plugins-official
```
If `install` takes one plugin at a time on your version, run one line per plugin.

Not needed (off in every preset, safe to skip): `gamedev`, `ebitengine`, `other-engines`, `web-engines`, `playwright`, `security-guidance`.

**Taste and Impeccable** were uploaded through the desktop app (`@local-desktop-app-uploads`). On a new PC, install them from their repositories ([Taste](https://github.com/Leonxlnx/taste-skill), [Impeccable](https://github.com/pbakaus/impeccable)), then update their IDs in `presets/` if the marketplace name differs.

**Synced from claude.ai** (no install command; appear in the desktop app when signed in): official Unity plugin, Unreal Engine Skills.

## Standalone skills
Installed with the skills CLI (`~/.agents/.skill-lock.json`):
```bash
npx skills add vercel-labs/agent-skills        # web-design-guidelines
npx skills add wearescientist/awesome-design-md
npx skills add microsoft/playwright-cli
npx skills add pixijs/pixijs-skills            # 27 PixiJS skills
```
Copied by hand into `~/.claude/skills/` (sources from `SKILLS.md`):
| Skills | Source |
|---|---|
| GameDevelopmentAudit (11: `game-feel-audit`, `elegance-audit`, …) | https://github.com/Lagunaswift/GameDevelopmentAudit |
| `game-review` | https://github.com/fagemx/gstack-game/tree/main/skills/game-review |
| Godot genre skills (7: `godot-ability-system`, …) | https://github.com/thedivergentai/Game-Dev-Agentic-Skills |
| `blender-image-to-3d` | https://github.com/majidmanzarpour/blender-game-skills |
| ElevenLabs `sound-effects`, `music`, `text-to-speech`, `setup-api-key` | https://github.com/elevenlabs/skills |
| `code-audit`, `tech-debt-audit`, animation and UI pack, `huashu-design` | source not recorded: copy the folders from VICTUS `~/.claude/skills/` |

Simplest on a new PC: copy the whole `~/.claude/skills/` folder from VICTUS.

## MCP servers (user scope)
```bash
claude mcp add --scope user meshy-mcp-server -- npx -y @meshy-ai/meshy-mcp-server
claude mcp add --scope user azure -- npx -y @azure/mcp@latest server start
```
Machine-specific (install the tool first, then point at its path on that PC):
- `unity-mcp`: Unity's relay, `~/.unity/relay/relay_win.exe --mcp` (installed by the Unity AI package).
- `godot-playtest`: `node ~/.claude/mcp-servers/godot-playtest/node_modules/godot-playtest-mcp/dist/index.js`, from https://github.com/64ix/godot-playtest.
- `rpgmaker-mz` and `context-mode` come with their plugins.

Meshy needs its API key; ElevenLabs needs its key when used.

## Other tools from `SKILLS.md`
RTK (`rtk`, Bash hook), Graphify CLI: install from their repositories listed in `SKILLS.md` if wanted.
