import { useCallback, useEffect, useMemo, useState, useRef } from 'react';
import {
  ReactFlow,
  Background,
  BackgroundVariant,
  MiniMap,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
  ReactFlowProvider,
  useReactFlow,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { nodeTypes } from './components/nodes';
import PropertyPanel from './components/PropertyPanel';
import CustomToolbar from './components/CustomToolbar';
import Sidebar, { nodePalette } from './components/Sidebar';
import { useEditorStore } from './hooks/useEditorStore';
import { useEditorApi } from './hooks/useApi';
import { dslToRf, rfToDsl } from './utils/adapter';
import type { DSLNodeData } from './types/reactflow';
import { Save, ArrowLeft, Loader2, Workflow, Sun, Moon, Bot } from 'lucide-react';
import './index.css';
import AgentChatPanel from './components/AgentChatPanel';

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
    <div 
      className="flex-1 bg-[var(--bg-base)] overflow-y-auto"
      style={{ padding: '40px 60px' }}
    >
      <div style={{ width: '100%', margin: '0 auto' }}>
        <h2 className="text-3xl font-bold text-[var(--text-primary)] tracking-tight" style={{ marginBottom: '12px' }}>工作流列表</h2>
        <p className="text-[var(--text-secondary)] font-medium" style={{ marginBottom: '40px' }}>选择一个工作流进行编辑与执行</p>
        {error && <div className="mb-6 p-4 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 backdrop-blur" style={{ marginBottom: '32px' }}>{error}</div>}
        
        <div 
          style={{ 
            display: 'grid', 
            gridTemplateColumns: 'repeat(5, 1fr)', 
            gap: '24px' 
          }}
        >
          {workflows.map((wf) => (
            <div
              key={wf.path}
              className="group relative cursor-pointer transition-all duration-300 transform hover:-translate-y-1"
              style={{
                background: 'var(--bg-base)',
                borderRadius: '8px',
                border: '1px solid var(--border-default)',
                boxShadow: 'var(--shadow-sm)',
                padding: '16px',
                display: 'flex',
                flexDirection: 'column',
                gap: '12px'
              }}
              onMouseEnter={(e) => {
                e.currentTarget.style.borderColor = '#f59e0b';
                e.currentTarget.style.boxShadow = '0 4px 12px rgba(245, 158, 11, 0.15)';
              }}
              onMouseLeave={(e) => {
                e.currentTarget.style.borderColor = 'var(--border-default)';
                e.currentTarget.style.boxShadow = 'var(--shadow-sm)';
              }}
              onClick={() => handleSelectWorkflow(wf.path, wf.name)}
            >
              <div 
                style={{ 
                  display: 'flex', 
                  alignItems: 'center', 
                  gap: '10px',
                  padding: '10px 12px',
                  background: 'var(--bg-elevated)',
                  borderRadius: '6px',
                  border: '1px solid var(--border-subtle)'
                }}
              >
                <Workflow size={18} color="#f59e0b" />
                <h3 className="text-[15px] font-bold text-[var(--text-primary)] truncate">{wf.name}</h3>
              </div>
              
              <div style={{ padding: '0 4px' }}>
                <p className="text-[13px] text-[var(--text-muted)] font-mono tracking-tight truncate" title={`${wf.directory}/${wf.path.split('/').pop()}`}>
                  {wf.directory}/{wf.path.split('/').pop()}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function WorkflowEditorContent({
  theme,
  onThemeToggle,
  highlightedNodeIds,
  highlightedEdgeIds,
}: {
  theme: 'dark' | 'light';
  onThemeToggle: () => void;
  highlightedNodeIds: string[];
  highlightedEdgeIds: string[];
}) {
  const store = useEditorStore();
  const api = useEditorApi();
  const { viewport, setViewport } = useEditorStore();
  const reactFlow = useReactFlow();
  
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
  const highlightedNodeSet = useMemo(() => new Set(highlightedNodeIds), [highlightedNodeIds]);
  const highlightedEdgeSet = useMemo(() => new Set(highlightedEdgeIds), [highlightedEdgeIds]);
  const renderedNodes = useMemo(() => {
    return (store.nodes as any[]).map((node: any) => {
      if (!highlightedNodeSet.has(node.id)) {
        return node;
      }
      return {
        ...node,
        style: {
          ...(node.style || {}),
          boxShadow: '0 0 0 3px rgba(245, 158, 11, 0.95), 0 0 0 8px rgba(245, 158, 11, 0.22)',
          borderRadius: 10,
        },
      };
    });
  }, [store.nodes, highlightedNodeSet]);

  useEffect(() => {
    if (!reactFlowInstance || !store.nodes.length || store.isDirty) return;
    const layoutNodeCount = Object.keys(store.currentLayout?.nodes || {}).length;
    if (layoutNodeCount >= store.nodes.length) return;

    // 新版本包含未写入布局的节点时，自动 fitView，避免“已添加但看不到”
    setTimeout(() => {
      reactFlow.fitView({ duration: 500, padding: 0.2 });
    }, 30);
  }, [reactFlow, reactFlowInstance, store.currentLayout, store.isDirty, store.nodes.length]);

  return (
    <div className="flex-1 flex overflow-hidden">
      <Sidebar />
      <div className="flex-1 relative bg-[var(--bg-base)]" ref={reactFlowWrapper}>
        <div className="absolute top-4 left-4 z-10 flex items-center gap-3">
          <button 
            className="flex items-center bg-[var(--bg-elevated)] hover:bg-[var(--bg-surface)] text-[var(--text-primary)] rounded-lg text-sm font-medium transition-all shadow-md mt-1 border border-[var(--border-default)]"
            style={{ padding: '6px 12px', gap: '8px' }}
            onClick={handleClose}
          >
            <ArrowLeft size={16} /> 返回
          </button>
          <button 
            className={`flex items-center rounded-lg text-sm font-semibold transition-all shadow-md mt-1 ${store.isDirty ? 'bg-[#f59e0b] text-white shadow-[#f59e0b/50] hover:brightness-110' : 'bg-[var(--bg-elevated)] text-[var(--text-muted)] cursor-not-allowed border border-[var(--border-default)]'}`}
            style={{ padding: '6px 16px', gap: '8px' }}
            onClick={handleSave}
            disabled={!store.isDirty}
          >
            <Save size={16} /> 保存
          </button>
          {store.isDirty && <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse ml-1" title="有未保存的更改" />}
        </div>
        
        <ReactFlow
          nodes={renderedNodes}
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

            return edges.map(e => {
              const isConnected = connectedEdgeIds.has(e.id);
              const isHighlighted = highlightedEdgeSet.has(e.id);
              const shouldHighlight = isConnected || isHighlighted;
              return {
                ...e,
                animated: shouldHighlight,
                style: shouldHighlight
                  ? {
                      ...(e.style || {}),
                      stroke: '#f59e0b',
                      strokeWidth: isHighlighted ? 3 : 2.5,
                      filter: 'drop-shadow(0 0 2px rgba(245,158,11,0.6))',
                    }
                  : e.style,
              };
            });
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
          <Background
            color={theme === 'dark' ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.04)'}
            gap={24}
            size={2}
            variant={BackgroundVariant.Dots}
          />
          <CustomToolbar theme={theme} onThemeToggle={onThemeToggle} />
          <MiniMap 
            position="bottom-left"
            maskColor={theme === 'dark' ? 'rgba(15, 23, 42, 0.8)' : 'rgba(241, 245, 249, 0.8)'}
            style={{ 
              backgroundColor: theme === 'dark' ? '#0f172a' : '#f8fafc',
              borderRadius: '12px', 
              border: `1px solid ${theme === 'dark' ? '#334155' : '#e2e8f0'}`,
              overflow: 'hidden',
              left: 24,
              bottom: 96,
              boxShadow: 'var(--shadow-lg)',
              width: 320,
              height: 200
            }}
            nodeComponent={({ id, x, y, width, height, selected }) => {
              const node = store.nodes.find((n: any) => n.id === id);
              const palette = nodePalette.find(p => p.type === node?.type);
              if (!palette) return <g />;
              
              return (
                <foreignObject x={x} y={y} width={width} height={height} xmlns="http://www.w3.org/1999/xhtml">
                  <div 
                    className="w-full h-full flex items-center justify-center rounded-2xl shadow-inner transition-transform text-white"
                    style={{
                      backgroundColor: palette.color,
                      borderWidth: selected ? '8px' : '4px',
                      borderColor: selected ? '#ffffff' : 'rgba(255, 255, 255, 0.4)',
                    }}
                  >
                    <palette.icon style={{ width: '45%', height: '45%' }} strokeWidth={3} />
                  </div>
                </foreignObject>
              );
            }}
          />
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
  const [theme, setTheme] = useState<'dark' | 'light'>('light');
  const [agentPanelOpen, setAgentPanelOpen] = useState(false);
  const [agentHighlightedNodeIds, setAgentHighlightedNodeIds] = useState<string[]>([]);
  const [agentHighlightedEdgeIds, setAgentHighlightedEdgeIds] = useState<string[]>([]);

  const handleThemeToggle = useCallback(() => setTheme(p => p === 'dark' ? 'light' : 'dark'), []);

  // Sync theme class on document.body so portal content inherits theme variables
  useEffect(() => {
    document.body.classList.toggle('light', theme === 'light');
    document.body.classList.toggle('dark', theme === 'dark');
  }, [theme]);

  return (
    <div className={`app h-screen w-screen flex flex-col font-sans overflow-hidden transition-colors duration-300 ${theme}`}>
      <header 
        className="h-[60px] border-b border-[var(--border-subtle)] bg-[var(--bg-glass)] backdrop-blur-md flex items-center justify-between shadow-sm z-50"
        style={{ padding: '0 24px' }}
      >
        <div className="flex items-center" style={{ gap: '12px' }}>
          <div 
            className="flex items-center justify-center shadow-md shadow-amber-500/30"
            style={{ 
              background: '#f59e0b',
              width: '32px', height: '32px', borderRadius: '8px' 
            }}
          >
            <Workflow size={18} color="white" strokeWidth={2.5} style={{ filter: 'drop-shadow(0 1px 2px rgba(0,0,0,0.2))' }} />
          </div>
          <h1 className="text-[17px] font-bold tracking-tight text-[var(--text-primary)]">DSL2Py Studio</h1>
        </div>
        <div className="flex items-center" style={{ gap: '16px' }}>
          {error && <span className="text-red-400 text-sm font-medium">{error}</span>}
          <button 
            className="rounded-lg bg-[var(--bg-elevated)] hover:bg-[var(--bg-surface)] text-[var(--text-primary)] transition-colors border border-[var(--border-default)] flex items-center justify-center"
            style={{ padding: '8px', width: '36px', height: '36px' }}
            onClick={handleThemeToggle}
          >
            {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button
            className="rounded-xl bg-[var(--accent-amber)] hover:bg-[#e69100] text-white transition-all flex items-center justify-center shadow-[var(--shadow-glow-amber)]"
            style={{ width: '36px', height: '36px' }}
            onClick={() => setAgentPanelOpen(true)}
            title="AI 修改助手"
          >
            <Bot size={20} />
          </button>
        </div>
      </header>

      {mode === 'list' ? (
        <WorkflowList />
      ) : (
        <ReactFlowProvider>
          <WorkflowEditorContent
            theme={theme}
            onThemeToggle={handleThemeToggle}
            highlightedNodeIds={agentHighlightedNodeIds}
            highlightedEdgeIds={agentHighlightedEdgeIds}
          />
        </ReactFlowProvider>
      )}

      {loading && (
        <div className="fixed inset-0 bg-[var(--bg-glass)]/60 backdrop-blur-sm z-[9999] flex items-center justify-center">
          <Loader2 className="w-10 h-10 animate-spin text-[var(--accent-amber)]" />
        </div>
      )}

      <AgentChatPanel
        isOpen={agentPanelOpen}
        onClose={() => {
          setAgentPanelOpen(false);
          setAgentHighlightedNodeIds([]);
          setAgentHighlightedEdgeIds([]);
        }}
        onHighlightChange={(nodeIds, edgeIds) => {
          setAgentHighlightedNodeIds(nodeIds);
          setAgentHighlightedEdgeIds(edgeIds);
        }}
      />
    </div>
  );
}
