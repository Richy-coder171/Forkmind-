import type { LucideIcon } from "lucide-react";

export function StatTile({ label, value, icon: Icon }: { label: string; value: number | string; icon: LucideIcon }) {
  return (
    <div className="rounded border border-line bg-panel p-4">
      <div className="mb-4 flex items-center justify-between">
        <span className="text-sm text-slate-400">{label}</span>
        <Icon size={18} className="text-sky" />
      </div>
      <div className="text-3xl font-semibold tracking-normal text-white">{value}</div>
    </div>
  );
}

