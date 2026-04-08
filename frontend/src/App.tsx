import { useCallback, useEffect, useMemo } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  applyNodeChanges,
  applyEdgeChanges,
  addEdge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import { nodeTypes } from './components/nodes';
import PropertyPanel from './components/PropertyPanel';
import { useEditorStore } from './hooks/useEditorStore';
import { useEditorApi } from './hooks/useApi';
import { dslToRf, rfToDsl } from './utils/adapter';
import type { DSLNodeData } from './types/reactflow';
import { Save, ArrowLeft } from './components/Icons';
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
    return <div className="workflow-list"><p>加载中...</p></div>;
  }

  return (
    <div className="workflow-list">
      <h2>工作流列表</h2>
      {error && <div className="error-banner">{error}</div>}
      <div className="workflow-grid">
        {workflows.map((wf) => (
          <div
            key={wf.path}
            className="workflow-card"
            onClick={() => handleSelectWorkflow(wf.path, wf.name)}
          >
            <h3>{wf.name}</h3>
            <p>{wf.directory}/{wf.path.split('/').pop()}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function WorkflowEditor() {
  const store = useEditorStore();
  const api = useEditorApi();
  const { viewport, setViewport } = useEditorStore();

  // 处理节点变化
  const handleNodesChange = useCallback((changes: any[]) => {
    const updatedNodes = applyNodeChanges(changes, store.nodes as any[]);
    store.setNodes(updatedNodes);
  }, [store]);

  // 处理边变化
  const handleEdgesChange = useCallback((changes: any[]) => {
    const updatedEdges = applyEdgeChanges(changes, store.edges as any[]);
    store.setEdges(updatedEdges);
  }, [store]);

  // 处理新连线（拖拽连线后松手）
  const handleConnect = useCallback((connection: any) => {
    const updatedEdges = addEdge(
      {
        ...connection,
        id: `edge-${connection.source}-${connection.sourceHandle || 'out'}-${connection.target}-${connection.targetHandle || 'in'}-${Date.now()}`,
        data: {},
      },
      store.edges as any[]
    );
    store.setEdges(updatedEdges);
  }, [store]);

  // 处理节点选择
  const handleNodeClick = useCallback((_: any, node: any) => {
    store.setSelectedNodeId(node.id);
  }, [store]);

  // 处理画布点击
  const handlePaneClick = useCallback(() => {
    store.setSelectedNodeId(null);
  }, [store]);

  // 更新节点
  const handleUpdateNode = useCallback((nodeId: string, data: Partial<DSLNodeData>) => {
    const updatedNodes = (store.nodes as any[]).map((node: any) => {
      if (node.id === nodeId) {
        return { ...node, data: { ...node.data, ...data } };
      }
      return node;
    });
    store.setNodes(updatedNodes);
  }, [store]);

  // 保存工作流
  const handleSave = useCallback(async () => {
    if (!store.currentPath || !store.originalDsl) return;

    const { dsl, layout } = rfToDsl(
      store.nodes as any,
      store.edges as any,
      store.originalDsl,
      store.viewport
    );

    try {
      await api.saveWorkflow(store.currentPath, dsl, layout);
      store.setDirty(false);
    } catch (e) {
      console.error('Save failed:', e);
    }
  }, [store, api]);

  // 关闭工作流
  const handleClose = useCallback(() => {
    if (store.isDirty) {
      if (!confirm('有未保存的更改，确定要关闭吗？')) {
        return;
      }
    }
    store.closeWorkflow();
  }, [store]);

  const selectedNode = useMemo(() => {
    return (store.nodes as any[]).find((n) => n.id === store.selectedNodeId) || null;
  }, [store.nodes, store.selectedNodeId]);

  return (
    <div className="main">
      <div className="canvas-container">
        <div className="toolbar">
          <button className="btn btn-secondary" onClick={handleClose}>
            <ArrowLeft size={14} /> 返回
          </button>
          <button
            className="btn btn-primary"
            onClick={handleSave}
            disabled={!store.isDirty}
          >
            <Save size={14} /> 保存
          </button>
          {store.isDirty && <span className="dirty-indicator" title="有未保存的更改" />}
        </div>

        <ReactFlow
          nodes={store.nodes as any[]}
          edges={store.edges as any[]}
          onNodesChange={handleNodesChange}
          onEdgesChange={handleEdgesChange}
          onConnect={handleConnect}
          onNodeClick={handleNodeClick}
          onPaneClick={handlePaneClick}
          nodeTypes={nodeTypes as any}
          viewport={viewport}
          onViewportChange={(vp: any) => setViewport(vp)}
          style={{ background: 'var(--bg-primary)' }}
          fitView
        >
          <Background color="#2a2a4a" gap={20} />
          <Controls style={{ background: 'var(--bg-secondary)', borderColor: 'var(--border)' }} />
          <MiniMap
            style={{ background: 'var(--bg-secondary)', borderColor: 'var(--border)' }}
            nodeColor={(node: any) => {
              switch (node.type) {
                case 'Start': return '#22c55e';
                case 'End': return '#ef4444';
                case 'LLM': return '#8b5cf6';
                case 'Judge': return '#f59e0b';
                case 'Script': return '#3b82f6';
                default: return '#6b7280';
              }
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

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1>DSL2Py 工作流编辑器</h1>
        </div>
        <div className="header-right">
          {error && <span style={{ color: '#ef4444', fontSize: '14px' }}>{error}</span>}
        </div>
      </header>

      {mode === 'list' ? <WorkflowList /> : <WorkflowEditor />}

      {loading && (
        <div className="loading-overlay">
          <div className="loading-spinner" />
        </div>
      )}
    </div>
  );
}
