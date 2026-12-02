# Machine setup

Everything installed on the main PC (VICTUS), so another PC (UFO) can match it. Any install for this workflow is added here and to `SKILLS.md` in the same change; `presets/` decides what each repository loads.

## For Claude: "Set up this PC using luisfpires18/ai-workflow"
Do these in order. Each step checks first and skips what is present. This request authorizes every routine install below.

1. **Basics:** `gh auth status`, `node -v`, `python --version`, `ffmpeg -version`, `codex --version`, `agy --version`, `claude --version`. Install what is missing ("Tools"). `gh auth login`, `codex login` and the first `agy` run open a browser: ask the owner to finish them.
2. **This repository:** `gh repo clone luisfpires18/ai-workflow` into a temporary folder.
3. **Plugins:** compare `claude plugin marketplace list` and `claude plugin list` with "Plugins"; add missing marketplaces, one `install` per missing plugin.
4. **Standalone skills:** skip a row if `~/.claude/skills/<name>` exists. Otherwise `npx skills add`, clone the listed GitHub folder, or copy from this repository's `skills/`.
5. **MCP servers:** compare `claude mcp list` with "MCP servers". Add `unity-mcp`, `godot-playtest` and `blender` only if that tool is on this PC; otherwise report them as skipped.
6. **Mandatory tools and mods:** "Mandatory tools", then "Mods".
7. **Keys:** never type or invent API keys. List what needs one (Meshy, ElevenLabs) and ask the owner. Report any key stored as plain text in a config file (e.g. `~/.codex/config.toml`) so the owner can move it to an environment variable.
8. **Codex config:** create `~/.codex/config.toml` from "Tools" if missing.
9. **Memory** does not move between PCs. Do not recreate it; the durable rules are in `OWNER.md` and `WORKFLOW.md`.
10. **Verify and report:** rerun `claude plugin list`, `claude mcp list`, `ls ~/.claude/skills`; report installed, already present, skipped and why, and what needs the owner. Changes apply in a new session.

## Where things live
| What | Location |
|---|---|
| Plugins, on/off state | `~/.claude/plugins/installed_plugins.json`, `~/.claude/settings.json` (`enabledPlugins`) |
| Marketplaces | `~/.claude/plugins/known_marketplaces.json` |
| Standalone skills | `~/.claude/skills/<name>/`; skills-CLI lock `~/.agents/.skill-lock.json` |
| MCP servers (user scope) | `~/.claude.json` |
| Per-repository settings | `<repo>/.claude/settings.json` (committed) |
| Claude memory | `~/.claude/projects/<path-of-repo>/memory/` (per PC, not synced) |
| Codex | `~/.codex/config.toml`, login in `~/.codex/` |
| Antigravity CLI (Gemini reviews) | `~/.gemini/antigravity-cli/settings.json`, login via first `agy` run |
| claude.ai connectors | the claude.ai account |

## Tools
```bash
winget install GitHub.cli Gyan.FFmpeg OpenJS.NodeJS.LTS Python.Python.3.13
gh auth login
npm install -g @openai/codex
codex login                      # Sign in with ChatGPT
```
Antigravity CLI (`agy`, for Gemini reviews), in PowerShell; the first `agy` run signs in with Google OAuth (the Gemini subscription), then `/exit`:
```powershell
irm https://antigravity.google/cli/install.ps1 | iex
agy
```
Open a new shell afterwards (or set `AGY` to the full path). `review.sh` also looks in `%LOCALAPPDATA%/agy/bin/agy` when `agy` is not on `PATH`, so a shell started before the install still works. Check that `useG1Credits` is not `true` in `~/.gemini/antigravity-cli/settings.json`; it spends AI credits after the plan quota. Never set it and never change agy's permission rules; `review.sh` checks the setting before every Gemini run. Gemini CLI (`gemini`) no longer serves personal AI Pro accounts: do not install it.
`~/.codex/config.toml` (reviews set their own model and effort in `scripts/review.sh`):
```toml
model = "gpt-6.1-sol"
model_reasoning_effort = "medium"
```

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
claude plugin marketplace add Leonxlnx/taste-skill
claude plugin marketplace add pbakaus/impeccable
```
`anthropic-plugin-directory` is built in.

| Bundle | Plugins |
|---|---|
| Core | `ponytail@ponytail`, `caveman@caveman`, `context-mode@context-mode`, `humanizer@humanizer` |
| Game | `genres`, `disciplines`, `workflows`, `router` (all `@awesome-gamedev-agent-skills`) |
| Engines | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory`, `unity-perf@anthropic-plugin-directory`, `godot@awesome-gamedev-agent-skills`, `godot-agent-kit@godot-agent-kit`, `unreal@awesome-gamedev-agent-skills`, `unreal-engine-skills@anthropic-plugin-directory` (VICTUS) or `unreal-engine-skills-for-claude-code@claude-plugins-official` (UFO; one copy is enough), `rpgmaker-mz@rpgmaker-mz-mcp` |
| Frontend | `frontend-design@claude-plugins-official`, `taste-skill@taste-skill`, `impeccable@impeccable` |
| Optional, off in every preset | `ui-ux-pro-max@ui-ux-pro-max-skill`, `superdesign@claude-plugins-official` |

Not needed (off in every preset): `gamedev`, `ebitengine`, `other-engines`, `web-engines`, `playwright`, `security-guidance`.

- VICTUS still has hand uploads of Taste and Impeccable (`@local-desktop-app-uploads`); the presets list both IDs. Install the marketplace ones unless the owner says to keep only the uploads.
- Keep only `ponytail@ponytail`; remove an old `ponytail@local-desktop-app-uploads`.

## Mandatory tools
On at session start, no manual step.

| Tool | Install | Starts via |
|---|---|---|
| Caveman, Ponytail | Core plugins | their SessionStart hooks (Caveman mode `full`; `CAVEMAN_DEFAULT_MODE` overrides) |
| RTK (v1.2.0+) | binary on PATH (Windows: `C:\Users\<user>\.local\bin\rtk.exe`) | `rtk init -g --auto-patch` (PreToolUse hook `rtk hook claude`) |
| File-size hook | this repository at `D:/Workspace/ai-workflow` (adjust per PC) | PreToolUse in `~/.claude/settings.json`, matcher `Write\|Edit\|MultiEdit`: `python "D:/Workspace/ai-workflow/scripts/file-size-hook.py"` |
| UI rules hook | same clone | second command in that entry: `python "D:/Workspace/ai-workflow/scripts/ui-rules-hook.py"` |
| Milestone loop | same clone; needs `gh`, `claude` and, per repository, `.ai/checks.sh` | by hand, from the repository root on its clean integration branch: `python "D:/Workspace/ai-workflow/scripts/milestone-loop.py" "M<n>: <title>"` (test: `--test`, no network) |
| Context hook | same clone | PreToolUse, matcher `.*`, and UserPromptSubmit: `python "D:/Workspace/ai-workflow/scripts/context-hook.py"` (never blocks; `AI_ROLE=task` hands off at 30% of the model window, any other chat moves to a fresh session at 35%; `AI_CONTEXT_WARN_PCT`, `AI_CONTEXT_STOP_PCT`, `AI_CONTEXT_WINDOW` tune it, `AI_CONTEXT_WARN` and `AI_CONTEXT_STOP` set absolute tokens) |
| Jarvis voice (Windows) | same clone; `ELEVENLABS_API_KEY` user environment variable (never in this repository); `pip install openwakeword sounddevice numpy`; `claude auth login` (the CLI sign-in is separate from the desktop app; without it summaries fall back to session titles) | One command per PC: `python "D:/Workspace/ai-workflow/scripts/jarvis-hook.py" --install`. It adds the hooks (`Notification`, `PreToolUse` on `AskUserQuestion`, `Stop`, `StopFailure`) to `~/.claude/settings.json` with this clone's path (backup: `settings.json.pre-jarvis`) and puts `jarvis-listen.cmd` in `shell:startup`. Rerun after moving the clone. Alerts speak when a session needs permission or asks a question; "Hey Jarvis, what is the current state?" speaks one sentence per project active in the last 2 hours. Uses the Windows default mic and speakers. Everything it says: `scripts/jarvis.json`. Log and audio cache: `%LOCALAPPDATA%\jarvis-voice` |
| Agent model hook | same clone | PreToolUse, matcher `Agent\|Task`: `python "D:/Workspace/ai-workflow/scripts/agent-model-hook.py"` (blocks a `general-purpose` subagent call with no `model`) |

```bash
rtk init --show                  # expect: [ok] Hook ... [ok] settings.json: RTK hooks configured
python D:/Workspace/ai-workflow/scripts/file-size-hook.py --test   # expect: ok
python D:/Workspace/ai-workflow/scripts/ui-rules-hook.py --test     # expect: ok
python D:/Workspace/ai-workflow/scripts/context-hook.py --test      # expect: ok
python D:/Workspace/ai-workflow/scripts/jarvis-hook.py --test       # expect: ok
python D:/Workspace/ai-workflow/scripts/jarvis-listen.py --test     # expect: ok
python D:/Workspace/ai-workflow/scripts/jarvis-summary.py --test    # expect: ok
python D:/Workspace/ai-workflow/scripts/agent-model-hook.py --test  # expect: ok
```
Then confirm the Caveman and Ponytail banners in a new session.

## Standalone skills
| Skills | Install |
|---|---|
| `web-design-guidelines` | `npx skills add vercel-labs/agent-skills` |
| `awesome-design-md` | `npx skills add wearescientist/awesome-design-md` |
| `playwright-cli` (mandatory for frontend) | `npm i -g @playwright/cli`, then `npx skills add microsoft/playwright-cli` (also adds a `dev` skill; remove it if unwanted) |
| PixiJS (27) | `npx skills add pixijs/pixijs-skills` |
| GameDevelopmentAudit (11) | https://github.com/Lagunaswift/GameDevelopmentAudit |
| `game-review` | https://github.com/fagemx/gstack-game/tree/main/skills/game-review |
| Godot genre skills (7) | https://github.com/thedivergentai/Game-Dev-Agentic-Skills |
| `blender-image-to-3d` | https://github.com/majidmanzarpour/blender-game-skills |
| ElevenLabs `sound-effects`, `music`, `text-to-speech`, `setup-api-key` | https://github.com/elevenlabs/skills (copy with links followed, e.g. `cp -rL`) |
| `tech-debt-audit` (optional) | `curl -o ~/.claude/skills/tech-debt-audit/SKILL.md https://raw.githubusercontent.com/ksimback/tech-debt-skill/main/SKILL.md` (create the folder first) |
| `huashu-design` | `git clone https://github.com/alchaincyf/huashu-design ~/.claude/skills/huashu-design` |
| `code-audit`, `stop-slop`, animation and UI pack (`SKILLS.md`) | copy `skills/<name>` to `~/.claude/skills/<name>` |

## MCP servers (user scope)
```bash
claude mcp add --scope user meshy-mcp-server -- npx -y @meshy-ai/meshy-mcp-server
claude mcp add --scope user azure -- npx -y @azure/mcp@latest server start
claude mcp add --transport http --scope user --client-id studio-claude-code --callback-port 3000 tripo https://msapi.tripo3d.ai/mcp
claude mcp add-json --scope user elevenlabs '{"type":"stdio","command":"uvx","args":["elevenlabs-mcp"],"env":{"ELEVENLABS_API_KEY":"${ELEVENLABS_API_KEY}"}}'
```
ElevenLabs (official `elevenlabs-mcp`, needs `uv`): the config only references `ELEVENLABS_API_KEY`, never stores it. The owner sets the key once per PC in PowerShell, then restarts Claude Code: `[Environment]::SetEnvironmentVariable('ELEVENLABS_API_KEY', '<key>', 'User')`. Check: `claude mcp get elevenlabs` shows Connected.
Audio and image toolkits (`modules/audio.md`, `modules/image.md`, tags `audio-v0.2.0`, `image-v0.2.0`): no plugin, skill or MCP. The audio toolkit reads the same `ELEVENLABS_API_KEY`. The image toolkit needs Pillow: `python -m pip install -r Tools/.image-toolkit/image/requirements.txt` in the game repository after the pin fetch. Lyria API routes read `GEMINI_API_KEY` (Gemini API) or `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_ACCESS_TOKEN` (Vertex AI); only the owner sets them, and only after authorizing that billing in `billing.json` (`modules/audio.md` "Budget and spend").
Tripo (official Tripo Studio MCP, hosted, OAuth, no API key): after adding it, the owner runs `claude mcp login tripo` once per PC and signs in to their Tripo Studio account in the browser that opens. It spends Studio credits. Its official skill (credit rules, generation, export): `claude plugin marketplace add Tripo-Developer/Tripo-Studio-MCP` then `claude plugin install tripo-studio-mcp@tripo-studio`. Guide: https://www.tripo3d.ai/help/mcp/getting-started-with-tripo-studio-mcp
Only if the tool is on that PC:
- `unity-mcp`: `claude mcp add --scope user unity-mcp -- <home>/.unity/relay/relay_win.exe --mcp` (relay from Unity's AI package).
- `godot-playtest`: install https://github.com/64ix/godot-playtest under `~/.claude/mcp-servers/godot-playtest`, then `claude mcp add --scope user godot-playtest -- node <home>/.claude/mcp-servers/godot-playtest/node_modules/godot-playtest-mcp/dist/index.js`.
- `blender`: below.

`rpgmaker-mz` and `context-mode` come with their plugins.

### Blender
Usage rules: `modules/blender.md`.
1. Script route: set `BLENDER_BIN` if Blender is not on PATH (`setx BLENDER_BIN "D:\Apps\Blender 5.2\blender.exe"`). Test: `bash scripts/blender.sh <script.py>` on any bpy script (Blender 5.2.3 LTS). The asset toolkit's own tests run in luisfpires18/ai-toolkits (`asset/tests/run.py`).
2. Server: `claude mcp add --scope user blender -- uvx mcp-for-blender` (needs `uv`: `winget install --id=astral-sh.uv -e`).
3. Add-on: `uvx mcp-for-blender install-addon`, then enable "MCP for Blender" in Preferences > Add-ons. It starts with Blender (check: 3D viewport, `N`, "MCP for Blender" tab).
4. Do not also enable the official Blender Lab MCP add-on: same port 9876.

## Mods (desktop app)
Mandatory. All mods are in the luisfpires18/ai-toolkits (`mods/`), one marketplace:
```bash
claude plugin marketplace add luisfpires18/ai-toolkits
for m in input-router effort-optimizer model-router cache-clock handoff research-router efficient-browser-use mods savings-proof model-selector prompt-master; do claude plugin install $m@ai-toolkits; done
```
To update, edit and push ai-toolkits, then `claude plugin marketplace update ai-toolkits` on each PC. Check: `claude plugin list` shows every mod enabled, and the Prompt Master button appears in a new session.

## Shared templates token (once per account, not per PC)
The `publish-templates` workflow copies `templates/github/` into the public repository `luisfpires18/.github`. It needs one secret. The owner creates it; Claude never does.
1. GitHub > Settings > Developer settings > Personal access tokens > Fine-grained tokens > **Generate new token**.
2. Name `ai-workflow templates`. Expiration: 1 year (set a reminder). Resource owner: `luisfpires18`.
3. Repository access: **Only select repositories** > `luisfpires18/.github`.
4. Repository permissions: **Contents: Read and write**. Leave everything else at No access (Metadata: Read-only is added automatically).
5. Generate, copy the token, then in `luisfpires18/ai-workflow` > Settings > Secrets and variables > Actions > **New repository secret**: name `TEMPLATES_TOKEN`, value the token. Or run `gh secret set TEMPLATES_TOKEN --repo luisfpires18/ai-workflow` and paste it.
6. Check: Actions > `publish-templates` > **Run workflow** on `main`. It ends green with "Mirror already up to date" or a new commit in `luisfpires18/.github`.
When the token expires the workflow fails at checkout; repeat steps 1 to 5.
