import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BrainCircuit, Search, ShieldOff } from "lucide-react";
import { api } from "../services/api";
import { EmptyState } from "../components/EmptyState";
import { SectionHeader } from "../components/SectionHeader";
import { StatusBadge } from "../components/StatusBadge";

const agents = ["Product Agent", "Engineering Agent", "Finance Agent"];
const statuses = ["", "proposed", "approved", "superseded", "forgotten", "failed"];

export function MemoryFeed() {
  const queryClient = useQueryClient();
  const projects = useQuery({ queryKey: ["projects"], queryFn: api.projects });
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const memories = useQuery({ queryKey: ["memories", status, search], queryFn: () => api.memories(status, search) });
  const [form, setForm] = useState({
    project_id: "",
    project_name: "VegasPay",
    agent_name: "Product Agent",
    session_id: "",
    source: "",
    content: ""
  });
  const create = useMutation({
    mutationFn: api.createMemory,
    onSuccess: () => {
      setForm((value) => ({ ...value, content: "", source: "" }));
      queryClient.invalidateQueries();
    }
  });
  const forget = useMutation({
    mutationFn: api.forgetMemory,
    onSuccess: () => queryClient.invalidateQueries()
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    create.mutate({
      project_id: form.project_id || undefined,
      project_name: form.project_id ? undefined : form.project_name,
      agent_name: form.agent_name,
      session_id: form.session_id || undefined,
      source: form.source,
      content: form.content
    });
  }

  return (
    <div>
      <SectionHeader title="Memory Feed" eyebrow="remember" />
      <form onSubmit={submit} className="mb-6 rounded border border-line bg-panel p-5">
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <label className="field">
            Project
            <select value={form.project_id} onChange={(e) => setForm({ ...form, project_id: e.target.value })}>
              <option value="">New or default project</option>
              {(projects.data ?? []).map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name}
                </option>
              ))}
            </select>
          </label>
          <label className="field">
            Project name
            <input value={form.project_name} onChange={(e) => setForm({ ...form, project_name: e.target.value })} />
          </label>
          <label className="field">
            Agent
            <select value={form.agent_name} onChange={(e) => setForm({ ...form, agent_name: e.target.value })}>
              {agents.map((agent) => (
                <option key={agent}>{agent}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Session ID
            <input value={form.session_id} onChange={(e) => setForm({ ...form, session_id: e.target.value })} placeholder="auto" />
          </label>
        </div>
        <label className="field mt-4">
          Source or evidence
          <input value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} placeholder="Planning meeting" />
        </label>
        <label className="field mt-4">
          Memory content
          <textarea
            value={form.content}
            onChange={(e) => setForm({ ...form, content: e.target.value })}
            placeholder="The VegasPay product launch is scheduled for June 30, 2026..."
            required
          />
        </label>
        <div className="mt-4 flex items-center justify-between">
          <p className="text-sm text-slate-400">{create.error ? String(create.error.message) : "Stored first in Cognee session memory."}</p>
          <button className="btn-primary" disabled={create.isPending}>
            <BrainCircuit size={16} />
            Add Memory
          </button>
        </div>
      </form>

      <div className="mb-4 flex flex-col gap-3 md:flex-row">
        <label className="field md:w-56">
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {statuses.map((item) => (
              <option key={item} value={item}>
                {item || "all"}
              </option>
            ))}
          </select>
        </label>
        <label className="field flex-1">
          Search
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 text-slate-500" size={17} />
            <input className="pl-9" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="launch, key, review" />
          </div>
        </label>
      </div>

      {(memories.data ?? []).length === 0 ? (
        <EmptyState icon={BrainCircuit} title="No memories match the current view." />
      ) : (
        <div className="grid gap-3">
          {(memories.data ?? []).map((memory) => (
            <article key={memory.id} className="rounded border border-line bg-panel p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge value={memory.status} />
                  <span className="text-sm text-slate-400">{memory.agent_name}</span>
                  <span className="text-xs text-slate-500">{new Date(memory.created_at).toLocaleString()}</span>
                </div>
                {memory.status !== "forgotten" ? (
                  <button className="btn-danger" onClick={() => forget.mutate(memory.id)} title="Forget this specific Cognee item">
                    <ShieldOff size={15} />
                    Forget
                  </button>
                ) : null}
              </div>
              <p className="text-sm leading-6 text-slate-100">{memory.content}</p>
              <div className="mt-3 grid gap-2 text-xs text-slate-400 md:grid-cols-3">
                <span>Source: {memory.source ?? "none"}</span>
                <span>Dataset: {memory.dataset_name}</span>
                <span>Memory: {memory.permanence}</span>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

