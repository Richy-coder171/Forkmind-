import { FormEvent, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { MessageSquareText, Send } from "lucide-react";
import { SectionHeader } from "../components/SectionHeader";
import { StatusBadge } from "../components/StatusBadge";
import { api } from "../services/api";

export function AskForkMind() {
  const projects = useQuery({ queryKey: ["projects"], queryFn: api.projects });
  const [projectId, setProjectId] = useState("");
  const [query, setQuery] = useState("When is VegasPay launching, and why was the date changed?");
  const recall = useMutation({ mutationFn: api.recall });

  function submit(event: FormEvent) {
    event.preventDefault();
    recall.mutate({ project_id: projectId || projects.data?.[0]?.id, project_name: projectId ? undefined : "VegasPay", query });
  }

  return (
    <div>
      <SectionHeader title="Ask ForkMind" eyebrow="recall" />
      <section className="rounded border border-line bg-panel">
        <div className="border-b border-line p-4">
          <form onSubmit={submit} className="grid gap-3 md:grid-cols-[220px_1fr_auto]">
            <select className="control" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
              <option value="">VegasPay</option>
              {(projects.data ?? []).map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
            <input className="control" value={query} onChange={(e) => setQuery(e.target.value)} />
            <button className="btn-primary" disabled={recall.isPending}>
              <Send size={16} />
              Ask
            </button>
          </form>
        </div>
        <div className="min-h-[480px] p-4">
          {!recall.data ? (
            <div className="grid h-80 place-items-center text-center text-slate-500">
              <div>
                <MessageSquareText className="mx-auto mb-3" size={34} />
                <p>Ask about approved decisions, prior conflicts, or forgotten memories.</p>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="max-w-3xl rounded border border-sky/30 bg-sky/10 p-4">
                <p className="text-sm leading-7 text-slate-100">{recall.data.answer}</p>
              </div>
              <div className="grid gap-3 lg:grid-cols-2">
                <Insight title="Current approved memory" value={recall.data.current_memory?.content} status={recall.data.current_memory?.status} />
                <Insight title="Previous superseded memory" value={recall.data.previous_superseded_memory?.content} status={recall.data.previous_superseded_memory?.status} />
                <Insight title="Reason it changed" value={recall.data.reason_for_change ?? undefined} />
                <Insight title="Cognee retrieval" value={`${recall.data.retrieval_details.length} item(s) from ${recall.data.cognee_dataset}`} />
              </div>
              <div className="rounded border border-line bg-ink/40 p-4">
                <h3 className="mb-3 text-sm font-semibold text-slate-200">Supporting evidence</h3>
                <div className="grid gap-2">
                  {recall.data.supporting_memories.map((memory) => (
                    <div key={memory.id} className="rounded border border-line bg-panel p-3">
                      <div className="mb-2 flex flex-wrap items-center gap-2">
                        <StatusBadge value={memory.status} />
                        <span className="text-xs text-slate-400">{memory.agent_name}</span>
                        <span className="text-xs text-slate-500">{memory.source}</span>
                      </div>
                      <p className="text-sm text-slate-300">{memory.content}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

function Insight({ title, value, status }: { title: string; value?: string; status?: string }) {
  return (
    <div className="rounded border border-line bg-ink/40 p-4">
      <div className="mb-2 flex items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-200">{title}</h3>
        {status ? <StatusBadge value={status} /> : null}
      </div>
      <p className="text-sm leading-6 text-slate-400">{value ?? "No matching memory."}</p>
    </div>
  );
}

