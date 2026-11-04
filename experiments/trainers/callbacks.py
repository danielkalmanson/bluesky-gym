"""Training callbacks that respect BlueSky's process-global singleton."""

import csv
import os
import shutil
import subprocess
import sys

from stable_baselines3.common.callbacks import BaseCallback


class SubprocessEvalCallback(BaseCallback):
    """Every ``eval_freq`` steps: save the model and evaluate it in a subprocess.

    SB3's ``EvalCallback`` builds a second environment in the training process.
    BlueSky is a process-global singleton, so that second env clobbers the
    first: with two ``NavHeadingEnv`` instances alive, stepping one moves the
    other's aircraft (measured — distance-to-goal jumped 12.3 km in a single
    10 s decision instead of 1.5 km). Training would keep running and the logs
    would look fine, which makes it the worst kind of bug.

    So evaluation is shelled out to ``experiments.eval_checkpoint``, which gets
    its own interpreter and its own BlueSky. Launches are non-blocking, so
    training continues while an eval runs; the cost is some CPU contention for
    roughly a minute per eval.

    Selection uses ``seed`` (43 by default), deliberately *not* the official
    seed 42. Picking the best checkpoint on the same episodes you then report
    inflates the reported figure — measured at **+1.6 to +2.6 pp** of goal rate
    on an earlier run, larger than any real effect that run found. Keeping the
    two disjoint costs nothing.

    At the end of training the outstanding subprocesses are reaped, the eval log
    is read, and the best checkpoint by ``clean_goal_rate`` (tie-break
    ``goal_rate``) is copied to ``<run>/best_model.zip``.
    """

    def __init__(self, config, eval_freq, n_episodes, seed, verbose=1):
        super().__init__(verbose)
        self.config = config
        self.eval_freq = eval_freq
        self.n_episodes = n_episodes
        self.seed = seed
        self.run_dir = f"{config.artifacts_dir}/{config.name}"
        self.ckpt_dir = f"{self.run_dir}/checkpoints"
        self.log_csv = f"{self.run_dir}/eval_log.csv"
        self._procs = []
        self._next = eval_freq

    def _launch(self, step):
        path = f"{self.ckpt_dir}/ckpt_{step}_steps.zip"
        if not os.path.exists(path):
            # CheckpointCallback writes on the same grid; save it ourselves if
            # this callback fired first or runs on a different cadence.
            os.makedirs(self.ckpt_dir, exist_ok=True)
            self.model.save(path[:-4])

        env = dict(os.environ, SDL_VIDEODRIVER="dummy",
                   OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        cmd = [sys.executable, "-m", "experiments.eval_checkpoint",
               "--config", self.config.source_key or self.config.name,
               "--model", path,
               "--episodes", str(self.n_episodes), "--seed", str(self.seed),
               "--out", self.log_csv, "--step", str(step)]
        log = open(f"{self.run_dir}/eval_{step}.log", "w")
        self._procs.append((step, subprocess.Popen(cmd, stdout=log, stderr=log, env=env), log))
        if self.verbose:
            print(f"[eval] launched seed-{self.seed} eval of {path} "
                  f"({self.n_episodes} episodes) in a subprocess")

    def _on_step(self):
        if self.num_timesteps >= self._next:
            self._launch(self.num_timesteps)
            # advance past the current step so a single trigger can't re-fire
            while self._next <= self.num_timesteps:
                self._next += self.eval_freq
        return True

    def _on_training_end(self):
        for step, proc, log in self._procs:
            proc.wait()
            log.close()
            if proc.returncode != 0 and self.verbose:
                print(f"[eval] step {step} eval FAILED "
                      f"(exit {proc.returncode}) — see {self.run_dir}/eval_{step}.log")
        self.select_best()

    def select_best(self):
        """Copy the best-scoring checkpoint to ``<run>/best_model.zip``."""
        if not os.path.exists(self.log_csv):
            print("[eval] no eval log — nothing to select")
            return None
        with open(self.log_csv) as fh:
            rows = [r for r in csv.DictReader(fh)]
        if not rows:
            return None
        best = max(rows, key=lambda r: (float(r["clean_goal_rate"]), float(r["goal_rate"])))
        dst = f"{self.run_dir}/best_model.zip"
        shutil.copyfile(best["model"], dst)
        print(f"[eval] best on seed {best['seed']}: step {best['step']} "
              f"(clean {float(best['clean_goal_rate'])*100:.1f}%, "
              f"goal {float(best['goal_rate'])*100:.1f}%) -> {dst}")
        print("[eval] selection used seed "
              f"{best['seed']}; report on the official seed-42 episodes separately.")
        return dst
