# Claude plugins and skills

Tool inventory and decisions. Bundles: `presets/README.md`. Setup: `SETUP.md`.
Safety tiers: **official** (vendor/Anthropic, unaudited), **reviewed** (read/scanned), **signals** (repo health only), **caution** (named risk), **unreviewed**. Inspect `SKILL.md` and hooks before installing anything not official or reviewed.

Skill packs: `scripts/sync_machine.py` reconciles `~/.claude/skill-packs/` copy-only (never moves or deletes a skill). `build_skill_packs.py` is destructive and a one-time migration tool; sync does not call it. Core plugin ids and marketplace names come from `presets/machine-manifest.json`.

## Security & code quality
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| `security-guidance` | Installed, off | Enable or remove | [repo](https://github.com/anthropics/claude-plugins-official) | Official. |
| `code-audit` (vendored), `tech-debt-audit` (not vendored) | Installed skills | Keep | — | Unreviewed. Standards, duplication, tech debt. |
| `gitleaks` | Not installed | Install | [repo](https://github.com/gitleaks/gitleaks) | Signals: MIT. Git secret scanner CLI. |
| `osv-scanner` | Not installed | Install | [repo](https://github.com/google/osv-scanner) | Signals: Google, Apache-2.0. Vulnerability scanner. |
| `lefthook` | Not installed | Install per repo | [repo](https://github.com/evilmartians/lefthook) | Signals: MIT. Git hooks. |
| `knip` | Not installed | Install per JS/TS repo | [repo](https://github.com/webpro-nl/knip) | Signals: ISC. Unused files/exports/deps. |
| `jscpd` | Not installed | Optional | [repo](https://github.com/kucherenko/jscpd) | Signals: MIT. Copy-paste detector. |
| Trail of Bits skills | Not installed | Install selected | [repo](https://github.com/trailofbits/skills) | Signals: CC-BY-SA-4.0, 3 hooks. Built-in `/security-review` also exists. |

## Engineering workflow
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Ponytail | v5.3.3, on | Keep, mandatory | [repo](https://github.com/DietrichGebert/ponytail) | Signals: MIT. Session hook; smallest working solution. |
| Caveman | v4.1.0, on | Keep | [repo](https://github.com/JuliusBrussee/caveman) | Signals: Apache-2.0. Session hook; terse replies. |
| RTK | v1.2.0, Bash hook | Keep, mandatory | [repo](https://github.com/rtk-ai/rtk) | Signals: Apache-2.0, telemetry off. Output compression (`rtk gain`). |
| Context Mode | v2.1.7, on | Keep if justified | [repo](https://github.com/mksglu/context-mode) | Caution: many hooks, source-available. Indexes tool output locally. |
| `ai-toolkits` mods (11: 9 token-saving + `model-selector` + `prompt-master`) | On | Keep, mandatory | `luisfpires18/ai-toolkit` | Local, reviewed. Separate production/toolkit layer (asset/image/audio/media + desktop mods), independent of `ai-workflow` overflow routing. |
| Agent Skills standard | In use | — | [spec](https://agentskills.io) | Open standard (`npx skills`). |
| Graphify | CLI | Optional | [repo](https://github.com/Graphify-Labs/graphify) | Signals: Apache-2.0. Codebase knowledge graph. |
| Headroom | CLI (`~/.local/headroom-venv`) | Optional (`headroom wrap claude`) | [repo](https://github.com/headroomlabs-ai/headroom) | Caution: proxies all API traffic locally. |
| OmniRoute | npm v3.8.51, off | Uninstall unless used | [repo](https://github.com/cheaper-inference/OmniRoute) | Caution: proxies traffic, stores keys, critical RCE advisory (2026-09). |
| Matt Pocock skills | Not installed | Install selected | [repo](https://github.com/mattpocock/skills) | Signals: MIT, no hooks. |
| Context7 | Installed (Frontend preset) | Keep | [repo](https://github.com/upstash/context7) | Signals: MIT. Live library docs (queries Upstash). |
| Superpowers | Not installed | Trial 1 repo max | [repo](https://github.com/obra/superpowers) | Caution: SessionStart rules may clash with workflow/Caveman/Ponytail. |
| `claude-mem`, ECC | Not installed | Skip / cherry-pick | [claude-mem](https://github.com/thedotmack/claude-mem), [ECC](https://github.com/affaan-m/ECC) | Caution: heavy hooks/analytics (`STATE.md` covers state). |
| Antigravity CLI (`agy`) | v1.5.22 | Keep (read-only: plan/fallback reviews & investigation) | [docs](https://antigravity.google/docs/cli/reference.md) | Official Google. Subscription auth; `useG1Credits` false; Backup 1 acting reviewer (`review-fallback.sh`) & primary investigator (`investigate-gemini.sh`); headless editing disabled (`#87` NO-GO: `--mode accept-edits --sandbox` lacked workspace write boundary on Windows). |
| Gemini CLI (`gemini`) | Not installed | Skip | [docs](https://antigravity.google/docs/cli/reference.md) | Discontinued for personal accounts. |

## Docs & writing
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Humanizer | On | Keep | [repo](https://github.com/blader/humanizer) | Signals: MIT. Removes AI tells. |
| `stop-slop` | Skill (`skills/stop-slop/`) | Keep | [repo](https://github.com/hardikpandya/stop-slop) | Signals: MIT, no scripts. |
| `lp-humanizer` | Project skill (`.claude/skills/lp-humanizer/`) | Keep, default for prose | — | Local. Applies stop-slop rules plus AI-signs list (`CLAUDE.md`). |
| `anthropic-skills` | Built in | Keep | Built in | Official. PDF, DOCX, XLSX, PPTX, skill-creator. |
| `cowork-plugin-management` | Synced | Keep if used | claude.ai | Official. Plugin authoring. |
| Diagram Design | Not installed | Optional | [repo](https://github.com/cathrynlavery/diagram-design) | Signals: MIT, no hooks. |

## Frontend & UI
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| Impeccable | Installed | Keep, mandatory (frontend) | [repo](https://github.com/pbakaus/impeccable) | Signals: Apache-2.0. Design, critique, polish. |
| Taste Skill | Installed | Keep, mandatory (frontend) | [repo](https://github.com/Leonxlnx/taste-skill) | Signals: MIT. Anti-template design rules. |
| `playwright-cli` | Skill | Keep, mandatory (frontend) | [repo](https://github.com/microsoft/playwright-cli) | Official. Browser checks and screenshots. |
| `frontend-design` | On | Keep | [repo](https://github.com/anthropics/claude-plugins-official) | Official. |
| `web-design-guidelines` | Skill | Keep | [repo](https://github.com/vercel-labs/agent-skills) | Official. UI compliance review. |
| PixiJS skills (26) | Skills | Keep if using PixiJS | [repo](https://github.com/pixijs/pixijs-skills) | Official. PixiJS v8. |
| Animation & UI pack (15 skills in `skills/`) | Skills | Keep what is used | — | Unreviewed. Motion, polish, Swift: `animate`, `animate-expo`, `animation-performance`, `animation-vocabulary`, `apple-design`, `ask-sonner`, `break-ui`, `emil-design-eng`, `find-animation-opportunities`, `improve-animations`, `mobile-native`, `pick-ui-library`, `prototype`, `review-animations`, `write-swift`. |
| `awesome-design-md`, `huashu-design` | Skills | Keep if used | [awesome](https://github.com/wearescientist/awesome-design-md), [huashu](https://github.com/alchaincyf/huashu-design) | Unreviewed. |
| `superdesign`, `ui-ux-pro-max` | Installed, off | Optional | [official](https://github.com/anthropics/claude-plugins-official), [repo](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Overlap Impeccable/Taste. |
| `playwright` plugin | Installed, off | Remove | [repo](https://github.com/anthropics/claude-plugins-official) | Replaced by `playwright-cli`. |

## Game development
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| `awesome-gamedev-agent-skills` (split per engine) | On per preset (`gamedev` off) | Keep | [repo](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Signals: Apache-2.0. Loads only active engine. |
| GameDevelopmentAudit (11) | Skills | Keep | [repo](https://github.com/Lagunaswift/GameDevelopmentAudit) | Reviewed: MIT, no scripts. |
| `game-review` | Skill | Keep | [repo](https://github.com/fagemx/gstack-game/tree/main/skills/game-review) | Reviewed: logs to `~/.gstack`. Skip rest of gstack-game (needs Bun). |
| Claude Code Game Studios | Not installed | Cherry-pick only | [repo](https://github.com/Donchitos/Claude-Code-Game-Studios) | Caution: collides with workflow; copy `level-designer`/`balance-check` only. |
| `godot-agent-kit` | On | Keep (needs `Shot` autoload) | [repo](https://github.com/kotaroyamazaki/godot-agent-kit) | Reviewed: MIT, Windows untested. |
| `godot-playtest` MCP | Connected | Keep | [repo](https://github.com/64ix/godot-playtest) | Reviewed: MIT, loopback only. |
| Godot genre skills (7) | Skills | Keep (check LGPL on scripts) | [repo](https://github.com/thedivergentai/Game-Dev-Agentic-Skills) | Reviewed: LGPL-3.0. |
| `godot` MCP | Available | Keep | — | Unreviewed. |
| Unity plugin (`unity@anthropic-plugin-directory`) | v0.1.9-beta | Keep (`unity` preset) | [repo](https://github.com/unity-technologies/unity-agent-plugin) | Official. |
| `unity-perf` | v1.1.0 | Keep (`unity` preset) | [repo](https://github.com/tianzhiying/unity-perf) | Community. |
| `unity-mcp` | Connected | Keep (check with Unity open) | Local relay | Unreviewed. |
| Unreal Engine Skills | v3.1.1 | Keep (`unreal` preset) | [repo](https://github.com/epicgames/unreal-engine-skills-for-claude-code-plugin) | Official. Session hook. |
| `rpgmaker-mz` | Connected | Keep (`rpg_woo`) | [repo](https://github.com/Redseb/rpgmaker-mz-mcp) | Caution: unpinned `@latest`. |

## Art, 3D & audio
| Name | State | Decision | Link | Notes |
|---|---|---|---|---|
| MCP for Blender (`blender`, ahujasid) | Connected | Keep, mandatory (games) | [repo](https://github.com/ahujasid/mcp-for-blender) | Caution: unsandboxed Python. Pair with `scripts/blender.sh` (`modules/blender.md`). |
| `blender-image-to-3d` | Skill | Keep | [repo](https://github.com/majidmanzarpour/blender-game-skills) | Reviewed: MIT, offline. |
| Meshy MCP | Connected | Keep | [site](https://www.meshy.ai) | Official. Spends credits. |
| Tripo Studio MCP (`tripo`) + skill | Added (`claude mcp login tripo`) | Keep | [guide](https://www.tripo3d.ai/help/mcp/getting-started-with-tripo-studio-mcp) | Official, OAuth, spends Studio credits. Skill `tripo-studio-mcp@tripo-studio` (docs only, no licence file). |
| ElevenLabs skills (4) | Installed | Keep | [repo](https://github.com/elevenlabs/skills) | Official: MIT. Prompts sent to ElevenLabs. |
| Audio & image toolkits (`audio-v0.2.0`, `image-v0.2.0`) | Pinned per repo | Keep | `luisfpires18/ai-toolkit` | No plugin/MCP; audio reads `ELEVENLABS_API_KEY`. |

## Accounts & connectors
| Name | State | Decision | Notes |
|---|---|---|---|
| Azure MCP | Connected | Keep if used | Official, unpinned `@latest`. |
| Figma, Gmail, Drive, Calendar, Cloudflare, Claude Docs | Connected | Disconnect unused | Official claude.ai connectors. |
| Notion, Cloudflare Developer Platform | Unauthenticated | Auth or remove | Official claude.ai connectors. |
| LorEvolve & lorex (6) | Mixed | Remove dead entries | Owner's servers. |
