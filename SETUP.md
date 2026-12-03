# Machine setup

Matches the main PC (VICTUS) on any second PC (UFO). Record every install/removal here, in `SKILLS.md`, and in `presets/` in the same change.

## Automated setup ("Set up this PC using luisfpires18/ai-workflow")
Steps 3, 4 and 7 are covered by `python scripts/sync_machine.py apply --yes` (see "Machine sync"); the lists below are the reference it follows.
Run in order; check first and skip anything present. Routine installs below are authorized.
1. **Basics:** check `gh auth status`, `node -v`, `python --version`, `ffmpeg -version`, `codex --version`, `agy --version`, `claude --version`; install missing ("Tools"). Ask owner to complete browser logins (`gh auth login`, `codex login`, first `agy` run).
2. **Repo:** `gh repo clone luisfpires18/ai-workflow` into a temporary folder.
3. **Plugins:** diff `claude plugin marketplace list` and `claude plugin list` against "Plugins"; add missing marketplaces and plugins.
4. **Standalone skills & skill packs:** install universal skills (`code-audit`, `stop-slop`, `tech-debt-audit`) in `~/.claude/skills/`, install domain skills once, then run `python scripts/build_skill_packs.py` to move domain skills into `~/.claude/skill-packs/` (`lp-skill-packs` marketplace, default `false` in `~/.claude/settings.json`).
5. **MCP servers:** keep only `github` in `~/.claude.json` user scope. Portable MCPs (`blender`, `meshy-mcp-server`, `tripo`, `elevenlabs`, `azure`) live in each repo's `.mcp.json` (synced via `scripts/preset_apply.py` / `scripts/sync-preset.sh`). Add `unity-mcp`, `godot`, `godot-playtest`, and `unreal-mcp` with `--scope local` inside the matching repo only.
6. **User defaults & visibility:** keep only Core plugins `true` in `~/.claude/settings.json` (all domain plugins and skill packs `false`). Run `python scripts/tools_loading.py --repo <path> --write --audit` to generate `tools_loading.md` and confirm zero scope leaks.
7. **Hooks & mods:** configure "Mandatory tools", then "Mods".
8. **Keys:** never invent or type API keys. Set `MESHY_API_KEY` and `ELEVENLABS_API_KEY` as Windows User env vars (`[Environment]::SetEnvironmentVariable(...)`) so repo `.mcp.json` files reference `${MESHY_API_KEY}` / `${ELEVENLABS_API_KEY}` with zero plaintext keys. Flag any plaintext key in config files (e.g. `~/.codex/config.toml`).
9. **Codex config:** create `~/.codex/config.toml` if missing (do not put project MCPs like `cloudflare` or `meshy-mcp-server` globally in Codex).
10. **Memory:** per-PC only; do not migrate (durable rules live in `OWNER.md` and `WORKFLOW.md`).
11. **Verify:** rerun `claude plugin list`, `claude mcp list`, `python scripts/tools_loading.py --repo . --audit`; report installed, existing, skipped (+ reason), and owner steps.

## Machine sync
`presets/machine-manifest.json` is the user-level baseline: hooks, marketplaces, plugins, skill packs, the `github` MCP and one Codex table. `scripts/sync_machine.py` checks and applies it. Run from the ai-workflow clone:
```bash
python scripts/sync_machine.py check                    # read-only drift report, exit 1 on drift; --hooks replays hook events
python scripts/sync_machine.py apply                    # dry run: lists planned changes
python scripts/sync_machine.py apply --yes              # writes, with backups and a journal in ~/.claude/ai-workflow-backups/
python scripts/sync_machine.py apply --yes --prune      # also uninstalls retired plugins and marketplaces (not undoable)
python scripts/sync_machine.py restore                  # lists runs; restore <timestamp> undoes one
```
Update a PC: `git pull --ff-only` on a clean tree, then `apply`. `session.sh claim` prints one `machine-sync:` line (drift count, or "not applied on this PC"); it never blocks.

Machine-specific domain exclusions: `presets/machine-manifest.json` maps domain capabilities (`domain_capabilities`) and per-host defaults (`machine_profiles`, e.g. `VICTUS` excludes `unreal`). Any PC can also add local exclusions in `~/.claude/ai-workflow-machine-local.json` (`{"exclude_capabilities": ["unreal"]}` or `exclude_plugins`). Excluded domain plugins are reported `NOT APPLICABLE` (non-failing), are never installed, replaced, or uninstalled by `apply`, and never block core tooling or hook reconciliation.

`apply` never writes `~/.claude.json`. When the user-scope `github` MCP is missing or wrong, it prints this one-time command; run it in your own shell:
```bash
claude mcp add -s user -t http github https://api.githubcopilot.com/mcp/readonly -H "Authorization: Bearer <your GitHub PAT>"
```
Never commit or paste a token. Check reports env and header names, never values.

## Ownership
ai-workflow owns every key in `machine-manifest.json`. `lp-config` (private) owns personal settings: theme, model, permissions, machine env, `desktop`, `windows`. Its `claude/settings.json` and `codex/config.toml` still list plugins, marketplaces and MCP that overlap the manifest. Dropping them is a separate lp-config issue. Nothing is deleted from lp-config here.

## Paths
| Item | Path |
|---|---|
| Plugins & state | `~/.claude/plugins/installed_plugins.json`, `~/.claude/settings.json` (`enabledPlugins`) |
| Marketplaces | `~/.claude/plugins/known_marketplaces.json` |
| Standalone skills | `~/.claude/skills/<name>/` (lock: `~/.agents/.skill-lock.json`) |
| User MCPs | `~/.claude.json` |
| Per-repo settings | `<repo>/.claude/settings.json` (committed) |
| Claude memory | `~/.claude/projects/<repo-path>/memory/` (per PC) |
| Codex | `~/.codex/config.toml`, auth in `~/.codex/` |
| Antigravity CLI (`agy`) | `~/.gemini/antigravity-cli/settings.json`, auth via first `agy` run |
| claude.ai connectors | claude.ai account |

## Tools
```bash
winget install GitHub.cli Gyan.FFmpeg OpenJS.NodeJS.LTS Python.Python.3.13
gh auth login
npm install -g @openai/codex
codex login   # Sign in with ChatGPT
```
Antigravity CLI (`agy`, PowerShell; first run signs in with Google OAuth, then `/exit`):
```powershell
irm https://antigravity.google/cli/install.ps1 | iex
agy
```
Open a new shell or set `AGY` (`review.sh` and `investigate-gemini.sh` also check `%LOCALAPPDATA%/agy/bin/agy`). Keep `useG1Credits` unset/false in `~/.gemini/antigravity-cli/settings.json` and do not alter `agy` permissions (checked before every run). `agy` is used strictly read-only (`--mode plan`) for advisory plan reviews and optional pre-plan investigation; headless file editing stays disabled (`#87` verified `--mode accept-edits --sandbox` did not enforce workspace write boundaries on Windows).

`~/.codex/config.toml` (reviews override model/effort in `scripts/review.sh`):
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
claude plugin marketplace add upstash/context7
```
`upstash/context7` registers as `context7-marketplace` (plugin `context7@context7-marketplace`). `ai-toolkits` and `tripo-studio` come from "Desktop mods" and "MCP servers". `anthropic-plugin-directory` is built in.

| Bundle | Plugins |
|---|---|
| Core | `ponytail@ponytail`, `caveman@caveman`, `context-mode@context-mode`, `humanizer@humanizer` |
| Game | `genres`, `disciplines`, `workflows`, `router` (`@awesome-gamedev-agent-skills`) |
| Engines | `unity@awesome-gamedev-agent-skills`, `unity@anthropic-plugin-directory`, `unity-perf@anthropic-plugin-directory`, `godot@awesome-gamedev-agent-skills`, `godot-agent-kit@godot-agent-kit`, `unreal@awesome-gamedev-agent-skills`, `unreal-engine-skills@anthropic-plugin-directory` or `unreal-engine-skills-for-claude-code@claude-plugins-official` (one copy), `rpgmaker-mz@rpgmaker-mz-mcp` |
| Frontend | `frontend-design@claude-plugins-official`, `taste-skill@taste-skill`, `impeccable@impeccable` |
| Optional (off in presets) | `ui-ux-pro-max@ui-ux-pro-max-skill`, `superdesign@claude-plugins-official` |

Off in all presets: `gamedev`, `ebitengine`, `other-engines`, `web-engines`, `playwright`, `security-guidance`. Keep only marketplace IDs (`ponytail@ponytail`, `taste-skill@taste-skill`, `impeccable@impeccable`); uninstall any legacy `@local-desktop-app-uploads` copies on VICTUS so plugins never double-load.

## Mandatory tools & hooks
| Tool | Setup | Hook / trigger |
|---|---|---|
| Caveman, Ponytail | Core plugins | SessionStart hooks (`CAVEMAN_DEFAULT_MODE` overrides `full`) |
| RTK (v1.2.0+) | Binary on PATH (`~/.local/bin/rtk.exe`) | `rtk init -g --auto-patch` (`PreToolUse`: `rtk hook claude`) |
| File-size hook | Repo clone (`<ai-workflow>/scripts/file-size-hook.py`) | `PreToolUse` (`Write\|Edit\|MultiEdit`) in `~/.claude/settings.json` |
| UI rules hook | `<ai-workflow>/scripts/ui-rules-hook.py` | Same `PreToolUse` entry |
| Agent model hook | `<ai-workflow>/scripts/agent-model-hook.py` | `PreToolUse` (`Agent\|Task`) — blocks `general-purpose`/`Plan` without `model` |
| Context hook | `<ai-workflow>/scripts/context-hook.py` | `PreToolUse` (`.*`) & `UserPromptSubmit` — caps at `min(110k, 30%)` (`AI_ROLE=task`), `min(140k, 35%)` (other), hard-blocks non-handoff tools at `min(180k, 50%)`; env overrides: `AI_CONTEXT_WARN`, `AI_CONTEXT_STOP`, `AI_CONTEXT_HARD` (`0` disables block), `*_PCT`, `AI_CONTEXT_WINDOW` |
| Milestone loop (opt-in) | `<ai-workflow>/scripts/milestone-loop.py` | From a clean integration branch: `python <ai-workflow>/scripts/milestone-loop.py "M<n>" --dry-run`; real run only with the owner's flag: `AI_SESSION=<lock id> python <ai-workflow>/scripts/milestone-loop.py "M<n>" --accept-unverified-boundary --detach`. Needs a claude.ai subscription login (`claude auth status`); API-key billing refuses |
| External helpers | `scripts/investigate-gemini.sh`, `scripts/delegate-codex.sh` | Pre-plan read-only Gemini brief (`useG1Credits` false); manual >=85% Claude overflow Codex delegation (`AI_CLAUDE_OVERFLOW=1` or `.ai/tmp/claude-overflow`, fail closed at Codex week >=80% / 5h >=85% / log >2h) |
| Jarvis voice (Windows) | `ELEVENLABS_API_KEY` user env var; `pip install openwakeword sounddevice numpy`; `claude auth login` | `python "<ai-workflow>/scripts/jarvis-hook.py" --install` (adds hooks + `shell:startup` `jarvis-listen.cmd`; backup: `settings.json.pre-jarvis`; rerun if clone moves). Copy: `scripts/jarvis.json`. Cache/logs: `%LOCALAPPDATA%\jarvis-voice` |

Milestone runner status per machine. The runner stays opt-in everywhere until a hard owner-only boundary is verified; a machine becomes the default path only after the two-issue smoke test passes there.
| Machine | Claude CLI | Desktop | Date | Tested sha | Status |
|---|---|---|---|---|---|
| VICTUS | 2.1.296 | 18.19841.1 | 2026-12-03 | none (mocked tests only, smoke test not run) | CONDITIONAL GO, opt-in |
| LP-UFOROG | not checked | not checked | — | none | UNVERIFIED, CONDITIONAL GO |

Self-checks:
```bash
rtk init --show
for s in file-size-hook ui-rules-hook context-hook agent-model-hook jarvis-hook jarvis-listen jarvis-summary milestone-loop; do
  python <ai-workflow>/scripts/$s.py --test
done
python <ai-workflow>/scripts/review_fallback_test.py
python <ai-workflow>/scripts/investigate_gemini_test.py
python <ai-workflow>/scripts/delegate_codex_test.py
```
Confirm Caveman and Ponytail banners in a new session.

## Standalone skills
| Skills | Install |
|---|---|
| `web-design-guidelines` | `npx skills add vercel-labs/agent-skills` |
| `awesome-design-md` | `npx skills add wearescientist/awesome-design-md` |
| `playwright-cli` (mandatory, frontend) | `npm i -g @playwright/cli && npx skills add microsoft/playwright-cli` |
| PixiJS (26) | `npx skills add pixijs/pixijs-skills` |
| GameDevelopmentAudit (11) | https://github.com/Lagunaswift/GameDevelopmentAudit |
| `game-review` | https://github.com/fagemx/gstack-game/tree/main/skills/game-review |
| Godot genre skills (7) | https://github.com/thedivergentai/Game-Dev-Agentic-Skills |
| `blender-image-to-3d` | https://github.com/majidmanzarpour/blender-game-skills |
| ElevenLabs (`sound-effects`, `music`, `text-to-speech`, `setup-api-key`) | https://github.com/elevenlabs/skills (follow symlinks, e.g. `cp -rL`) |
| `tech-debt-audit` (optional) | `mkdir -p ~/.claude/skills/tech-debt-audit && curl -o ~/.claude/skills/tech-debt-audit/SKILL.md https://raw.githubusercontent.com/ksimback/tech-debt-skill/main/SKILL.md` |
| `huashu-design` | `git clone https://github.com/alchaincyf/huashu-design ~/.claude/skills/huashu-design` |
| `code-audit`, `stop-slop`, animation & UI pack (`SKILLS.md`) | Copy `skills/<name>` to `~/.claude/skills/<name>` |

## MCP servers (prefer project scope to keep base context lean across PCs)
Add portable MCPs (no secrets or machine-specific paths) with `--scope project` inside the repos that need them — writes `.mcp.json` in git so VICTUS and UFO stay in sync without loading game/cloud schemas in unrelated repos:
```bash
# Run inside the target repo (writes .mcp.json; never commit raw API keys)
claude mcp add --scope project meshy-mcp-server -- npx -y @meshy-ai/meshy-mcp-server
claude mcp add --scope project azure -- npx -y @azure/mcp@latest server start
claude mcp add --transport http --scope project --client-id studio-claude-code --callback-port 3000 tripo https://msapi.tripo3d.ai/mcp
claude mcp add-json --scope project elevenlabs '{"type":"stdio","command":"uvx","args":["elevenlabs-mcp"],"env":{"ELEVENLABS_API_KEY":"${ELEVENLABS_API_KEY}"}}'
```
- **ElevenLabs** (needs `uv`): set key once per PC in PowerShell, then restart Claude Code: `[Environment]::SetEnvironmentVariable('ELEVENLABS_API_KEY', '<key>', 'User')`. Verify: `claude mcp get elevenlabs`.
- **Audio & image toolkits** (`audio-v0.2.0`, `image-v0.2.0`): no plugin/MCP. Audio reads `ELEVENLABS_API_KEY`; Lyria API routes read `GEMINI_API_KEY` or `GOOGLE_CLOUD_PROJECT`/`GOOGLE_CLOUD_ACCESS_TOKEN` (only after owner authorizes `billing.json`). Image needs Pillow (`pip install -r Tools/.image-toolkit/image/requirements.txt`).
- **Tripo** (hosted OAuth, spends Studio credits): run `claude mcp login tripo` once per PC. Official skill: `claude plugin marketplace add Tripo-Developer/Tripo-Studio-MCP && claude plugin install tripo-studio-mcp@tripo-studio`.
- **Engine-conditional MCPs with PC-specific paths** (add with `--scope local` inside the matching repo on each PC that has the engine):
  - `unity-mcp`: `claude mcp add --scope local unity-mcp -- <home>/.unity/relay/relay_win.exe --mcp`
  - `godot-playtest`: install https://github.com/64ix/godot-playtest under `~/.claude/mcp-servers/godot-playtest`, then `claude mcp add --scope local godot-playtest -- node <home>/.claude/mcp-servers/godot-playtest/node_modules/godot-playtest-mcp/dist/index.js`
  - `blender`: `--scope project` in game repos (uses `uvx`, portable across PCs; below).

`rpgmaker-mz` and `context-mode` ship with their plugins.

### Blender (`modules/blender.md`)
1. Set `BLENDER_BIN` if not on PATH (`setx BLENDER_BIN "D:\Apps\Blender 5.2\blender.exe"`). Verify: `bash scripts/blender.sh <script.py>`.
2. Inside each game repo: `claude mcp add --scope project blender -- uvx mcp-for-blender` (needs `uv`: `winget install --id=astral-sh.uv -e`).
3. `uvx mcp-for-blender install-addon`, enable "MCP for Blender" in Preferences > Add-ons (3D viewport `N` tab). Do not enable the official Blender Lab MCP add-on (same port 9876).

## Desktop mods (`luisfpires18/ai-toolkit`)
Mandatory:
```bash
claude plugin marketplace add luisfpires18/ai-toolkit
for m in input-router effort-optimizer model-router cache-clock handoff research-router efficient-browser-use mods savings-proof model-selector prompt-master; do claude plugin install $m@ai-toolkits; done
```
Update via `claude plugin marketplace update ai-toolkits`. Verify all enabled in `claude plugin list` and Prompt Master button visible.

## Shared templates token (once per account)
`publish-templates` mirrors `templates/github/` into `luisfpires18/.github` using secret `TEMPLATES_TOKEN` (owner creates; Claude never does):
1. GitHub > Settings > Developer settings > Fine-grained tokens > **Generate new token** (`ai-workflow templates`, 1 year, owner `luisfpires18`, repo `luisfpires18/.github` only, permission **Contents: Read and write**).
2. Store via `gh secret set TEMPLATES_TOKEN --repo luisfpires18/ai-workflow`.
3. Verify via Actions > `publish-templates` > **Run workflow** (ends green). Repeat when expired.
