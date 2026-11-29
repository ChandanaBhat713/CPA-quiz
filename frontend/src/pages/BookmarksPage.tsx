import { motion } from "framer-motion";
import { BookMarked, Search, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { ErrorState, EmptyState, LoadingState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import { deleteBookmark, fetchBookmarks, type Bookmark } from "../utils/api";
import { notify } from "../utils/toast";

export default function BookmarksPage() {
  const [items, setItems] = useState<Bookmark[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (search: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchBookmarks(search);
      setItems(result.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bookmarks could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => void load(query), 250);
    return () => window.clearTimeout(timer);
  }, [load, query]);

  const remove = async (id: number) => {
    try {
      await deleteBookmark(id);
      setItems((current) => current.filter((item) => item.id !== id));
      notify("Bookmark removed", "success");
    } catch (err) {
      notify(err instanceof Error ? err.message : "Bookmark could not be removed.", "error");
    }
  };

  if (loading) return <LoadingState message="Loading bookmarks…" />;
  if (error) return <ErrorState message={error} onRetry={() => void load(query)} />;
  if (!items.length) {
    return (
      <EmptyState
        title="No bookmarks found"
        message={query ? "Try a different search term." : "Bookmark questions during a quiz to revisit them here."}
      />
    );
  }

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-sm text-emerald-300">Saved concepts</p>
            <h2 className="mt-2 text-2xl font-semibold">Your bookmarked study points</h2>
          </div>
          <div className="flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-300">
            <Search size={14} />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="bg-transparent outline-none"
              placeholder="Search bookmarks"
            />
          </div>
        </div>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        {items.map((item) => (
          <motion.article
            key={item.id}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="rounded-[28px] border border-white/10 bg-slate-900/70 p-6 shadow-xl shadow-black/20"
          >
            <div className="flex items-start gap-3">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-emerald-500/15">
                <BookMarked className="text-emerald-300" />
              </div>
              <div>
                <p className="text-sm text-slate-400">Saved question</p>
                <h3 className="mt-2 text-lg font-semibold text-white">
                  {item.question.question_text}
                </h3>
              </div>
            </div>
            <div className="mt-6 flex justify-end">
              <Button
                onClick={() => void remove(item.id)}
                className="border-white/10 bg-white/5 text-slate-200"
              >
                <Trash2 size={14} className="mr-2" /> Remove
              </Button>
            </div>
          </motion.article>
        ))}
      </div>
    </div>
  );
}
