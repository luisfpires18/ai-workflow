# Claude plugins and skills

Per-repo bundles: `presets/README.md`. Status comes from `claude plugin list`, `claude mcp list`, `~/.claude/skills` and PATH on this machine.

Total entries: 🟢 41 installed, 🔴 25 not installed.

## Legend

| Status | Suggestion | Safe? |
|---|---|---|
| 🟢 Installed and working | 🟦 Install | 🏅 Official: vendor or Anthropic, not audited here |
| 🟡 Installed, needs attention | 🟩 Keep | ✅ Reviewed: read or scanned in this chat, not a full audit |
| 🔴 Not installed | 🟨 Optional or decide | 🔍 Signals only: repo health checked, code not read |
| ⚫ Unavailable | 🟧 Copy parts only | ⚠️ Caution: specific risk named in row |
| | 🟥 Skip or remove | ❔ Not reviewed |
| | | 🏠 Your own server |

Read `SKILL.md` and hooks before installing anything marked 🔍, ⚠️ or ❔.

## Sections

- 🔒 Security and code quality: 🟢 2, 🔴 6
- ⚙️ Engineering workflow: 🟢 3, 🔴 6
- 📝 Docs and writing: 🟢 3, 🔴 2
- 🎨 Frontend and UI design: 🟢 9, 🔴 2
- 🌐 Web and browser: 🟢 3, 🔴 0
- 🎮 Game development: any engine: 🟢 4, 🔴 3
- 🟦 Godot: 🟢 4, 🔴 2
- ⬛ Unity: 🟢 3, 🔴 0
- 🟪 Unreal: 🟢 1, 🔴 0
- 🗡️ RPG Maker: 🟢 1, 🔴 0
- 🧊 Art and 3D assets: 🟢 2, 🔴 3
- 🔊 Audio: 🟢 1, 🔴 1
- 🔌 Accounts and cloud connectors: 🟢 4, 🔴 0

---

## 🔒 Security and code quality

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **security-guidance** | 🟡 Installed, disabled | 🟨 Enable or remove | [repo](https://github.com/anthropics/claude-plugins-official) | 🏅 Official | Security | Security guidance plugin. |
| **`code-audit`, `tech-debt-audit`** | 🟢 Installed skills | 🟩 Keep | Source not recorded | ❔ Not reviewed | Code quality | Standards, duplication and tech debt audits. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **gitleaks** | 🔴 Not installed | 🟦 **Install** | [repo](https://github.com/gitleaks/gitleaks) | 🔍 Signals only: MIT, 30.8k stars | Security CLI | Finds secrets in git history and staged files. Not a Claude plugin. |
| **osv-scanner** | 🔴 Not installed | 🟦 **Install** | [repo](https://github.com/google/osv-scanner) | 🔍 Signals only: Google, Apache-2.0 | Security CLI | Checks dependencies against known vulnerabilities. |
| **lefthook** | 🔴 Not installed | 🟦 **Install per repo** | [repo](https://github.com/evilmartians/lefthook) | 🔍 Signals only: MIT, 9k stars. Adds git hooks to each repo | Git hooks | Runs gitleaks, lint and tests on commit or push. |
| **knip** | 🔴 Not installed | 🟦 **Install per JS/TS repo** | [repo](https://github.com/webpro-nl/knip) | 🔍 Signals only: ISC, 12.6k stars | JS/TS cleanup | Finds unused files, exports and dependencies. No use in Godot, Unity or Unreal code. |
| **jscpd** | 🔴 Not installed | 🟨 Optional, run on demand | [repo](https://github.com/kucherenko/jscpd) | 🔍 Signals only: MIT, 6.5k stars | Duplication | Copy-paste detector. Installed `code-audit` already covers duplication at a lighter level. |
| **Security audit skill (Trail of Bits suggested)** | 🔴 Not installed. Built-in `/security-review` available | 🟦 **Install selected plugins** | [repo](https://github.com/trailofbits/skills) | 🔍 Signals only: known security firm, CC-BY-SA-4.0, 3 hook files | Security review | Name was ambiguous, this is the strongest match. Static analysis, insecure defaults, variant analysis. |

---

## ⚙️ Engineering workflow

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Graphify** | 🟡 Installed as CLI. No Claude skill detected | 🟩 Keep | [repo](https://github.com/Graphify-Labs/graphify) | 🔍 Signals only: Apache-2.0, 144k stars | Code knowledge graph | Builds a knowledge graph of a codebase. |
| **Ponytail** | 🟢 Installed v5.3.3, enabled | 🟩 Keep | [repo](https://github.com/DietrichGebert/ponytail) | 🔍 Signals only: MIT, 187k stars. Session hook active | Lean code | Pushes the smallest working solution. |
| **OmniRoute** | 🟡 Installed globally v3.8.51 (npm), not running, Claude not routed through it | 🟥 Uninstall unless you use it | [repo](https://github.com/cheaper-inference/OmniRoute) | ⚠️ Caution: proxy for all model traffic, stores provider keys locally, had critical RCE advisory 2026-09 | Model router | Gateway routing Claude Code and other agents to many providers, including free ones. |
| **Agent Skills standard** | 🟢 In use: skills CLI lock lists 29 skills | 🟩 Keep, nothing to install | [spec](https://agentskills.io) | 🏅 Open standard from Anthropic, Apache-2.0 | Skill format | `SKILL.md` folder format your skills already follow. `npx skills` is the Vercel installer for it. |
| **RTK** | 🟢 Installed v1.2.0, Bash hook only | 🟩 Keep | [repo](https://github.com/rtk-ai/rtk) | 🔍 Signals only: Apache-2.0, 86k stars, checksum verified, telemetry off by default. Rewrites Bash commands | Token saving | Compresses command output before Claude reads it. `rtk gain` shows savings. |
| **Caveman** | 🟢 Installed v4.1.0, enabled | 🟩 Keep | [repo](https://github.com/JuliusBrussee/caveman) | 🔍 Signals only: Apache-2.0. Session hook active | Token saving | Terse response mode. |
| **Token-saving mods** (9: `input-router`, `effort-optimizer`, `model-router`, `cache-clock`, `handoff`, `research-router`, `efficient-browser-use`, `mods`, `savings-proof`) | 🟢 Installed, enabled | 🟩 Keep, mandatory | this repo: `mods/token-saving-mods` | 🔍 Local mod pack, reviewed in repo | Token saving | Desktop app mods that route input, effort, model and research to cheaper paths and show the savings. Install: `SETUP.md`, "Mods". |
| **Model selector** (`model-selector@claude-model-selector`) | 🟢 Installed, enabled | 🟩 Keep, mandatory | this repo: `mods/claude-model-selector` | 🔍 Local mod pack, reviewed in repo | Token saving | Desktop app mod for picking the model per prompt. Install: `SETUP.md`, "Mods". |
| **Prompt Master** (`prompt-master@prompt-master`) | 🟢 Installed, enabled | 🟩 Keep, mandatory | this repo: `mods/prompt-master` | 🔍 Local mod, reviewed in repo | Prompting | Button above the prompt box that rewrites a rough draft into a full prompt. Install: `SETUP.md`, "Mods". |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Matt Pocock skills** | 🔴 Not installed | 🟦 **Install selected skills** | [repo](https://github.com/mattpocock/skills) | 🔍 Signals only: MIT, 39 skills, no hook file | Engineering workflow | Small composable skills that do not take over your process. |
| **Context7** | 🔴 Not installed | 🟦 **Install** | [repo](https://github.com/upstash/context7) | 🔍 Signals only: MIT, 64k stars. Library queries go to Upstash | Live docs | Current library docs for Claude, which reduces outdated API use. |
| **Superpowers** | 🔴 Not installed | 🟨 Trial in one repo only | [repo](https://github.com/obra/superpowers) | ⚠️ Caution: SessionStart hook injects process rules. MIT | Agent workflow | Enforced brainstorm, plan and TDD workflow. Can clash with your Issue-driven repos, Caveman and Ponytail. |
| **Context Mode** | 🟢 Installed v2.1.7, enabled | 🟨 Keep if `rtk gain` and use justify both | [repo](https://github.com/mksglu/context-mode) | ⚠️ Caution: hooks on many events, runs agent scripts on host, source-available license. Local, no telemetry claimed | Token saving | Keeps tool output in local SQLite index, agent searches it. |
| **Headroom** | 🟡 Installed CLI in `~/.local/headroom-venv`, not routing traffic | 🟨 Use per session with `headroom wrap claude` | [repo](https://github.com/headroomlabs-ai/headroom) | ⚠️ Caution: all API traffic routes through local proxy. Apache-2.0 | Token saving | Compresses tool output and logs in a local proxy. Reports about 20% for coding agents. |
| **claude-mem** | 🔴 Not installed | 🟥 Skip for now | [repo](https://github.com/thedotmack/claude-mem) | ⚠️ Caution: 6 hook events, local worker, stores tool activity, analytics on by default, auto-installs Bun | Memory | Long-term session memory. Your repos already keep state in `.ai/STATE.md`. |
| **Everything Claude Code (ECC)** | 🔴 Not installed | 🟧 **Do not install whole**, copy single items | [repo](https://github.com/affaan-m/ECC) | ⚠️ Caution: 1,068 skills, 310 agents, hooks and MCP config | Everything bundle | Huge collection. Whole install adds noise and context cost. |
| **awesome-claude-code** | 🔴 Not installed | 🟨 Bookmark, nothing to install | [repo](https://github.com/hesreallyhim/awesome-claude-code) | 🔍 Safe as a list. Linked projects vary | Directory | Curated list of Claude Code resources. |

---

## 📝 Docs and writing

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Humanizer** | 🟢 Installed, enabled | 🟩 Keep. Clean up stale project entries | [repo](https://github.com/blader/humanizer) | 🔍 Signals only: MIT | Writing | Removes AI tells from prose. |
| **anthropic-skills** | 🟢 Installed | 🟩 Keep | Built in | 🏅 Official | Documents and setup | PDF, DOCX, XLSX, PPTX, skill-creator and more. |
| **cowork-plugin-management** | 🟢 Installed, synced from claude.ai | 🟩 Keep if used | Synced | 🏅 Official | Plugin authoring | Creates and customizes plugins. |
| **stop-slop** | 🟢 Installed skill, copy in `skills/stop-slop/` | 🟩 Keep | [repo](https://github.com/hardikpandya/stop-slop) | 🔍 Signals only: MIT, `SKILL.md` and reference files, no scripts | Writing | Removes AI writing patterns from prose. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Diagram Design** | 🔴 Not installed | 🟦 **Install if you write docs often** | [repo](https://github.com/cathrynlavery/diagram-design) | 🔍 Signals only: MIT, 66k stars, no hook file | Diagrams | Editorial HTML and SVG diagrams instead of generic boxes. |
| **Anatomy ("anamoty")** | 🔴 Not installed | 🟨 Optional | [repo](https://github.com/wheresryan22/anatomy) | 🔍 Signals only: MIT, 26k stars, 98 script files, young project | Explainer graphics | Name assumed from "anamoty". Makes explanatory graphics for docs and landing pages. |

---

## 🎨 Frontend and UI design

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Impeccable** | 🟢 Installed, local upload v4.3.1 (VICTUS); `impeccable@impeccable` marketplace plugin (UFO) | 🟩 Keep. Reinstall from repo to get updates | [repo](https://github.com/pbakaus/impeccable) | 🔍 Signals only: Apache-2.0, 106k stars | Frontend design | Design, critique, audit and polish of interfaces. |
| **Taste Skill** | 🟢 Installed, local upload v1.0.0 (VICTUS); `taste-skill@taste-skill` marketplace plugin (UFO) | 🟩 Keep. Reinstall from repo to get updates | [repo](https://github.com/Leonxlnx/taste-skill) | 🔍 Signals only: MIT, 112k stars | Frontend design | Anti-template frontend design rules. |
| **frontend-design** | 🟢 Installed, enabled | 🟩 Keep. Clean up stale project entries | [repo](https://github.com/anthropics/claude-plugins-official) | 🏅 Official | Frontend design | Anthropic design guidance. |
| **superdesign** | 🟢 Installed, enabled | 🟩 Keep if used | [repo](https://github.com/anthropics/claude-plugins-official) | 🔍 Listed in official marketplace | Frontend design | Design workflow plugin. |
| **ui-ux-pro-max** | 🟢 Installed, enabled | 🟩 Keep if used, overlaps Impeccable and Taste | [repo](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | 🔍 Signals only: MIT, 147k stars | UI and UX | Searchable styles, palettes and UX rules. |
| **web-design-guidelines** | 🟢 Installed skill | 🟩 Keep | [repo](https://github.com/vercel-labs/agent-skills) | 🏅 Official | UI review | Web interface compliance review. |
| **awesome-design-md** | 🟢 Installed skill | 🟩 Keep if used | [repo](https://github.com/wearescientist/awesome-design-md) | ❔ Not reviewed | UI style | Applies brand-inspired `DESIGN.md` styles. |
| **Animation and UI pack: `animate`, `animate-expo`, `animation-performance`, `animation-vocabulary`, `improve-animations`, `review-animations`, `find-animation-opportunities`, `emil-design-eng`, `apple-design`, `ask-sonner`, `break-ui`, `pick-ui-library`, `prototype`, `mobile-native`, `write-swift`** | 🟢 Installed skills | 🟩 Keep what you use | Source not recorded | ❔ Not reviewed | Frontend and motion | Motion, UI polish, library choice and Swift. |
| **huashu-design** | 🟢 Installed skill | 🟩 Keep if used | Source not recorded | ❔ Not reviewed | HTML design | Prototypes, slides and animations. Chinese-language triggers. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Hallmark** | 🔴 Not installed | 🟥 Skip for now | [repo](https://github.com/Nutlope/hallmark) | 🔍 Signals only: MIT, 51k stars, no hook file | Frontend design | Anti-AI-look design skill. Overlaps Impeccable and Taste, and a third voice can conflict. |
| **Claude Design plugin** | 🔴 Not installed | 🟥 Skip | Anthropic Directory | 🏅 Official | Product design | Critique and handoff. Not game related. |

---

## 🌐 Web and browser

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **playwright plugin** | 🟡 Installed, disabled | 🟥 Remove, `playwright-cli` covers it | [repo](https://github.com/anthropics/claude-plugins-official) | 🏅 Official | Browser testing | Playwright integration. |
| **playwright-cli** | 🟢 Installed skill | 🟩 Keep, mandatory for frontend apps | [repo](https://github.com/microsoft/playwright-cli) | 🏅 Official | Browser testing | Browser automation and tests. |
| **PixiJS skills (27)** | 🟢 Installed skills | 🟩 Keep if using PixiJS | [repo](https://github.com/pixijs/pixijs-skills) | 🏅 Official | Web 2D rendering | PixiJS v8 reference skills. |

---

## 🎮 Game development: any engine

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **gamedev** | 🟢 Installed, off in every preset | 🟥 Off per repo: bundles every engine, so a Unity repo would load Godot and Unreal skills | [repo](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | 🔍 Signals only: Apache-2.0, 8k stars, no hook file | All engines | Router and engine, genre, discipline and shipping skills. |
| **`godot`, `unity`, `unreal`, `web-engines`, `other-engines`, `genres`, `disciplines`, `workflows`, `router`, `ebitengine`** | 🟢 Installed, on per preset | 🟩 **Keep**: per-engine split of `gamedev`, so each repo loads only its engine (`presets/`) | [repo](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | 🔍 Same as above | All engines | Same skills split into smaller plugins. |
| **GameDevelopmentAudit (11 skills)** | 🟢 Installed | 🟩 Keep | [repo](https://github.com/Lagunaswift/GameDevelopmentAudit) | ✅ Reviewed: MIT, no scripts | Game design, any engine | Feel, emotion, elegance, skill curve, reward and playtest audits. |
| **`game-review`** | 🟢 Installed | 🟩 Keep | [repo](https://github.com/fagemx/gstack-game/tree/main/skills/game-review) | ✅ Reviewed: writes local logs to `~/.gstack`, Codex second opinion if installed | GDD review, any engine | Scored design document review. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Claude Code Game Studios** | 🔴 Not installed | 🟧 **Do not install whole**, copy `level-designer`, `balance-check` if wanted | [repo](https://github.com/Donchitos/Claude-Code-Game-Studios) | ⚠️ Caution: project settings file, built to run the whole project. MIT | Game studio roles | 49 agents and 74 skills. Would collide with your Issue-driven workflow. |
| **gstack-game (rest)** | 🔴 Not installed | 🟥 Skip, only `game-review` needed | [repo](https://github.com/fagemx/gstack-game) | ❔ Not reviewed | Game production | 28 review skills. Needs Bun. |
| **game-visual-art-direction** | ⚫ Unavailable | 🟥 Do not install | [listing](https://skills.lc/d954mas/game-67-idle/d954mas-game-67-idle-claude-skills-game-visual-art-direction-skill-md) | ❔ Removed by author, repo has no license | Art direction | Listing is stale. |

---

## 🟦 Godot

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **godot-agent-kit** | 🟢 Installed, enabled | 🟩 Keep. Needs `Shot` autoload in project | [repo](https://github.com/kotaroyamazaki/godot-agent-kit) | ✅ Reviewed: MIT, 2 stars, Windows untested | Godot | Screenshots, replayed input, blind playtests. |
| **godot-playtest MCP** | 🟢 Installed, connected | 🟩 Keep. Addon not in any game yet | [repo](https://github.com/64ix/godot-playtest) | ✅ Reviewed: MIT, v0, loopback only, off unless activated | Godot | Agent plays the game, then freezes the session into tests. |
| **Godot skills (7): action RPG, RTS, combat, ability, tilemap, procedural, audio** | 🟢 Installed | 🟩 Keep. Check LGPL before copying scripts into closed games | [repo](https://github.com/thedivergentai/Game-Dev-Agentic-Skills) | ✅ Reviewed: LGPL-3.0 | Godot | Genre blueprints and system patterns. |
| **godot MCP** | 🟢 Available in this session | 🟩 Keep | Source not recorded | ❔ Not reviewed | Godot | Launch, run and scene edits. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Godot AI** | 🔴 Not installed | 🟨 Consider, needs addon | [listing](https://voyager.so/blog/godot-mcp) | ❔ Not reviewed | Godot | Free MCP reported to cover run, input and screenshots. |
| **claude-godot-tools** | 🔴 Not installed | 🟨 Optional | [listing](https://skillselion.com/plugin/minami110/claude-godot-tools) | 🔍 Signals only: MIT, 14 stars | Godot | Language server, formatting, gdUnit4. |

---

## ⬛ Unity

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Unity plugin** | 🟢 Installed v0.1.9-beta (`unity@anthropic-plugin-directory`, user scope, 2026-11-10) | 🟩 Keep. On in the `unity` preset only. Same plugin name as `unity@awesome-gamedev-agent-skills` | [repo](https://github.com/unity-technologies/unity-agent-plugin) | 🏅 Official | Unity | 33 skills for UI, URP, navigation, audio and more. |
| **unity-perf** | 🟢 Installed v1.1.0 (`unity-perf@anthropic-plugin-directory`, user scope, 2026-11-10) | 🟩 Keep. On in the `unity` preset only | [repo](https://github.com/tianzhiying/unity-perf) | 🔍 Directory listed, review state "none", community author | Unity | Performance, zero-GC and C# standards. |
| **unity-mcp** | 🟡 Connected, tool fetch timed out | 🟨 Check when Unity is open | Local relay | ❔ Not reviewed | Unity | Editor control. |

---

## 🟪 Unreal

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Unreal Engine Skills** | 🟢 Installed v3.1.1 (`unreal-engine-skills@anthropic-plugin-directory`, or `unreal-engine-skills-for-claude-code@claude-plugins-official` on some machines, user scope) | 🟩 Keep. On in the `unreal` preset only. Align with woo-3d issue #40 | [repo](https://github.com/epicgames/unreal-engine-skills-for-claude-code-plugin) | 🏅 Official. Session hook | Unreal | Controls Unreal Editor through MCP. |

---

## 🗡️ RPG Maker

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **rpgmaker-mz** | 🟢 Installed, connected | 🟩 Keep for rpg_woo | [repo](https://github.com/Redseb/rpgmaker-mz-mcp) | ⚠️ Caution: 30 stars, MCP runs unpinned `@latest` | RPG Maker | Edits maps, database and events. |

---

## 🧊 Art and 3D assets

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **blender-image-to-3d** | 🟢 Installed | 🟩 Keep | [repo](https://github.com/majidmanzarpour/blender-game-skills) | ✅ Reviewed: MIT, no network calls | 3D assets, any engine | Reference image to game-ready model with measured gates. |
| **Meshy** | 🟢 Connected | 🟩 Keep | [site](https://www.meshy.ai) | 🏅 Official. Spends credits, unpinned npx | 3D generation | Text or image to 3D. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **MCP for Blender** (`blender`, ahujasid) | 🟢 Connected (VICTUS) | 🟩 Keep, mandatory for games (owner's choice, 2026-11-19) | [repo](https://github.com/ahujasid/mcp-for-blender) | ⚠️ Caution: runs unsandboxed code in Blender. MIT | 3D | Live Blender control and inspection. Pair with `scripts/blender.sh` for builds (`modules/blender.md`). |
| **Blender MCP** (official Blender Lab) | 🔴 Server removed (VICTUS) | 🟥 Skip, same port 9876 as MCP for Blender | [repo](https://projects.blender.org/lab/blender_mcp) | 🏅 Official Blender Lab, GPL-3.0 | 3D | Replaced 2026-11-19: its add-on would not load in the GUI Blender on VICTUS. |
| **SpriteCook** | 🔴 Not installed | 🟥 Skip, Runeforge uses Blender renders | Anthropic Directory | 🔍 Directory reviewed | 2D art | Sprites, tilesets and UI kits. |
| **Game Assets Enhancer** | 🔴 Not installed | 🟥 Skip | [repo](https://github.com/adamlyttleapps/claude-skill-game-assets-enhancer) | ❔ Not reviewed. Paid fal.ai | 2D art | Style guide and sprite generation. |

---

## 🔊 Audio

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **ElevenLabs: `sound-effects`, `music`, `text-to-speech`, `setup-api-key`** | 🟡 Installed. API key not set | 🟩 Keep. Set key when needed | [repo](https://github.com/elevenlabs/skills) | 🏅 Official: MIT. Prompts go to ElevenLabs, setup uses unpinned CLI | Audio, any engine | Generates sound effects, music and voice. |

### 🔴 Not installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **audiogen** | 🔴 Not installed | 🟥 Skip | [repo](https://github.com/zeveck/audiogen) | ❔ 1 star, no license | Audio | ElevenLabs game audio wrapper. |

---

## 🔌 Accounts and cloud connectors

### 🟢 Installed

| Name | Status | Suggestion | Link | Safe? | Focus | Description |
|---|---|---|---|---|---|---|
| **Azure** | 🟢 Connected | 🟩 Keep if used | [repo](https://github.com/microsoft/mcp) | 🏅 Official. Runs unpinned `@latest` | Cloud | Azure operations. |
| **Figma, Gmail, Google Drive, Google Calendar, Cloudflare, Claude Docs** | 🟢 Connected | 🟩 Keep. Disconnect what you do not use | claude.ai connectors | 🏅 Official. Access to your accounts | Integrations | Account connectors. |
| **Notion, Cloudflare Developer Platform** | 🟡 Needs authentication | 🟨 Authenticate or remove | claude.ai connectors | 🏅 Official | Integrations | Account connectors. |
| **LorEvolve and lorex connectors (6)** | 🟡 1 connected, 4 need authentication, lorex failing | 🟥 Remove dead ones | Your own servers | 🏠 Your own | Lore | Your universe servers. |
