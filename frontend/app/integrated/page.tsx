"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  CloudRain,
  IndianRupee,
  Layers,
  Loader2,
  Radio,
  Sprout,
} from "lucide-react";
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
import { fetchIntegratedCompare, fetchIntegratedMetadata } from "@/lib/api";
import type {
  DualHorizonCompareResponse,
  IntegratedMetadata,
  SingleOutlookResponse,
} from "@/types/api";

function OutlookPanel({
  data,
  accent,
}: {
  data: SingleOutlookResponse;
  accent: "amber" | "emerald";
}) {
  const borderCls = accent === "amber" ? "border-amber-200" : "border-emerald-200";
  const badgeCls =
    accent === "amber"
      ? "bg-amber-50 text-amber-800 ring-amber-200"
      : "bg-emerald-50 text-emerald-800 ring-emerald-200";

  return (
    <div className={`rounded-2xl border ${borderCls} bg-white p-6 shadow-sm space-y-5`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <span
            className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${badgeCls}`}
          >
            {data.mode === "cultivation" ? "Forecast A • Early Outlook" : "Forecast B • Post-Harvest"}
          </span>
          <h2 className="mt-1.5 text-lg font-bold text-slate-900">{data.mode_title}</h2>
          <p className="text-xs text-slate-500">
            Origin: <strong>{data.stage3_price.origin_month}</strong> (₹
            {data.stage3_price.origin_modal_price_rs_q.toLocaleString("en-IN")}/q) &rarr;
            6-Month Window:{" "}
            <strong>
              {data.stage3_price.forecast_start_month} to {data.stage3_price.forecast_end_month}
            </strong>
          </p>
        </div>
      </div>

      {/* Stage 1 & Stage 2 Summary Strip */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div className="rounded-xl bg-sky-50/70 p-3.5 ring-1 ring-sky-200/70">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-sky-900">
            <CloudRain className="h-3.5 w-3.5" />
            Stage 1: Growing-Season Weather ({data.season})
          </div>
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-700">
            <span>
              Rain: <strong>{data.stage1_weather.seasonal_rain_mm} mm</strong>
            </span>
            <span>
              Tmax: <strong>{data.stage1_weather.seasonal_tmax_c} °C</strong>
            </span>
            <span>
              Tmin: <strong>{data.stage1_weather.seasonal_tmin_c} °C</strong>
            </span>
          </div>
          <div className="mt-1.5 text-[11px] text-sky-800">
            {data.stage1_weather.growing_season_months[0]?.provenance}
          </div>
        </div>

        <div className="rounded-xl bg-emerald-50/70 p-3.5 ring-1 ring-emerald-200/70">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-900">
            <Sprout className="h-3.5 w-3.5" />
            Stage 2: Harvest Yield ({data.yield_crop}, {data.yield_district})
          </div>
          <div className="mt-1.5 text-lg font-bold text-agri-900">
            {data.stage2_yield.yield_t_per_ha}{" "}
            <span className="text-xs font-medium text-slate-600">t/ha</span>
          </div>
          <div className="mt-0.5 text-[11px] text-emerald-800">
            {data.stage2_yield.provenance} • {data.stage2_yield.hybrid_routing_used}
          </div>
        </div>
      </div>

      {/* Stage 3 Six-Month Price Table */}
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-xs">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
              <th className="px-2.5 py-2 font-semibold">Step</th>
              <th className="px-2.5 py-2 font-semibold">Month</th>
              <th className="px-2.5 py-2 font-semibold">Predicted (₹/q)</th>
              <th className="px-2.5 py-2 font-semibold">Δ from Origin</th>
              <th className="px-2.5 py-2 font-semibold">Persistence</th>
              <th className="px-2.5 py-2 font-semibold">Observed Actual</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.stage3_price.monthly_forecasts.map((s) => (
              <tr key={s.target_month} className="hover:bg-slate-50/70">
                <td className="px-2.5 py-2 font-medium text-slate-500">h+{s.horizon_step}</td>
                <td className="px-2.5 py-2 font-semibold text-slate-800">{s.target_month}</td>
                <td className="px-2.5 py-2 font-bold text-slate-900">
                  ₹{s.predicted_modal_price_rs_q.toLocaleString("en-IN")}
                </td>
                <td
                  className={`px-2.5 py-2 font-medium ${
                    s.cumulative_change_from_origin_rs_q >= 0
                      ? "text-emerald-700"
                      : "text-rose-700"
                  }`}
                >
                  {s.cumulative_change_from_origin_rs_q >= 0 ? "+" : ""}₹
                  {s.cumulative_change_from_origin_rs_q.toFixed(0)}
                </td>
                <td className="px-2.5 py-2 text-slate-600">
                  ₹{s.persistence_baseline_rs_q.toLocaleString("en-IN")}
                </td>
                <td className="px-2.5 py-2">
                  {s.actual_modal_price_rs_q !== null ? (
                    <span className="rounded bg-emerald-50 px-1.5 py-0.5 font-semibold text-emerald-900">
                      ₹{s.actual_modal_price_rs_q.toLocaleString("en-IN")}
                    </span>
                  ) : (
                    <span className="text-slate-400">Future / N/A</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Assumptions & Uncertainty */}
      <div className="rounded-xl bg-slate-50 p-3.5 text-[11px] leading-relaxed text-slate-600 space-y-1">
        <div className="font-semibold text-slate-800">Assumptions &amp; Uncertainty:</div>
        <ul className="list-disc pl-4 space-y-0.5">
          {data.assumptions.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
        <p className="pt-1 text-slate-500">{data.uncertainty_note}</p>
      </div>
    </div>
  );
}

export default function IntegratedPage() {
  const [meta, setMeta] = useState<IntegratedMetadata | null>(null);
  const [commodity, setCommodity] = useState("");
  const [apmc, setApmc] = useState("");
  const [season, setSeason] = useState("Kharif");
  const [cycleYear, setCycleYear] = useState<number>(2025);
  const [scenario, setScenario] = useState("seasonal_normal");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DualHorizonCompareResponse | null>(null);

  useEffect(() => {
    fetchIntegratedMetadata()
      .then((m) => {
        setMeta(m);
        const defComm = m.commodities.includes("Maize") ? "Maize" : m.commodities[0];
        setCommodity(defComm);
      })
      .catch((e) => setError(`Could not load integrated metadata: ${e.message}`));
  }, []);

  const availableApmcs = useMemo(() => {
    if (!meta || !commodity || !meta.combinations[commodity]) return [];
    return Object.keys(meta.combinations[commodity]).sort();
  }, [meta, commodity]);

  useEffect(() => {
    if (availableApmcs.length > 0 && !availableApmcs.includes(apmc)) {
      setApmc(
        availableApmcs.includes("Davangere APMC") ? "Davangere APMC" : availableApmcs[0]
      );
    }
  }, [availableApmcs, apmc]);

  const availableSeasons = useMemo(() => {
    if (!meta || !commodity || !apmc) return [];
    return Object.keys(meta.combinations[commodity]?.[apmc] || {});
  }, [meta, commodity, apmc]);

  useEffect(() => {
    if (availableSeasons.length > 0 && !availableSeasons.includes(season)) {
      setSeason(availableSeasons.includes("Kharif") ? "Kharif" : availableSeasons[0]);
    }
  }, [availableSeasons, season]);

  const availableYears = useMemo(() => {
    if (!meta || !commodity || !apmc || !season) return [];
    return (meta.combinations[commodity]?.[apmc]?.[season] || []).slice().reverse();
  }, [meta, commodity, apmc, season]);

  useEffect(() => {
    if (availableYears.length > 0 && !availableYears.includes(cycleYear)) {
      setCycleYear(availableYears[0]);
    }
  }, [availableYears, cycleYear]);

  async function handleRun(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await fetchIntegratedCompare({
        commodity,
        apmc,
        season,
        cycle_year: cycleYear,
        arrivals_scenario: scenario,
      });
      setResult(res);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Integrated forecast failed.");
    } finally {
      setLoading(false);
    }
  }

  const mappedDistrict = meta?.apmc_district_map?.[apmc];

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-2">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-agri-50 px-3 py-1 text-xs font-semibold text-agri-800 ring-1 ring-agri-200">
          <Layers className="h-3.5 w-3.5" />
          Option C • Integrated Dual-Horizon Pipeline (NOAA + Open-Meteo &rarr; Weather &rarr; Yield &rarr; 6m Price)
        </span>
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Integrated Dual-Horizon Price Outlook
        </h1>
        <p className="max-w-3xl text-sm text-slate-600">
          Generates both <strong>Forecast A (Cultivation-Stage 6-Month Outlook)</strong> and{" "}
          <strong>Forecast B (Post-Harvest 6-Month Market Outlook)</strong> across the 7 overlapping
          Karnataka commodities using live Open-Meteo weather, NOAA climate indices, and your
          existing trained Weather, Yield, and Price models (zero retraining).
        </p>
      </div>

      {/* Live API Freshness Strip */}
      {meta?.live_data_status && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs shadow-sm">
          <span className="inline-flex items-center gap-1.5 font-semibold text-agri-800">
            <Radio className="h-3.5 w-3.5 text-emerald-600" />
            Live Data Freshness:
          </span>
          <span className="rounded-full bg-sky-50 px-2.5 py-0.5 font-medium text-sky-800 ring-1 ring-sky-200">
            Open-Meteo: {meta.live_data_status.open_meteo_source} (through{" "}
            {meta.live_data_status.latest_weather_month})
          </span>
          <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 font-medium text-indigo-800 ring-1 ring-indigo-200">
            NOAA PSL: {meta.live_data_status.noaa.source} (ONI:{" "}
            {meta.live_data_status.noaa.latest_valid_month.oni || "cached"})
          </span>
        </div>
      )}

      {/* Pipeline Selector Form */}
      <form
        onSubmit={handleRun}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6 lg:items-end">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Commodity (7 Integrated)
            </label>
            <select
              value={commodity}
              onChange={(e) => setCommodity(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900"
            >
              {(meta?.commodities || []).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Karnataka APMC
            </label>
            <select
              value={apmc}
              onChange={(e) => setApmc(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900"
            >
              {availableApmcs.map((a) => (
                <option key={a} value={a}>
                  {a}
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
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900"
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
              Cultivation Year
            </label>
            <select
              value={cycleYear}
              onChange={(e) => setCycleYear(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900"
            >
              {availableYears.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Arrivals Scenario
            </label>
            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900"
            >
              {Object.entries(meta?.arrivals_scenarios || {}).map(([k, lbl]) => (
                <option key={k} value={k}>
                  {lbl}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={loading || !commodity || !apmc}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-agri-800 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-agri-700 disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Running...
              </>
            ) : (
              <>
                Run Dual Outlook
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </div>

        {mappedDistrict && (
          <p className="text-xs text-slate-500">
            Canonical mapping: <strong>{commodity}</strong> &harr; Yield crop{" "}
            <strong>{meta?.crop_mapping[commodity]}</strong> • APMC <strong>{apmc}</strong> &rarr;{" "}
            District <strong>{mappedDistrict.price_district}</strong> (Yield key:{" "}
            <code>{mappedDistrict.yield_district}</code>).
          </p>
        )}
      </form>

      {error && (
        <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {!result && !error && !loading && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 p-10 text-center text-sm text-slate-500">
          Select one of the 7 integrated commodities, an APMC, season, cultivation year, and
          arrivals scenario above, then click <strong>Run Dual Outlook</strong> to compare Forecast
          A (Cultivation-Stage) vs. Forecast B (Post-Harvest).
        </div>
      )}

      {result && (
        <div className="space-y-8">
          {/* Comparative Dual-Horizon Chart */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-bold text-slate-900">
                  Comparative Six-Month Wholesale Price Trajectories — {result.forecast_a.commodity}{" "}
                  at {result.forecast_a.apmc} (₹/quintal)
                </h2>
                <p className="text-xs text-slate-500">
                  Compares Historical Observed Prices against Forecast A (Cultivation-Stage 6m) and
                  Forecast B (Post-Harvest 6m). Not a guaranteed future market price.
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5 text-[11px] font-medium">
                <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-700">
                  Observed Actual
                </span>
                <span className="rounded bg-amber-50 px-2 py-0.5 text-amber-800">
                  Forecast A (ML)
                </span>
                <span className="rounded bg-emerald-50 px-2 py-0.5 text-emerald-800">
                  Forecast B (ML)
                </span>
              </div>
            </div>

            <div className="mt-4 h-80">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.comparative_timeline}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey="observed_price_rs_q"
                    name="Observed Wholesale Price (₹/q)"
                    stroke="#334155"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                    connectNulls
                  />
                  <Line
                    type="monotone"
                    dataKey="forecast_a_price_rs_q"
                    name="Forecast A: Cultivation-Stage (₹/q)"
                    stroke="#d97706"
                    strokeWidth={2.5}
                    strokeDasharray="5 3"
                    dot={{ r: 4 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="forecast_b_price_rs_q"
                    name="Forecast B: Post-Harvest (₹/q)"
                    stroke="#166534"
                    strokeWidth={2.5}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Two Separated Forecast Mode Panels */}
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
            <OutlookPanel data={result.forecast_a} accent="amber" />
            <OutlookPanel data={result.forecast_b} accent="emerald" />
          </div>

          {/* Honest Recursive Uncertainty Footer */}
          <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs leading-relaxed text-amber-950">
            <div className="flex items-center gap-1.5 font-bold">
              <IndianRupee className="h-3.5 w-3.5" />
              Important Methodological Disclosure (Recursive 6-Month Forecasting)
            </div>
            <p className="mt-1">
              The deployed Phase 1 Random Forest was trained for one-month-ahead wholesale modal
              price change. In empirical held-out testing across 139 series, recursive MAE increases
              from <strong>₹173.52/q (h+1)</strong> to <strong>₹535.24/q (h+6)</strong>. Use both
              six-month outlooks as indicative scenario trajectories rather than guaranteed future
              prices. Original independent Architecture B evaluations remain preserved on the{" "}
              <code>/weather</code>, <code>/yield</code>, and <code>/price</code> pages.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
