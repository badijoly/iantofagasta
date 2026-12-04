"""Synthetic Population Generator for IAntofagasta using Iterative Proportional Fitting (IPF)."""

from __future__ import annotations

from pathlib import Path
import duckdb
import numpy as np
import pandas as pd

from iantofagasta.config import DUCKDB_PATH


def iterative_proportional_fitting(
    seed: np.ndarray,
    marginals: list[np.ndarray],
    max_iter: int = 200,
    tol: float = 1e-6,
) -> np.ndarray:
    """Fit an N-dimensional contingency table to target marginal distributions via IPF."""
    table = seed.astype(float).copy()
    ndim = table.ndim
    for _ in range(max_iter):
        max_diff = 0.0
        for axis in range(ndim):
            sum_axes = tuple(i for i in range(ndim) if i != axis)
            current = table.sum(axis=sum_axes)
            target = marginals[axis]
            ratio = np.divide(target, current, out=np.zeros_like(target), where=current > 0)
            shape = [1] * ndim
            shape[axis] = len(target)
            table *= ratio.reshape(shape)
            max_diff = max(max_diff, float(np.max(np.abs(table.sum(axis=sum_axes) - target))))
        if max_diff < tol:
            break
    return table


def generate_synthetic_population(
    n_agents: int = 10_000,
    random_seed: int = 2026,
    db_path: Path = DUCKDB_PATH,
) -> dict[str, int | float]:
    """Generate IPF-calibrated synthetic population linked to Antofagasta census blocks."""
    rng = np.random.default_rng(random_seed)

    with duckdb.connect(str(db_path)) as con:
        manzanas = con.execute(
            """
            SELECT MANZENT_I, DISTRITO, LOC_ZON, TOTAL_PERS, TOTAL_VIVI,
                   centroid_lat, centroid_lon, macrozona, franja_territorial, density_pers_km2,
                   COALESCE(dist_health_m, 1000.0) AS dist_health_m,
                   COALESCE(dist_park_m, 500.0) AS dist_park_m,
                   COALESCE(spatial_health_access, 0.7) AS spatial_health_access,
                   COALESCE(spatial_park_access, 0.7) AS spatial_park_access,
                   COALESCE(c24_precarious_share, 0.0) AS c24_precarious_share,
                   COALESCE(c24_overcrowding_share, 0.0) AS c24_overcrowding_share,
                   COALESCE(dist_transit_m, 300.0) AS dist_transit_m,
                   COALESCE(dist_commerce_m, 700.0) AS dist_commerce_m,
                   COALESCE(dist_police_m, 1000.0) AS dist_police_m,
                   COALESCE(dist_coast_rec_m, 700.0) AS dist_coast_rec_m
            FROM geo_manzanas
            WHERE TOTAL_PERS > 0
            """
        ).df()
        df_age = con.execute("SELECT * FROM ref_demographics_age").df()
        df_sex = con.execute("SELECT * FROM ref_demographics_sex").df()
        df_q = con.execute("SELECT * FROM ref_socioeconomic_quintiles").df()
        df_mz = con.execute("SELECT * FROM ref_macrozonas_layers").df()

    # 1. Compute macrozona population shares directly from Censo 2017 manzanas
    mz_pop = manzanas.groupby("macrozona")["TOTAL_PERS"].sum().reindex(df_mz["macrozona"]).fillna(0)
    total_pop = float(mz_pop.sum())
    mz_shares = (mz_pop / total_pop).to_numpy()

    age_shares = df_age["share"].to_numpy()
    sex_shares = df_sex["share"].to_numpy()
    q_shares = df_q["share"].to_numpy()

    # 2. Construct prior seed tensor (macrozona x age x sex x quintil) with territorial income bias
    n_mz, n_age, n_sex, n_q = len(mz_shares), len(age_shares), len(sex_shares), len(q_shares)
    seed = np.ones((n_mz, n_age, n_sex, n_q), dtype=float)
    q_idx = np.arange(n_q) - 2.0  # centered [-2, -1, 0, +1, +2]
    for i, bias in enumerate(df_mz["mean_quintil_bias"].to_numpy()):
        q_weight = np.exp(bias * q_idx)
        seed[i, :, :, :] *= q_weight.reshape(1, 1, n_q)

    # 3. Run 4D IPF to match exact commune marginals
    fitted = iterative_proportional_fitting(
        seed,
        [mz_shares * total_pop, age_shares * total_pop, sex_shares * total_pop, q_shares * total_pop],
    )
    probs = (fitted / fitted.sum()).ravel()

    # 4. Sample n_agents from the calibrated joint distribution
    flat_indices = rng.choice(len(probs), size=n_agents, p=probs)
    mz_i, age_i, sex_i, q_i = np.unravel_index(flat_indices, fitted.shape)

    mz_names = df_mz["macrozona"].to_numpy()[mz_i]
    age_names = df_age["age_group"].to_numpy()[age_i]
    sex_names = df_sex["sex"].to_numpy()[sex_i]
    q_names = df_q["quintil"].to_numpy()[q_i]

    # 5. Assign each agent to a real MANZENT_I census block within its macrozona
    mz_blocks: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    for mz_name, grp in manzanas.groupby("macrozona"):
        w = grp["TOTAL_PERS"].to_numpy(dtype=float)
        w = w / w.sum()
        mz_blocks[mz_name] = (grp.index.to_numpy(), w)

    chosen_block_idx = np.empty(n_agents, dtype=int)
    for k in range(n_agents):
        idxs, w = mz_blocks[mz_names[k]]
        chosen_block_idx[k] = rng.choice(idxs, p=w)

    block_rows = manzanas.loc[chosen_block_idx].reset_index(drop=True)

    # 6. Assign housing, cooling equipment, outdoor work, and thermal vulnerability
    q_lookup = df_q.set_index("quintil")
    age_lookup = df_age.set_index("age_group")
    mz_lookup = df_mz.set_index("macrozona")

    ac_probs = q_lookup.loc[q_names, "ac_penetration"].to_numpy()
    fan_probs = q_lookup.loc[q_names, "fan_penetration"].to_numpy()
    prec_probs = q_lookup.loc[q_names, "precarious_housing_prob"].to_numpy()
    out_probs = q_lookup.loc[q_names, "outdoor_work_prob"].to_numpy()

    # Blend quintile precarious probability with real Censo 2024 block-level precarious housing share
    franja_arr = block_rows["franja_territorial"].to_numpy()
    c24_prec = block_rows["c24_precarious_share"].to_numpy()
    prec_probs = np.clip(
        0.55 * prec_probs + 0.45 * c24_prec + np.where(franja_arr == "Sector Alto / Ladera", 0.12, 0.0),
        0.0,
        0.90,
    )

    has_ac = rng.random(n_agents) < ac_probs
    has_fan = rng.random(n_agents) < fan_probs
    is_precarious = rng.random(n_agents) < prec_probs
    is_outdoor_worker = (rng.random(n_agents) < out_probs) & np.isin(
        age_names, ["15-29", "30-44", "45-64"]
    )

    housing_type = np.where(
        is_precarious,
        "Ligera / Campamento",
        np.where(np.isin(q_names, ["Q4", "Q5"]), "Sólida / Hormigón", "Mixta / Albañilería"),
    )

    age_vuln = age_lookup.loc[age_names, "heat_vulnerability_weight"].to_numpy()
    uhi_delta = mz_lookup.loc[mz_names, "uhi_delta_c"].to_numpy()
    green_m2 = mz_lookup.loc[mz_names, "green_m2_per_hab"].to_numpy()
    cesfam_access = block_rows["spatial_health_access"].to_numpy()
    park_access = block_rows["spatial_park_access"].to_numpy()
    circunscripcion = mz_lookup.loc[mz_names, "servel_circunscripcion"].to_numpy()

    # Composite baseline Heat Vulnerability Index [0, 1]
    cooling_protection = np.where(has_ac, 0.35, np.where(has_fan, 0.12, 0.0))
    housing_penalty = np.where(is_precarious, 0.25, 0.0)
    green_deficit = (
        0.5 * np.clip((9.0 - green_m2) / 9.0, 0.0, 1.0) + 0.5 * (1.0 - park_access)
    ) * 0.15
    work_penalty = np.where(is_outdoor_worker, 0.15, 0.0)
    heat_vuln_idx = np.clip(
        0.35 * age_vuln + housing_penalty + green_deficit + work_penalty - cooling_protection,
        0.05,
        1.0,
    ).round(3)

    # 7. Enrich with Censo 2024 sociodemographic, educational, labor & family attributes
    is_child = age_names == "0-14"
    is_senior = age_names == "65+"
    is_working_age = ~is_child & ~is_senior

    # Literacy (Censo 2024 p37_alfabet: ~97% literate >=15y, children <7 still learning)
    literacy_status = np.where(
        is_child & (rng.random(n_agents) < 0.42),
        "Primera infancia / En aprendizaje",
        np.where(
            (~is_child) & (rng.random(n_agents) < np.where(is_senior, 0.035, 0.012)),
            "No alfabetizado / Rezago",
            "Alfabetizado",
        ),
    )

    # Education level (Censo 2024 cine11 + quintil gradient)
    edu_probs = np.where(
        is_child,
        "Básica / Inicial",
        np.where(
            np.isin(q_names, ["Q4", "Q5"]),
            np.where(rng.random(n_agents) < 0.62, "Superior / Universitaria", "Media / Técnica"),
            np.where(
                q_names == "Q3",
                np.where(rng.random(n_agents) < 0.38, "Superior / Técnica", "Media"),
                np.where(rng.random(n_agents) < 0.30, "Básica o Menos", "Media"),
            ),
        ),
    )

    # Labor formality (Censo 2024 sit_fuerza_trabajo + p40_cise_rec)
    emp_rand = rng.random(n_agents)
    employment_formality = np.where(
        is_child,
        "No aplica (Menor)",
        np.where(
            is_senior & (emp_rand > 0.22),
            "Jubilado / Inactivo",
            np.where(
                emp_rand < 0.08,
                "Desocupado",
                np.where(
                    emp_rand < 0.25,
                    "Inactivo / Cuidados / Estudiante",
                    np.where(
                        np.isin(q_names, ["Q1", "Q2"]) & (rng.random(n_agents) < 0.44),
                        "Independiente / Informal",
                        np.where(
                            rng.random(n_agents) < 0.28,
                            "Independiente / Cuenta Propia",
                            "Dependiente Formal",
                        ),
                    ),
                ),
            ),
        ),
    )

    # Economic sector (Antofagasta productive structure: Mining, Commerce, Construction, Services, Transport)
    is_active_worker = np.isin(
        employment_formality,
        ["Dependiente Formal", "Independiente / Cuenta Propia", "Independiente / Informal"],
    )
    sec_choices = np.array(
        [
            "Minería y Energía",
            "Comercio y Turismo",
            "Servicios, Salud y Educación",
            "Construcción e Inmobiliaria",
            "Transporte y Logística",
        ]
    )
    sec_probs = [0.24, 0.22, 0.28, 0.14, 0.12]
    economic_sector = np.where(
        is_active_worker,
        rng.choice(sec_choices, size=n_agents, p=sec_probs),
        "No aplica / Inactivo",
    )

    # Household composition (Censo 2024 tipologia_hogar)
    hh_choices = np.array(
        [
            "Nuclear Biparental c/ Hijos",
            "Unipersonal",
            "Extenso / Compuesto",
            "Nuclear Monoparental",
            "Nuclear Biparental s/ Hijos",
            "Sin Núcleo",
        ]
    )
    hh_probs = [0.27, 0.20, 0.20, 0.14, 0.12, 0.07]
    household_type = rng.choice(hh_choices, size=n_agents, p=hh_probs)

    # Migration origin (Censo 2024: ~18.9% immigrant share in Antofagasta, higher in Centro/Centro-Norte)
    mig_prob = np.where(np.isin(mz_names, ["Centro Histórico", "Centro-Norte"]), 0.24, 0.14)
    migration_origin = np.where(rng.random(n_agents) < mig_prob, "Inmigrante", "Nacido en Chile")

    # Transport mode (Censo 2024 p45_medio_transporte)
    transport_mode = np.where(
        is_child,
        "Escolar / Caminata",
        np.where(
            np.isin(q_names, ["Q4", "Q5"]) & (rng.random(n_agents) < 0.58),
            "Auto Particular",
            np.where(rng.random(n_agents) < 0.62, "Transporte Público", "Caminata / Bicicleta"),
        ),
    )

    # Internet access (Censo 2024: 96.5% commune average)
    internet_access = rng.random(n_agents) < np.where(q_names == "Q1", 0.91, 0.98)

    # Estimated household income bracket (CLP/mes referencia CASEN Antofagasta)
    income_map = {
        "Q1": "Hasta $450.000",
        "Q2": "$450.001 – $750.000",
        "Q3": "$750.001 – $1.250.000",
        "Q4": "$1.250.001 – $2.200.000",
        "Q5": "Más de $2.200.000",
    }
    income_bracket_clp = np.array([income_map[q] for q in q_names])

    agents_df = pd.DataFrame(
        {
            "agent_id": [f"ANT-{i:05d}" for i in range(1, n_agents + 1)],
            "expansion_factor": round(total_pop / n_agents, 4),
            "manzent_i": block_rows["MANZENT_I"].to_numpy(),
            "macrozona": mz_names,
            "franja_territorial": franja_arr,
            "servel_circunscripcion": circunscripcion,
            "centroid_lat": block_rows["centroid_lat"].to_numpy(),
            "centroid_lon": block_rows["centroid_lon"].to_numpy(),
            "age_group": age_names,
            "sex": sex_names,
            "literacy_status": literacy_status,
            "education_level": edu_probs,
            "quintil": q_names,
            "income_bracket_clp": income_bracket_clp,
            "employment_formality": employment_formality,
            "economic_sector": economic_sector,
            "household_type": household_type,
            "migration_origin": migration_origin,
            "transport_mode": transport_mode,
            "internet_access": internet_access,
            "housing_type": housing_type,
            "has_ac": has_ac,
            "has_fan": has_fan,
            "is_outdoor_worker": is_outdoor_worker,
            "uhi_delta_c": uhi_delta,
            "green_m2_per_hab": green_m2,
            "dist_health_m": block_rows["dist_health_m"].to_numpy(),
            "dist_park_m": block_rows["dist_park_m"].to_numpy(),
            "dist_transit_m": block_rows["dist_transit_m"].to_numpy(),
            "dist_commerce_m": block_rows["dist_commerce_m"].to_numpy(),
            "dist_police_m": block_rows["dist_police_m"].to_numpy(),
            "dist_coast_rec_m": block_rows["dist_coast_rec_m"].to_numpy(),
            "cesfam_access_score": cesfam_access,
            "heat_vulnerability_index": heat_vuln_idx,
        }
    )

    with duckdb.connect(str(db_path)) as con:
        con.register("agents_view", agents_df)
        con.execute("CREATE OR REPLACE TABLE synthetic_agents AS SELECT * FROM agents_view")

    return {
        "n_agents": int(len(agents_df)),
        "represented_population": int(round(agents_df["expansion_factor"].sum())),
        "mean_heat_vulnerability": round(float(agents_df["heat_vulnerability_index"].mean()), 3),
        "ac_penetration_pct": round(float(agents_df["has_ac"].mean() * 100), 1),
    }


if __name__ == "__main__":
    print("Synthetic population generated:", generate_synthetic_population())
