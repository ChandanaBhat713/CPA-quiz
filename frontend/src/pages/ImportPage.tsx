import { motion } from "framer-motion";
import { AlertTriangle, CheckCircle2, FileText, History, UploadCloud } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { ErrorState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import {
  fetchImportHistory,
  fetchInvalidImportQuestions,
  importPdf,
  type ImportHistoryItem,
  type ImportResult,
  type InvalidImportItem,
} from "../utils/api";
import { notify } from "../utils/toast";

type ReviewItem = Pick<InvalidImportItem, "question_text" | "pdf_page" | "parse_error"> & {
  id?: number;
};

const progressMessages = [
  "Uploading and validating the PDF...",
  "Extracting questions and answer options...",
  "Checking explanations and answer keys...",
  "Saving questions to your question bank...",
];

export default function ImportPage() {
  const [file, setFile] = useState<File | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [progressMessage, setProgressMessage] = useState(progressMessages[0]);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const [history, setHistory] = useState<ImportHistoryItem[]>([]);
  const [reviewItems, setReviewItems] = useState<ReviewItem[]>([]);
  const [reviewingBatch, setReviewingBatch] = useState<number | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      setHistory((await fetchImportHistory()).items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Import history could not be loaded.");
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    if (!isImporting) return;
    let index = 0;
    setProgressMessage(progressMessages[0]);
    const timer = window.setInterval(() => {
      index = (index + 1) % progressMessages.length;
      setProgressMessage(progressMessages[index]);
    }, 1800);
    return () => window.clearInterval(timer);
  }, [isImporting]);

  const handleImport = async () => {
    if (!file) {
      setError("Choose a PDF file first.");
      return;
    }
    setIsImporting(true);
    setError(null);
    setResult(null);
    setReviewItems([]);
    try {
      const imported = await importPdf(file);
      setResult(imported);
      setReviewItems(imported.invalid_items);
      notify(imported.questions_imported + " questions imported", "success");
      setFile(null);
      await loadHistory();
    } catch (err) {
      const message = err instanceof Error ? err.message : "PDF import failed.";
      setError(message);
      notify(message, "error");
    } finally {
      setIsImporting(false);
    }
  };

  const reviewInvalid = async (batchId: number) => {
    setReviewingBatch(batchId);
    setError(null);
    try {
      setReviewItems((await fetchInvalidImportQuestions(batchId)).items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid questions could not be loaded.");
    } finally {
      setReviewingBatch(null);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div>
          <p className="text-sm text-emerald-300">Import workspace</p>
          <h2 className="mt-2 text-2xl font-semibold">Bring PDF questions into your learning flow</h2>
          <p className="mt-2 text-sm text-slate-400">Valid imported questions are approved automatically. Questions that need review are reported below.</p>
        </div>
      </Card>

      {error ? <ErrorState message={error} /> : null}
      {result ? (
        <Card className="border-emerald-500/20 bg-emerald-500/10 text-emerald-100">
          <div className="flex items-start gap-2">
            <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
            <div>
              <p>{result.questions_imported} questions imported; {result.approved_questions} approved and ready for quizzes.</p>
              {result.invalid_questions ? (
                <p className="mt-1 text-sm text-amber-200">{result.invalid_questions} question{result.invalid_questions === 1 ? "" : "s"} need review.</p>
              ) : null}
            </div>
          </div>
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
              <input type="file" accept="application/pdf,.pdf" className="hidden" disabled={isImporting} onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
            </label>
            <Button onClick={() => void handleImport()} disabled={!file || isImporting} className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200">
              {isImporting ? "Importing..." : "Start import"}
            </Button>
          </div>
          <p className="mt-4 text-sm text-slate-400">{file ? file.name : "No file selected"}</p>
          {isImporting ? (
            <div className="mt-6 text-left" aria-live="polite">
              <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                <div className="h-full w-1/2 animate-pulse rounded-full bg-emerald-500" />
              </div>
              <p className="mt-2 text-xs text-emerald-300">{progressMessage}</p>
            </div>
          ) : null}
        </motion.div>

        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex items-center gap-3"><FileText className="text-emerald-300" /><div><p className="font-semibold text-white">Import settings</p><p className="text-sm text-slate-400">Questions are added to your general question bank.</p></div></div>
          <div className="mt-6 rounded-2xl border border-white/10 bg-slate-800/70 p-4 text-sm text-slate-300">Use the practice categories to work through attempted, unattempted, incorrect, or unattempted and incorrect questions.</div>
          <p className="mt-6 text-sm text-slate-400">Teachers and administrators can import PDFs. Students can use the approved question bank for practice.</p>
        </Card>
      </div>

      {reviewItems.length ? (
        <Card className="border-amber-400/20 bg-amber-500/10 text-slate-100">
          <div className="flex items-center gap-2 text-amber-200"><AlertTriangle size={18} /><h3 className="font-semibold">Questions needing review</h3></div>
          <div className="mt-4 space-y-3">
            {reviewItems.map((item, index) => (
              <div key={item.id ?? index} className="rounded-2xl border border-amber-400/20 bg-slate-900/50 p-4">
                <p className="text-sm text-white">{item.question_text}</p>
                <p className="mt-2 text-xs text-amber-200">{item.parse_error || "Review this extracted question before use."}{item.pdf_page ? " Page " + item.pdf_page + "." : ""}</p>
              </div>
            ))}
          </div>
        </Card>
      ) : null}

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-2 text-sky-300"><History size={18} /><h3 className="font-semibold">Import history</h3></div>
        {!history.length ? <p className="mt-4 text-sm text-slate-500">No imports have been recorded yet.</p> : (
          <div className="mt-4 divide-y divide-white/10">
            {history.map((item) => (
              <div key={item.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="font-medium text-white">{item.filename}</p>
                  <p className="mt-1 text-xs text-slate-500">{item.topic} · {new Date(item.created_at).toLocaleString()}</p>
                  <p className="mt-1 text-xs text-slate-400">{item.approved_questions} approved · {item.invalid_questions} needing review</p>
                </div>
                {item.invalid_questions ? (
                  <Button disabled={reviewingBatch === item.id} onClick={() => void reviewInvalid(item.id)} className="border-amber-400/30 bg-amber-500/10 text-amber-200">
                    {reviewingBatch === item.id ? "Loading..." : "Review invalid"}
                  </Button>
                ) : null}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
