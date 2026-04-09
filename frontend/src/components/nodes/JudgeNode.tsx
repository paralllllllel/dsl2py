import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { GitBranch, MoreHorizontal, Plus } from 'lucide-react';

interface BranchData {
  key?: string;
  id?: string;
  is_default?: boolean;
  label?: string;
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
  
  return (
    <div 
      className={`flow-node group ${selected ? 'selected' : ''}`} 
      style={{ 
        padding: 0, 
        width: '240px', 
        borderColor: selected ? 'var(--node-judge)' : 'var(--border-default)',
        background: 'var(--bg-surface)' 
      }}
    >
      {/* Node Header */}
      <div 
        className="flex items-center justify-between border-b border-[var(--border-subtle)]"
        style={{ padding: '12px 16px' }}
      >
        <div className="flex items-center overflow-hidden" style={{ gap: '12px' }}>
          <div
            className="flex-shrink-0 rounded-lg shadow-inner transition-transform duration-300 group-hover:scale-110 flex items-center justify-center text-white"
            style={{ padding: '8px', width: '34px', height: '34px', backgroundColor: '#f59e0b' }}
          >
            <GitBranch size={18} strokeWidth={3} />
          </div>
          <div className="font-semibold text-[14px] text-[var(--text-primary)] tracking-tight truncate">{data.label}</div>
        </div>
        <div className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer transition-colors rounded-md hover:bg-[var(--bg-elevated)]" style={{ padding: '4px' }}>
          <MoreHorizontal size={18} />
        </div>
      </div>
      
      {/* Target Handle */}
      <Handle
        type="target"
        position={Position.Left}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#8b5cf6] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '28px', left: '-7px' }}
      />
      
      {/* Branch List */}
      <div className="flex flex-col gap-2" style={{ padding: '12px' }}>
        {branches.length === 0 && (
          <div className="text-xs text-[var(--text-muted)] text-center py-2">No branches configured</div>
        )}
        
        {branches.map((branch, index) => {
          const branchKey = (branch.key || branch.id || `branch_${index}`) as string;
          const isDefault = branchKey.toLowerCase() === 'default' || branch.is_default;
          const displayName = branch.label || (branchKey === 'default' ? '默认' : branchKey);

          return (
            <div 
              key={branchKey} 
              className="relative flex items-center justify-between bg-[var(--bg-elevated)] hover:bg-[var(--border-subtle)] transition-colors rounded-xl border border-transparent hover:border-[var(--border-default)]"
              style={{ padding: '6px 32px 6px 14px', borderRadius: '6px' }}
            >
              <span className="text-[13px] font-medium text-[var(--text-secondary)]">{displayName}</span>
              <span className="text-[11px] font-bold text-[var(--text-muted)] mt-0.5 tracking-wider font-mono">
                {isDefault ? 'ELSE' : 'IF'}
              </span>
              
              {/* Source Handle right edge of the row */}
              <Handle
                type="source"
                position={Position.Right}
                id={branchKey}
                className="!w-[18px] !h-[18px] !border-[2px] !border-[#8b5cf6] !bg-[#ede9fe] text-[#8b5cf6] flex items-center justify-center transition-all hover:!scale-110 cursor-crosshair z-10"
                style={{ top: '50%', transform: 'translateY(-50%)', right: '-9px' }}
              >
                <Plus size={12} strokeWidth={3} className="opacity-80" />
              </Handle>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default memo(JudgeNode);
