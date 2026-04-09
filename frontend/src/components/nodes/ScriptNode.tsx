import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { Code2, MoreHorizontal } from 'lucide-react';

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
    <div 
      className={`flow-node group ${selected ? 'selected' : ''}`} 
      style={{ 
        padding: 0, 
        width: '240px', 
        borderColor: selected ? 'var(--node-script)' : 'var(--border-default)',
        background: 'var(--bg-surface)' 
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#3b82f6] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '28px', left: '-7px' }}
      />

      <div 
        className="flex items-center justify-between border-b border-[var(--border-subtle)]"
        style={{ padding: '12px 16px' }}
      >
        <div className="flex items-center overflow-hidden" style={{ gap: '12px' }}>
          <div
            className="flex-shrink-0 rounded-lg shadow-inner transition-transform duration-300 group-hover:scale-110 flex items-center justify-center text-white"
            style={{ padding: '8px', width: '34px', height: '34px', backgroundColor: '#3b82f6' }}
          >
            <Code2 size={18} strokeWidth={3} />
          </div>
          <div className="font-semibold text-[14px] text-[var(--text-primary)] tracking-tight truncate">{data.label}</div>
        </div>
        <div className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer transition-colors rounded-md hover:bg-[var(--bg-elevated)]" style={{ padding: '4px' }}>
          <MoreHorizontal size={18} />
        </div>
      </div>
      
      <div className="flex flex-col" style={{ padding: '12px 16px' }}>
         <div 
            className="text-[11px] font-mono font-medium text-[var(--text-muted)] bg-[var(--bg-elevated)] rounded-md border border-[var(--border-subtle)] truncate" 
            style={{ padding: '6px 10px' }}
         >
           <span className="opacity-60 mr-2">def</span>
           {code ? (code.length > 18 ? code.substring(0, 18) + '...' : code) : 'main():'}
         </div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#3b82f6] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '50%', right: '-7px' }}
      />
    </div>
  );
}

export default memo(ScriptNode);
