import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface VariableHandleNodeProps {
  data: { label: string };
  selected?: boolean;
}

function VariableHandleNode({ data, selected }: VariableHandleNodeProps) {
  return (
    <div className={`flow-node flow-node-variable ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">VARIABLE</div>
      <div className="flow-node-title">{data.label}</div>
      <Handle
        type="source"
        position={Position.Right}
        className="flow-handle flow-handle-source"
      />
    </div>
  );
}

export default memo(VariableHandleNode);
