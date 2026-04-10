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

export type ConversationStatus =
  | 'collecting'
  | 'ready_to_plan'
  | 'pending_confirm'
  | 'executing'
  | 'done'
  | 'failed';

export interface ChatMessageRequest {
  conversation_id?: string;
  workflow_key: string;
  message: string;
  dsl?: DSL;
}

export interface ChatEditInstruction {
  workflow_key: string;
  goal: string;
  constraints: string[];
  selection?: {
    node_ids?: string[];
    edge_ids?: string[];
  };
  confirmation_required: boolean;
  acceptance_criteria: string[];
}

export interface ChatMessageResponse {
  conversation_id: string;
  status: ConversationStatus;
  reply: string;
  edit_instruction?: ChatEditInstruction | null;
  confirmation_required: boolean;
  warnings: string[];
  is_high_risk: boolean;
}

export interface ConfirmEditRequest {
  conversation_id: string;
  confirm: boolean;
  patch?: PatchOperation[];
  patch_summary?: string;
}

export interface ConfirmEditResponse {
  success: boolean;
  conversation_id: string;
  status: ConversationStatus;
  message: string;
  patch_summary?: string | null;
  validation_result?: {
    valid: boolean;
    errors: string[];
  } | null;
  error?: string | null;
  error_class?: string | null;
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
