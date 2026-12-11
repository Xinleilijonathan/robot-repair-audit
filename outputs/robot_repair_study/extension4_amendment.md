# Extension 4 amendment 1 (infrastructure only; before any successful Extension 4 rollout)

2026-12-10, about 18:25 PST.

- **Failure.** The first queue launch failed before any rollout: both attempts of `audit_parent` exited with code 103 and 0 rollouts. The Isaac Sim virtual environment's `pyvenv.cfg` pointed to a Python 3.12.14 inside a Codex runtime package that had since been updated to a new install path ("No Python at ...").
- **Fix.** `pyvenv.cfg` (backed up as `pyvenv.cfg.bak-20261210`) now points to the same Python version, 3.12.14, at the updated package path. Nothing else changed: the runner, controller, scenes, configurations and analysis are all unchanged.
- **Replay check.** The parent was rerun on the first 10 scenes of the Extension 1 audit manifest, in their frozen order, and compared with `results/ext3/audit_parent`.
  - 10/10 outcomes agree.
  - The maximum final-error difference is 0.0 m.
  - There are 0 step-count mismatches.
- **Failed attempts.** Both are recorded in `results/ext4/ext4_batch_ledger.json` and `work/ext4_audit_parent.attempt*.log`.
