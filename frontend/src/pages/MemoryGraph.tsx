import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import ReactFlow, { Background, Controls, Edge, Node } from "reactflow";
import { Network } from "lucide-react";
import { EmptyState } from "../components/EmptyState";
import { SectionHeader } from "../components/SectionHeader";
import { api } from "../services/api";

export function MemoryGraph() {
  const graph = useQuery({ queryKey: ["graph"], queryFn: api.graph });
  const nodes = useMemo<Node[]>(() => {
    const items = graph.data?.nodes ?? [];
    return items.map((item, index) => ({
      id: item.id,
      position: { x: (index % 4) * 260, y: Math.floor(index / 4) * 150 },
      data: { label: `${item.label}${item.status ? ` (${item.status})` : ""}` },
      className: nodeClass(item.type)
    }));
  }, [graph.data]);
  const edges = useMemo<Edge[]>(
    () =>
      (graph.data?.edges ?? []).map((item) => ({
        id: item.id,
        source: item.source,
        target: item.target,
        label: item.label,
        animated: item.label.includes("supersedes"),
        style: { stroke: item.label.includes("supersedes") ? "#f7b955" : "#52617c" }
      })),
    [graph.data]
  );

  return (
    <div>
      <SectionHeader title="Memory Graph" eyebrow="visualize" />
      <div className="mb-3 rounded border border-line bg-panel p-3 text-sm text-slate-400">
        {graph.data?.graph_source ?? "ForkMind governance graph derived from workflow metadata."}
      </div>
      {nodes.length === 0 ? (
        <EmptyState icon={Network} title="Seed the demo or add memories to populate the graph." />
      ) : (
        <div className="h-[650px] overflow-hidden rounded border border-line bg-[#08111f]">
          <ReactFlow nodes={nodes} edges={edges} fitView>
            <Background color="#263149" />
            <Controls />
          </ReactFlow>
        </div>
      )}
    </div>
  );
}

function nodeClass(type: string) {
  if (type === "agent") return "rf-agent";
  if (type === "memory") return "rf-memory";
  if (type === "conflict") return "rf-conflict";
  if (type === "cognee_dataset") return "rf-dataset";
  return "rf-project";
}

