"""Electoral & Public Policy Simulation Engine for IAntofagasta."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from iantofagasta.config import DUCKDB_PATH


def simulate_policy_and_electoral_response(
    policy_name: str = "Plan Sombra, Áreas Verdes y Refugios Climáticos",
    territorial_focus: str = "Todas",
    health_safety_gain: float = 0.75,
    household_cost_impact: float = 0.15,
    climate_urgency_weight: float = 0.65,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, object]:
    """Simulate public policy approval and turnout-weighted electoral support across Antofagasta."""
    with duckdb.connect(str(db_path), read_only=True) as con:
        agents = con.execute("SELECT * FROM synthetic_agents").df()
        mz_ref = con.execute("SELECT macrozona, turnout_baseline FROM ref_macrozonas_layers").df()

    agents = agents.merge(mz_ref, on="macrozona", how="left")
    rng = np.random.default_rng(2026)

    # 1. Turnout propensity (mandatory voting era in Chile + age/quintil gradient)
    age_turnout_adj = np.where(
        agents["age_group"] == "65+",
        -0.04,
        np.where(agents["age_group"] == "15-29", -0.06, 0.03),
    )
    q_turnout_adj = np.where(agents["quintil"].isin(["Q4", "Q5"]), 0.04, -0.02)
    is_adult = agents["age_group"] != "0-14"
    turnout_prob = np.where(
        is_adult,
        np.clip(agents["turnout_baseline"] + age_turnout_adj + q_turnout_adj, 0.45, 0.96),
        0.0,
    )
    will_vote = rng.random(len(agents)) < turnout_prob

    # 2. Policy utility score [-1, +1]
    focus_match = np.where(
        (territorial_focus == "Todas") | (agents["macrozona"] == territorial_focus),
        1.0,
        0.35,
    )
    vuln_salience = 0.4 + 0.6 * agents["heat_vulnerability_index"]
    cost_sensitivity = np.where(
        agents["quintil"].isin(["Q1", "Q2"]),
        1.35,
        np.where(agents["quintil"] == "Q3", 1.0, 0.65),
    )

    utility = (
        health_safety_gain * focus_match * (0.5 + 0.5 * climate_urgency_weight * vuln_salience)
        - household_cost_impact * cost_sensitivity
        + rng.normal(0.0, 0.14, size=len(agents))
    )

    stance = np.where(
        utility >= 0.22,
        "Aprueba",
        np.where(utility <= -0.08, "Rechaza", "Indeciso / Neutro"),
    )

    df = agents.copy()
    df["is_voter"] = is_adult
    df["will_vote"] = will_vote
    df["policy_utility"] = utility.round(3)
    df["stance"] = stance

    voters = df[df["is_voter"]].copy()
    active_voters = df[df["will_vote"]].copy()

    by_mz = (
        voters.groupby("macrozona", as_index=False)
        .agg(
            approval_pct=("stance", lambda s: round(float((s == "Aprueba").mean() * 100), 1)),
            rejection_pct=("stance", lambda s: round(float((s == "Rechaza").mean() * 100), 1)),
            neutral_pct=("stance", lambda s: round(float((s == "Indeciso / Neutro").mean() * 100), 1)),
            turnout_pct=("will_vote", lambda s: round(float(s.mean() * 100), 1)),
        )
        .sort_values("approval_pct", ascending=False)
        .reset_index(drop=True)
    )

    by_circ = (
        active_voters.groupby("servel_circunscripcion", as_index=False)
        .agg(
            active_voters_sample=("agent_id", "count"),
            approval_pct=("stance", lambda s: round(float((s == "Aprueba").mean() * 100), 1)),
            rejection_pct=("stance", lambda s: round(float((s == "Rechaza").mean() * 100), 1)),
        )
    )

    return {
        "policy_name": policy_name,
        "territorial_focus": territorial_focus,
        "adult_approval_pct": round(float((voters["stance"] == "Aprueba").mean() * 100), 1),
        "adult_rejection_pct": round(float((voters["stance"] == "Rechaza").mean() * 100), 1),
        "turnout_pct": round(float(voters["will_vote"].mean() * 100), 1),
        "active_voter_approval_pct": round(float((active_voters["stance"] == "Aprueba").mean() * 100), 1),
        "by_macrozona": by_mz.to_dict(orient="records"),
        "by_circunscripcion": by_circ.to_dict(orient="records"),
    }


if __name__ == "__main__":
    print(simulate_policy_and_electoral_response())
