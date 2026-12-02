# Claude plugins and skills

Inventory with decisions. Per-repo bundles: `presets/README.md`. Install commands: `SETUP.md`. Status comes from `claude plugin list`, `claude mcp list`, `~/.claude/skills` and PATH.

Safety: **official** (vendor or Anthropic, not audited), **reviewed** (read or scanned, not a full audit), **signals** (repo health only, code not read), **caution** (risk named), **unreviewed**. Read `SKILL.md` and hooks before installing anything that is not official or reviewed.

## Security and code quality
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| security-guidance | Installed, disabled | Enable or remove | [repo](https://github.com/anthropics/claude-plugins-official) | Official. |
| `code-audit`, `tech-debt-audit` | Installed skills | Keep | Source not recorded | Unreviewed. Standards, duplication, tech debt. |
| gitleaks | Not installed | Install | [repo](https://github.com/gitleaks/gitleaks) | Signals: MIT. Finds secrets in git history. CLI. |
| osv-scanner | Not installed | Install | [repo](https://github.com/google/osv-scanner) | Signals: Google, Apache-2.0. Dependency vulnerabilities. |
| lefthook | Not installed | Install per repo | [repo](https://github.com/evilmartians/lefthook) | Signals: MIT. Git hooks running gitleaks, lint, tests. |
| knip | Not installed | Install per JS/TS repo | [repo](https://github.com/webpro-nl/knip) | Signals: ISC. Unused files, exports, dependencies. |
| jscpd | Not installed | Optional, on demand | [repo](https://github.com/kucherenko/jscpd) | Signals: MIT. Copy-paste detector; `code-audit` covers the basics. |
| Trail of Bits skills | Not installed (built-in `/security-review` exists) | Install selected plugins | [repo](https://github.com/trailofbits/skills) | Signals: CC-BY-SA-4.0, 3 hook files. Static analysis, insecure defaults. |

## Engineering workflow
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Ponytail | v5.3.3, enabled | Keep, mandatory | [repo](https://github.com/DietrichGebert/ponytail) | Signals: MIT. Session hook. Smallest working solution. |
| Caveman | v4.1.0, enabled | Keep | [repo](https://github.com/JuliusBrussee/caveman) | Signals: Apache-2.0. Session hook. Terse replies. |
| RTK | v1.2.0, Bash hook | Keep, mandatory | [repo](https://github.com/rtk-ai/rtk) | Signals: Apache-2.0, telemetry off. Compresses command output; `rtk gain` shows savings. |
| Context Mode | v2.1.7, enabled | Keep if `rtk gain` and use justify both | [repo](https://github.com/mksglu/context-mode) | Caution: hooks on many events, source-available license. Indexes tool output locally. |
| Token-saving mods (9: `input-router`, `effort-optimizer`, `model-router`, `cache-clock`, `handoff`, `research-router`, `efficient-browser-use`, `mods`, `savings-proof`) | Enabled | Keep, mandatory | luisfpires18/ai-toolkits | Local, reviewed in repo. Route input, effort, model and research to cheaper paths. |
| Model selector (`model-selector@ai-toolkits`) | Enabled | Keep, mandatory | luisfpires18/ai-toolkits | Pick the model per prompt. |
| Prompt Master (`prompt-master@ai-toolkits`) | Enabled | Keep, mandatory | luisfpires18/ai-toolkits | Button that rewrites a draft into a full prompt. |
| Agent Skills standard | In use (29 skills in the skills-CLI lock) | Nothing to install | [spec](https://agentskills.io) | Open standard. `npx skills` installs it. |
| Graphify | CLI only | Optional | [repo](https://github.com/Graphify-Labs/graphify) | Signals: Apache-2.0. Codebase knowledge graph. |
| Headroom | CLI in `~/.local/headroom-venv`, not routing | Use per session: `headroom wrap claude` | [repo](https://github.com/headroomlabs-ai/headroom) | Caution: all API traffic through a local proxy. |
| OmniRoute | npm v3.8.51, not running | Uninstall unless used | [repo](https://github.com/cheaper-inference/OmniRoute) | Caution: proxies all model traffic, stores keys, critical RCE advisory 2026-09. |
| Matt Pocock skills | Not installed | Install selected skills | [repo](https://github.com/mattpocock/skills) | Signals: MIT, no hooks. |
| Context7 | Not installed | Install | [repo](https://github.com/upstash/context7) | Signals: MIT. Live library docs; queries go to Upstash. |
| Superpowers | Not installed | Trial in one repo only | [repo](https://github.com/obra/superpowers) | Caution: SessionStart hook injects process rules; can clash with Issue-driven repos, Caveman, Ponytail. |
| claude-mem | Not installed | Skip | [repo](https://github.com/thedotmack/claude-mem) | Caution: 6 hooks, analytics on, auto-installs Bun. `.ai/STATE.md` covers state. |
| Everything Claude Code | Not installed | Copy single items only | [repo](https://github.com/affaan-m/ECC) | Caution: 1,068 skills, 310 agents, hooks. |
| awesome-claude-code | Not installed | Bookmark | [repo](https://github.com/hesreallyhim/awesome-claude-code) | A list. |
| Antigravity CLI (`agy`) | Installed 1.5.20 (VICTUS) | Keep for Gemini plan reviews | [docs](https://antigravity.google/docs/cli/reference.md) | Official Google. Subscription sign-in; `useG1Credits` stays false. Lyria and Flow Music on AI Pro: not confirmed by Google's plan page (checked 2026-11-30), so no row. |
| Gemini CLI (`gemini`) | Not installed | Skip | [docs](https://antigravity.google/docs/cli/reference.md) | Stopped serving personal accounts 2026-06-18. |

## Docs and writing
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Humanizer | Enabled | Keep; clean stale project entries | [repo](https://github.com/blader/humanizer) | Signals: MIT. Removes AI tells. |
| stop-slop | Skill, copy in `skills/stop-slop/` | Keep | [repo](https://github.com/hardikpandya/stop-slop) | Signals: MIT, no scripts. |
| anthropic-skills | Built in | Keep | Built in | Official. PDF, DOCX, XLSX, PPTX, skill-creator. |
| cowork-plugin-management | Synced from claude.ai | Keep if used | Synced | Official. Plugin authoring. |
| Diagram Design | Not installed | Install if writing docs often | [repo](https://github.com/cathrynlavery/diagram-design) | Signals: MIT, no hooks. |
| Anatomy | Not installed | Optional | [repo](https://github.com/wheresryan22/anatomy) | Signals: MIT, young, 98 scripts. Name assumed from "anamoty". |

## Frontend and UI design
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Impeccable | Local upload v4.3.1 (VICTUS); `impeccable@impeccable` (UFO) | Keep, mandatory for frontend | [repo](https://github.com/pbakaus/impeccable) | Signals: Apache-2.0. Design, critique, polish. |
| Taste Skill | Local upload v1.0.0 (VICTUS); `taste-skill@taste-skill` (UFO) | Keep, mandatory for frontend | [repo](https://github.com/Leonxlnx/taste-skill) | Signals: MIT. Anti-template design rules. |
| playwright-cli | Skill | Keep, mandatory for frontend | [repo](https://github.com/microsoft/playwright-cli) | Official. Browser checks and screenshots. |
| frontend-design | Enabled | Keep | [repo](https://github.com/anthropics/claude-plugins-official) | Official. |
| web-design-guidelines | Skill | Keep | [repo](https://github.com/vercel-labs/agent-skills) | Official. UI compliance review. |
| PixiJS skills (27) | Skills | Keep if using PixiJS | [repo](https://github.com/pixijs/pixijs-skills) | Official. PixiJS v8. |
| Animation and UI pack (`animate`, `animate-expo`, `animation-performance`, `animation-vocabulary`, `improve-animations`, `review-animations`, `find-animation-opportunities`, `emil-design-eng`, `apple-design`, `ask-sonner`, `break-ui`, `pick-ui-library`, `prototype`, `mobile-native`, `write-swift`) | Skills, copies in `skills/` | Keep what you use | Source not recorded | Unreviewed. Motion, polish, Swift. |
| awesome-design-md | Skill | Keep if used | [repo](https://github.com/wearescientist/awesome-design-md) | Unreviewed. |
| huashu-design | Skill | Keep if used | [repo](https://github.com/alchaincyf/huashu-design) | Unreviewed. Chinese triggers. |
| superdesign, ui-ux-pro-max | Installed, off in presets | Keep if used | [official](https://github.com/anthropics/claude-plugins-official), [repo](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Overlap Impeccable and Taste. |
| playwright plugin | Installed, disabled | Remove | [repo](https://github.com/anthropics/claude-plugins-official) | `playwright-cli` covers it. |
| Hallmark | Not installed | Skip | [repo](https://github.com/Nutlope/hallmark) | A third design voice would conflict. |
| Claude Design plugin | Not installed | Skip | Anthropic Directory | Not game related. |

## Game development
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| `godot`, `unity`, `unreal`, `web-engines`, `other-engines`, `genres`, `disciplines`, `workflows`, `router`, `ebitengine` | Installed, on per preset | Keep | [repo](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Signals: Apache-2.0. Per-engine split, so each repo loads only its engine. |
| gamedev | Installed, off everywhere | Keep off | same repo | Bundles every engine. |
| GameDevelopmentAudit (11) | Skills | Keep | [repo](https://github.com/Lagunaswift/GameDevelopmentAudit) | Reviewed: MIT, no scripts. |
| `game-review` | Skill | Keep | [repo](https://github.com/fagemx/gstack-game/tree/main/skills/game-review) | Reviewed: logs to `~/.gstack`. Rest of gstack-game: skip (needs Bun). |
| Claude Code Game Studios | Not installed | Copy `level-designer`, `balance-check` only | [repo](https://github.com/Donchitos/Claude-Code-Game-Studios) | Caution: runs the whole project; collides with the workflow. |
| godot-agent-kit | Enabled | Keep; needs `Shot` autoload | [repo](https://github.com/kotaroyamazaki/godot-agent-kit) | Reviewed: MIT, Windows untested. |
| godot-playtest MCP | Connected | Keep; addon in no game yet | [repo](https://github.com/64ix/godot-playtest) | Reviewed: MIT, loopback only. |
| Godot skills (7) | Skills | Keep; check LGPL before copying scripts | [repo](https://github.com/thedivergentai/Game-Dev-Agentic-Skills) | Reviewed: LGPL-3.0. |
| godot MCP | Available | Keep | Source not recorded | Unreviewed. |
| Godot AI, claude-godot-tools | Not installed | Optional | [listing](https://voyager.so/blog/godot-mcp), [listing](https://skillselion.com/plugin/minami110/claude-godot-tools) | Unreviewed. |
| Unity plugin (`unity@anthropic-plugin-directory`) | v0.1.9-beta, user scope | Keep, `unity` preset only | [repo](https://github.com/unity-technologies/unity-agent-plugin) | Official. Same name as `unity@awesome-gamedev-agent-skills`. |
| unity-perf | v1.1.0, user scope | Keep, `unity` preset only | [repo](https://github.com/tianzhiying/unity-perf) | Community author. |
| unity-mcp | Connected, tool fetch times out | Check with Unity open | Local relay | Unreviewed. |
| Unreal Engine Skills | v3.1.1 (`unreal-engine-skills@anthropic-plugin-directory` or `unreal-engine-skills-for-claude-code@claude-plugins-official`) | Keep, `unreal` preset only; align with woo-3d #40 | [repo](https://github.com/epicgames/unreal-engine-skills-for-claude-code-plugin) | Official. Session hook. |
| rpgmaker-mz | Connected | Keep for rpg_woo | [repo](https://github.com/Redseb/rpgmaker-mz-mcp) | Caution: unpinned `@latest`. |

## Art, 3D and audio
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| MCP for Blender (`blender`, ahujasid) | Connected (VICTUS) | Keep, mandatory for games (2026-11-19) | [repo](https://github.com/ahujasid/mcp-for-blender) | Caution: runs unsandboxed code. Pair with `scripts/blender.sh` (`modules/blender.md`). |
| Blender Lab MCP (official) | Removed | Skip | [repo](https://projects.blender.org/lab/blender_mcp) | Same port 9876; its add-on would not load on VICTUS. |
| blender-image-to-3d | Skill | Keep | [repo](https://github.com/majidmanzarpour/blender-game-skills) | Reviewed: MIT, no network. |
| Meshy | Connected | Keep | [site](https://www.meshy.ai) | Official. Spends credits. |
| Tripo Studio MCP (`tripo`) | Added (VICTUS), needs `claude mcp login tripo` | Keep (2026-11-30) | [guide](https://www.tripo3d.ai/help/mcp/getting-started-with-tripo-studio-mcp) | Official, hosted at `msapi.tripo3d.ai/mcp`, OAuth. Spends Studio credits (paid monthly plan). Skill plugin `tripo-studio-mcp@tripo-studio` installed (instructions only, no code; repo has no licence file). |
| ElevenLabs (`sound-effects`, `music`, `text-to-speech`, `setup-api-key`) | Installed, no API key | Keep; set key when needed | [repo](https://github.com/elevenlabs/skills) | Official: MIT. Prompts go to ElevenLabs. |
| SpriteCook, Game Assets Enhancer, audiogen | Not installed | Skip | Directory, [repo](https://github.com/adamlyttleapps/claude-skill-game-assets-enhancer), [repo](https://github.com/zeveck/audiogen) | Not needed, paid, or unlicensed. |

Audio and image production (`modules/audio.md`, `modules/image.md`) runs through the pinned ai-toolkits `audio-v0.2.0` and `image-v0.2.0`. Checked against those tags: they need no plugin, skill or MCP. The audio toolkit calls ElevenLabs itself with `ELEVENLABS_API_KEY`; images are made in the owner's own tool and imported.

## Accounts and connectors
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Azure MCP | Connected | Keep if used | [repo](https://github.com/microsoft/mcp) | Official. Unpinned `@latest`. |
| Figma, Gmail, Google Drive, Google Calendar, Cloudflare, Claude Docs | Connected | Disconnect what is unused | claude.ai | Official. Account access. |
| Notion, Cloudflare Developer Platform | Need authentication | Authenticate or remove | claude.ai | Official. |
| LorEvolve and lorex (6) | 1 connected, 4 need auth, lorex failing | Remove dead ones | Own servers | Owner's servers. |
