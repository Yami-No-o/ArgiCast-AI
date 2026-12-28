import Link from "next/link";
import {
  ArrowRight,
  CloudRain,
  GitFork,
  IndianRupee,
  ShieldCheck,
  Sprout,
} from "lucide-react";

const MODULES = [
  {
    title: "Weather Prediction",
    owner: "Arya",
    href: "/weather",
    icon: CloudRain,
    accent: "bg-sky-50 text-sky-700 ring-sky-200",
    algorithm: "XGBoost (3 Independent Models)",
    scope: "Karnataka state-wide • Monthly • 1-month-ahead (1991–2026)",
    metrics: [
      { label: "Rainfall Test MAE / RMSE / R²", value: "37.80 mm / 55.54 mm / 0.700" },
      { label: "Max Temp Test MAE / RMSE / R²", value: "0.62 °C / 0.88 °C / 0.873" },
      { label: "Min Temp Test MAE / RMSE / R²", value: "0.50 °C / 0.69 °C / 0.891" },
    ],
    baselineNote:
      "Beats Persistence across all targets and Climatology on Min Temp; Monthly Climatology slightly edges out XGBoost on Rainfall test RMSE (52.35 mm).",
  },
  {
    title: "Crop Yield Prediction",
    owner: "Anuranjan",
    href: "/yield",
    icon: Sprout,
    accent: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    algorithm: "Track A Hybrid XGBoost",
    scope: "31 Karnataka districts • 58 crops • 4 seasons (1997–2022)",
    metrics: [
      { label: "Held-Out Test MAE", value: "0.8585 tonnes/hectare" },
      { label: "Held-Out Test RMSE", value: "2.4322 tonnes/hectare" },
      { label: "Held-Out Test R²", value: "0.9636" },
    ],
    baselineNote:
      "Strongest ML model (routing 17 crops to crop-specific models, 23 to common); previous-year Persistence achieved slightly better aggregate test metrics (MAE 0.7808 t/ha).",
  },
  {
    title: "Wholesale Price Prediction",
    owner: "Chethan",
    href: "/price",
    icon: IndianRupee,
    accent: "bg-amber-50 text-amber-700 ring-amber-200",
    algorithm: "Phase 1 Random Forest (Delta-Target)",
    scope: "92 active Karnataka APMCs • 7 commodities • 1-month-ahead",
    metrics: [
      { label: "Held-Out Test MAE", value: "₹239.87 / quintal" },
      { label: "Held-Out Test RMSE", value: "₹387.99 / quintal" },
      { label: "Held-Out Test R²", value: "0.9635" },
    ],
    baselineNote:
      "Wholesale modal price forecast (not retail). Beats Persistence on Test RMSE (₹387.99 vs ₹390.83) and R², while Persistence achieves slightly lower MAE (₹236.74).",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-10">
      {/* Hero Banner */}
      <section className="rounded-2xl border border-emerald-900/10 bg-gradient-to-br from-agri-900 via-agri-800 to-emerald-800 p-8 text-white shadow-sm sm:p-10">
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-medium text-emerald-100 ring-1 ring-white/20">
            <ShieldCheck className="h-3.5 w-3.5" />
            Karnataka Agricultural Forecasting • AIML Engineering Lab
          </div>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            ArgiCast AI Decision-Support Dashboard
          </h1>
          <p className="text-sm leading-relaxed text-emerald-100/95 sm:text-base">
            An integrated agricultural forecasting platform for Karnataka combining three
            independently trained, chronologically evaluated machine-learning modules for{" "}
            <strong className="font-semibold text-white">Weather</strong>,{" "}
            <strong className="font-semibold text-white">Crop Yield</strong>, and{" "}
            <strong className="font-semibold text-white">Wholesale Modal Price</strong>.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              href="/integrated"
              className="inline-flex items-center gap-2 rounded-lg bg-white px-4 py-2.5 text-sm font-semibold text-agri-900 shadow-sm transition hover:bg-emerald-50"
            >
              Integrated Dual-Horizon Outlook (Option C)
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/weather"
              className="inline-flex items-center gap-2 rounded-lg bg-white/10 px-4 py-2.5 text-sm font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20"
            >
              Weather Module
            </Link>
            <Link
              href="/yield"
              className="inline-flex items-center gap-2 rounded-lg bg-white/10 px-4 py-2.5 text-sm font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20"
            >
              Crop Yield Module
            </Link>
            <Link
              href="/price"
              className="inline-flex items-center gap-2 rounded-lg bg-white/10 px-4 py-2.5 text-sm font-semibold text-white ring-1 ring-white/25 transition hover:bg-white/20"
            >
              Wholesale Price Module
            </Link>
          </div>
        </div>
      </section>

      {/* Three Independent Module Cards */}
      <section className="space-y-4">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
          <div>
            <h2 className="text-xl font-bold text-slate-900">
              Three Independent Forecasting Modules
            </h2>
            <p className="text-sm text-slate-600">
              All metrics shown are historical held-out test evaluations, not guaranteed accuracy for future predictions.
            </p>
          </div>
          <Link
            href="/about"
            className="text-sm font-semibold text-agri-700 hover:text-agri-900"
          >
            View full methodology &rarr;
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {MODULES.map((m) => {
            const Icon = m.icon;
            return (
              <div
                key={m.title}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-agri-200 hover:shadow-md"
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div
                      className={`inline-flex h-11 w-11 items-center justify-center rounded-xl ring-1 ${m.accent}`}
                    >
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
                      Owner: {m.owner}
                    </span>
                  </div>

                  <div>
                    <h3 className="text-lg font-bold text-slate-900">{m.title}</h3>
                    <p className="mt-0.5 text-xs font-semibold text-agri-700">
                      {m.algorithm}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">{m.scope}</p>
                  </div>

                  <div className="space-y-2 rounded-xl bg-slate-50 p-3.5 ring-1 ring-slate-200/70">
                    {m.metrics.map((metric) => (
                      <div
                        key={metric.label}
                        className="flex flex-col text-xs sm:flex-row sm:items-center sm:justify-between"
                      >
                        <span className="text-slate-500">{metric.label}</span>
                        <span className="font-semibold text-slate-900">{metric.value}</span>
                      </div>
                    ))}
                  </div>

                  <p className="text-xs leading-relaxed text-slate-600">
                    {m.baselineNote}
                  </p>
                </div>

                <Link
                  href={m.href}
                  className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-agri-800 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-agri-700"
                >
                  Open {m.title}
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            );
          })}
        </div>
      </section>

      {/* Architecture B & Scientific Integrity Note */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2 text-agri-800">
            <GitFork className="h-5 w-5" />
            <h3 className="text-base font-bold">
              Architecture B — Parallel Independent ML Modules
            </h3>
          </div>
          <p className="mt-2 text-sm leading-relaxed text-slate-600">
            ArgiCast AI operates three completely independent prediction services behind a
            unified FastAPI backend. Predictions from the Weather model are{" "}
            <strong className="font-semibold text-slate-800">not</strong> piped into the
            Crop Yield model, and Yield predictions are{" "}
            <strong className="font-semibold text-slate-800">not</strong> piped into the
            Price model. This avoids compounding prediction errors across modules and
            preserves each module&apos;s validated historical feature pipeline.
          </p>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="text-base font-bold text-slate-900">
            Historical Observations vs. Model Predictions
          </h3>
          <p className="mt-2 text-sm leading-relaxed text-slate-600">
            Each module retrieves real, pre-validated historical observations from IMD,
            DES/Agricultural records, NOAA ENSO indices, and AGMARKNET to construct exact
            training-time feature vectors. Where historical actuals exist, charts display
            observed values alongside ML predictions and persistence/climatology baselines
            for transparent evaluation. Outputs represent statistical forecasts — not
            causal relationships between weather, yield, and market prices.
          </p>
        </div>
      </section>
    </div>
  );
}
