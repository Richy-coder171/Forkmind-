const tone: Record<string, string> = {
  approved: "border-mint/40 bg-mint/10 text-mint",
  active: "border-sky/40 bg-sky/10 text-sky",
  proposed: "border-amber/40 bg-amber/10 text-amber",
  open: "border-coral/40 bg-coral/10 text-coral",
  superseded: "border-slate-500/40 bg-slate-500/10 text-slate-300",
  forgotten: "border-slate-600/40 bg-slate-600/10 text-slate-400",
  rejected: "border-coral/40 bg-coral/10 text-coral"
};

export function StatusBadge({ value }: { value: string }) {
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 text-xs font-medium ${tone[value] ?? tone.active}`}>
      {value.replaceAll("_", " ")}
    </span>
  );
}

