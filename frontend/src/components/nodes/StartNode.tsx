import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface StartNodeProps {
  data: { label: string };
  selected?: boolean;
}

function StartNode({ data, selected }: StartNodeProps) {
  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#22c55e',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #16a34a' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '100px',
        textAlign: 'center',
      }}
    >
      <div style={{ fontSize: '12px', opacity: 0.9 }}>▶</div>
      <div>{data.label}</div>
      <Handle
        type="source"
        position={Position.Right}
        style={{ background: '#16a34a', width: 8, height: 8 }}
      />
    </div>
  );
}

export default memo(StartNode);