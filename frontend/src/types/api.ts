export type Project = {
  id: string;
  name: string;
  dataset_name: string;
  description?: string | null;
  created_at: string;
};

export type Memory = {
  id: string;
  cognee_data_id?: string | null;
  dataset_name: string;
  content: string;
  agent_name: string;
  project_id: string;
  session_id: string;
  source?: string | null;
  claim_subject?: string | null;
  claim_type?: string | null;
  claim_value?: string | null;
  status: string;
  created_at: string;
  approved_at?: string | null;
  superseded_memory_id?: string | null;
  confidence: number;
  cognee_operation_status: string;
  permanence: string;
  decision_reason?: string | null;
};

export type Conflict = {
  id: string;
  project_id: string;
  old_memory_id: string;
  new_memory_id: string;
  status: string;
  conflict_type: string;
  subject?: string | null;
  old_value?: string | null;
  new_value?: string | null;
  explanation: string;
  confidence: number;
  suggested_action?: string | null;
  decision_reason?: string | null;
  created_at: string;
  resolved_at?: string | null;
  old_memory?: Memory | null;
  new_memory?: Memory | null;
};

export type RecallResponse = {
  answer: string;
  current_memory?: SupportingMemory | null;
  supporting_memories: SupportingMemory[];
  source_agents: string[];
  sources: string[];
  approval_statuses: string[];
  previous_superseded_memory?: SupportingMemory | null;
  reason_for_change?: string | null;
  confidence: number;
  cognee_dataset: string;
  retrieval_details: Record<string, unknown>[];
};

export type SupportingMemory = {
  id: string;
  content: string;
  agent_name: string;
  source?: string | null;
  status: string;
  confidence: number;
  dataset_name: string;
  cognee_data_id?: string | null;
};

export type GraphResponse = {
  graph_source: string;
  nodes: { id: string; label: string; type: string; status?: string | null }[];
  edges: { id: string; source: string; target: string; label: string }[];
};

export type Health = {
  ok: boolean;
  app: string;
  cognee: Record<string, unknown>;
  database: string;
};

