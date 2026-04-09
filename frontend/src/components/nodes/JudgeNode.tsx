import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';

interface BranchData {
  key?: string;
  id?: string;
  is_default?: boolean;
}

interface JudgeNodeProps {
  data: {
    label: string;
    config?: Record<string, unknown>;
  };
  selected?: boolean;
}

function JudgeNode({ data, selected }: JudgeNodeProps) {
  const config = data.config || {};
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const branches = (nodeParam.branches as BranchData[]) || [];
  const branchCount = branches.length;

  return (
    <div className={`flow-node flow-node-judge ${selected ? 'selected' : ''}`}>
      <Handle
        type="target"
        position={Position.Left}
        className="flow-handle flow-handle-target"
      />
      <div className="flow-node-label">JUDGE</div>
      <div className="flow-node-title">{data.label}</div>
      <div className="flow-node-badge">{branchCount} branch{branchCount !== 1 ? 'es' : ''}</div>

      {branches.map((branch, index) => {
        const branchKey = (branch.key || branch.id || `branch_${index}`) as string;
        const isDefault = branchKey === 'default' || branch.is_default;

        return (
          <Handle
            key={branchKey}
            type="source"
            position={Position.Right}
            id={branchKey}
            className={`flow-handle flow-handle-source ${isDefault ? 'flow-handle-default' : ''}`}
            style={{ top: `${50 + (index + 1) * 24}px` }}
          />
        );
      })}
    </div>
  );
}

export default memo(JudgeNode);
