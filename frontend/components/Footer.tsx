export default function Footer() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-3 px-4 py-6 text-xs text-slate-500 sm:flex-row sm:items-center sm:px-6 lg:px-8">
        <div>
          <span className="font-semibold text-agri-800">ArgiCast AI</span> — AIML Engineering Lab Project (Karnataka, India)
        </div>
        <div>
          Architecture B: Weather (XGBoost), Crop Yield (Hybrid XGBoost), and Wholesale Price (Phase 1 Random Forest) operate independently.
        </div>
      </div>
    </footer>
  );
}
