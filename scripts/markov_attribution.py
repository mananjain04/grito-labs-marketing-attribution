"""Exact absorbing Markov Chain attribution with channel removal effects.

Uses linear algebra (I - Q)^-1 R on empirical state transitions across both
converting and non-converting user journeys (no Monte Carlo noise).
"""

from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

START = "(start)"
CONV = "(conversion)"
NULL = "(null)"


def _collapse_consecutive(seq: list[str]) -> list[str]:
    """Collapse immediate duplicate channel repeats (e.g. A -> A -> B => A -> B)."""
    out = []
    for ch in seq:
        if not out or out[-1] != ch:
            out.append(ch)
    return out


def build_transition_matrix(journeys: list[tuple[list[str], int]], channels: list[str]) -> tuple[list[str], np.ndarray]:
    states = [START] + channels + [CONV, NULL]
    idx = {s: i for i, s in enumerate(states)}
    counts = np.zeros((len(states), len(states)), dtype=float)

    for seq, converted in journeys:
        clean = _collapse_consecutive(seq)
        path = [START] + clean + ([CONV] if converted else [NULL])
        for a, b in zip(path[:-1], path[1:]):
            counts[idx[a], idx[b]] += 1.0

    # Absorbing self-loops
    counts[idx[CONV], idx[CONV]] = 1.0
    counts[idx[NULL], idx[NULL]] = 1.0

    row_sums = counts.sum(axis=1, keepdims=True)
    probs = np.divide(counts, row_sums, out=np.zeros_like(counts), where=row_sums > 0)
    return states, probs


def conversion_probability(states: list[str], probs: np.ndarray, removed_channel: str | None = None) -> float:
    """Exact probability of reaching (conversion) from (start) via (I - Q)^-1 R."""
    idx = {s: i for i, s in enumerate(states)}
    p = probs.copy()

    if removed_channel is not None:
        r_idx = idx[removed_channel]
        null_idx = idx[NULL]
        # Redirect all transitions INTO removed_channel directly to (null)
        p[:, null_idx] += p[:, r_idx]
        p[:, r_idx] = 0.0
        # Keep removed_channel self-absorbing at (null) so it never routes back
        p[r_idx, :] = 0.0
        p[r_idx, null_idx] = 1.0

    transient = [i for i, s in enumerate(states) if s not in (CONV, NULL)]
    absorbing = [idx[CONV], idx[NULL]]

    Q = p[np.ix_(transient, transient)]
    R = p[np.ix_(transient, absorbing)]
    I = np.eye(len(transient))
    B = np.linalg.solve(I - Q, R)
    start_pos = transient.index(idx[START])
    return float(B[start_pos, 0])


def compute_markov_attribution(db_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (markov_attribution_df, transition_matrix_df)."""
    conn = sqlite3.connect(db_path)
    tp = pd.read_sql_query(
        """
        SELECT t.user_id, t.channel, t.timestamp, t.touchpoint_id, c.converted, t.revenue_usd
        FROM touchpoints t
        JOIN customers c ON t.user_id = c.user_id
        ORDER BY t.user_id, t.timestamp, t.touchpoint_id
        """,
        conn,
    )
    spend_df = pd.read_sql_query(
        "SELECT channel, ROUND(SUM(spend_usd), 2) AS spend_usd FROM channel_daily_metrics GROUP BY channel",
        conn,
    )
    conn.close()

    channels = sorted(spend_df["channel"].tolist())
    total_conv = int(tp.groupby("user_id")["converted"].max().sum())
    total_rev = float(tp["revenue_usd"].sum())

    journeys = []
    for _, grp in tp.groupby("user_id", sort=False):
        journeys.append((grp["channel"].tolist(), int(grp["converted"].iloc[0])))

    states, probs = build_transition_matrix(journeys, channels)
    base_prob = conversion_probability(states, probs)

    rows = []
    for ch in channels:
        p_without = conversion_probability(states, probs, removed_channel=ch)
        removal_effect = 1.0 - (p_without / base_prob)
        rows.append({
            "channel": ch,
            "base_conv_prob": round(base_prob, 6),
            "prob_without_channel": round(p_without, 6),
            "removal_effect": round(removal_effect, 6),
        })

    df = pd.DataFrame(rows)
    re_sum = df["removal_effect"].sum()
    df["markov_share_pct"] = (100.0 * df["removal_effect"] / re_sum).round(2)
    df["markov_weight"] = df["removal_effect"] / re_sum
    df["markov_conv"] = (df["markov_weight"] * total_conv).round(2)
    df["markov_rev"] = (df["markov_weight"] * total_rev).round(2)

    # Adjust final cent rounding on largest channel so sum matches total_rev exactly
    rev_diff = round(total_rev - df["markov_rev"].sum(), 2)
    max_idx = df["markov_rev"].idxmax()
    df.loc[max_idx, "markov_rev"] = round(df.loc[max_idx, "markov_rev"] + rev_diff, 2)

    df = df.merge(spend_df, on="channel", how="left")
    df["markov_roas"] = (df["markov_rev"] / df["spend_usd"]).round(2)
    df["markov_cac"] = (df["spend_usd"] / df["markov_conv"]).round(2)
    df = df.drop(columns=["markov_weight"]).sort_values("markov_roas", ascending=False).reset_index(drop=True)

    tm_df = pd.DataFrame(probs.round(4), index=states, columns=states)
    tm_df.index.name = "from_state"
    return df, tm_df


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    m_df, tm_df = compute_markov_attribution(root / "data" / "marketing.db")
    print(m_df.to_string(index=False))
    print("\nTransition Matrix:")
    print(tm_df.to_string())
