import { Loader2, Play } from "lucide-react";
import { strike } from "../../services/strike";

export default function LaunchButton({ onClick, loading, disabled, label = "Launch demo" }: { onClick: () => void; loading: boolean; disabled: boolean; label?: string }) {
  return (
    <button
      type="button"
      onClick={() => { strike(); onClick(); }}
      disabled={disabled || loading}
      aria-busy={loading}
      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-purple px-4 py-2.5 text-sm font-semibold text-ground transition hover:bg-purple/90 disabled:cursor-not-allowed disabled:opacity-50"
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <Play className="h-4 w-4" aria-hidden />}
      {loading ? "Launching…" : label}
    </button>
  );
}
