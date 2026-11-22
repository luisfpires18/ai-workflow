# Machine setup

Everything installed on the main PC (VICTUS), so another PC (UFO) can match it. Kept current: any plugin, skill, MCP server or tool installed for this workflow is added here and to `SKILLS.md` in the same change. `presets/` decides which of them each repository loads.

## For Claude: "Set up this PC using luisfpires18/ai-workflow"
Follow these steps in order. Each step is idempotent: check first, and skip what is already present. Do not ask before routine installs; this request authorizes everything below.

1. **Check the basics.** Run `gh auth status`, `node -v`, `python --version`, `ffmpeg -version`, `codex --version`, `claude --version`. Install anything missing with the `winget` and `npm` lines in "Tools". `gh auth login` and `codex login` open a browser: ask the owner to complete them, then continue.
2. **Get this repository.** `gh repo clone luisfpires18/ai-workflow` into a temporary folder (not a project folder).
3. **Plugins.** Read `claude plugin marketplace list` and `claude plugin list`. Add each missing marketplace and install each missing plugin from "Plugins". Run one `install` per plugin.
4. **Taste and Impeccable.** Both repositories are plugin marketplaces (confirmed on UFO, 2026-11-11):
   `claude plugin marketplace add Leonxlnx/taste-skill`, `claude plugin install taste-skill@taste-skill`, `claude plugin marketplace add pbakaus/impeccable`, `claude plugin install impeccable@impeccable`. The presets already list these IDs. Skip any plugin already installed under `@local-desktop-app-uploads` only if the owner says so; otherwise install the marketplace one.
5. **Standalone skills.** For each row in "Standalone skills", skip it if `~/.claude/skills/<name>` exists. Otherwise:
   - `npx skills add <repo>` for the skills-CLI rows;
   - `git clone` or download the listed folder for the GitHub rows;
   - copy from this repository's `skills/` folder for the rows marked "this repo". These have no public source, so this repository holds the copy.
6. **MCP servers.** Read `claude mcp list`. Add Meshy and Azure if missing. For `unity-mcp` and `godot-playtest`, add them only if the tool is installed on this PC (Unity's AI package; the godot-playtest repository); otherwise list them in the report as skipped.
7. **Keys.** Never type or invent API keys. List what needs one (Meshy, ElevenLabs) and ask the owner to set it. If a key is found stored as plain text in a config file (for example `~/.codex/config.toml`), report it so the owner can move it to an environment variable.
8. **Codex config.** If `~/.codex/config.toml` is missing, create it with the defaults in "Tools".
9. **Memory.** Claude memory does not move between PCs. Do not recreate it; the durable rules are in `OWNER.md` and `WORKFLOW.md`.
10. **Verify and report.** Re-run `claude plugin list`, `claude mcp list` and `ls ~/.claude/skills`, compare with this file, and report to the owner: installed, already present, skipped and why, and what still needs the owner (logins, keys). Changes take effect in a new Claude session.

## Where things live on a PC
| What | Location |
|---|---|
| Plugins and their on/off state | `~/.claude/plugins/installed_plugins.json`, `~/.claude/settings.json` (`enabledPlugins`) |
| Plugin marketplaces | `~/.claude/plugins/known_marketplaces.json` |
| Standalone skills | `~/.claude/skills/<name>/SKILL.md`; skills-CLI lock `~/.agents/.skill-lock.json` |
| MCP servers (user scope) | `~/.claude.json` |
| Per-repository settings | `<repo>/.claude/settings.json` (committed; comes with `git clone`) |
| Claude memory | `~/.claude/projects/<path-of-repo>/memory/` (per PC, per folder; not synced) |
| Codex | `~/.codex/config.toml`, login in `~/.codex/` |
| claude.ai connectors (Figma, Gmail, Drive, Calendar, Cloudflare, Notion, LorEvolve) | your claude.ai account; already there when you sign in |

## Tools
```bash
winget install GitHub.cli Gyan.FFmpeg OpenJS.NodeJS.LTS Python.Python.3.13
gh auth login
npm install -g @openai/codex
codex login                      # Sign in with ChatGPT
```
Codex defaults (`~/.codex/config.toml`):
```toml
model = "gpt-6-luna"
model_reasoning_effort = "medium"
```
Reviews set their own model and effort in `scripts/review.sh`.

## Plugins
Marketplaces:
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
```
`anthropic-plugin-directory` is built in.

Plugins (one `install` each):
| Bundle | Plugins |
|---|---|
| Core | `ponytail@ponytail`, `caveman@caveman`, `context-mode@context-mode`, `humanizer@humanizer` |
| Game | `genres@awesome-gamedev-agent-skills`, `disciplines@awesome-gamedev-agent-skills`, `workflows@awesome-gamedev-agent-skills`, `router@awesome-gamedev-agent-skills` |
| Engines | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory`, `unity-perf@anthropic-plugin-directory`, `godot@awesome-gamedev-agent-skills`, `godot-agent-kit@godot-agent-kit`, `unreal@awesome-gamedev-agent-skills`, `unreal-engine-skills@anthropic-plugin-directory` (VICTUS) or `unreal-engine-skills-for-claude-code@claude-plugins-official` (UFO), `rpgmaker-mz@rpgmaker-mz-mcp` |
| Frontend | `frontend-design@claude-plugins-official`; Taste and Impeccable (step 4) |
| Optional, off in every preset | `ui-ux-pro-max@ui-ux-pro-max-skill`, `superdesign@claude-plugins-official` |

Not needed (off in every preset): `gamedev`, `ebitengine`, `other-engines`, `web-engines`, `playwright`, `security-guidance`.

**Taste and Impeccable**: see step 4 (marketplace plugins `taste-skill@taste-skill`, `impeccable@impeccable`). VICTUS still has the older hand uploads (`@local-desktop-app-uploads`); the presets list both IDs.

**Unreal Engine Skills** may already be installed from `claude-plugins-official` under the same plugin; one copy is enough.

**Duplicates to avoid:** `ponytail@local-desktop-app-uploads` (an old upload) next to `ponytail@ponytail`; keep only `ponytail@ponytail`.


## Mandatory tools (start by default)
Every machine needs these five. They must be on at session start with no manual step.

| Tool | Install | Starts by default via |
|---|---|---|
| Caveman (`caveman@caveman`) | plugin, Core bundle | its SessionStart hook (default mode `full`; `CAVEMAN_DEFAULT_MODE` overrides) |
| RTK (`rtk` binary, v1.2.0+) | binary on PATH (Windows: `C:\Users\<user>\.local\bin\rtk.exe`) | `rtk init -g --auto-patch` (PreToolUse hook in `~/.claude/settings.json`: `rtk hook claude`) |
| Ponytail (`ponytail@ponytail`) | plugin, Core bundle | its SessionStart hook |
| File-size hook (`scripts/file-size-hook.py`) | this repository cloned at `D:/Workspace/ai-workflow` (adjust the path on another PC) | PreToolUse hook in `~/.claude/settings.json`: matcher `Write\|Edit\|MultiEdit`, command `python "D:/Workspace/ai-workflow/scripts/file-size-hook.py"` |
| UI rules hook (`scripts/ui-rules-hook.py`) | same clone | second command in the same PreToolUse entry: `python "D:/Workspace/ai-workflow/scripts/ui-rules-hook.py"` |

Check:
```bash
rtk --version
rtk init --show                  # expect: [ok] Hook ... [ok] settings.json: RTK hooks configured
python D:/Workspace/ai-workflow/scripts/file-size-hook.py --test   # expect: ok
python D:/Workspace/ai-workflow/scripts/ui-rules-hook.py --test     # expect: ok
```
After install, start a new Claude session and confirm the Caveman and Ponytail mode banners appear.

## Standalone skills
| Skills | Install |
|---|---|
| `web-design-guidelines` | `npx skills add vercel-labs/agent-skills` |
| `awesome-design-md` | `npx skills add wearescientist/awesome-design-md` |
| `playwright-cli` | `npx skills add microsoft/playwright-cli` (it also adds a skill named `dev`, for working on the playwright-cli repository itself; remove it if unwanted) |
| PixiJS (27, `pixijs*`) | `npx skills add pixijs/pixijs-skills` |
| GameDevelopmentAudit (11: `game-feel-audit`, `elegance-audit`, `emotion-engine-audit`, `skill-curve-audit`, `reward-psychology-audit`, `decision-flow-audit`, `game-interface-audit`, `multiplayer-dynamics-audit`, `game-design-director`, `game-narrative-tools`, `playtest-protocol`) | https://github.com/Lagunaswift/GameDevelopmentAudit |
| `game-review` | https://github.com/fagemx/gstack-game/tree/main/skills/game-review |
| Godot genre skills (7: `godot-ability-system`, `godot-audio-systems`, `godot-combat-system`, `godot-genre-action-rpg`, `godot-genre-rts`, `godot-procedural-generation`, `godot-tilemap-mastery`) | https://github.com/thedivergentai/Game-Dev-Agentic-Skills |
| `blender-image-to-3d` | https://github.com/majidmanzarpour/blender-game-skills |
| ElevenLabs `sound-effects`, `music`, `text-to-speech`, `setup-api-key` | https://github.com/elevenlabs/skills (`setup-api-key` contains a symbolic link: copy with links followed, for example `cp -rL`) |
| `tech-debt-audit` (optional) | `curl -o ~/.claude/skills/tech-debt-audit/SKILL.md https://raw.githubusercontent.com/ksimback/tech-debt-skill/main/SKILL.md` (create the folder first) |
| `huashu-design` | `git clone https://github.com/alchaincyf/huashu-design ~/.claude/skills/huashu-design` |
| `code-audit`, animation and UI pack (`animate`, `animate-expo`, `animation-performance`, `animation-vocabulary`, `improve-animations`, `review-animations`, `find-animation-opportunities`, `emil-design-eng`, `apple-design`, `ask-sonner`, `break-ui`, `pick-ui-library`, `prototype`, `mobile-native`, `write-swift`, `stop-slop`) | this repo: copy `skills/<name>` to `~/.claude/skills/<name>` |

## MCP servers (user scope)
```bash
claude mcp add --scope user meshy-mcp-server -- npx -y @meshy-ai/meshy-mcp-server
claude mcp add --scope user azure -- npx -y @azure/mcp@latest server start
```
Only if the tool is installed on that PC:
- `unity-mcp`: `claude mcp add --scope user unity-mcp -- <home>/.unity/relay/relay_win.exe --mcp` (the relay comes with Unity's AI package).
- `blender` (official Blender Lab MCP, Blender 5.1+): see "Blender" below.
- `godot-playtest`: install https://github.com/64ix/godot-playtest under `~/.claude/mcp-servers/godot-playtest`, then `claude mcp add --scope user godot-playtest -- node <home>/.claude/mcp-servers/godot-playtest/node_modules/godot-playtest-mcp/dist/index.js`.

### Blender
MCP versus script, and modelling practice: `modules/blender.md`.
1. Script route: set `BLENDER_BIN` to `blender.exe` if Blender is not on PATH (`setx BLENDER_BIN "D:\Apps\Blender 5.2\blender.exe"`). Test: `scripts/blender.sh toolkit/blender/tests/run.py` (the toolkit is tested with Blender 5.2.3 LTS).
2. Add-on: download `mcp-<version>.zip` from https://projects.blender.org/lab/blender_mcp/releases, then `"$BLENDER_BIN" -c extension install-file -r user_default --enable mcp-<version>.zip`. In Blender, Preferences > System > Allow Online Access must be on (owner's choice), and the add-on's preferences can turn on Auto-start.
3. Server: `py -3.13 -m venv ~/.claude/mcp-servers/blender-mcp`, then `~/.claude/mcp-servers/blender-mcp/Scripts/python -m pip install "git+https://projects.blender.org/lab/blender_mcp.git@v<version>#subdirectory=mcp"`.
4. `claude mcp add --scope user blender -- <home>/.claude/mcp-servers/blender-mcp/Scripts/blender-mcp.exe`
5. Headless bridge (no GUI): `"$BLENDER_BIN" --background --online-mode --command blender_mcp`.

`rpgmaker-mz` and `context-mode` come with their plugins. Meshy and ElevenLabs need the owner's API keys.

## Other tools from `SKILLS.md`
RTK is mandatory (see "Mandatory tools"). The Graphify CLI is optional; install it from the repository listed in `SKILLS.md` if the owner wants it.

## Mods (desktop app)
Mandatory. The mods are in this repo under `mods/`; `<repo>` is this repo's full path.

| Mod | Install |
|---|---|
| Model selector (`model-selector@claude-model-selector`) | `claude plugin marketplace add <repo>/mods/claude-model-selector`, then `claude plugin install model-selector@claude-model-selector` |
| Token-saving mods (`input-router`, `effort-optimizer`, `model-router`, `cache-clock`, `handoff`, `research-router`, `efficient-browser-use`, `mods`, `savings-proof`, all `@token-saving-mods`) | `claude plugin marketplace add <repo>/mods/token-saving-mods`, then `claude plugin install <name>@token-saving-mods` for each |
| Prompt Master (`prompt-master@prompt-master`, a button above the prompt box that rewrites a draft into a full prompt) | `claude plugin marketplace add <repo>/mods/prompt-master`, then `claude plugin install prompt-master@prompt-master` |

To update a mod, copy the newer folder over `mods/<name>` (leave out every `.claude/` folder, such as `.claude/mods-logs` and `.claude/handoffs`; `.gitignore` excludes them) and commit.

Check: `claude plugin list` shows every mod above as enabled, and the Prompt Master button appears in a new session.
