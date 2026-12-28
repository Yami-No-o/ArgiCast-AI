"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  CloudRain,
  Loader2,
  Thermometer,
  ThermometerSnowflake,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { fetchMetadata, predictWeather } from "@/lib/api";
import type { WeatherMetadata, WeatherPredictResponse } from "@/types/api";

const MONTHS = [
  { value: 1, label: "January" },
  { value: 2, label: "February" },
  { value: 3, label: "March" },
  { value: 4, label: "April" },
  { value: 5, label: "May" },
  { value: 6, label: "June" },
  { value: 7, label: "July" },
  { value: 8, label: "August" },
  { value: 9, label: "September" },
  { value: 10, label: "October" },
  { value: 11, label: "November" },
  { value: 12, label: "December" },
];

export default function WeatherPage() {
  const [meta, setMeta] = useState<WeatherMetadata | null>(null);
  const [year, setYear] = useState<number>(2026);
  const [month, setMonth] = useState<number>(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<WeatherPredictResponse | null>(null);

  useEffect(() => {
    fetchMetadata()
      .then((m) => {
        if (m.weather) {
          setMeta(m.weather);
          const [opY, opM] = m.weather.operational_forecast_date.split("-").map(Number);
          setYear(opY);
          setMonth(opM);
        }
      })
      .catch((e) => setError(`Could not load metadata: ${e.message}`));
  }, []);

  const availableMonths = useMemo(() => {
    if (!meta) return MONTHS;
    const [maxY, maxM] = meta.max_target_date.split("-").map(Number);
    if (year === maxY) return MONTHS.filter((m) => m.value <= maxM);
    return MONTHS;
  }, [meta, year]);

  useEffect(() => {
    if (!availableMonths.some((m) => m.value === month) && availableMonths.length > 0) {
      setMonth(availableMonths[availableMonths.length - 1].value);
    }
  }, [availableMonths, month]);

  async function handlePredict(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await predictWeather({ target_year: year, target_month: month });
      setResult(res);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Prediction failed.");
    } finally {
      setLoading(false);
    }
  }

  const rainChartData = useMemo(() => {
    if (!result) return [];
    const hist: Array<{ date: string; Observed: number | null; Predicted: number | null }> =
      result.history_context.map((h) => ({
        date: h.date,
        Observed: h.rainfall_mm,
        Predicted: null,
      }));
    hist.push({
      date: `${result.forecast_target} (Target)`,
      Observed: result.predictions.rainfall_mm.actual,
      Predicted: result.predictions.rainfall_mm.value,
    });
    return hist;
  }, [result]);

  const tempChartData = useMemo(() => {
    if (!result) return [];
    const hist: Array<{
      date: string;
      "Obs Max Temp": number | null;
      "Obs Min Temp": number | null;
      "Pred Max Temp": number | null;
      "Pred Min Temp": number | null;
    }> = result.history_context.map((h) => ({
      date: h.date,
      "Obs Max Temp": h.max_temp_c,
      "Obs Min Temp": h.min_temp_c,
      "Pred Max Temp": null,
      "Pred Min Temp": null,
    }));
    hist.push({
      date: `${result.forecast_target}`,
      "Obs Max Temp": result.predictions.max_temp_c.actual,
      "Obs Min Temp": result.predictions.min_temp_c.actual,
      "Pred Max Temp": result.predictions.max_temp_c.value,
      "Pred Min Temp": result.predictions.min_temp_c.value,
    });
    return hist;
  }, [result]);

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-800 ring-1 ring-sky-200">
          <CloudRain className="h-3.5 w-3.5" />
          Module 1 • Arya • XGBoost (3 Independent Models)
        </span>
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Karnataka Monthly Weather Prediction
        </h1>
        <p className="text-sm text-slate-600">
          One-month-ahead state-wide forecast using IMD Karnataka gridded weather (0.25° rainfall, 1° temperature) and lagged NOAA ENSO indices (ONI, MEI.v2).
        </p>
      </div>

      {/* Form Card */}
      <form
        onSubmit={handlePredict}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 sm:items-end">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Target Year
            </label>
            <select
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none focus:ring-2 focus:ring-agri-600/20"
            >
              {(meta?.supported_years ?? [2025, 2026])
                .slice()
                .reverse()
                .map((y) => (
                  <option key={y} value={y}>
                    {y} {y === 2026 ? "(Operational Forecast)" : ""}
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Target Month
            </label>
            <select
              value={month}
              onChange={(e) => setMonth(Number(e.target.value))}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none focus:ring-2 focus:ring-agri-600/20"
            >
              {availableMonths.map((m) => (
                <option key={m.value} value={m.value}>
                  {m.label}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-agri-800 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-agri-700 disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Forecasting...
              </>
            ) : (
              "Predict Weather"
            )}
          </button>
        </div>

        {meta && (
          <p className="mt-3 text-xs text-slate-500">
            Coverage: Historical backtesting from <strong>{meta.min_target_date}</strong> to{" "}
            <strong>{meta.latest_observed_date}</strong>; operational one-month-ahead forecast for{" "}
            <strong>{meta.operational_forecast_date}</strong>. The backend automatically retrieves the preceding 12 months of weather &amp; ENSO lags.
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
          Select a target year and month above and click <strong>Predict Weather</strong> to run the serialized XGBoost models.
        </div>
      )}

      {result && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-agri-50 px-4 py-3 text-xs font-medium text-agri-900 ring-1 ring-agri-200">
            <span>
              Forecast Target: <strong>{result.forecast_target}</strong> ({result.region})
            </span>
            <span className="rounded-full bg-white px-2.5 py-0.5 font-semibold text-agri-800 ring-1 ring-agri-200">
              {result.forecast_mode}
            </span>
          </div>

          {/* 3 Prominent Result Cards */}
          <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
            {[
              {
                key: "rainfall_mm" as const,
                title: "Predicted Monthly Rainfall",
                icon: CloudRain,
                color: "text-sky-700 bg-sky-50",
              },
              {
                key: "max_temp_c" as const,
                title: "Predicted Mean Max Temp",
                icon: Thermometer,
                color: "text-rose-700 bg-rose-50",
              },
              {
                key: "min_temp_c" as const,
                title: "Predicted Mean Min Temp",
                icon: ThermometerSnowflake,
                color: "text-emerald-700 bg-emerald-50",
              },
            ].map(({ key, title, icon: Icon, color }) => {
              const p = result.predictions[key];
              const m = result.test_metrics_summary[key];
              return (
                <div
                  key={key}
                  className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-500">{title}</span>
                    <div className={`rounded-lg p-2 ${color}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                  </div>
                  <div className="mt-3 flex items-baseline gap-1.5">
                    <span className="text-3xl font-bold text-slate-900">{p.value}</span>
                    <span className="text-sm font-medium text-slate-500">{p.units}</span>
                  </div>
                  <div className="mt-4 space-y-1.5 border-t border-slate-100 pt-3 text-xs">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Algorithm</span>
                      <span className="font-semibold text-slate-800">{p.model}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Persistence (prior month)</span>
                      <span className="font-medium text-slate-700">
                        {p.persistence_baseline} {p.units}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Monthly Climatology</span>
                      <span className="font-medium text-slate-700">
                        {p.climatology_baseline} {p.units}
                      </span>
                    </div>
                    {p.actual !== null && (
                      <div className="flex justify-between rounded bg-emerald-50 px-2 py-1">
                        <span className="font-medium text-emerald-800">Observed Actual</span>
                        <span className="font-bold text-emerald-900">
                          {p.actual} {p.units}
                        </span>
                      </div>
                    )}
                    {m && (
                      <div className="pt-1 text-[11px] text-slate-400">
                        Held-out Test: MAE {m.mae} • RMSE {m.rmse} • R² {m.r2}
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900">
                Preceding 12-Month Rainfall &amp; Target Forecast (mm/month)
              </h3>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={rainChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} angle={-25} textAnchor="end" height={50} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Observed" fill="#0284c7" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Predicted" fill="#166534" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900">
                Preceding 12-Month Temperature Trend &amp; Forecast (°C)
              </h3>
              <div className="mt-4 h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={tempChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} angle={-25} textAnchor="end" height={50} />
                    <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line type="monotone" dataKey="Obs Max Temp" stroke="#e11d48" strokeWidth={2} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="Obs Min Temp" stroke="#16a34a" strokeWidth={2} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="Pred Max Temp" stroke="#881337" strokeWidth={0} dot={{ r: 6, fill: "#881337" }} />
                    <Line type="monotone" dataKey="Pred Min Temp" stroke="#14532d" strokeWidth={0} dot={{ r: 6, fill: "#14532d" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs leading-relaxed text-slate-600">
            <strong className="text-slate-800">Interpretation &amp; Honesty Note:</strong>{" "}
            {result.notes} Note that on the 2020–2025 held-out test set, Monthly Climatology
            achieved slightly lower Rainfall RMSE (52.35 mm/month) than XGBoost (55.54 mm/month)
            due to extreme monsoon anomalies.
          </div>
        </div>
      )}
    </div>
  );
}
