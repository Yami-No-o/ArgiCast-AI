"use client";

import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  IndianRupee,
  Loader2,
  TrendingDown,
  TrendingUp,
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
import { fetchMetadata, predictPrice } from "@/lib/api";
import type { PriceMetadata, PricePredictResponse } from "@/types/api";

export default function PricePage() {
  const [meta, setMeta] = useState<PriceMetadata | null>(null);
  const [commodity, setCommodity] = useState("");
  const [apmc, setApmc] = useState("");
  const [targetYm, setTargetYm] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<PricePredictResponse | null>(null);

  useEffect(() => {
    fetchMetadata()
      .then((m) => {
        if (m.price) {
          setMeta(m.price);
          const defaultComm = m.price.commodities.includes("Maize")
            ? "Maize"
            : m.price.commodities[0];
          setCommodity(defaultComm);
        }
      })
      .catch((e) => setError(`Could not load metadata: ${e.message}`));
  }, []);

  const availableApmcs = useMemo(() => {
    if (!meta || !commodity || !meta.combinations[commodity]) return [];
    return Object.keys(meta.combinations[commodity]).sort();
  }, [meta, commodity]);

  useEffect(() => {
    if (availableApmcs.length > 0 && !availableApmcs.includes(apmc)) {
      setApmc(
        availableApmcs.includes("Davangere APMC")
          ? "Davangere APMC"
          : availableApmcs[0]
      );
    }
  }, [availableApmcs, apmc]);

  const availableDates = useMemo(() => {
    if (!meta || !commodity || !apmc) return [];
    return (meta.combinations[commodity]?.[apmc] || []).slice().reverse();
  }, [meta, commodity, apmc]);

  useEffect(() => {
    if (availableDates.length > 0 && !availableDates.includes(targetYm)) {
      setTargetYm(availableDates[0]);
    }
  }, [availableDates, targetYm]);

  async function handlePredict(e: React.FormEvent) {
    e.preventDefault();
    if (!targetYm) return;
    const [y, m] = targetYm.split("-").map(Number);
    setLoading(true);
    setError(null);
    try {
      const res = await predictPrice({
        apmc,
        commodity,
        target_year: y,
        target_month: m,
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
      date: h.date,
      "Observed Modal Price (₹/q)": h.modal_price_rs_q,
      "Predicted Modal Price (₹/q)":
        h.date === result.forecast_target ? result.predicted_modal_price_rs_q : null,
    }));
  }, [result]);

  return (
    <div className="space-y-8">
      <div className="space-y-1">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800 ring-1 ring-amber-200">
          <IndianRupee className="h-3.5 w-3.5" />
          Module 3 • Chethan • Phase 1 Random Forest (Delta-Target)
        </span>
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Karnataka Wholesale Modal Price Prediction
        </h1>
        <p className="text-sm text-slate-600">
          One-month-ahead AGMARKNET wholesale modal-price forecast (not retail price) in ₹/quintal, predicting monthly price change ΔP(t+1) and reconstructing P(t) + ΔP(t+1).
        </p>
      </div>

      {/* Form Card */}
      <form
        onSubmit={handlePredict}
        className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600">
              Commodity
            </label>
            <select
              value={commodity}
              onChange={(e) => setCommodity(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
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
              Karnataka APMC Market
            </label>
            <select
              value={apmc}
              onChange={(e) => setApmc(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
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
              Target Month &amp; Year
            </label>
            <select
              value={targetYm}
              onChange={(e) => setTargetYm(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm font-medium text-slate-900 focus:border-agri-600 focus:outline-none"
            >
              {availableDates.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={loading || !commodity || !apmc || !targetYm}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-agri-800 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-agri-700 disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Forecasting...
              </>
            ) : (
              "Predict Wholesale Price"
            )}
          </button>
        </div>

        <p className="mt-3 text-xs text-slate-500">
          Dropdowns show verified AGMARKNET commodity–APMC–month series with complete Phase 1 features (52 features including price lags, arrivals, IMD weather, ENSO/IOD, and smoothed market target encoding).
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
          Choose a commodity, Karnataka APMC, and target month above, then click{" "}
          <strong>Predict Wholesale Price</strong> to run the Phase 1 Random Forest model.
        </div>
      )}

      {result && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Primary Price Card */}
            <div className="rounded-2xl border border-amber-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Predicted Wholesale Modal Price
              </span>
              <div className="mt-3 flex items-baseline gap-1.5">
                <span className="text-4xl font-bold text-slate-900">
                  ₹{result.predicted_modal_price_rs_q.toLocaleString("en-IN")}
                </span>
                <span className="text-sm font-semibold text-slate-500">/ quintal</span>
              </div>
              <div
                className={`mt-3 inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                  result.predicted_price_change_rs_q >= 0
                    ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200"
                    : "bg-rose-50 text-rose-800 ring-1 ring-rose-200"
                }`}
              >
                {result.predicted_price_change_rs_q >= 0 ? (
                  <TrendingUp className="h-3.5 w-3.5" />
                ) : (
                  <TrendingDown className="h-3.5 w-3.5" />
                )}
                Predicted ΔP: {result.predicted_price_change_rs_q >= 0 ? "+" : ""}
                ₹{result.predicted_price_change_rs_q.toFixed(2)}/q
              </div>
              <p className="mt-3 text-xs text-slate-500">
                {result.commodity} • {result.apmc} ({result.origin_month} &rarr;{" "}
                {result.forecast_target})
              </p>
            </div>

            {/* Baseline & Actual Comparison */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Persistence &amp; Actual Comparison
              </span>
              <div className="mt-4 space-y-2.5 text-sm">
                <div className="flex justify-between">
                  <span className="text-slate-500">Previous Observed P(t)</span>
                  <span className="font-semibold text-slate-800">
                    ₹{result.previous_modal_price_rs_q.toLocaleString("en-IN")}/q
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Persistence Baseline</span>
                  <span className="font-semibold text-slate-800">
                    ₹{result.persistence_baseline_rs_q.toLocaleString("en-IN")}/q
                  </span>
                </div>
                {result.actual_modal_price_rs_q !== null && (
                  <div className="flex justify-between rounded-lg bg-emerald-50 px-3 py-2">
                    <span className="font-medium text-emerald-800">Observed Actual</span>
                    <span className="font-bold text-emerald-900">
                      ₹{result.actual_modal_price_rs_q.toLocaleString("en-IN")}/q
                    </span>
                  </div>
                )}
              </div>
            </div>

            {/* Held-Out Test Metrics */}
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Held-Out Test Metrics (1,696 rows)
              </span>
              <div className="mt-4 space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-500">Phase 1 RF MAE / RMSE</span>
                  <span className="font-semibold text-slate-900">
                    ₹{result.test_metrics_summary.mae} / ₹{result.test_metrics_summary.rmse}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Phase 1 RF R²</span>
                  <span className="font-semibold text-slate-900">
                    {result.test_metrics_summary.r2}
                  </span>
                </div>
                <div className="flex justify-between border-t border-slate-100 pt-2">
                  <span className="text-slate-500">Persistence MAE / RMSE</span>
                  <span className="font-semibold text-slate-700">
                    ₹{result.test_metrics_summary.persistence_test_mae} / ₹
                    {result.test_metrics_summary.persistence_test_rmse}
                  </span>
                </div>
                <p className="pt-1 text-[11px] text-slate-500">
                  Phase 1 RF beats Persistence on RMSE &amp; R², while Persistence achieves lower MAE.
                </p>
              </div>
            </div>
          </div>

          {/* Historical Price Chart */}
          {chartData.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900">
                Monthly Wholesale Modal Price History — {result.commodity} at {result.apmc} (₹/quintal)
              </h3>
              <div className="mt-4 h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="Observed Modal Price (₹/q)"
                      stroke="#b45309"
                      strokeWidth={2}
                      dot={{ r: 3.5 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="Predicted Modal Price (₹/q)"
                      stroke="#166534"
                      strokeWidth={0}
                      dot={{ r: 7, fill: "#166534" }}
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
