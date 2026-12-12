#!/usr/bin/env python3
"""End-to-end offline verification for all 8 public flagship Harbor tasks in BioBench."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    tasks_root = repo_root / "tasks"
    task_dirs = sorted([p for p in tasks_root.iterdir() if p.is_dir()])

    print(f"BioBench Harbor Verification Suite — {len(task_dirs)} Public Flagship Tasks")
    print("=" * 82)

    passed = 0
    for tdir in task_dirs:
        ws_src = tdir / "environment" / "workspace"
        solve_sh = tdir / "solution" / "solve.sh"
        test_sh = tdir / "tests" / "test.sh"

        raw_files = sorted([p for p in ws_src.rglob("*") if p.is_file()])
        sample_digest = sha256_file(raw_files[0]) if raw_files else "empty"

        with tempfile.TemporaryDirectory() as tmp:
            ws_tmp = Path(tmp) / "workspace"
            logs_tmp = Path(tmp) / "logs"
            shutil.copytree(ws_src, ws_tmp)
            logs_tmp.mkdir(parents=True, exist_ok=True)

            env = os.environ.copy()
            env["BIOBENCH_WS_DIR"] = str(ws_tmp)
            env["HARBOR_VERIFIER_LOG_DIR"] = str(logs_tmp)

            r_solve = subprocess.run(
                ["bash", str(solve_sh)],
                cwd=str(ws_tmp),
                env=env,
                capture_output=True,
                text=True,
            )
            if r_solve.returncode != 0:
                print(f"[FAIL] {tdir.name}: solve.sh exited {r_solve.returncode}\n{r_solve.stderr}")
                return 1

            r_test = subprocess.run(
                ["bash", str(test_sh), str(ws_tmp)],
                cwd=str(ws_tmp),
                env=env,
                capture_output=True,
                text=True,
            )
            if r_test.returncode != 0:
                print(f"[FAIL] {tdir.name}: test.sh exited {r_test.returncode}\n{r_test.stderr}")
                return 1

            reward_file = logs_tmp / "reward.txt"
            reward_val = float(reward_file.read_text().strip())
            if abs(reward_val - 1.0) > 1e-6:
                print(f"[FAIL] {tdir.name}: expected reward 1.0, got {reward_val}")
                return 1

            print(
                f"[PASS] {tdir.name:<48} | files={len(raw_files):<2} | "
                f"sha256={sample_digest} | oracle_reward={reward_val:.1f}"
            )
            passed += 1

    print("=" * 82)
    print(f"All {passed}/{len(task_dirs)} flagship Harbor tasks verified cleanly (Oracle = 1.0).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
