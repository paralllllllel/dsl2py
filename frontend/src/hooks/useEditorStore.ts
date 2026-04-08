import { create } from 'zustand';
import type { DSL, DSLLayout } from '../types/dsl';

export type EditorMode = 'list' | 'edit';

interface WorkflowInfo {
  name: string;
  path: string;
  directory: string;
}

interface EditorState {
  // 模式
  mode: EditorMode;

  // 工作流列表
  workflows: WorkflowInfo[];
  setWorkflows: (workflows: WorkflowInfo[]) => void;

  // 当前打开的工作流
  currentPath: string | null;
  currentName: string | null;
  originalDsl: DSL | null;
  currentLayout: DSLLayout | null;
  setCurrentWorkflow: (path: string, name: string, dsl: DSL, layout: DSLLayout | null) => void;
  clearCurrentWorkflow: () => void;

  // React Flow 数据 - 使用 any 避免复杂的类型约束
  nodes: any[];
  edges: any[];
  viewport: { x: number; y: number; zoom: number };
  setNodes: (nodes: any[]) => void;
  setEdges: (edges: any[]) => void;
  setViewport: (viewport: { x: number; y: number; zoom: number }) => void;

  // 选中节点
  selectedNodeId: string | null;
  setSelectedNodeId: (id: string | null) => void;

  // Dirty 状态
  isDirty: boolean;
  setDirty: (dirty: boolean) => void;

  // API 状态
  loading: boolean;
  error: string | null;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;

  // Actions
  openWorkflow: (
    path: string,
    name: string,
    dsl: DSL,
    layout: DSLLayout | null,
    nodes: any[],
    edges: any[],
    viewport: { x: number; y: number; zoom: number }
  ) => void;
  closeWorkflow: () => void;
}

export const useEditorStore = create<EditorState>((set) => ({
  // 初始状态
  mode: 'list',
  workflows: [],
  currentPath: null,
  currentName: null,
  originalDsl: null,
  currentLayout: null,
  nodes: [],
  edges: [],
  viewport: { x: 0, y: 0, zoom: 1 },
  selectedNodeId: null,
  isDirty: false,
  loading: false,
  error: null,

  // Setters
  setWorkflows: (workflows) => set({ workflows }),

  setCurrentWorkflow: (path, name, dsl, layout) => set({
    currentPath: path,
    currentName: name,
    originalDsl: dsl,
    currentLayout: layout,
  }),

  clearCurrentWorkflow: () => set({
    currentPath: null,
    currentName: null,
    originalDsl: null,
    currentLayout: null,
    nodes: [],
    edges: [],
    viewport: { x: 0, y: 0, zoom: 1 },
    selectedNodeId: null,
    isDirty: false,
  }),

  setNodes: (nodes) => set({ nodes, isDirty: true }),
  setEdges: (edges) => set({ edges, isDirty: true }),
  setViewport: (viewport) => set({ viewport }),

  setSelectedNodeId: (selectedNodeId) => set({ selectedNodeId }),
  setDirty: (isDirty) => set({ isDirty }),

  setLoading: (loading) => set({ loading }),
  setError: (error) => set({ error }),

  // Actions
  openWorkflow: (path, name, dsl, layout, nodes, edges, viewport) => set({
    mode: 'edit',
    currentPath: path,
    currentName: name,
    originalDsl: dsl,
    currentLayout: layout,
    nodes,
    edges,
    viewport,
    isDirty: false,
    error: null,
  }),

  closeWorkflow: () => set({
    mode: 'list',
    currentPath: null,
    currentName: null,
    originalDsl: null,
    currentLayout: null,
    nodes: [],
    edges: [],
    viewport: { x: 0, y: 0, zoom: 1 },
    selectedNodeId: null,
    isDirty: false,
  }),
}));