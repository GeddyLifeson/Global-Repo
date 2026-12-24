# Merge the re-judged assay into the power tables

Run this in the cloud project. `PANSCRIPTUM_MASTER.tsv` and the `BEING_POWER*` tables exist only in `/mnt/project-files/plans`.

1. Pull `main`. It must contain Global-Repo PR 147 and the `merge_judged.py` fix for full-page quotes. Without the fix, the tool drops 82% of the new powers.
2. Copy `BEING_POWER_EVIDENCE.tsv`, `BEING_POWERS.tsv` and `GEAR_SCALE.tsv` to a dated backup folder. The tool rewrites them in place.
3. From the repo root, run:

   `python3 cloud/tools/powers/merge_judged.py /mnt/project-files/plans/powers plans/powers/judge/out/shard_*.out.jsonl`

   The tool runs `validate.py` on each shard first, so the run is long. One failed shard stops the run before any table changes.
4. Compare the row counts with the backup. No being can lose its row.

A being that the new assay judged with no powers keeps its old rows. The tool did this before the fix also.
