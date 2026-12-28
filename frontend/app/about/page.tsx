export default function AboutPage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2">
        <h1 className="text-2xl font-bold text-slate-900 sm:text-3xl">
          Methodology &amp; System Architecture
        </h1>
        <p className="max-w-3xl text-sm text-slate-600">
          Academic documentation of ArgiCast AI — an AIML Engineering Lab project focused on
          Karnataka agricultural forecasting through three independently trained,
          chronologically evaluated machine-learning modules.
        </p>
      </div>

      {/* Architecture B */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-3">
        <h2 className="text-lg font-bold text-agri-900">
          1. System Architecture (Architecture B — Independent Parallel Modules)
        </h2>
        <p className="text-sm leading-relaxed text-slate-600">
          Each team member independently cleaned their datasets, engineered leakage-free
          features, evaluated multiple candidate algorithms chronologically, and serialized
          their selected model artifacts. All three models are served independently via a
          FastAPI backend (<code>/api/weather/predict</code>, <code>/api/yield/predict</code>,{" "}
          <code>/api/price/predict</code>) and rendered in this Next.js + Tailwind dashboard.
          Model outputs are <strong>never</strong> chained serially, preventing error
          propagation across domains.
        </p>
      </section>

      {/* Consolidated Test Performance Table */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
        <h2 className="text-lg font-bold text-agri-900">
          2. Held-Out Test Performance Summary
        </h2>
        <p className="text-xs text-slate-500">
          All figures below are historical held-out test-set evaluations. R² measures variance
          explained relative to a constant mean predictor and is not a percentage accuracy.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-700">
                <th className="px-3 py-2.5 font-semibold">Module / Target</th>
                <th className="px-3 py-2.5 font-semibold">Selected ML Model</th>
                <th className="px-3 py-2.5 font-semibold">Test MAE</th>
                <th className="px-3 py-2.5 font-semibold">Test RMSE</th>
                <th className="px-3 py-2.5 font-semibold">Test R²</th>
                <th className="px-3 py-2.5 font-semibold">Baseline Comparison</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-slate-700">
              <tr>
                <td className="px-3 py-2.5 font-medium">Weather — Rainfall</td>
                <td className="px-3 py-2.5">XGBoost</td>
                <td className="px-3 py-2.5">37.80 mm/mo</td>
                <td className="px-3 py-2.5">55.54 mm/mo</td>
                <td className="px-3 py-2.5">0.700</td>
                <td className="px-3 py-2.5 text-xs">Climatology Test RMSE: 52.35 mm/mo</td>
              </tr>
              <tr>
                <td className="px-3 py-2.5 font-medium">Weather — Max Temp</td>
                <td className="px-3 py-2.5">XGBoost</td>
                <td className="px-3 py-2.5">0.62 °C</td>
                <td className="px-3 py-2.5">0.88 °C</td>
                <td className="px-3 py-2.5">0.873</td>
                <td className="px-3 py-2.5 text-xs">Persistence Test RMSE: 1.82 °C</td>
              </tr>
              <tr>
                <td className="px-3 py-2.5 font-medium">Weather — Min Temp</td>
                <td className="px-3 py-2.5">XGBoost</td>
                <td className="px-3 py-2.5">0.50 °C</td>
                <td className="px-3 py-2.5">0.69 °C</td>
                <td className="px-3 py-2.5">0.891</td>
                <td className="px-3 py-2.5 text-xs">Climatology Test RMSE: 0.83 °C</td>
              </tr>
              <tr>
                <td className="px-3 py-2.5 font-medium">Crop Yield (Track A)</td>
                <td className="px-3 py-2.5">Hybrid XGBoost</td>
                <td className="px-3 py-2.5">0.8585 t/ha</td>
                <td className="px-3 py-2.5">2.4322 t/ha</td>
                <td className="px-3 py-2.5">0.9636</td>
                <td className="px-3 py-2.5 text-xs">Persistence Test MAE: 0.7808 t/ha</td>
              </tr>
              <tr>
                <td className="px-3 py-2.5 font-medium">Wholesale Price</td>
                <td className="px-3 py-2.5">Phase 1 Random Forest</td>
                <td className="px-3 py-2.5">₹239.87/q</td>
                <td className="px-3 py-2.5">₹387.99/q</td>
                <td className="px-3 py-2.5">0.9635</td>
                <td className="px-3 py-2.5 text-xs">Persistence: MAE ₹236.74, RMSE ₹390.83</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* Dataset Sources & Limitations */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-2">
          <h2 className="text-base font-bold text-slate-900">3. Data Sources</h2>
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-600">
            <li>
              <strong>IMD Gridded Weather (1990–2025):</strong> 0.25° daily rainfall &amp; 1.0°
              daily max/min temperature, strictly masked to the Karnataka state polygon.
            </li>
            <li>
              <strong>NOAA PSL Climate Indices:</strong> Monthly ONI, MEI.v2, RONI, and DMI
              (IOD).
            </li>
            <li>
              <strong>Karnataka Agricultural Yield Records (1997–98 to 2022–23):</strong> 31
              districts, 58 crops, 4 agricultural seasons.
            </li>
            <li>
              <strong>AGMARKNET Wholesale Markets (2021–2026):</strong> 7 commodities across
              Karnataka APMCs (wholesale modal prices &amp; arrivals).
            </li>
          </ul>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-2">
          <h2 className="text-base font-bold text-slate-900">4. Limitations &amp; Transparency</h2>
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-slate-600">
            <li>
              State-wide weather aggregation smooths sub-regional differences between Coastal,
              Malnad, and Interior Karnataka.
            </li>
            <li>
              Strong historical continuity makes Persistence a competitive baseline for both
              annual Crop Yield and monthly Wholesale Prices.
            </li>
            <li>
              Additional comparative experiments (Kharif Maize Ridge/RF/XGBoost + soil ablation;
              SARIMAX &amp; Phase 2 ExtraTrees for Price) are preserved in project documentation.
            </li>
            <li>
              No causal inference or econometric policy claims are made from these ML forecasts.
            </li>
          </ul>
        </div>
      </section>
    </div>
  );
}
