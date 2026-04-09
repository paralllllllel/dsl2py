import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface StartNodeProps {
  data: { label: string };
  selected?: boolean;
}

function StartNode({ data, selected }: StartNodeProps) {
  return (
    <div className={`flow-node flow-node-start ${selected ? 'selected' : ''}`}>
      <Handle
        type="source"
        position={Position.Right}
        className="flow-handle flow-handle-source"
      />
      <div className="flow-node-label">START</div>
      <div className="flow-node-title">{data.label}</div>
    </div>
  );
}

export default memo(StartNode);
