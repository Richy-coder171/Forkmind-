import type { LucideIcon } from "lucide-react";

export function EmptyState({ icon: Icon, title }: { icon: LucideIcon; title: string }) {
  return (
    <div className="grid min-h-48 place-items-center rounded border border-dashed border-line bg-white/[0.02] p-8 text-center">
      <div>
        <Icon className="mx-auto mb-3 text-slate-500" size={30} />
        <p className="text-sm text-slate-400">{title}</p>
      </div>
    </div>
  );
}

