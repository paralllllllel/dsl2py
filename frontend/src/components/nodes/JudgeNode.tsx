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
    <div
      style={{
        padding: '12px 16px',
        borderRadius: '8px',
        background: '#f59e0b',
        color: 'white',
        fontWeight: 500,
        boxShadow: selected ? '0 0 0 2px #d97706' : '0 2px 4px rgba(0,0,0,0.1)',
        minWidth: '140px',
        textAlign: 'center',
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        style={{ background: '#d97706', width: 8, height: 8 }}
      />
      <div style={{ fontSize: '12px', opacity: 0.9 }}>⚖️ Judge</div>
      <div>{data.label}</div>
      <div style={{ fontSize: '10px', opacity: 0.7, marginTop: '4px' }}>
        {branchCount} branch{branchCount !== 1 ? 'es' : ''}
      </div>

      {/* 分支输出 */}
      {branches.map((branch, index) => {
        const branchKey = (branch.key || branch.id || `branch_${index}`) as string;
        const isDefault = branchKey === 'default' || branch.is_default;

        return (
          <Handle
            key={branchKey}
            type="source"
            position={Position.Right}
            id={branchKey}
            style={{
              background: isDefault ? '#6b7280' : '#d97706',
              width: 8,
              height: 8,
              top: `${40 + (index + 1) * 20}px`,
            }}
          />
        );
      })}
    </div>
  );
}

export default memo(JudgeNode);