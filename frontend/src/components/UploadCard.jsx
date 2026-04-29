import { UploadCloud } from "lucide-react";

const TARGET_LANGUAGES = [
  { label: "Spanish", value: "es", languageCode: "es-ES", defaultVoice: "es-ES-Wavenet-B" },
  { label: "French", value: "fr", languageCode: "fr-FR", defaultVoice: "fr-FR-Wavenet-C" },
  { label: "German", value: "de", languageCode: "de-DE", defaultVoice: "de-DE-Wavenet-D" },
  { label: "Hindi", value: "hi", languageCode: "hi-IN", defaultVoice: "hi-IN-Wavenet-A" },
  { label: "Japanese", value: "ja", languageCode: "ja-JP", defaultVoice: "ja-JP-Wavenet-B" },
];

export default function UploadCard({
  selectedFile,
  setSelectedFile,
  selectedLanguage,
  setSelectedLanguage,
  voiceName,
  setVoiceName,
  speakingRate,
  setSpeakingRate,
  pitch,
  setPitch,
  onSubmit,
  busy,
}) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-6">
      <h2 className="text-xl font-semibold text-white">Upload Video</h2>
      <p className="mt-1 text-sm text-slate-400">Drop a source video and select dubbing options.</p>

      <label className="mt-5 flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-slate-600 bg-slate-950 px-6 py-10 text-center text-slate-300">
        <UploadCloud className="h-8 w-8" />
        <span>{selectedFile ? selectedFile.name : "Click to choose or drag a video file"}</span>
        <input
          type="file"
          accept="video/*"
          className="hidden"
          onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}
        />
      </label>

      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <div>
          <label className="text-sm text-slate-300">Target Language</label>
          <select
            value={selectedLanguage.value}
            onChange={(e) =>
              setSelectedLanguage(TARGET_LANGUAGES.find((item) => item.value === e.target.value) ?? TARGET_LANGUAGES[0])
            }
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-white"
          >
            {TARGET_LANGUAGES.map((lang) => (
              <option key={lang.value} value={lang.value}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-sm text-slate-300">Voice Name</label>
          <input
            value={voiceName}
            onChange={(e) => setVoiceName(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-white"
          />
        </div>

        <div>
          <label className="text-sm text-slate-300">Speaking Rate ({speakingRate})</label>
          <input
            type="range"
            min="0.8"
            max="1.25"
            step="0.05"
            value={speakingRate}
            onChange={(e) => setSpeakingRate(Number(e.target.value))}
            className="mt-2 w-full"
          />
        </div>

        <div>
          <label className="text-sm text-slate-300">Pitch ({pitch})</label>
          <input
            type="range"
            min="-5"
            max="5"
            step="0.5"
            value={pitch}
            onChange={(e) => setPitch(Number(e.target.value))}
            className="mt-2 w-full"
          />
        </div>
      </div>

      <button
        onClick={onSubmit}
        disabled={!selectedFile || busy}
        className="mt-6 w-full rounded-xl bg-indigo-600 px-4 py-2 font-medium text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:bg-slate-700"
      >
        {busy ? "Submitting..." : "Start Dubbing"}
      </button>
    </div>
  );
}

export { TARGET_LANGUAGES };
