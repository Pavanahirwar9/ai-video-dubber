import { useEffect, useMemo, useState } from "react";
import { getResult, getStatus, uploadVideo } from "./api";
import UploadCard, { TARGET_LANGUAGES } from "./components/UploadCard";
import JobStatusCard from "./components/JobStatusCard";

export default function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [selectedLanguage, setSelectedLanguage] = useState(TARGET_LANGUAGES[0]);
  const [voiceName, setVoiceName] = useState(TARGET_LANGUAGES[0].defaultVoice);
  const [speakingRate, setSpeakingRate] = useState(1.0);
  const [pitch, setPitch] = useState(0.0);
  const [jobId, setJobId] = useState("");
  const [status, setStatus] = useState("idle");
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState("");
  const [resultUrl, setResultUrl] = useState("");
  const [srtUrl, setSrtUrl] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setVoiceName(selectedLanguage.defaultVoice);
  }, [selectedLanguage]);

  useEffect(() => {
    if (!jobId) return;
    const timer = setInterval(async () => {
      try {
        const job = await getStatus(jobId);
        setStatus(job.status);
        setProgress(job.progress);
        setCurrentStep(job.current_step ?? "");
        if (job.status === "failed") {
          setError(job.error ?? "Job failed.");
        }
        if (job.status === "completed") {
          const result = await getResult(jobId);
          setResultUrl(result.output_url ?? "");
          setSrtUrl(result.srt_url ?? "");
        }
      } catch (err) {
        setError(err?.response?.data?.detail ?? err.message ?? "Failed to fetch status.");
      }
    }, 2500);
    return () => clearInterval(timer);
  }, [jobId]);

  const previewUrl = useMemo(() => (selectedFile ? URL.createObjectURL(selectedFile) : ""), [selectedFile]);
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl]);

  async function handleUpload() {
    if (!selectedFile) return;
    try {
      setBusy(true);
      setError("");
      setStatus("uploading");
      setProgress(5);
      const form = new FormData();
      form.append("file", selectedFile);
      form.append("target_language", selectedLanguage.value);
      form.append("language_code", selectedLanguage.languageCode);
      form.append("voice_name", voiceName);
      form.append("speaking_rate", String(speakingRate));
      form.append("pitch", String(pitch));
      const data = await uploadVideo(form);
      setJobId(data.job_id);
      setStatus("processing");
      setCurrentStep("Job queued");
    } catch (err) {
      setStatus("failed");
      setError(err?.response?.data?.detail ?? err.message ?? "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 p-6 text-white">
      <div className="mx-auto max-w-6xl">
        <h1 className="text-3xl font-bold">AI Auto Dubbing Dashboard</h1>
        <p className="mt-2 text-slate-400">Upload, translate, and dub videos asynchronously with live progress tracking.</p>

        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <UploadCard
            selectedFile={selectedFile}
            setSelectedFile={setSelectedFile}
            selectedLanguage={selectedLanguage}
            setSelectedLanguage={setSelectedLanguage}
            voiceName={voiceName}
            setVoiceName={setVoiceName}
            speakingRate={speakingRate}
            setSpeakingRate={setSpeakingRate}
            pitch={pitch}
            setPitch={setPitch}
            onSubmit={handleUpload}
            busy={busy}
          />
          <JobStatusCard
            status={status}
            progress={progress}
            currentStep={currentStep}
            resultUrl={resultUrl}
            srtUrl={srtUrl}
            error={error}
          />
        </div>

        {previewUrl && (
          <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900 p-6">
            <h2 className="text-xl font-semibold">Source Preview</h2>
            <video controls className="mt-4 w-full rounded-lg border border-slate-800">
              <source src={previewUrl} type={selectedFile?.type || "video/mp4"} />
            </video>
          </div>
        )}
      </div>
    </main>
  );
}
