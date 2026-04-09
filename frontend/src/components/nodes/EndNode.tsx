import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface EndNodeProps {
  data: { label: string };
  selected?: boolean;
}

function EndNode({ data, selected }: EndNodeProps) {
  return (
    <div className={`flow-node flow-node-end ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">END</div>
      <div className="flow-node-title">{data.label}</div>
    </div>
  );
}

export default memo(EndNode);
