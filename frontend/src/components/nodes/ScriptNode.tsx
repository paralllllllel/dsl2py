import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface ScriptNodeProps {
  data: {
    label: string;
    config?: Record<string, unknown>;
  };
  selected?: boolean;
}

function ScriptNode({ data, selected }: ScriptNodeProps) {
  const config = data.config || {};
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const code = (nodeParam.code as string) || '';

  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#3b82f6',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #2563eb' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '140px',
        textAlign: 'center',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#2563eb', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>📜 Script</div>
      <div>{data.label}</div>
      {code && (
        <div style={{ fontSize: '9px', opacity: 0.7, marginTop: '4px', maxWidth: '120px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {code.substring(0, 20)}...
        </div>
      )}
      <Handle
        type="source"
        position={Position.Right}
        style={{ background: '#2563eb', width: 8, height: 8 }}
      />
    </div>
  );
}

export default memo(ScriptNode);