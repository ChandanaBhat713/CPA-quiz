import { motion } from "framer-motion";

export default function MetricCard({
  label,
  value,
  detail,
  accent,
}: {
  label: string;
  value: string;
  detail: string;
  accent?: string;
}) {
  return (
    <motion.div
      whileHover={{ y: -4, scale: 1.01 }}
      className="rounded-2xl border border-white/10 bg-slate-900/70 p-5 shadow-2xl shadow-black/20"
    >
      <p className="text-sm text-slate-400">{label}</p>
      <div className="mt-3 flex items-end justify-between">
        <p className="text-3xl font-semibold text-white">{value}</p>
        <div className={`h-3 w-3 rounded-full ${accent ?? "bg-emerald-400"}`} />
      </div>
      <p className="mt-3 text-sm text-slate-400">{detail}</p>
    </motion.div>
  );
}
