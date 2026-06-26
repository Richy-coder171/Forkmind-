import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GitPullRequestArrow, Merge, ThumbsDown, ThumbsUp, XCircle } from "lucide-react";
import { EmptyState } from "../components/EmptyState";
import { SectionHeader } from "../components/SectionHeader";
import { StatusBadge } from "../components/StatusBadge";
import { api } from "../services/api";
import type { Conflict } from "../types/api";

export function ConflictInbox() {
  const queryClient = useQueryClient();
  const conflicts = useQuery({ queryKey: ["conflicts"], queryFn: api.conflicts });
  const decide = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "accept-new" | "keep-old" | "merge" | "dismiss" }) =>
      api.decide(id, action, defaultReason(action)),
    onSuccess: () => queryClient.invalidateQueries()
  });

  return (
    <div>
      <SectionHeader title="Conflict Inbox" eyebrow="review" />
      {(conflicts.data ?? []).length === 0 ? (
        <EmptyState icon={GitPullRequestArrow} title="No conflicts yet. Add two incompatible memories to create one." />
      ) : (
        <div className="grid gap-4">
          {(conflicts.data ?? []).map((conflict) => (
            <ConflictCard key={conflict.id} conflict={conflict} onDecision={(action) => decide.mutate({ id: conflict.id, action })} />
          ))}
        </div>
      )}
    </div>
  );
}

function ConflictCard({
  conflict,
  onDecision
}: {
  conflict: Conflict;
  onDecision: (action: "accept-new" | "keep-old" | "merge" | "dismiss") => void;
}) {
  return (
    <article className="rounded border border-line bg-panel p-4">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <StatusBadge value={conflict.status} />
            <span className="text-sm text-amber">{conflict.conflict_type}</span>
            <span className="text-sm text-slate-400">{Math.round(conflict.confidence * 100)}% confidence</span>
          </div>
          <h3 className="font-semibold text-white">{conflict.subject}</h3>
          <p className="mt-1 text-sm text-slate-300">{conflict.explanation}</p>
        </div>
        {conflict.status === "open" ? (
          <div className="flex flex-wrap gap-2">
            <button className="btn-primary" onClick={() => onDecision("accept-new")}>
              <ThumbsUp size={15} />
              Accept New
            </button>
            <button className="btn-secondary" onClick={() => onDecision("keep-old")}>
              <ThumbsDown size={15} />
              Keep Old
            </button>
            <button className="btn-secondary" onClick={() => onDecision("merge")}>
              <Merge size={15} />
              Merge
            </button>
            <button className="btn-secondary" onClick={() => onDecision("dismiss")}>
              <XCircle size={15} />
              Dismiss
            </button>
          </div>
        ) : null}
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        <MemoryComparison label="Old memory" memory={conflict.old_memory} value={conflict.old_value} />
        <MemoryComparison label="New memory" memory={conflict.new_memory} value={conflict.new_value} />
      </div>
    </article>
  );
}

function MemoryComparison({ label, memory, value }: { label: string; memory?: Conflict["old_memory"]; value?: string | null }) {
  return (
    <div className="rounded border border-line bg-ink/40 p-3">
      <div className="mb-2 flex items-center justify-between gap-2">
        <span className="text-sm font-medium text-slate-200">{label}</span>
        {memory ? <StatusBadge value={memory.status} /> : null}
      </div>
      <p className="text-sm leading-6 text-slate-300">{memory?.content ?? "Unavailable"}</p>
      <div className="mt-3 grid gap-1 text-xs text-slate-500">
        <span>Agent: {memory?.agent_name ?? "unknown"}</span>
        <span>Evidence: {memory?.source ?? "none"}</span>
        <span>Value: {value ?? "n/a"}</span>
      </div>
    </div>
  );
}

function defaultReason(action: string) {
  if (action === "accept-new") return "Latest evidence is more specific and supersedes the older memory.";
  if (action === "keep-old") return "Reviewer kept the existing approved decision.";
  if (action === "merge") return "Reviewer merged the useful parts of both memories.";
  return "Reviewer dismissed this as not a meaningful conflict.";
}

