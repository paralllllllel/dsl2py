// React Flow Node/Edge types
import type { Node, Edge, XYPosition, NodeProps } from '@xyflow/react';

export type DSLNodeType = 'Start' | 'LLM' | 'Judge' | 'Script' | 'VariableHandle' | 'End' | 'Unknown';

export interface DSLNodeData extends Record<string, unknown> {
  label: string;
  nodeType: DSLNodeType;
  config: Record<string, unknown>;
  dslFormat: 'canonical' | 'legacy';
  // 原始 DSL 节点数据，用于 round-trip
  raw: Record<string, unknown>;
}

export type DSLNode = Node<DSLNodeData>;
export type DSLEdge = Edge;

export interface ViewportState {
  x: number;
  y: number;
  zoom: number;
}

export interface LayoutState {
  viewport?: ViewportState;
  nodePositions: Record<string, XYPosition>;
}
