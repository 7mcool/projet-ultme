#!/usr/bin/env python3
"""Compute loss-streak probabilities for OMNI risk calibration.

The common shortcut q**L only answers: "what is the probability that the next
L trades are losses?". It is not the same as "at least one run of L losses
somewhere inside N trades".
"""
from __future__ import annotations

import argparse


def prob_at_least_one_loss_run(trades: int, win_rate: float, loss_run: int) -> float:
    """Exact DP probability of >= loss_run consecutive losses in trades."""
    if trades <= 0 or loss_run <= 0:
        return 0.0
    p_win = win_rate
    p_loss = 1.0 - win_rate
    # dp[k] = probability that no forbidden run happened yet and current loss run length is k.
    dp = [0.0] * loss_run
    dp[0] = 1.0
    for _ in range(trades):
        nxt = [0.0] * loss_run
        # A win resets the current loss run.
        nxt[0] += sum(dp) * p_win
        # A loss extends the run, except transitions into length=loss_run are excluded.
        for k, val in enumerate(dp[:-1]):
            nxt[k + 1] += val * p_loss
        dp = nxt
    return max(0.0, min(1.0, 1.0 - sum(dp)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", type=int, default=100)
    ap.add_argument("--runs", default="3,4,5,6,7,8,9,10")
    ap.add_argument("--win-rates", default="0.30,0.40,0.50,0.60,0.70")
    ap.add_argument(
        "--mode",
        choices=("next", "cumulative", "both"),
        default="both",
        help="next=q**X for the next X trades; cumulative=at least one run inside N trades",
    )
    args = ap.parse_args()

    runs = [int(x) for x in args.runs.split(",") if x.strip()]
    win_rates = [float(x) for x in args.win_rates.split(",") if x.strip()]

    header = ["metric", "loss_run"] + [f"WR{int(w*100)}%" for w in win_rates]
    print(",".join(header))
    for run in runs:
        if args.mode in ("next", "both"):
            row = ["next_X_losses", str(run)]
            for wr in win_rates:
                row.append(f"{((1.0-wr)**run)*100:.2f}%")
            print(",".join(row))
        if args.mode in ("cumulative", "both"):
            row = [f"at_least_once_in_{args.trades}", str(run)]
            for wr in win_rates:
                row.append(f"{prob_at_least_one_loss_run(args.trades, wr, run)*100:.2f}%")
            print(",".join(row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
