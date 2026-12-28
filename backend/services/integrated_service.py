"""
ArgiCast AI — Integrated Dual-Horizon Forecasting Service (Option C)
====================================================================
Orchestrates the three existing trained ML modules without retraining:
    NOAA + Open-Meteo -> Model_Weather (XGBoost x3)
                      -> Model_Yield (Track A Hybrid XGBoost)
                      -> Model_Price (Phase 1 Random Forest, 6-month recursive)

Provides TWO distinct six-month wholesale price outlooks:
  - Forecast A (Cultivation-Stage Outlook): t_cult + 1 .. t_cult + 6
  - Forecast B (Post-Harvest Market Outlook): t_harv + 1 .. t_harv + 6

Preserves all existing independent Architecture B services untouched.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from backend.services.live_climate import LiveClimateClient
from backend.services.price_service import PricePredictionService
from backend.services.weather_adapter import WeatherServiceManager
from backend.services.yield_service import (
    CATEGORICAL_COMMON,
    CATEGORICAL_CROP,
    NUMERIC_FEATURES as YIELD_NUMERIC_FEATURES,
    YieldPredictionService,
)
from backend.utils.mappings import (
    ARRIVALS_SCENARIOS,
    PRICE_TO_YIELD_CROP,
    SEASON_CONFIG,
    enso_phase_from_oni,
    estimate_monthly_rainy_days,
    normalize_district_for_yield,
    target_ag_season_for_month,
)


class IntegratedForecastError(ValueError):
    """Raised when integrated pipeline inputs or coverage checks fail."""


class IntegratedForecastService:
    """Dual-Horizon Option C orchestrator over the three loaded ML services."""

    def __init__(
        self,
        weather_mgr: WeatherServiceManager,
        yield_svc: YieldPredictionService,
        price_svc: PricePredictionService,
    ) -> None:
        self.weather_mgr = weather_mgr
        self.yield_svc = yield_svc
        self.price_svc = price_svc
        self.live_client = LiveClimateClient()

        # Precompute historical seasonal weather climatology from yield_features.csv
        self._season_clim: Dict[str, Dict[str, float]] = {}
        for season, grp in self.yield_svc.df.groupby("season"):
            self._season_clim[str(season)] = {
                "rain_mean": float(grp["season_rain_mm"].mean()),
                "rain_std": float(max(grp["season_rain_mm"].std(), 1.0)),
                "tmean_mean": float(grp["season_tmean_c"].mean()),
            }

        # Precompute APMC -> district lookup from price dataset
        apmc_dist_df = (
            self.price_svc.df[["market_name", "district"]]
            .dropna()
            .drop_duplicates(subset=["market_name"])
        )
        self._apmc_to_price_district: Dict[str, str] = dict(
            zip(apmc_dist_df["market_name"], apmc_dist_df["district"])
        )

        # Precompute seasonal normal arrivals by (commodity, apmc, month) and (commodity, month)
        pdf = self.price_svc.df.copy()
        pdf["origin_month_num"] = pdf["origin_date"].dt.month
        self._arrivals_cam = (
            pdf.groupby(["commodity", "market_name", "origin_month_num"])["arrivals_t"]
            .mean()
            .to_dict()
        )
        self._arrivals_cm = (
            pdf.groupby(["commodity", "origin_month_num"])["arrivals_t"]
            .mean()
            .to_dict()
        )

        # Build supported integrated catalog: commodity -> apmc -> season -> valid cycle years
        self._catalog = self._build_catalog()

    def _build_catalog(self) -> Dict[str, Any]:
        pdf = self.price_svc.df
        combos: Dict[str, Dict[str, Dict[str, List[int]]]] = {}
        apmc_info: Dict[str, Dict[str, str]] = {}

        for (comm, apmc), grp in pdf.groupby(["commodity", "market_name"]):
            if comm not in PRICE_TO_YIELD_CROP:
                continue
            p_dist = self._apmc_to_price_district.get(apmc)
            if not p_dist:
                continue
            y_dist = normalize_district_for_yield(p_dist)
            y_crop = PRICE_TO_YIELD_CROP[comm]
            if y_dist not in self.yield_svc._combo_years:
                continue

            origin_dates = set(grp["origin_date"].dt.strftime("%Y-%m").unique())
            valid_seasons: Dict[str, List[int]] = {}
            for season, scfg in SEASON_CONFIG.items():
                years_ok: List[int] = []
                for yr in range(2021, 2026):
                    cult_ym = f"{yr:04d}-{scfg['cultivation_month']:02d}"
                    harv_yr = yr + scfg["harvest_year_offset"]
                    harv_ym = f"{harv_yr:04d}-{scfg['harvest_month']:02d}"
                    # Include cycles where at least cultivation origin OR harvest origin exists
                    if cult_ym in origin_dates or harv_ym in origin_dates:
                        years_ok.append(yr)
                if years_ok:
                    valid_seasons[season] = sorted(years_ok)

            if valid_seasons:
                combos.setdefault(comm, {})[apmc] = valid_seasons
                apmc_info[apmc] = {
                    "price_district": p_dist,
                    "yield_district": y_dist,
                }

        return {
            "commodities": sorted(combos.keys()),
            "crop_mapping": PRICE_TO_YIELD_CROP,
            "apmc_district_map": apmc_info,
            "seasons": {k: v["label"] for k, v in SEASON_CONFIG.items()},
            "arrivals_scenarios": {k: v[0] for k, v in ARRIVALS_SCENARIOS.items()},
            "combinations": combos,
        }

    def get_metadata(self, refresh_live: bool = False) -> Dict[str, Any]:
        _, freshness = self.live_client.get_stitched_monthly_weather(force_refresh=refresh_live)
        return {
            **self._catalog,
            "live_data_status": freshness,
            "recursive_price_horizon_months": 6,
            "empirical_6m_mae_by_step_rs_q": {
                "h1": 173.52,
                "h2": 294.55,
                "h3": 373.14,
                "h4": 408.61,
                "h5": 466.72,
                "h6": 535.24,
            },
        }

    def _forecast_weather_window(
        self,
        stitched_weather: pd.DataFrame,
        cutoff_date: pd.Timestamp,
        target_months: List[pd.Timestamp],
        allow_observed_up_to: Optional[pd.Timestamp] = None,
    ) -> Tuple[Dict[pd.Timestamp, Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Produce monthly weather records for target_months.
        Any month <= allow_observed_up_to uses actual observed IMD/Open-Meteo data;
        any month > cutoff_date is generated recursively via WeatherPredictionService.
        """
        obs_cutoff = allow_observed_up_to if allow_observed_up_to is not None else cutoff_date
        max_target = max(target_months)

        # Build initial 12-month history ending at cutoff_date
        hist_df = stitched_weather[stitched_weather["date"] <= cutoff_date].tail(12).copy()
        if len(hist_df) < 12:
            raise IntegratedForecastError(
                f"Insufficient 12-month weather history ending at {cutoff_date.strftime('%Y-%m')}."
            )

        # Index all observed rows for fast lookup
        obs_map = {
            row["date"]: row
            for _, row in stitched_weather[stitched_weather["date"] <= obs_cutoff].iterrows()
        }
        latest_oni = float(hist_df["oni"].iloc[-1])
        latest_mei = float(hist_df["mei_v2"].iloc[-1])
        latest_roni = float(hist_df["roni"].iloc[-1]) if "roni" in hist_df.columns and not pd.isna(hist_df["roni"].iloc[-1]) else latest_oni
        latest_dmi = float(hist_df["dmi"].iloc[-1]) if "dmi" in hist_df.columns and not pd.isna(hist_df["dmi"].iloc[-1]) else 0.0

        # Step forward month-by-month from cutoff_date + 1 up to max_target
        rolling = hist_df[["date", "rainfall_mm", "max_temp_c", "min_temp_c", "oni", "mei_v2"]].copy()
        generated: Dict[pd.Timestamp, Dict[str, Any]] = {}
        cur = cutoff_date + pd.DateOffset(months=1)
        while cur <= max_target:
            if cur in obs_map:
                r = obs_map[cur]
                prov = "Live Observed (Open-Meteo)" if cur > pd.Timestamp("2025-12-01") else "Historical Observed (IMD)"
                rec = {
                    "date": cur.strftime("%Y-%m"),
                    "rainfall_mm": round(float(r["rainfall_mm"]), 2),
                    "max_temp_c": round(float(r["max_temp_c"]), 2),
                    "min_temp_c": round(float(r["min_temp_c"]), 2),
                    "oni": round(float(r["oni"]), 2) if not pd.isna(r["oni"]) else round(latest_oni, 2),
                    "roni": round(float(r["roni"]), 2) if "roni" in r and not pd.isna(r["roni"]) else round(latest_roni, 2),
                    "dmi": round(float(r["dmi"]), 2) if "dmi" in r and not pd.isna(r["dmi"]) else round(latest_dmi, 2),
                    "provenance": prov,
                }
                mei_use = float(r["mei_v2"]) if not pd.isna(r["mei_v2"]) else latest_mei
            else:
                pred = self.weather_mgr.core_service.predict_next_month(
                    history=rolling.tail(12),
                    target_year=cur.year,
                    target_month=cur.month,
                )["predictions"]
                rec = {
                    "date": cur.strftime("%Y-%m"),
                    "rainfall_mm": float(pred["rainfall_mm"]["value"]),
                    "max_temp_c": float(pred["max_temp_c"]["value"]),
                    "min_temp_c": float(pred["min_temp_c"]["value"]),
                    "oni": round(latest_oni, 2),
                    "roni": round(latest_roni, 2),
                    "dmi": round(latest_dmi, 2),
                    "provenance": "ML Predicted (Recursive Weather XGBoost)",
                }
                mei_use = latest_mei

            generated[cur] = rec
            rolling = pd.concat(
                [
                    rolling,
                    pd.DataFrame(
                        [
                            {
                                "date": cur,
                                "rainfall_mm": rec["rainfall_mm"],
                                "max_temp_c": rec["max_temp_c"],
                                "min_temp_c": rec["min_temp_c"],
                                "oni": rec["oni"],
                                "mei_v2": mei_use,
                            }
                        ]
                    ),
                ],
                ignore_index=True,
            )
            cur = cur + pd.DateOffset(months=1)

        # Also include any requested target_months <= cutoff_date from obs_map
        for tm in target_months:
            if tm not in generated and tm in obs_map:
                r = obs_map[tm]
                prov = "Live Observed (Open-Meteo)" if tm > pd.Timestamp("2025-12-01") else "Historical Observed (IMD)"
                generated[tm] = {
                    "date": tm.strftime("%Y-%m"),
                    "rainfall_mm": round(float(r["rainfall_mm"]), 2),
                    "max_temp_c": round(float(r["max_temp_c"]), 2),
                    "min_temp_c": round(float(r["min_temp_c"]), 2),
                    "oni": round(float(r["oni"]), 2) if not pd.isna(r["oni"]) else round(latest_oni, 2),
                    "roni": round(float(r["roni"]), 2) if "roni" in r and not pd.isna(r["roni"]) else round(latest_roni, 2),
                    "dmi": round(float(r["dmi"]), 2) if "dmi" in r and not pd.isna(r["dmi"]) else round(latest_dmi, 2),
                    "provenance": prov,
                }

        ordered_list = [generated[tm] for tm in target_months if tm in generated]
        return generated, ordered_list

    def _run_stage2_yield(
        self,
        yield_district: str,
        yield_crop: str,
        season: str,
        cycle_year: int,
        season_weather_list: List[Dict[str, Any]],
        prefer_observed_yield: bool,
    ) -> Dict[str, Any]:
        ydf = self.yield_svc.df
        sub = ydf[
            (ydf["district"] == yield_district)
            & (ydf["crop"] == yield_crop)
            & (ydf["season"] == season)
        ].sort_values("start_year")

        # Fallback to same crop + district across any season if exact season missing
        if sub.empty:
            sub = ydf[
                (ydf["district"] == yield_district) & (ydf["crop"] == yield_crop)
            ].sort_values("start_year")
        if sub.empty:
            sub = ydf[ydf["crop"] == yield_crop].sort_values("start_year")
        if sub.empty:
            raise IntegratedForecastError(f"No historical yield records found for crop '{yield_crop}'.")

        # Check if observed harvested yield exists for Forecast B
        exact_row = sub[sub["start_year"] == cycle_year]
        if prefer_observed_yield and not exact_row.empty and not pd.isna(exact_row.iloc[0]["yield_t_per_ha"]):
            obs_y = float(exact_row.iloc[0]["yield_t_per_ha"])
            return {
                "yield_t_per_ha": round(obs_y, 4),
                "yield_provenance": "Observed Harvested Yield (DES Record)",
                "hybrid_routing_used": "Observed Actual (No ML Substitution Needed)",
                "latest_historical_year_used": int(cycle_year),
                "seasonal_rain_mm": round(sum(w["rainfall_mm"] for w in season_weather_list), 2),
                "seasonal_tmax_c": round(float(np.mean([w["max_temp_c"] for w in season_weather_list])), 2),
                "seasonal_tmin_c": round(float(np.mean([w["min_temp_c"] for w in season_weather_list])), 2),
            }

        # Historical yield series strictly prior to cycle_year
        hist = sub[sub["start_year"] < cycle_year].sort_values("start_year")
        if hist.empty:
            hist = sub.sort_values("start_year")

        prev_y = float(hist["yield_t_per_ha"].iloc[-1])
        lag2_y = float(hist["yield_t_per_ha"].iloc[-2]) if len(hist) >= 2 else prev_y
        prev_area = float(hist["prev_year_area_ha"].dropna().iloc[-1]) if not hist["prev_year_area_ha"].dropna().empty else 1000.0
        hist_3yr = float(hist["yield_t_per_ha"].tail(3).mean())
        hist_all = float(hist["yield_t_per_ha"].mean())
        hist_std = float(hist["yield_t_per_ha"].std()) if len(hist) >= 2 else 0.0
        crop_mean = float(ydf[ydf["crop"] == yield_crop]["yield_t_per_ha"].mean())
        rel_yield = hist_all / max(crop_mean, 0.05)

        # Aggregate Stage 1 seasonal weather
        s_rain = float(sum(w["rainfall_mm"] for w in season_weather_list))
        s_tmax = float(np.mean([w["max_temp_c"] for w in season_weather_list]))
        s_tmin = float(np.mean([w["min_temp_c"] for w in season_weather_list]))
        s_tmean = 0.5 * (s_tmax + s_tmin)
        s_rdays = float(sum(estimate_monthly_rainy_days(w["rainfall_mm"]) for w in season_weather_list))
        clim = self._season_clim.get(season, {"rain_mean": s_rain, "rain_std": 100.0, "tmean_mean": s_tmean})

        row_dict = {
            "crop": yield_crop,
            "district": yield_district,
            "season": season,
            "prev_year_yield": prev_y,
            "lag2_yield": lag2_y,
            "prev_year_area_ha": prev_area,
            "yield_trend_1yr": prev_y - lag2_y,
            "hist_yield_mean_3yr": hist_3yr,
            "hist_yield_mean_all": hist_all,
            "hist_yield_std_all": hist_std,
            "crop_hist_mean_yield": crop_mean,
            "district_crop_rel_yield": rel_yield,
            "season_rain_mm": s_rain,
            "season_tmax_mean_c": s_tmax,
            "season_tmin_mean_c": s_tmin,
            "season_tmean_c": s_tmean,
            "season_rainy_days": s_rdays,
            "season_rain_anom_mm": s_rain - clim["rain_mean"],
            "season_rain_anom_z": (s_rain - clim["rain_mean"]) / clim["rain_std"],
            "season_temp_anom_c": s_tmean - clim["tmean_mean"],
        }
        row_df = pd.DataFrame([row_dict])

        route_choice = self.yield_svc.routing.get(yield_crop, "Common")
        if route_choice == "Crop_Specific" and yield_crop in self.yield_svc.cs_models:
            cb = self.yield_svc.cs_models[yield_crop]
            Xc = pd.get_dummies(row_df[CATEGORICAL_CROP], drop_first=False, dtype=float)
            X_in = pd.concat([row_df[YIELD_NUMERIC_FEATURES].copy(), Xc], axis=1)
            X_in.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_in.columns]
            X_in = X_in.reindex(columns=cb["features"], fill_value=0.0)
            pred_y = float(np.clip(cb["model"].predict(X_in)[0], 0.0, None))
            routing_label = f"Crop-Specific XGBoost (routed for {yield_crop})"
        else:
            Xn = row_df[YIELD_NUMERIC_FEATURES].copy()
            Xc = pd.get_dummies(row_df[CATEGORICAL_COMMON], drop_first=False, dtype=float)
            X_in = pd.concat([Xn, Xc], axis=1)
            X_in.columns = [str(c).replace("[", "_").replace("]", "_").replace("<", "_") for c in X_in.columns]
            X_in = X_in.reindex(columns=self.yield_svc.common_bundle["features"], fill_value=0.0)
            pred_y = float(np.clip(self.yield_svc.common_bundle["model"].predict(X_in)[0], 0.0, None))
            routing_label = "Common XGBoost (multi-crop model)"

        prov = (
            "ML Predicted Yield (Fallback — Post-Harvest Weather Updated)"
            if prefer_observed_yield
            else "ML Predicted Yield (Cultivation-Stage Forecast)"
        )
        return {
            "yield_t_per_ha": round(pred_y, 4),
            "yield_provenance": prov,
            "hybrid_routing_used": routing_label,
            "latest_historical_year_used": int(hist["start_year"].iloc[-1]),
            "seasonal_rain_mm": round(s_rain, 2),
            "seasonal_tmax_c": round(s_tmax, 2),
            "seasonal_tmin_c": round(s_tmin, 2),
        }

    def _run_stage3_recursive_price(
        self,
        commodity: str,
        apmc: str,
        origin_date: pd.Timestamp,
        stage2_yield_t_ha: float,
        weather_by_month: Dict[pd.Timestamp, Dict[str, Any]],
        arrivals_scenario: str,
    ) -> Dict[str, Any]:
        if arrivals_scenario not in ARRIVALS_SCENARIOS:
            raise IntegratedForecastError(f"Unsupported arrivals scenario '{arrivals_scenario}'.")
        scen_label, scen_mult = ARRIVALS_SCENARIOS[arrivals_scenario]

        pdf = self.price_svc.df
        series = pdf[(pdf["commodity"] == commodity) & (pdf["market_name"] == apmc)].sort_values("target_date")
        if series.empty:
            raise IntegratedForecastError(f"No AGMARKNET price series found for ({commodity}, {apmc}).")

        # Locate origin price at origin_date (or latest available before origin_date if exact month missing)
        origin_rows = series[series["origin_date"] == origin_date]
        if not origin_rows.empty:
            origin_row = origin_rows.iloc[0]
            actual_origin_date = origin_date
            origin_price = float(origin_row["price_t"])
            origin_spread = float(origin_row["price_spread_t"]) if not pd.isna(origin_row["price_spread_t"]) else float(self.price_svc.train_medians["price_spread_t"])
            primary_season = str(origin_row["primary_season"])
            base_state_yield = float(origin_row["state_yield_t_per_ha"]) if not pd.isna(origin_row["state_yield_t_per_ha"]) else stage2_yield_t_ha
            base_dist_yield = float(origin_row["district_yield_t_per_ha"]) if not pd.isna(origin_row["district_yield_t_per_ha"]) else stage2_yield_t_ha
            base_state_prod = float(origin_row["state_production_tonnes"]) if not pd.isna(origin_row["state_production_tonnes"]) else float(self.price_svc.train_medians["state_production_tonnes"])
        else:
            prior = series[series["target_date"] <= origin_date]
            if prior.empty:
                raise IntegratedForecastError(
                    f"No historical price available on or before {origin_date.strftime('%Y-%m')} for ({commodity}, {apmc})."
                )
            last_r = prior.iloc[-1]
            actual_origin_date = pd.Timestamp(last_r["target_date"])
            origin_price = float(last_r["target_modal_price_t1"])
            origin_spread = float(last_r["price_spread_t"]) if not pd.isna(last_r["price_spread_t"]) else float(self.price_svc.train_medians["price_spread_t"])
            primary_season = str(last_r["primary_season"])
            base_state_yield = float(last_r["state_yield_t_per_ha"]) if not pd.isna(last_r["state_yield_t_per_ha"]) else stage2_yield_t_ha
            base_dist_yield = float(last_r["district_yield_t_per_ha"]) if not pd.isna(last_r["district_yield_t_per_ha"]) else stage2_yield_t_ha
            base_state_prod = float(last_r["state_production_tonnes"]) if not pd.isna(last_r["state_production_tonnes"]) else float(self.price_svc.train_medians["state_production_tonnes"])

        # Scale state yield & production proportionally with Stage 2 district yield
        ratio = stage2_yield_t_ha / max(base_dist_yield, 0.05)
        injected_state_yield = base_state_yield * np.clip(ratio, 0.5, 1.5)
        injected_state_prod = base_state_prod * np.clip(ratio, 0.5, 1.5)

        # Build 12-month historical price buffer up to origin_date
        pre = series[series["target_date"] <= origin_date].sort_values("target_date")
        price_hist = [float(x) for x in pre["target_modal_price_t1"].dropna().values[-12:]]
        if not price_hist:
            price_hist = [origin_price]
        elif abs(price_hist[-1] - origin_price) > 0.01:
            price_hist.append(origin_price)

        # Lookup actuals for post-hoc chart verification (never fed into model!)
        actuals_lookup = {
            r["target_date"].strftime("%Y-%m"): round(float(r["target_modal_price_t1"]), 2)
            for _, r in series.iterrows()
            if not pd.isna(r["target_modal_price_t1"])
        }

        arr_hist: List[float] = []
        steps: List[Dict[str, Any]] = []
        for h in range(1, 7):
            step_origin = origin_date + pd.DateOffset(months=h - 1)
            step_target = origin_date + pd.DateOffset(months=h)
            target_ym = step_target.strftime("%Y-%m")

            cur_p = price_hist[-1]
            lag1_p = price_hist[-2] if len(price_hist) >= 2 else cur_p
            lag2_p = price_hist[-3] if len(price_hist) >= 3 else cur_p
            lag3_p = price_hist[-4] if len(price_hist) >= 4 else cur_p
            lag6_p = price_hist[-7] if len(price_hist) >= 7 else cur_p
            lag12_p = price_hist[-13] if len(price_hist) >= 13 else cur_p

            # Scenario-based arrivals (never future actual arrivals!)
            base_arr = self._arrivals_cam.get(
                (commodity, apmc, step_origin.month),
                self._arrivals_cm.get((commodity, step_origin.month), float(self.price_svc.train_medians["arrivals_t"])),
            )
            scen_arr = float(base_arr) * scen_mult
            arr_hist.append(scen_arr)
            arr_lag1 = arr_hist[-2] if len(arr_hist) >= 2 else scen_arr
            arr_roll3 = float(np.mean(arr_hist[-3:]))

            # Weather for step_origin (and lags)
            w_cur = weather_by_month.get(step_origin) or list(weather_by_month.values())[-1]
            w_l1 = weather_by_month.get(step_origin - pd.DateOffset(months=1), w_cur)
            w_l2 = weather_by_month.get(step_origin - pd.DateOffset(months=2), w_l1)

            rain_t = float(w_cur["rainfall_mm"])
            rain_l1 = float(w_l1["rainfall_mm"])
            rain_l2 = float(w_l2["rainfall_mm"])
            tmax_t = float(w_cur["max_temp_c"])
            tmin_t = float(w_cur["min_temp_c"])
            oni_t = float(w_cur["oni"])
            roni_t = float(w_cur.get("roni", oni_t))
            dmi_t = float(w_cur.get("dmi", 0.0))
            oni_l1 = float(w_l1["oni"])
            dmi_l1 = float(w_l1.get("dmi", dmi_t))

            row_dict = {
                "market_name": apmc,
                "commodity": commodity,
                "primary_season": primary_season,
                "target_ag_season": target_ag_season_for_month(step_target.month),
                "enso_phase": enso_phase_from_oni(oni_t),
                "price_t": cur_p,
                "price_lag1": lag1_p,
                "price_lag2": lag2_p,
                "price_lag3": lag3_p,
                "price_lag6": lag6_p,
                "price_lag12": lag12_p,
                "price_roll_mean_3m": float(np.mean(price_hist[-3:])),
                "price_roll_std_3m": float(np.std(price_hist[-3:], ddof=1)) if len(price_hist) >= 2 else 0.0,
                "price_roll_mean_6m": float(np.mean(price_hist[-6:])),
                "price_roll_mean_12m": float(np.mean(price_hist[-12:])),
                "price_pct_change_1m": (cur_p - lag1_p) / max(lag1_p, 1.0),
                "price_spread_t": origin_spread,
                "arrivals_t": scen_arr,
                "arrivals_lag1": arr_lag1,
                "arrivals_roll_mean_3m": arr_roll3,
                "target_month": step_target.month,
                "month_sin": float(np.sin(2.0 * np.pi * step_target.month / 12.0)),
                "month_cos": float(np.cos(2.0 * np.pi * step_target.month / 12.0)),
                "imd_rain_total_mm": rain_t,
                "imd_rain_lag1": rain_l1,
                "imd_rain_lag2": rain_l2,
                "imd_rain_3m_sum": rain_t + rain_l1 + rain_l2,
                "imd_tmax_mean_c": tmax_t,
                "imd_tmin_mean_c": tmin_t,
                "imd_tmean_c": 0.5 * (tmax_t + tmin_t),
                "imd_diurnal_range_c": tmax_t - tmin_t,
                "imd_rainy_days": estimate_monthly_rainy_days(rain_t),
                "oni": oni_t,
                "roni": roni_t,
                "dmi": dmi_t,
                "enso_intensity": abs(oni_t),
                "oni_lag1": oni_l1,
                "dmi_lag1": dmi_l1,
                "state_yield_t_per_ha": injected_state_yield,
                "district_yield_t_per_ha": stage2_yield_t_ha,
                "state_production_tonnes": injected_state_prod,
            }

            X_in = self.price_svc._transform_row(pd.DataFrame([row_dict]))
            pred_delta = float(self.price_svc.model.predict(X_in)[0])
            pred_price = max(0.0, cur_p + pred_delta)

            steps.append(
                {
                    "horizon_step": h,
                    "target_month": target_ym,
                    "predicted_modal_price_rs_q": round(pred_price, 2),
                    "step_price_change_rs_q": round(pred_delta, 2),
                    "cumulative_change_from_origin_rs_q": round(pred_price - origin_price, 2),
                    "persistence_baseline_rs_q": round(origin_price, 2),
                    "actual_modal_price_rs_q": actuals_lookup.get(target_ym),
                    "scenario_arrivals_tonnes": round(scen_arr, 2),
                    "weather_provenance": w_cur["provenance"],
                }
            )
            price_hist.append(pred_price)

        return {
            "origin_month": actual_origin_date.strftime("%Y-%m"),
            "forecast_start_month": (origin_date + pd.DateOffset(months=1)).strftime("%Y-%m"),
            "forecast_end_month": (origin_date + pd.DateOffset(months=6)).strftime("%Y-%m"),
            "origin_modal_price_rs_q": round(origin_price, 2),
            "arrivals_scenario_label": scen_label,
            "monthly_forecasts": steps,
        }

    def _build_single_outlook(
        self,
        mode: str,
        commodity: str,
        apmc: str,
        season: str,
        cycle_year: int,
        arrivals_scenario: str,
    ) -> Dict[str, Any]:
        if commodity not in PRICE_TO_YIELD_CROP:
            raise IntegratedForecastError(
                f"Commodity '{commodity}' is not supported in the integrated 3-stage pipeline. "
                f"Supported: {', '.join(sorted(PRICE_TO_YIELD_CROP.keys()))}."
            )
        if season not in SEASON_CONFIG:
            raise IntegratedForecastError(f"Unsupported season '{season}'. Choose Kharif, Rabi, or Summer.")
        if apmc not in self._apmc_to_price_district:
            raise IntegratedForecastError(f"APMC '{apmc}' is not in the supported Karnataka APMC catalog.")

        scfg = SEASON_CONFIG[season]
        yield_crop = PRICE_TO_YIELD_CROP[commodity]
        price_district = self._apmc_to_price_district[apmc]
        yield_district = normalize_district_for_yield(price_district)

        stitched_weather, freshness = self.live_client.get_stitched_monthly_weather()

        # Construct growing-season timestamps for cycle_year
        growing_dates = [
            pd.Timestamp(
                year=cycle_year + (1 if (season == "Rabi" and m <= 2) else 0),
                month=m,
                day=1,
            )
            for m in scfg["growing_months"]
        ]

        if mode == "cultivation":
            origin_date = pd.Timestamp(year=cycle_year, month=scfg["cultivation_month"], day=1)
            weather_cutoff = origin_date - pd.DateOffset(months=1)
            price_targets = [origin_date + pd.DateOffset(months=h) for h in range(0, 6)]
            all_needed = sorted(set(growing_dates + price_targets + [origin_date - pd.DateOffset(months=1), origin_date - pd.DateOffset(months=2)]))
            weather_map, _ = self._forecast_weather_window(
                stitched_weather=stitched_weather,
                cutoff_date=weather_cutoff,
                target_months=all_needed,
                allow_observed_up_to=weather_cutoff,
            )
            season_weather_list = [weather_map[d] for d in growing_dates]
            stage2 = self._run_stage2_yield(
                yield_district=yield_district,
                yield_crop=yield_crop,
                season=season,
                cycle_year=cycle_year,
                season_weather_list=season_weather_list,
                prefer_observed_yield=False,
            )
            stage3 = self._run_stage3_recursive_price(
                commodity=commodity,
                apmc=apmc,
                origin_date=origin_date,
                stage2_yield_t_ha=stage2["yield_t_per_ha"],
                weather_by_month=weather_map,
                arrivals_scenario=arrivals_scenario,
            )
            mode_title = "Forecast A — Cultivation-Stage 6-Month Price Outlook"
            uncertainty_note = (
                "Early cultivation-stage outlook with higher uncertainty: growing-season weather is "
                "recursively predicted by Weather XGBoost, yield is predicted by Hybrid XGBoost, and "
                "six consecutive wholesale prices are recursively forecast by Phase 1 Random Forest "
                "(empirical test MAE rises from ₹173.52/q at h=+1m to ₹535.24/q at h=+6m)."
            )
        elif mode == "post_harvest":
            harv_year = cycle_year + scfg["harvest_year_offset"]
            origin_date = pd.Timestamp(year=harv_year, month=scfg["harvest_month"], day=1)
            weather_cutoff = origin_date
            price_targets = [origin_date + pd.DateOffset(months=h) for h in range(0, 6)]
            all_needed = sorted(set(growing_dates + price_targets + [origin_date - pd.DateOffset(months=1), origin_date - pd.DateOffset(months=2)]))
            weather_map, _ = self._forecast_weather_window(
                stitched_weather=stitched_weather,
                cutoff_date=weather_cutoff,
                target_months=all_needed,
                allow_observed_up_to=weather_cutoff,
            )
            season_weather_list = [weather_map[d] for d in growing_dates]
            stage2 = self._run_stage2_yield(
                yield_district=yield_district,
                yield_crop=yield_crop,
                season=season,
                cycle_year=cycle_year,
                season_weather_list=season_weather_list,
                prefer_observed_yield=True,
            )
            stage3 = self._run_stage3_recursive_price(
                commodity=commodity,
                apmc=apmc,
                origin_date=origin_date,
                stage2_yield_t_ha=stage2["yield_t_per_ha"],
                weather_by_month=weather_map,
                arrivals_scenario=arrivals_scenario,
            )
            mode_title = "Forecast B — Post-Harvest 6-Month Market Outlook"
            uncertainty_note = (
                "Updated post-harvest outlook anchored to observed growing-season weather and latest "
                "harvest-month wholesale modal price. Six consecutive months are recursively forecast "
                "by Phase 1 Random Forest with scenario-based arrivals; uncertainty widens across h=+2..+6."
            )
        else:
            raise IntegratedForecastError(f"Unknown mode: {mode}")

        return {
            "mode": mode,
            "mode_title": mode_title,
            "commodity": commodity,
            "yield_crop": yield_crop,
            "apmc": apmc,
            "district": price_district,
            "yield_district": yield_district,
            "season": season,
            "cycle_year": cycle_year,
            "stage1_weather": {
                "growing_season_months": season_weather_list,
                "seasonal_rain_mm": stage2["seasonal_rain_mm"],
                "seasonal_tmax_c": stage2["seasonal_tmax_c"],
                "seasonal_tmin_c": stage2["seasonal_tmin_c"],
            },
            "stage2_yield": {
                "yield_t_per_ha": stage2["yield_t_per_ha"],
                "unit": "tonnes/hectare",
                "provenance": stage2["yield_provenance"],
                "hybrid_routing_used": stage2["hybrid_routing_used"],
                "latest_historical_year_used": stage2["latest_historical_year_used"],
            },
            "stage3_price": {
                **stage3,
                "unit": "₹/quintal",
                "model_name": "Phase 1 Random Forest (Recursive 6-Month Delta-Target)",
            },
            "live_data_status": freshness,
            "assumptions": [
                f"Arrivals: {stage3['arrivals_scenario_label']} (no future actual arrivals used).",
                f"Yield input to Price model: {stage2['yield_provenance']}.",
                "NOAA ENSO/IOD indices persist at latest observed values beyond publication cutoff.",
            ],
            "uncertainty_note": uncertainty_note,
        }

    def forecast_cultivation(
        self, commodity: str, apmc: str, season: str, cycle_year: int, arrivals_scenario: str = "seasonal_normal"
    ) -> Dict[str, Any]:
        return self._build_single_outlook("cultivation", commodity, apmc, season, cycle_year, arrivals_scenario)

    def forecast_post_harvest(
        self, commodity: str, apmc: str, season: str, cycle_year: int, arrivals_scenario: str = "seasonal_normal"
    ) -> Dict[str, Any]:
        return self._build_single_outlook("post_harvest", commodity, apmc, season, cycle_year, arrivals_scenario)

    def compare_dual_horizon(
        self, commodity: str, apmc: str, season: str, cycle_year: int, arrivals_scenario: str = "seasonal_normal"
    ) -> Dict[str, Any]:
        fa = self.forecast_cultivation(commodity, apmc, season, cycle_year, arrivals_scenario)
        fb = self.forecast_post_harvest(commodity, apmc, season, cycle_year, arrivals_scenario)

        # Build unified comparative timeline (historical + Forecast A + Forecast B)
        pdf = self.price_svc.df
        series = pdf[(pdf["commodity"] == commodity) & (pdf["market_name"] == apmc)].sort_values("target_date")
        start_hist = pd.Timestamp(fa["stage3_price"]["origin_month"] + "-01") - pd.DateOffset(months=6)
        end_window = pd.Timestamp(fb["stage3_price"]["forecast_end_month"] + "-01")
        hist_slice = series[(series["target_date"] >= start_hist) & (series["target_date"] <= end_window)]

        timeline_map: Dict[str, Dict[str, Any]] = {}
        for _, r in hist_slice.iterrows():
            ym = r["target_date"].strftime("%Y-%m")
            timeline_map[ym] = {
                "month": ym,
                "observed_price_rs_q": round(float(r["target_modal_price_t1"]), 2),
                "forecast_a_price_rs_q": None,
                "forecast_b_price_rs_q": None,
            }

        for s in fa["stage3_price"]["monthly_forecasts"]:
            ym = s["target_month"]
            entry = timeline_map.setdefault(
                ym,
                {"month": ym, "observed_price_rs_q": s["actual_modal_price_rs_q"], "forecast_a_price_rs_q": None, "forecast_b_price_rs_q": None},
            )
            entry["forecast_a_price_rs_q"] = s["predicted_modal_price_rs_q"]

        for s in fb["stage3_price"]["monthly_forecasts"]:
            ym = s["target_month"]
            entry = timeline_map.setdefault(
                ym,
                {"month": ym, "observed_price_rs_q": s["actual_modal_price_rs_q"], "forecast_a_price_rs_q": None, "forecast_b_price_rs_q": None},
            )
            entry["forecast_b_price_rs_q"] = s["predicted_modal_price_rs_q"]

        comparative_timeline = [timeline_map[k] for k in sorted(timeline_map.keys())]
        return {
            "forecast_a": fa,
            "forecast_b": fb,
            "comparative_timeline": comparative_timeline,
        }
