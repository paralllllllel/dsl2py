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
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#8b5cf6',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #7c3aed' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '140px',
        textAlign: 'center',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#7c3aed', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>🤖 LLM</div>
      <div>{data.label}</div>
      <div style={{ fontSize: '10px', opacity: 0.7, marginTop: '4px' }}>{modelId}</div>
      <Handle
        type="source"
        position={Position.Right}
        style={{ background: '#7c3aed', width: 8, height: 8 }}
      />
    </div>
  );
}

export default memo(LLMNode);
