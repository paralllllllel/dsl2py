// DSL Types - 描述 YAML DSL 的结构

export interface DSLEdge {
  id: string;
  source: string;
  target: string;
  source_handle?: string;
  target_handle?: string;
  // Legacy 格式支持
  sourceHandle?: string;
  targetHandle?: string;
}

export interface DSLNode {
  id: string;
  type: string;
  name?: string;
  config?: Record<string, unknown>;
  data?: Record<string, unknown>;
  // Legacy 格式支持
  nodeParam?: Record<string, unknown>;
  inputParams?: Array<Record<string, unknown>>;
  outputParams?: Array<Record<string, unknown>>;
  inputs?: Array<{ key: string; type: string; source?: { kind: string; value: string } }>;
  outputs?: Array<{ key: string; type: string; description?: string }>;
}

export interface DSLGraph {
  nodes: DSLNode[];
  edges: DSLEdge[];
}

export interface DSLWorkflow {
  graph: DSLGraph;
  globals?: Record<string, unknown>;
  ui?: DSLLayout;
}

export interface DSL {
  dsl_version?: string;
  kind?: string;
  metadata?: {
    id?: string;
    name?: string;
    description?: string;
    tags?: string[];
  };
  workflow: DSLWorkflow;
  // Legacy 格式支持
  app?: {
    mode?: string;
    name?: string;
  };
}

export interface DSLLayout {
  viewport?: {
    x: number;
    y: number;
    zoom: number;
  };
  nodes?: Record<string, {
    position?: { x: number; y: number };
    collapsed?: boolean;
  }>;
}

export interface Position {
  x: number;
  y: number;
}