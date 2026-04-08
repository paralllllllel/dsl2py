import { useCallback, useMemo } from 'react';
import { X } from './Icons';
import type { DSLNodeData, DSLNodeType } from '../types/reactflow';

interface NodeData {
  id: string;
  data: DSLNodeData;
}

interface PropertyPanelProps {
  selectedNode: NodeData | null;
  onUpdateNode: (nodeId: string, data: Partial<DSLNodeData>) => void;
  onClose: () => void;
}

function PropertyPanel({ selectedNode, onUpdateNode, onClose }: PropertyPanelProps) {
  const handleLabelChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    if (!selectedNode) return;
    onUpdateNode(selectedNode.id, { label: e.target.value });
  }, [selectedNode, onUpdateNode]);

  const config = useMemo(() => {
    if (!selectedNode) return {};
    return selectedNode.data.config || {};
  }, [selectedNode]);

  const handleConfigChange = useCallback((path: string, value: unknown) => {
    if (!selectedNode) return;
    const newConfig = { ...config };
    const keys = path.split('.');
    let current = newConfig;
    for (let i = 0; i < keys.length - 1; i++) {
      const key = keys[i];
      if (!(key in current)) {
        current[key] = {};
      }
      current = current[key] as Record<string, unknown>;
    }
    current[keys[keys.length - 1]] = value;
    onUpdateNode(selectedNode.id, { config: newConfig });
  }, [selectedNode, config, onUpdateNode]);

  if (!selectedNode) {
    return (
      <div className="side-panel">
        <div className="side-panel-header">
          <h3>属性</h3>
        </div>
        <div className="side-panel-empty">
          选择节点以编辑属性
        </div>
      </div>
    );
  }

  const nodeType = selectedNode.data.nodeType;

  return (
    <div className="side-panel">
      <div className="side-panel-header">
        <h3>{NODE_TYPE_LABELS[nodeType] || '节点'} 属性</h3>
        <button className="btn btn-icon" onClick={onClose}>
          <X size={16} />
        </button>
      </div>
      <div className="side-panel-content">
        <div className="form-group">
          <label>节点 ID</label>
          <input type="text" value={selectedNode.id} disabled />
        </div>

        <div className="form-group">
          <label>显示名称</label>
          <input
            type="text"
            value={selectedNode.data.label}
            onChange={handleLabelChange}
          />
        </div>

        <div className="form-group">
          <label>类型</label>
          <input type="text" value={nodeType} disabled />
        </div>

        <hr style={{ borderColor: 'var(--border)', margin: '16px 0' }} />

        {renderTypeSpecificFields(nodeType, config, handleConfigChange)}
      </div>
    </div>
  );
}

const NODE_TYPE_LABELS: Record<DSLNodeType, string> = {
  Start: '开始',
  End: '结束',
  LLM: 'LLM',
  Judge: '判断',
  Script: '脚本',
  VariableHandle: '变量',
  Unknown: '未知',
};

function renderTypeSpecificFields(
  nodeType: DSLNodeType,
  config: Record<string, unknown>,
  onChange: (path: string, value: unknown) => void
) {
  switch (nodeType) {
    case 'LLM':
      return <LLMFields config={config} onChange={onChange} />;
    case 'Judge':
      return <JudgeFields config={config} />;
    case 'Script':
      return <ScriptFields config={config} onChange={onChange} />;
    default:
      return (
        <div style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
          此节点类型暂无可编辑属性
        </div>
      );
  }
}

interface FieldsProps {
  config: Record<string, unknown>;
  onChange?: (path: string, value: unknown) => void;
}

function LLMFields({ config, onChange }: FieldsProps) {
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const prompt = (nodeParam.prompt as Record<string, string>) || {};
  const model = (nodeParam.model as Record<string, unknown>) || {};

  return (
    <>
      <div className="form-group">
        <label>System Prompt</label>
        <textarea
          value={prompt.system || ''}
          onChange={(e) => onChange?.('nodeParam.prompt.system', e.target.value)}
          placeholder="系统提示词..."
        />
      </div>
      <div className="form-group">
        <label>User Prompt</label>
        <textarea
          value={prompt.user || ''}
          onChange={(e) => onChange?.('nodeParam.prompt.user', e.target.value)}
          placeholder="用户提示词..."
        />
      </div>
      <div className="form-group">
        <label>模型</label>
        <input
          type="text"
          value={(model.model as string) || ''}
          onChange={(e) => onChange?.('nodeParam.model.model', e.target.value)}
          placeholder="e.g., qwen-max"
        />
      </div>
    </>
  );
}

function JudgeFields({ config }: { config: Record<string, unknown> }) {
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const branches = (nodeParam.branches as Array<Record<string, unknown>>) || [];

  return (
    <>
      <div className="form-group">
        <label>分支数量</label>
        <input type="text" value={branches.length} disabled />
      </div>
      {branches.length > 0 && (
        <div className="form-group">
          <label>分支列表</label>
          <div style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
            {branches.map((branch, i) => {
              const key = (branch.key || branch.id || `branch_${i}`) as string;
              return (
                <div key={i} style={{ padding: '4px 0', borderBottom: '1px solid var(--border)' }}>
                  {key}
                </div>
              );
            })}
          </div>
        </div>
      )}
      <p style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
        分支详情编辑即将推出
      </p>
    </>
  );
}

function ScriptFields({ config, onChange }: FieldsProps) {
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const code = (nodeParam.code as string) || '';

  return (
    <>
      <div className="form-group">
        <label>代码</label>
        <textarea
          value={code}
          onChange={(e) => onChange?.('nodeParam.code', e.target.value)}
          placeholder="def main(): ..."
          style={{ fontFamily: 'monospace', minHeight: '120px' }}
        />
      </div>
    </>
  );
}

export default PropertyPanel;