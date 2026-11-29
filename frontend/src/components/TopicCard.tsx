import { ArrowRight, BarChart3 } from "lucide-react";
import { motion } from "framer-motion";
import { Button } from "./ui";

export default function TopicCard({
  topic,
  onContinue,
}: {
  topic: any;
  onContinue?: () => void;
}) {
  return (
    <motion.article
      whileHover={{ y: -4, scale: 1.01 }}
      className="rounded-3xl border border-white/10 bg-slate-900/70 p-6 shadow-xl shadow-black/20"
    >
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-500/15 text-2xl">
            {topic.icon}
          </div>
          <h3 className="mt-4 text-lg font-semibold text-white">
            {topic.title}
          </h3>
          <p className="mt-2 text-sm text-slate-400">{topic.difficulty}</p>
        </div>
        <div className="rounded-full border border-emerald-400/20 bg-emerald-500/10 px-3 py-1 text-sm text-emerald-300">
          {topic.accuracy}% accuracy
        </div>
      </div>

      <div className="mt-6 space-y-3 text-sm text-slate-300">
        <div className="flex items-center justify-between">
          <span>Solved</span>
          <span className="font-medium text-white">
            {topic.solved} / {topic.count}
          </span>
        </div>
        <div className="h-2 overflow-hidden rounded-full bg-slate-800">
          <div
            className="h-full rounded-full bg-emerald-500"
            style={{ width: `${topic.progress}%` }}
          />
        </div>
        <div className="flex items-center justify-between text-slate-400">
          <span>Last studied</span>
          <span>{topic.lastStudied}</span>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-3">
        <Button
          onClick={onContinue}
          className="bg-emerald-500 text-white hover:bg-emerald-400"
        >
          Continue <ArrowRight size={14} />
        </Button>
        <Button className="border-white/10 bg-white/5 text-slate-300">
          <BarChart3 size={14} className="mr-2" /> Analytics
        </Button>
      </div>
    </motion.article>
  );
}
