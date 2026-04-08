import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface UnknownNodeProps {
  data: { label: string; nodeType: string };
  selected?: boolean;
}

function UnknownNode({ data, selected }: UnknownNodeProps) {
  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#6b7280',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #4b5563' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '120px',
        textAlign: 'center',
        border: '2px dashed #9ca3af',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#4b5563', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>❓ Unknown</div>
      <div>{data.label}</div>
      <div style={{ fontSize: '10px', opacity: 0.7, marginTop: '4px' }}>
        {data.nodeType}
      </div>
      <Handle
        type="source"
        position={Position.Right}
        style={{ background: '#4b5563', width: 8, height: 8 }}
      />
    </div>
  );
}

export default memo(UnknownNode);