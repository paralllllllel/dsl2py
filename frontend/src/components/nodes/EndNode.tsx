import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface EndNodeProps {
  data: { label: string };
  selected?: boolean;
}

function EndNode({ data, selected }: EndNodeProps) {
  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#ef4444',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #dc2626' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '100px',
        textAlign: 'center',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#dc2626', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>■</div>
      <div>{data.label}</div>
    </div>
  );
}

export default memo(EndNode);