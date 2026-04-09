import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface UnknownNodeProps {
  data: { label: string; nodeType: string };
  selected?: boolean;
}

function UnknownNode({ data, selected }: UnknownNodeProps) {
  return (
    <div className={`flow-node flow-node-unknown ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">UNKNOWN</div>
      <div className="flow-node-title">{data.label}</div>
      <div className="flow-node-badge">{data.nodeType}</div>
      <Handle
        type="source"
        position={Position.Right}
        className="flow-handle flow-handle-source"
      />
    </div>
  );
}

export default memo(UnknownNode);
