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
  autoLayout: (markDirty?: boolean) => void;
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

  autoLayout: (markDirty = true) => set((state) => {
    if (!state.nodes.length) return state;

    const nodes = JSON.parse(JSON.stringify(state.nodes)); // deep clone to force ReactFlow rerender
    const edges = state.edges;

    const inDegree: Record<string, number> = {};
    const adj: Record<string, string[]> = {};
    const depths: Record<string, number> = {};

    nodes.forEach((n: any) => {
      inDegree[n.id] = 0;
      adj[n.id] = [];
      depths[n.id] = 0;
    });

    edges.forEach((e: any) => {
      if (adj[e.source] && inDegree[e.target] !== undefined) {
        adj[e.source].push(e.target);
        inDegree[e.target]++;
      }
    });

    const queue: string[] = Object.keys(inDegree).filter(id => inDegree[id] === 0);
    
    // Fallback if there's a cycle and no nodes have 0 in-degree
    if (queue.length === 0 && nodes.length > 0) {
      queue.push(nodes[0].id);
    }

    while(queue.length > 0) {
      const u = queue.shift()!;
      adj[u]?.forEach(v => {
        depths[v] = Math.max(depths[v], depths[u] + 1);
        inDegree[v]--;
        if (inDegree[v] === 0) queue.push(v);
      });
    }

    const levels: Record<number, string[]> = {};
    nodes.forEach((n: any) => {
      const d = depths[n.id] || 0;
      if (!levels[d]) levels[d] = [];
      levels[d].push(n.id);
    });

    // Estimate node height based on type and data
    const getNodeHeight = (node: any): number => {
      // Use measured height from React Flow if available
      if (node.measured?.height && node.measured.height > 0) {
        return node.measured.height;
      }
      // Estimate based on node type
      const nodeType = (node.type || '').toLowerCase();
      if (nodeType === 'judge') {
        const config = node.data?.config || {};
        const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
        const branches = (nodeParam.branches as unknown[]) || [];
        // header ~58px + each branch ~42px + padding ~16px
        return 74 + Math.max(branches.length, 1) * 42;
      }
      if (nodeType === 'llm') return 110;
      // Default for start, end, script, variable, unknown
      return 90;
    };

    const hSpacing = 420;
    const vGap = 40; // minimum gap between nodes
    
    Object.keys(levels).forEach(levelStr => {
      const depth = parseInt(levelStr, 10);
      const group = levels[depth];
      
      // Get heights for all nodes in this level
      const nodeHeights: Record<string, number> = {};
      group.forEach(nodeId => {
        const node = nodes.find((n: any) => n.id === nodeId)!;
        nodeHeights[nodeId] = getNodeHeight(node);
      });

      // Calculate total height needed for this level
      const totalHeight = group.reduce((sum, nodeId) => sum + nodeHeights[nodeId], 0) 
        + (group.length - 1) * vGap;

      // Position nodes vertically, centered around y=200
      let currentY = 200 - totalHeight / 2;

      group.forEach((nodeId) => {
        const node = nodes.find((n: any) => n.id === nodeId)!;
        const x = depth * hSpacing + 100;
        node.position = { x, y: currentY };
        currentY += nodeHeights[nodeId] + vGap;
      });
    });

    return { nodes, isDirty: markDirty };
  })
}));
