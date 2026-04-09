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
    <div className={`flow-node flow-node-script ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">SCRIPT</div>
      <div className="flow-node-title">{data.label}</div>
      {code && <div className="flow-node-badge">{code.substring(0, 15)}...</div>}
      <Handle
        type="source"
        position={Position.Right}
        className="flow-handle flow-handle-source"
      />
    </div>
  );
}

export default memo(ScriptNode);
