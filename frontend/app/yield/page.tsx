"use client";

import { useEffect, useMemo, useState } from "react";
import { AlertCircle, GitBranch, Loader2, Sprout } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchMetadata, predictYield } from "@/lib/api";
import type { YieldMetadata, YieldPredictResponse } from "@/types/api";

export default function YieldPage() {
  const [meta, setMeta] = useState<YieldMetadata | null>(null);
  const [district, setDistrict] = useState("");
  const [crop, setCrop] = useState("");
  const [season, setSeason] = useState("");
  const [year, setYear] = useState<number>(2022);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<YieldPredictResponse | null>(null);

  useEffect(() => {
    fetchMetadata()
      .then((m) => {
        if (m.yield) {
          setMeta(m.yield);
          const defaultDist = m.yield.districts.includes("Mysore")
            ? "Mysore"
            : m.yield.districts.includes("Mysuru")
            ? "Mysuru"
            : m.yield.districts[0];
          setDistrict(defaultDist);
        }
      })
      .catch((e) => setError(`Could not load metadata: ${e.message}`));
  }, []);

  const availableCrops = useMemo(() => {
    if (!meta || !district || !meta.combinations[district]) return [];
    return Object.keys(meta.combinations[district]).sort();
  }, [meta, district]);

  useEffect(() => {
    if (availableCrops.length > 0 && !availableCrops.includes(crop)) {
      setCrop(availableCrops.includes("Ragi") ? "Ragi" : availableCrops[0]);
    }
  }, [availableCrops, crop]);

  const availableSeasons = useMemo(() => {
    if (!meta || !district || !crop || !meta.combinations[district]?.[crop]) return [];
    return Object.keys(meta.combinations[district][crop]).sort();
  }, [meta, district, crop]);

  useEffect(() => {
    if (availableSeasons.length > 0 && !availableSeasons.includes(season)) {
      setSeason(availableSeasons.includes("Kharif") ? "Kharif" : availableSeasons[0]);
    }
  }, [availableSeasons, season]);

  const availableYears = useMemo(() => {
    if (!meta || !district || !crop || !season) return [];
    return (meta.combinations[district]?.[crop]?.[season] || []).slice().reverse();
  }, [meta, district, crop, season]);

  useEffect(() => {
    if (availableYears.length > 0 && !availableYears.includes(year)) {
      setYear(availableYears[0]);
    }
  }, [availableYears, year]);

  async function handlePredict(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await predictYield({
        district,
        crop,
        season,
        target_year: year,
      });
      setResult(res);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Prediction failed.");
    } finally {
      setLoading(false);
    }
  }

  const chartData = useMemo(() => {
    if (!result) return [];
    return result.history_context.map((h) => ({
      year: h.agricultural_year,
      "Observed Yield (t/ha)": h.actual_yield_t_per_ha,
      "Predicted Yield (t/ha)":
        h.start_year === result.target_year ? result.predicted_yield_t_per_ha : null,
    }));
  }, [result]);

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800 ring-1 ring-emerald-200">
          <Sprout className="h-3.5 w-3.5" />
          Module 2 • Anuranjan • Track A Hybrid XGBoost
        </span>
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Karnataka Crop Yield Prediction
        </h1>
        <p className="text-sm text-slate-600">
          District-, crop-, and season-level yield forecasting (tonnes/hectare) across 31 Karnataka districts and 58 crops using validation-routed Common + Crop-Specific XGBoost models.
        </p>
      </div>

      {/* Form Card */}
      <form
        onSubmit={handlePredict}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5 lg:items-end">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              District
            </label>
            <select
              value={district}
              onChange={(e) => setDistrict(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
            >
              {(meta?.districts || []).map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Crop
            </label>
            <select
              value={crop}
              onChange={(e) => setCrop(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
            >
              {availableCrops.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Season
            </label>
            <select
              value={season}
              onChange={(e) => setSeason(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
            >
              {availableSeasons.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Agricultural Year
            </label>
            <select
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
            >
              {availableYears.map((y) => (
                <option key={y} value={y}>
                  {y}–{String(y + 1).slice(-2)}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={loading || !district || !crop || !season}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-agri-800 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-agri-700 disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Predicting...
              </>
            ) : (
              "Predict Yield"
            )}
          </button>
        </div>

        <p className="mt-3 text-xs text-slate-500">
          Dropdowns dynamically filter to verified historical district–crop–season–year records from the backend dataset (1997–98 to 2022–23).
        </p>
      </form>

      {error && (
        <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!result && !error && !loading && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 p-10 text-center text-sm text-slate-500">
          Select a Karnataka district, crop, season, and agricultural year above, then click{" "}
          <strong>Predict Yield</strong> to run the Hybrid XGBoost router.
        </div>
      )}

      {result && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Primary Prediction Card */}
            <div className="rounded-2xl border border-emerald-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Predicted Crop Yield
              </span>
              <div className="mt-3 flex items-baseline gap-2">
                <span className="text-4xl font-bold text-agri-900">
                  {result.predicted_yield_t_per_ha}
                </span>
                <span className="text-sm font-semibold text-slate-500">{result.unit}</span>
              </div>
              <div className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-agri-50 px-3 py-1 text-xs font-semibold text-agri-800 ring-1 ring-agri-200">
                <GitBranch className="h-3.5 w-3.5" />
                {result.hybrid_routing_used}
              </div>
              <div className="mt-4 space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-600">
                <div>
                  <strong>Selection:</strong> {result.crop} • {result.district} ({result.season},{" "}
                  {result.agricultural_year})
                </div>
              </div>
            </div>

            {/* Baseline & Actual Comparison */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Baseline &amp; Observed Comparison
              </span>
              <div className="mt-4 space-y-2.5 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-500">Persistence (prev-year yield)</span>
                  <span className="font-semibold text-slate-800">
                    {result.persistence_baseline_t_per_ha !== null
                      ? `${result.persistence_baseline_t_per_ha} t/ha`
                      : "N/A"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Historical Mean Yield</span>
                  <span className="font-semibold text-slate-800">
                    {result.historical_mean_baseline_t_per_ha !== null
                      ? `${result.historical_mean_baseline_t_per_ha} t/ha`
                      : "N/A"}
                  </span>
                </div>
                {result.actual_yield_t_per_ha !== null && (
                  <div className="flex justify-between rounded-lg bg-emerald-50 px-3 py-2">
                    <span className="font-medium text-emerald-800">Observed Actual Yield</span>
                    <span className="font-bold text-emerald-900">
                      {result.actual_yield_t_per_ha} t/ha
                    </span>
                  </div>
                )}
              </div>
            </div>

            {/* Held-Out Test Metrics */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Held-Out Test Metrics (2020–22, 4,984 rows)
              </span>
              <div className="mt-4 space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">Hybrid XGBoost MAE / RMSE</span>
                  <span className="font-semibold text-slate-900">
                    {result.test_metrics_summary.mae} / {result.test_metrics_summary.rmse} t/ha
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Hybrid XGBoost R²</span>
                  <span className="font-semibold text-slate-900">
                    {result.test_metrics_summary.r2}
                  </span>
                </div>
                <div className="flex justify-between border-t border-slate-100 pt-2">
                  <span className="text-slate-500">Persistence MAE / RMSE</span>
                  <span className="font-semibold text-slate-700">
                    {result.test_metrics_summary.persistence_test_mae} /{" "}
                    {result.test_metrics_summary.persistence_test_rmse} t/ha
                  </span>
                </div>
                <p className="pt-1 text-[11px] text-slate-500">
                  Persistence achieved slightly stronger aggregate test metrics due to strong year-to-year yield continuity.
                </p>
              </div>
            </div>
          </div>

          {/* Historical Yield Trend Chart */}
          {chartData.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900">
                Historical Yield Series — {result.crop} in {result.district} ({result.season})
              </h3>
              <div className="mt-4 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="year" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="Observed Yield (t/ha)"
                      stroke="#166534"
                      strokeWidth={2}
                      dot={{ r: 3.5 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="Predicted Yield (t/ha)"
                      stroke="#d97706"
                      strokeWidth={0}
                      dot={{ r: 7, fill: "#d97706" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-600">
            <strong className="text-slate-800">Notes:</strong> {result.notes}
          </div>
        </div>
      )}
    </div>
  );
}
