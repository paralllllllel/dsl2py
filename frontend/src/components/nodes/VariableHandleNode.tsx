import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { Variable, MoreHorizontal } from 'lucide-react';

interface VariableHandleNodeProps {
  data: { label: string };
  selected?: boolean;
}

function VariableHandleNode({ data, selected }: VariableHandleNodeProps) {
  return (
    <div 
      className={`flow-node group ${selected ? 'selected' : ''}`} 
      style={{ 
        padding: 0, 
        width: '240px', 
        borderColor: selected ? 'var(--node-variable)' : 'var(--border-default)',
        background: 'var(--bg-surface)' 
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#06b6d4] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '28px', left: '-7px' }}
      />

      <div 
        className="flex items-center justify-between border-b border-[var(--border-subtle)]"
        style={{ padding: '12px 16px' }}
      >
        <div className="flex items-center overflow-hidden" style={{ gap: '12px' }}>
          <div
            className="flex-shrink-0 rounded-lg shadow-inner transition-transform duration-300 group-hover:scale-110 flex items-center justify-center text-white"
            style={{ padding: '8px', width: '34px', height: '34px', backgroundColor: '#06b6d4' }}
          >
            <Variable size={18} strokeWidth={3} />
          </div>
          <div className="font-semibold text-[14px] text-[var(--text-primary)] tracking-tight truncate">{data.label}</div>
        </div>
        <div className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer transition-colors rounded-md hover:bg-[var(--bg-elevated)]" style={{ padding: '4px' }}>
          <MoreHorizontal size={18} />
        </div>
      </div>
      
      <div className="flex flex-col" style={{ padding: '12px 16px' }}>
         <div className="text-[12px] font-medium text-[var(--text-secondary)]">Variable Access</div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#06b6d4] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '50%', right: '-7px' }}
      />
    </div>
  );
}

export default memo(VariableHandleNode);
