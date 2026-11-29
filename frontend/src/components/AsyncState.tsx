import { Button, Card } from "./ui";

export function LoadingState({ message = "Loading…" }: { message?: string }) {
  return (
    <Card className="border-white/10 bg-slate-900/70 text-slate-300">
      <div className="flex items-center gap-3">
        <div className="h-4 w-4 animate-pulse rounded-full bg-emerald-400" />
        <p>{message}</p>
      </div>
    </Card>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message: string;
  onRetry?: () => void;
}) {
  return (
    <Card className="border-rose-500/20 bg-slate-900/70 text-slate-100">
      <p className="text-sm text-rose-300">Could not load this section</p>
      <p className="mt-2 text-sm text-slate-400">{message}</p>
      {onRetry ? (
        <Button
          onClick={onRetry}
          className="mt-4 border-rose-500/30 bg-rose-500/10 text-rose-200"
        >
          Try again
        </Button>
      ) : null}
    </Card>
  );
}

export function EmptyState({
  title,
  message,
}: {
  title: string;
  message: string;
}) {
  return (
    <Card className="border-white/10 bg-slate-900/70 text-slate-300">
      <h3 className="text-lg font-semibold text-white">{title}</h3>
      <p className="mt-2 text-sm text-slate-400">{message}</p>
    </Card>
  );
}
