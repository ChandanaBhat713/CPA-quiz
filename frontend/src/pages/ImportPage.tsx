import { motion } from "framer-motion";
import { CheckCircle2, FileText, UploadCloud } from "lucide-react";
import { useState } from "react";
import { ErrorState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import { importPdf } from "../utils/api";
import { notify } from "../utils/toast";

export default function ImportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ questions_imported: number; approved_questions: number; pending_questions: number; topic?: string } | null>(null);

  const handleImport = async () => {
    if (!file) {
      setError("Choose a PDF file first.");
      return;
    }
    setIsImporting(true);
    setError(null);
    setResult(null);
    try {
      const imported = await importPdf(file);
      setResult(imported);
      notify(`${imported.questions_imported} questions imported`, "success");
      setFile(null);
    } catch (err) {
      const message = err instanceof Error ? err.message : "PDF import failed.";
      setError(message);
      notify(message, "error");
    } finally {
      setIsImporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div>
          <p className="text-sm text-emerald-300">Import workspace</p>
          <h2 className="mt-2 text-2xl font-semibold">Bring PDF questions into your learning flow</h2>
          <p className="mt-2 text-sm text-slate-400">Valid imported questions are approved automatically and available for quizzes immediately.</p>
        </div>
      </Card>

      {error ? <ErrorState message={error} /> : null}
      {result ? (
        <Card className="border-emerald-500/20 bg-emerald-500/10 text-emerald-100">
          <div className="flex items-center gap-2"><CheckCircle2 size={18} /><span>{result.questions_imported} questions imported; {result.approved_questions} approved and ready for quizzes.</span></div>
        </Card>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.45fr]">
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="rounded-[32px] border border-dashed border-emerald-400/30 bg-slate-900/70 p-10 text-center shadow-xl shadow-black/20">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-emerald-500/15 text-emerald-300"><UploadCloud size={30} /></div>
          <h3 className="mt-6 text-2xl font-semibold text-white">Choose a PDF to parse</h3>
          <p className="mt-3 text-sm text-slate-400">The parser extracts questions, options, explanations, and highlighted answers where available.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <label className="inline-flex cursor-pointer items-center justify-center rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm font-medium text-slate-200">
              <UploadCloud size={14} className="mr-2" /> Choose file
              <input type="file" accept="application/pdf,.pdf" className="hidden" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
            </label>
            <Button onClick={() => void handleImport()} disabled={!file || isImporting} className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200">
              {isImporting ? "Importing…" : "Start import"}
            </Button>
          </div>
          <p className="mt-4 text-sm text-slate-400">{file ? file.name : "No file selected"}</p>
        </motion.div>

        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex items-center gap-3"><FileText className="text-emerald-300" /><div><p className="font-semibold text-white">Import settings</p><p className="text-sm text-slate-400">Questions are added to your general question bank.</p></div></div>
          <div className="mt-6 rounded-2xl border border-white/10 bg-slate-800/70 p-4 text-sm text-slate-300">Use the practice categories to work through attempted, unattempted, incorrect, or unattempted and incorrect questions.</div>
          <p className="mt-6 text-sm text-slate-400">Auto-approval is enabled, so valid new questions appear in quizzes as soon as import finishes.</p>
        </Card>
      </div>
    </div>
  );
}
