// Agent Types - DSL 修改 Agent 的类型定义
import type { DSL, DSLLayout } from './dsl';

export interface AgentPlanRequest {
  message: string;
  dsl: DSL;
  layout?: DSLLayout;
  selection?: {
    node_ids?: string[];
  };
}

export interface AgentPlanResponse {
  summary: string;
  patch: PatchOperation[];
  warnings: string[];
}

export type PatchOperation =
  | UpdateNodeOp
  | AddNodeOp
  | RemoveNodeOp
  | AddEdgeOp
  | RemoveEdgeOp
  | RelinkEdgeOp;

export interface UpdateNodeOp {
  op: 'update_node';
  id: string;
  changes: Record<string, unknown>;
}

export interface AddNodeOp {
  op: 'add_node';
  node: {
    id: string;
    type: string;
    name?: string;
    data?: Record<string, unknown>;
    config?: Record<string, unknown>;
  };
}

export interface RemoveNodeOp {
  op: 'remove_node';
  id: string;
}

export interface AddEdgeOp {
  op: 'add_edge';
  edge: {
    id?: string;
    source: string;
    target: string;
    source_handle?: string;
    target_handle?: string;
  };
}

export interface RemoveEdgeOp {
  op: 'remove_edge';
  id: string;
}

export interface RelinkEdgeOp {
  op: 'relink_edge';
  from: {
    source: string;
    target: string;
  };
  to: {
    source: string;
    target: string;
  };
}

export interface AgentApplyRequest {
  dsl: DSL;
  patch: PatchOperation[];
}

export interface AgentApplyResponse {
  success: boolean;
  dsl: DSL;
  layout?: DSLLayout;
  validation: {
    valid: boolean;
    errors: string[];
  };
  error?: string;
}

export interface AgentCommitRequest {
  path: string;
  dsl: DSL;
  layout?: DSLLayout;
}

export interface AgentCommitResponse {
  success: boolean;
  path: string;
  message: string;
}

// Chat message types for UI
export type ChatMessageRole = 'user' | 'agent' | 'system';

export interface ChatMessage {
  id: string;
  role: ChatMessageRole;
  content: string;
  timestamp: number;
  planResponse?: AgentPlanResponse;
  isLoading?: boolean;
}
