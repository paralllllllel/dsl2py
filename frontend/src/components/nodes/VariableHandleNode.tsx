import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface VariableHandleNodeProps {
  data: { label: string };
  selected?: boolean;
}

function VariableHandleNode({ data, selected }: VariableHandleNodeProps) {
  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#06b6d4',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #0891b2' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '120px',
        textAlign: 'center',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#0891b2', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>🔗 Variable</div>
      <div>{data.label}</div>
      <Handle
        type="source"
        position={Position.Right}
        style={{ background: '#0891b2', width: 8, height: 8 }}
      />
    </div>
  );
}

export default memo(VariableHandleNode);