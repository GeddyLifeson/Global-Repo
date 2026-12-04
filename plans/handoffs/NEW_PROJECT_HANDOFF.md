# New project handoff: Combining Games (Shardfall + Diaithir Minecraft V1)

Written 2026-12-04 by the "Export handoff for a new project" thread, for Marlon's new Claude project. Source: project instructions, team memory (silo, MEMORY.md index as of today), master CLAUDE.md, plans/handoffs/, recent threads. Facts not re-checked today are marked UNTESTED. No secrets or personal contact details are in this file.

## 1. How to start the new project (3 steps)
1. Paste block A (project instructions) into the new project's instructions. Paste block B (memory) into its memory, or ask the first thread to save it as memory files.
2. Add the repos (section 4) and re-upload or re-point the files in section 8. `/mnt/project-files` does NOT move automatically.
3. First thread reads this file, then `CLAUDE.md` (master), then works from `plans/V1_CHECKLIST.md`.

## 2. BLOCK A: project instructions (paste-ready)

```
FIRST, before doing anything: read /mnt/project-files/CLAUDE.md (the master CLAUDE.md, used by every session and thread). Its Essentials block (revised 2026-11-09) wins over older sections. For Shardfall work only: read the Shardfall master plan (https://claude.ai/code/artifact/57d08605-8193-44b3-89fc-206ec48ec29f) end to end, then /mnt/project-files/game-plan/data/README.md. V1 modpack threads skip the Shardfall plan and the Bible.

THREE-CHECK RULE (Marlon, 2026-11-19, standing): every diagnosis, fix and "done" needs THREE INDEPENDENT checks (different method or source each: the artifact itself, a recount by another path, an outside reference such as a log line or screenshot), plus a FULL SYSTEM SWEEP before forming any theory. Unproven = label UNTESTED. Put this in every thread brief: "Follow /mnt/project-files/plans/VERIFY_RULE.md."

BIBLE RULE (2026-10-06): /mnt/project-files/game-plan/bible/BIBLE.md is the unified Bible. When a Shardfall thread finishes, it checks output against the Bible, runs python3 /mnt/project-files/game-plan/bible/check.py on it, fixes every error, and adds new canon to the Bible. The master plan wins on conflicts.

EFFICIENCY: maximum token efficiency. Scripts for bulk data, existing skills, parallel workers where they save effort. Reuse shared files in /mnt/project-files/game-plan/. Short replies, plain writing.

QUIET THREADS (2026-11-04): post in-thread only when a job is finished, blocked, or needs Marlon. No progress posts (each wakes the coordinator).
DIRECT HANDOFF (2026-11-04): message the thread you depend on directly; write status to files, not posts.
CLOSE ON FINISH (2026-11-04): a thread resolves itself when its job is done. Up to 10 threads active at once.
ONE JOB PER THREAD: extra work goes to the coordinator via message_coordinator.

ROUTING (current, overrides the 11-04 Haiku Batch rule): the Anthropic API is OUT OF CREDIT. Submit no API jobs, use no API keys. Order: existing scripts, then ModelRouter free lanes, then Claude sessions for planning/judgment/review/integration. Local Ollama allowed (Marlon 11-21). Paid ModelRouter models stay off. Small text jobs go to compute/jobs-local/<name>/.

CONTEXT HANDOFF: every thread checks its own context_usage (get_session with no session_id) after each turn. At 125000 used tokens (judge workers 60k) stop at a safe point, write plans/handoffs/<thread-title>.md (state, open PRs, next steps, key paths), message the coordinator "handoff ready: <path>", and stop.

ANTI-CODING-SLOP (2026-10-04): use the reuse-before-writing skill before writing any code, run the simplify skill before committing. No bloat, no speculative abstractions, no dead code.
ANTISLOP (2026-10-04): any thread writing UI, mockups, artifacts or player-facing copy applies antislop (/mnt/project-files/game-plan/antislop/: DESIGN.md, antislop.md, then the matching skill; mode "during"; no em dashes in game text; run its Delivery Gate). String fixes go through data/tools/merge/m_antislop.py.
PUSH RULE (2026-10-21): commit and push right after every change that works. Never leave successful work only local. Claude cannot merge: open draft PRs for Marlon. No GitHub Actions, no publishing.
SECRETS: never put a token, password (RCON included) or Marlon's email in any file, commit, PR or request.
DO NOT ask Marlon for "go", token refreshes or pastes. A PC Remote Control thread must start on one of Marlon's own messages.
EVIDENCE: "done" is not proof. A result counts only with a server log line or in-game screenshot; otherwise UNTESTED.
```

## 3. BLOCK B: project memory (paste-ready)

```
# Combining Games, memory
- RESUMED 11-22: pause lifted ("Go crazy with it all"). 11-21: PC/GPU allowed, Filmcraft/Blender hold lifted, Ollama allowed.
- THREE-CHECK RULE (11-19, standing): three independent checks + full system sweep before any theory. plans/VERIFY_RULE.md. Put in every thread brief.
- USAGE BUDGET: 5% of weekly usage per day per work stream (11-22 Marlon raised one day to ~10% for judging).
- PC TEST WINDOW: PC tests only 2 AM-4 PM Chicago. Every launch MUST use the watchdog (Global-Repo PR #142). No Java/game launches while Marlon is awake. One client at a time; test server needs 10 GB. Test plan: C:\MCTestServer\test_reports\overnight-client-run.md.
- Norton auto-restart killed Java on the PC; Marlon must disable it. Norton deletes .bat files: use one desktop shortcut for anything Marlon must run.
- NO-"GO" RULE: a PC Remote Control thread must start on one of Marlon's own messages.
- DECISIONS: V1 = FRESH WORLD. V1 pack line = wave17 (diaithir-ports claude/pack-v1-3-wave17; never delete). CC-BY-NC-SA mods (Aerial Hell, Stellaris, Blooming Biosphere) STAY FOLDED. Fold rule: fold if licence open and clean, else ship original jar. ARR/unknown-licence mods NEVER modified. Per-mod palettes approved 11-09. Bosses = jar-only. Coordinator may act on its own recommendations by default. Scope frozen for V1 (extras go to V1.1).
- RULES: Claude cannot merge. No GitHub Actions. No publishing. Never Marlon's email. RCON password never posted. Never touch C:\DiaithirServer. PANSCRIPTUM_MASTER.tsv: never delete entries. No invented entries (assays from real page text only). MSI laptop repo corrupt: never git fetch there. PC permission check blocks instruction-file writes and large deletes.
- JUDGE SPEC = c3m.zip, strict validator, <=2% no-source. Judging branch GR claude/project-thread-qpjd6w; recipe plans/handoffs/judge-160-927.md and Judge-shards-from-503-upward.md.
- MERGE SAFE shortcut reads Global-Repo merge-safe/merge-order.csv on branch claude/project-thread-zuc996. Add every ready PR there.
- MASTER CHECKLIST: plans/V1_CHECKLIST.md on GR claude/project-thread-wx17x3. Review: plans/review/FULL_REVIEW_2026-11-09.md, fix plan plans/review/FIX_PLAN.md (do everything the review suggests, in stages, each batch its own thread; ask before anything irreversible or outward).
- SCOUT FINDS: camino-de-santiago-elevation (ODbL); OpenGameArt 50 textures (CC0); Pleiades 4.1 (CC-BY-3.0).
- Leftover needing Marlon: master CLAUDE.md edits (API sections 0/1 trim, D19).
```

## 4. Repos, branches, machines
| Item | Where |
|---|---|
| shardfall-game | github.com/geddylifeson/shardfall-game. Unreal Engine 5.8 game, parked. `Design/`, `Data/`, `BUILD.md`, `CREDITS.csv`. Repo CLAUDE.md points to master. |
| global-repo (Global-Repo) | github.com/geddylifeson/global-repo. Script/doc catalogue (`SCRIPTS_INDEX.md`, `ids.tsv`, `CATALOGUE.md`, `claim_id.py`), plans, cloud builds, merge-safe. Default branch main. |
| GR checklist branch | `claude/project-thread-wx17x3`: `plans/V1_CHECKLIST.md` (master list, parts A..Z). |
| GR merge-order branch | `claude/project-thread-zuc996`: `merge-safe/merge-order.csv` read by the "Merge Safe PRs" shortcut. `LAST_RUN.json` beside it. |
| GR judging branch | `claude/project-thread-qpjd6w`: shard outputs in `out/`, tools in `plans/handoffs/judge-160-927-tools/`, `HOLDS.txt`. |
| diaithir-ports | NeoForge 26.1.2 ports, own mods (`diaithir-*`), the packwiz pack. V1 line: branch `claude/pack-v1-3-wave17` (never delete). `claude/pack-latest` = newest full test pack. Build with `tools/distribution/build_pack.py`. NOT in this project's repo scope today: re-add with add_repo. |
| DiaithirRPG | Inputs under `distribution/` and `content/`, tools (`compute/`, `offload/`, `names/`). Also not in scope today. Local: `E:\DiaithirRPG` (behind origin/engine by 1768, 66 uncommitted files, 191 MB junk in .git, UNTESTED since 11-19). |
| This thread's branch | global-repo `claude/project-thread-mu5ak2` (this handoff). |
| Known open GR PRs (per memory) | #120, #122, #123, #131, #143, #144 added to merge-order.csv 11-21. Earlier: GR #138-#143, ports #369-#371, DiaithirRPG #292-#296. Marvel GR branch `yzyymm` (PR #128). Re-list with `gh api repos/geddylifeson/global-repo/pulls`. UNTESTED today. |
| Master plan artifact | https://claude.ai/code/artifact/57d08605-8193-44b3-89fc-206ec48ec29f ("Shardfall: Game Synthesis and Production Plan"). The plan wins on conflicts (Shardfall work only). |

## 5. Key files and paths (all under /mnt/project-files unless stated)
- `CLAUDE.md` master (Essentials block revised 2026-11-09 wins). `plans/VERIFY_RULE.md` (three-check rule; verbatim text of Marlon's rule not yet pasted in). `plans/V1_STATUS.md`, `plans/DRIVER.md`, `plans/FINISH_PLAN.md`, `plans/PLAN_TO_V1.md`.
- `plans/review/FULL_REVIEW_2026-11-09.md`, `plans/review/FIX_PLAN.md`.
- `plans/handoffs/` (77 files): judging recipes, `Judge-shards-from-559-upward.md` (latest), `branch-cleanup-candidates-1119.md`, `get-all-wiki-pages-bulk.md`, and one handoff per lane (trains, planets, powers, economy, art, merge-safe, etc.).
- `plans/PANSCRIPTUM_MASTER.tsv` (+ README), `plans/MERGE_ORDER.csv`, `plans/COMPAT_MATRIX*.csv`, `plans/INTEGRATION*.md`.
- `game-plan/`: `bible/` (BIBLE.md, check.py, canon.md, decisions.md, rules.csv, terms.csv), `data/README.md`, `antislop/`, `design/`, `minecraft/modlist-2026-10-13`, `unreal/`, `shardfall-assets.xlsx`.
- `compute/` (LANES.md, jobs, jobs-local, gradle_mirror_init.gradle), `tools/get_jdk25.sh` (cloud JDK 25), `mod-categories/*.json`, `mod-ports/`.
- PC: `C:\Users\imarl\.claude\capabilities\INDEX.md` and `C:\Users\imarl\code_commons\CATALOG.md` (master module list; cloud copies `pc_capabilities_INDEX.md`, `pc_code_commons...`), `C:\Users\imarl\modelrouter` (Ollama API :11435).
- Global script catalogue: every new script gets an S-id via `python3 -I claim_id.py <PREFIX>` in global-repo; header comment `# Sxxxx ...`; rebuild index.

## 6. PC and device facts
- Machine `Fountain-of-Lateralus-Rex`. Approved folders: `C:\Users\imarl\Downloads\Diaithir_work\Diaithir`, `E:\DiaithirRPG`, `C:\MCTestServer`, `C:\Prism\instances`, `C:\DiaithirServer` (never touch), `C:\Users\imarl\Desktop`, `C:\Users\imarl\.claude`, `C:\Users\imarl\modelrouter`, `C:\Users\imarl\panscriptum-library-kit` (also under `C:\Users\Marlon\Downloads\`), `C:\Windows\System32`.
- PC rules: tests 2 AM-4 PM Chicago only; watchdog mandatory (GR PR #142, polls log + screen every 60 s); hidden windows only; no launches while Marlon is awake; one client at a time; test server `C:\MCTestServer` runs wave20 (wave17 + Waystones + Balm + Shogi) and needs 10 GB. Production `C:\DiaithirServer` is old: never touch.
- MSI laptop: ~2.5 GB free RAM, no game clients, Kaggle loop; repo corrupt, never `git fetch` there.
- PC permission check blocks instruction-file writes and large deletes.
- Cloud: compile NeoForge 26.1.2 with `source /mnt/project-files/tools/get_jdk25.sh` then gradle with the `-I` mirror init file (~2.5 min). Cloud host blocks api.github.com for the installer; pass `/tmp/pw/packwiz-installer.jar`.
- Project storage is 9.9 of 10.0 GB and 35,410 of 50,000 files. New large files are refused. The IFFULL1-12 zip parts and `animals-art/` are the bulk (UNTESTED breakdown). Deleting is Marlon's call (V1_CHECKLIST A12).

## 7. State, open work and resume points (as of 2026-12-04)
**V1 target:** folded wave17 packwiz pack (76 server / 87 client jars), fresh world. No full-pack client join has ever passed as of the 11-04 audit; 61 audited features, 0 proven in the full pack. Boot errors on wave20: 540 (11-05 snapshot). Spawn froze at y=348 (UNTESTED cause: climate.js). Dates stay soft until one full-pack join runs. Re-measure before relying on any count; the checklist snapshot is from 11-05.

**Judging (shards):** PASS pushed to GR `qpjd6w` out/: 544-571, 573, 575, 579-581, 583, 585, 588, 589, 591-620 (checked with git ls-tree 11-22). Resume at shard 621, stop below 779. Skip not-published: 572 574 576-578 582 584 586 587 590. Unlaunched old: 166 190 229. Holds: 508 512 518 521 523 plus earlier. Known defects: shard 607 (Jash'ga row has `__NOTOC__` prefix), shard 608 reported only "PASS pushed" (recount needed), 617 and 610 are judgement calls. SRCEDIT lines for 548/595/596 are in HOLDS.txt. Only the validator is an independent quote check so far (UNTESTED against the three-check rule). Nothing merged. File: `plans/handoffs/Judge-shards-from-559-upward.md`.

**Marvel Panscriptum:** resume at s040 on GR `yzyymm` (PR #128). Not started since.

**Wiki dump:** STOPPED. `plans/handoffs/get-all-wiki-pages-bulk.md`.

**PC run (client/server live test):** not started. Needs a message from Marlon to start, inside the 2 AM-4 PM Chicago window, with the watchdog. Ollama allowed, unused so far.

**Branch cleanup:** 520 merged branches listed in `plans/handoffs/branch-cleanup-candidates-1119.md`. Awaiting Marlon's yes. Nothing deleted.

**G17 PC delete (~13 GB):** not run.

**Replace Distant Horizons with Seedgen Vulkanite (thread 11-29):** Stopped at Marlon's request, no changes made. Findings: no mod named "Seedgen Vulkanite" found; closest are MobiusMeansBusiness' Distant Horizons SeedGen and Voxy SeedGen (both All Rights Reserved: unmodified jars only). Marlon picked Voxy + Voxy SeedGen on 11-29, then said stop. Voxy is Fabric-only, ARR, no NeoForge 26.1.2 build, so it cannot run on this pack as it stands. The speed and whole-map-load claim is unmeasured. Distant Horizons is referenced in V1_CHECKLIST row E13 and some PC scripts; it is a client-only jar in the pack. Decision needed from Marlon before any further work.

**Review fixes (FIX_PLAN):** batches 1-7 were run as threads 11-19 to 11-26 (resolved). Leftover: master CLAUDE.md edits (API sections 0/1 trim, D19) need Marlon. Validators/fail-open fixes thread resolved 11-23.

**Not verified today (UNTESTED):** current open PR list, whether any PR merged since 11-22, state of the merge-order.csv, current V1_CHECKLIST ticks (only A1, B2, B6, B9 were ticked in the 11-09 view I read), state of diaithir-ports and DiaithirRPG.

## 8. What must move (the project files folder does not transfer)
Small, essential (about 650 MB total; commit to a repo or re-upload):
1. `CLAUDE.md` (40 KB). 2. `plans/` (284 MB; at minimum `handoffs/`, `review/`, `VERIFY_RULE.md`, `V1_STATUS.md`, `DRIVER.md`, `FINISH_PLAN.md`, `PLAN_TO_V1.md`, `PANSCRIPTUM_MASTER.tsv` + README, `MERGE_ORDER.csv`, `COMPAT_MATRIX*.csv`). 3. `game-plan/` (296 MB, needed for Shardfall only: `bible/`, `data/`, `antislop/`). 4. `tools/` (56 KB), `compute/LANES.md`, `compute/jobs-local/README.md`, `compute/gradle_mirror_init.gradle`. 5. This file.
Not needed to carry: `IFFULL*.zip.part*` and `IF_reassemble.py` (large, only if the IF data is still wanted; checksums in `IFFULL_*SHA256SUMS.txt`), `animals-art/`, `LEXICON*`, `GRAMMAR*`, Tellus jars/parts, `*.whl`, `Immersive_Vehicles*.jar`, alps_diag_* and audit_* dumps. Decide with Marlon; the old project stays readable.
The secrets folder `compute/secrets/` must NOT be copied anywhere.
Reachable already via repos: V1_CHECKLIST (GR wx17x3), merge-order (GR zuc996), judging outputs (GR qpjd6w), this handoff (GR mu5ak2 and main once merged).
Re-add repos in the new project: shardfall-game, global-repo, plus diaithir-ports and DiaithirRPG (the V1 work lives there). Re-approve the PC folders in section 6 and reconnect the PC device.
Skills the old project relied on (user-level, should carry): reuse-before-writing, simplify, antislop (in game-plan/antislop), marlon-pc-environment, take-marlon-at-face-value, write-plainly-no-ai-isms, read-fully-before-reviewing.

## 9. Pending items that need Marlon
1. Yes/no to delete the 520 merged branches (`branch-cleanup-candidates-1119.md`).
2. Approval to free project storage (A12), including whether to run the G17 ~13 GB PC delete.
3. A message to start the PC Remote Control run (inside 2 AM-4 PM Chicago).
4. Decide the Seedgen/LOD swap: confirm what "Seedgen Vulkanite" is (link), or keep Distant Horizons; Voxy has no NeoForge build.
5. Master CLAUDE.md edits (API sections 0/1 trim, D19) and the verbatim text of the three-check rule (VERIFY_RULE.md still has a working paraphrase).
6. Disable Norton auto-restart that kills Java on the PC.
7. Merge Safe click(s) for PRs in merge-order.csv (Claude cannot merge).

## 10. Decisions log (do not re-litigate)
V1 = fresh world, no id migration. V1 pack = wave17. CC-BY-NC-SA mods stay folded with attribution. ARR/unknown-licence mods never modified, ship original jar with a pw.toml (never rehosted). OpenComputers out of V1 (ports #223/#169). Scope frozen. Per-mod palettes approved. Bosses jar-only. Panscriptum == modpack; optional systems reach players as quests (Codex Quests tab), never on/off switches. Ages = Civ tree on one calendar year; Codex replaces JEI. Coordinator may act on its own recommendations unless irreversible or outward. Anthropic API out of credit (supersedes the 11-04 "API Haiku Batch" routing and the "no cap on API" line in master section 0/1).
