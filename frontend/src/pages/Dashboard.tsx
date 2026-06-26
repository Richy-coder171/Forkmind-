import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrainCircuit, CheckCircle2, Database, GitPullRequestArrow, RotateCcw, ShieldOff } from "lucide-react";
import { api } from "../services/api";
import { SectionHeader } from "../components/SectionHeader";
import { StatTile } from "../components/StatTile";
import { StatusBadge } from "../components/StatusBadge";

export function Dashboard() {
  const queryClient = useQueryClient();
  const health = useQuery({ queryKey: ["health"], queryFn: api.health });
  const memories = useQuery({ queryKey: ["memories"], queryFn: () => api.memories() });
  const conflicts = useQuery({ queryKey: ["conflicts"], queryFn: api.conflicts });
  const seed = useMutation({
    mutationFn: api.seedDemo,
    onSuccess: () => queryClient.invalidateQueries()
  });
  const reset = useMutation({
    mutationFn: api.resetDemo,
    onSuccess: () => queryClient.invalidateQueries()
  });

  const all = memories.data ?? [];
  const openConflicts = (conflicts.data ?? []).filter((item) => item.status === "open").length;

  return (
    <div>
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <SectionHeader title="Governed AI Memory" eyebrow="Dashboard" />
        <div className="flex gap-2">
          <button className="btn-secondary" onClick={() => reset.mutate()} title="Reset demo state">
            <RotateCcw size={16} />
            Reset
          </button>
          <button className="btn-primary" onClick={() => seed.mutate()} title="Seed the VegasPay demo">
            <Database size={16} />
            Seed Demo
          </button>
        </div>
      </div>

      <div className="mb-6 grid gap-3 sm:grid-cols-2 xl:grid-cols-6">
        <StatTile label="Total memories" value={all.length} icon={BrainCircuit} />
        <StatTile label="Active" value={all.filter((m) => m.status === "active").length} icon={Database} />
        <StatTile label="Proposed" value={all.filter((m) => m.status === "proposed").length} icon={GitPullRequestArrow} />
        <StatTile label="Open conflicts" value={openConflicts} icon={GitPullRequestArrow} />
        <StatTile label="Approved" value={all.filter((m) => m.status === "approved").length} icon={CheckCircle2} />
        <StatTile label="Forgotten" value={all.filter((m) => m.status === "forgotten").length} icon={ShieldOff} />
      </div>

      <section className="mb-6 rounded border border-line bg-panel p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-lg font-semibold">Cognee connection</h3>
          <StatusBadge value={String(health.data?.cognee?.mode ?? "checking")} />
        </div>
        <div className="grid gap-3 text-sm text-slate-300 md:grid-cols-3">
          <div>
            <span className="text-slate-500">Installed</span>
            <p>{String(health.data?.cognee?.installed_version ?? "not installed")}</p>
          </div>
          <div>
            <span className="text-slate-500">Tested</span>
            <p>{String(health.data?.cognee?.tested_version ?? "1.2.1")}</p>
          </div>
          <div>
            <span className="text-slate-500">Database</span>
            <p className="truncate">{health.data?.database ?? "loading"}</p>
          </div>
        </div>
      </section>

      <section className="rounded border border-line bg-[#0f182a] p-5">
        <h3 className="mb-4 text-lg font-semibold">Lifecycle diagram</h3>
        <div className="grid gap-3 md:grid-cols-[1fr_auto_1fr_auto_1fr] md:items-center">
          <DiagramNode title="AI Agents" detail="Product, Engineering, Finance" tone="sky" />
          <Arrow />
          <DiagramNode title="ForkMind" detail="conflict inbox, approvals, audit" tone="amber" />
          <Arrow />
          <DiagramNode title="Cognee memory" detail="session and permanent graph-vector memory" tone="mint" />
        </div>
      </section>
    </div>
  );
}

function DiagramNode({ title, detail, tone }: { title: string; detail: string; tone: "sky" | "amber" | "mint" }) {
  const colors = { sky: "border-sky/50 bg-sky/10", amber: "border-amber/50 bg-amber/10", mint: "border-mint/50 bg-mint/10" };
  return (
    <div className={`min-h-28 rounded border p-4 ${colors[tone]}`}>
      <h4 className="font-semibold text-white">{title}</h4>
      <p className="mt-2 text-sm text-slate-300">{detail}</p>
    </div>
  );
}

function Arrow() {
  return <div className="hidden h-px w-12 bg-line md:block" />;
}

