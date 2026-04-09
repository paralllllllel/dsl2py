import { useCallback, useEffect, useMemo, useState, useRef } from 'react';
import {
  ReactFlow,
  Background,
  MiniMap,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
  ReactFlowProvider,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { nodeTypes } from './components/nodes';
import PropertyPanel from './components/PropertyPanel';
import CustomToolbar from './components/CustomToolbar';
import Sidebar from './components/Sidebar';
import { useEditorStore } from './hooks/useEditorStore';
import { useEditorApi } from './hooks/useApi';
import { dslToRf, rfToDsl } from './utils/adapter';
import type { DSLNodeData } from './types/reactflow';
import { Save, ArrowLeft, Loader2, Workflow, Sun, Moon } from 'lucide-react';
import './index.css';

function WorkflowList() {
  const { workflows, setWorkflows, openWorkflow } = useEditorStore();
  const { listWorkflows, readWorkflow, loading, error } = useEditorApi();

  useEffect(() => {
    listWorkflows().then(setWorkflows).catch(console.error);
  }, [listWorkflows, setWorkflows]);

  const handleSelectWorkflow = useCallback((path: string, name: string) => {
    readWorkflow(path).then((data) => {
      const { nodes, edges, viewport } = dslToRf(data.dsl, data.layout);
      openWorkflow(path, name, data.dsl, data.layout || null, nodes, edges, viewport);
    }).catch(console.error);
  }, [readWorkflow, openWorkflow]);

  if (loading && workflows.length === 0) {
    return <div className="flex h-full items-center justify-center text-slate-400"><Loader2 className="animate-spin w-8 h-8" /></div>;
  }

  return (
    <div className="flex-1 p-10 bg-[var(--bg-base)] overflow-y-auto">
      <div className="max-w-6xl mx-auto">
        <h2 className="text-3xl font-bold text-[var(--text-primary)] mb-2 mt-4 tracking-tight">工作流列表</h2>
        <p className="text-[var(--text-secondary)] mb-8 font-medium">选择一个工作流进行编辑与执行</p>
        {error && <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 backdrop-blur">{error}</div>}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {workflows.map((wf) => (
            <div
              key={wf.path}
              className="group relative p-6 bg-[var(--bg-surface)] border border-[var(--border-default)] rounded-2xl cursor-pointer hover:border-[var(--accent-amber)] hover:shadow-lg transition-all duration-300 transform hover:-translate-y-1"
              onClick={() => handleSelectWorkflow(wf.path, wf.name)}
            >
              <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-amber-500 to-teal-500 opacity-0 group-hover:opacity-100 transition-opacity rounded-t-2xl" />
              <div className="w-12 h-12 bg-[var(--bg-elevated)] rounded-xl flex items-center justify-center mb-4 text-[var(--accent-amber)] group-hover:scale-110 transition-transform shadow-inner">
                <Workflow size={22} className="opacity-90" />
              </div>
              <h3 className="text-lg font-bold text-[var(--text-primary)] mb-1">{wf.name}</h3>
              <p className="text-sm text-[var(--text-muted)] font-mono tracking-tight">{wf.directory}/{wf.path.split('/').pop()}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function WorkflowEditorContent({ theme, onThemeToggle }: { theme: 'dark' | 'light'; onThemeToggle: () => void }) {
  const store = useEditorStore();
  const api = useEditorApi();
  const { viewport, setViewport } = useEditorStore();
  
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const [reactFlowInstance, setReactFlowInstance] = useState<any>(null);

  const handleNodesChange = useCallback((changes: any[]) => {
    store.setNodes(applyNodeChanges(changes, store.nodes as any[]));
  }, [store]);

  const handleEdgesChange = useCallback((changes: any[]) => {
    store.setEdges(applyEdgeChanges(changes, store.edges as any[]));
  }, [store]);

  const handleConnect = useCallback((connection: any) => {
    const updatedEdges = addEdge(
      {
        ...connection,
        id: `edge-${connection.source}-${connection.sourceHandle || 'out'}-${connection.target}-${connection.targetHandle || 'in'}-${Date.now()}`,
        data: {},
        animated: true,
      },
      store.edges as any[]
    );
    store.setEdges(updatedEdges);
  }, [store]);

  const onDragOver = useCallback((event: any) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const onDrop = useCallback(
    (event: any) => {
      event.preventDefault();

      const type = event.dataTransfer.getData('application/reactflow');
      const label = event.dataTransfer.getData('application/label');

      if (typeof type === 'undefined' || !type || !reactFlowInstance) {
        return;
      }

      const position = reactFlowInstance.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });
      const newNode = {
        id: `${type}-${Date.now()}`,
        type,
        position,
        data: { label },
      };

      store.setNodes([...store.nodes, newNode]);
    },
    [reactFlowInstance, store]
  );

  const handleNodeClick = useCallback((_: any, node: any) => {
    store.setSelectedNodeId(node.id);
  }, [store]);

  const handlePaneClick = useCallback(() => {
    store.setSelectedNodeId(null);
  }, [store]);

  const handleUpdateNode = useCallback((nodeId: string, data: Partial<DSLNodeData>) => {
    store.setNodes((store.nodes as any[]).map((node: any) => {
      if (node.id === nodeId) return { ...node, data: { ...node.data, ...data } };
      return node;
    }));
  }, [store]);

  const handleSave = useCallback(async () => {
    if (!store.currentPath || !store.originalDsl) return;
    const { dsl, layout } = rfToDsl(store.nodes as any, store.edges as any, store.originalDsl, store.viewport);
    try {
      await api.saveWorkflow(store.currentPath, dsl, layout);
      store.setDirty(false);
    } catch (e) {
      console.error('Save failed:', e);
    }
  }, [store, api]);

  const handleClose = useCallback(() => {
    if (store.isDirty && !confirm('有未保存的更改，确定要关闭吗？')) return;
    store.closeWorkflow();
  }, [store]);

  const selectedNode = useMemo(() => {
    return (store.nodes as any[]).find((n) => n.id === store.selectedNodeId) || null;
  }, [store.nodes, store.selectedNodeId]);

  return (
    <div className="flex-1 flex overflow-hidden">
      <Sidebar />
      <div className="flex-1 relative bg-[var(--bg-base)]" ref={reactFlowWrapper}>
        <div className="absolute top-4 left-4 z-10 flex items-center gap-3">
          <button 
            className="flex items-center gap-2 px-3 py-1.5 bg-[var(--bg-elevated)] hover:bg-[var(--bg-surface)] text-[var(--text-primary)] rounded-lg text-sm font-medium transition-all shadow-md mt-1 border border-[var(--border-default)]"
            onClick={handleClose}
          >
            <ArrowLeft size={16} /> 返回
          </button>
          <button 
            className={`flex items-center gap-2 px-4 py-1.5 rounded-lg text-sm font-semibold transition-all shadow-md mt-1 ${store.isDirty ? 'bg-[var(--accent-amber)] text-white shadow-[var(--accent-amber-glow)] hover:brightness-110' : 'bg-[var(--bg-elevated)] text-[var(--text-muted)] cursor-not-allowed border border-[var(--border-default)]'}`}
            onClick={handleSave}
            disabled={!store.isDirty}
          >
            <Save size={16} /> 保存
          </button>
          {store.isDirty && <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse ml-1" title="有未保存的更改" />}
        </div>
        
        <ReactFlow
          nodes={store.nodes as any[]}
          edges={(() => {
            const staticEdges = store.edges.map((e: any) => ({ ...e, animated: false }));
            if (!store.selectedNodeId) return staticEdges;

            const edges = store.edges as any[];
            const connectedEdgeIds = new Set<string>();

            const traverse = (startId: string, direction: 'forward' | 'backward') => {
              const queue = [startId];
              const visited = new Set<string>();
              
              while (queue.length) {
                const curr = queue.shift()!;
                if (visited.has(curr)) continue;
                visited.add(curr);
                
                edges.forEach(e => {
                  if (direction === 'forward' && e.source === curr) {
                    connectedEdgeIds.add(e.id);
                    queue.push(e.target);
                  } else if (direction === 'backward' && e.target === curr) {
                    connectedEdgeIds.add(e.id);
                    queue.push(e.source);
                  }
                });
              }
            };

            traverse(store.selectedNodeId, 'forward');
            traverse(store.selectedNodeId, 'backward');

            return edges.map(e => ({
              ...e,
              animated: connectedEdgeIds.has(e.id)
            }));
          })()}
          onNodesChange={handleNodesChange}
          onEdgesChange={handleEdgesChange}
          onConnect={handleConnect}
          onInit={setReactFlowInstance}
          onDrop={onDrop}
          onDragOver={onDragOver}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
          nodeTypes={nodeTypes as any}
          viewport={viewport}
          onViewportChange={(vp: any) => setViewport(vp)}
          fitView
          defaultEdgeOptions={{
            type: 'default'
          }}
          className={theme}
        >
          <Background color={theme === 'dark' ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.04)'} gap={24} size={2} variant="dots" />
          <CustomToolbar theme={theme} onThemeToggle={onThemeToggle} />
        </ReactFlow>
      </div>

      <PropertyPanel
        selectedNode={selectedNode as any}
        onUpdateNode={handleUpdateNode}
        onClose={() => store.setSelectedNodeId(null)}
      />
    </div>
  );
}

export default function App() {
  const { mode, loading, error } = useEditorStore();
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  const handleThemeToggle = useCallback(() => setTheme(p => p === 'dark' ? 'light' : 'dark'), []);

  return (
    <div className={`app h-screen w-screen flex flex-col font-sans overflow-hidden transition-colors duration-300 ${theme}`}>
      <header className="h-[60px] border-b border-[var(--border-subtle)] bg-[var(--bg-glass)] backdrop-blur-md px-6 flex items-center justify-between shadow-sm z-50">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-[linear-gradient(135deg,var(--accent-amber),var(--accent-teal))] flex items-center justify-center shadow-lg shadow-amber-500/20">
            <span className="text-slate-950 font-bold text-sm tracking-tighter">D2</span>
          </div>
          <h1 className="text-[17px] font-bold tracking-tight text-[var(--text-primary)]">DSL2Py Studio</h1>
        </div>
        <div className="flex items-center gap-4">
          {error && <span className="text-red-400 text-sm font-medium">{error}</span>}
          <button 
            className="p-2 rounded-lg bg-[var(--bg-elevated)] hover:bg-[var(--bg-surface)] text-[var(--text-primary)] transition-colors border border-[var(--border-default)]"
            onClick={handleThemeToggle}
          >
            {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>
      </header>

      {mode === 'list' ? (
        <WorkflowList />
      ) : (
        <ReactFlowProvider>
          <WorkflowEditorContent theme={theme} onThemeToggle={handleThemeToggle} />
        </ReactFlowProvider>
      )}

      {loading && (
        <div className="fixed inset-0 bg-[var(--bg-glass)]/60 backdrop-blur-sm z-[9999] flex items-center justify-center">
          <Loader2 className="w-10 h-10 animate-spin text-[var(--accent-amber)]" />
        </div>
      )}
    </div>
  );
}
