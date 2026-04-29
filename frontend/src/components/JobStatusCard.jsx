export default function JobStatusCard({ status, progress, currentStep, resultUrl, srtUrl, error }) {
  const statusColor =
    status === "completed" ? "text-emerald-400" : status === "failed" ? "text-rose-400" : "text-amber-300";

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <h2 className="text-xl font-semibold text-white">Job Status</h2>
      <p className={`mt-2 text-sm capitalize ${statusColor}`}>{status || "idle"}</p>
      <p className="mt-1 text-sm text-slate-400">{currentStep || "No active job."}</p>

      <div className="mt-4 h-2 w-full rounded bg-slate-800">
        <div className="h-2 rounded bg-indigo-500 transition-all" style={{ width: `${progress ?? 0}%` }} />
      </div>
      <p className="mt-2 text-xs text-slate-400">{progress ?? 0}%</p>

      {error && <p className="mt-3 rounded bg-rose-950 p-2 text-sm text-rose-300">{error}</p>}

      {resultUrl && (
        <div className="mt-4 space-y-2">
          <a
            href={resultUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-block rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-500"
          >
            Download Dubbed Video
          </a>
          {srtUrl && (
            <div>
              <a href={srtUrl} target="_blank" rel="noreferrer" className="text-sm text-indigo-300 underline">
                Download Subtitle (SRT)
              </a>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
