import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface LLMNodeProps {
  data: {
    label: string;
    config?: Record<string, unknown>;
  };
  selected?: boolean;
}

function LLMNode({ data, selected }: LLMNodeProps) {
  const config = data.config || {};
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const modelConfig = (nodeParam.modelConfig as Record<string, unknown>) || {};
  const model = (nodeParam.model as Record<string, unknown>) || {};
  const modelId = (model.model as string) || (modelConfig.modelId as string) || 'unknown';

  return (
    <div className={`flow-node flow-node-llm ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">LLM</div>
      <div className="flow-node-title">{data.label}</div>
      <div className="flow-node-badge">{modelId}</div>
      <Handle
        type="source"
        position={Position.Right}
        className="flow-handle flow-handle-source"
      />
    </div>
  );
}

export default memo(LLMNode);
