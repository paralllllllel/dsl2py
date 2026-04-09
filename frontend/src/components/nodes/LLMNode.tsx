import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { Sparkles, MoreHorizontal } from 'lucide-react';

interface LLMNodeProps {
  data: {
    label: string;
    config?: Record<string, unknown>;
  };
  selected?: boolean;
}

function LLMNode({ data, selected }: LLMNodeProps) {
  const config = data.config || {};
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const modelConfig = (nodeParam.modelConfig as Record<string, unknown>) || {};
  const model = (nodeParam.model as Record<string, unknown>) || {};
  const modelId = (model.model as string) || (modelConfig.modelId as string) || 'No model configured';

  return (
    <div 
      className={`flow-node group ${selected ? 'selected' : ''}`} 
      style={{ 
        padding: 0, 
        width: '240px', 
        borderColor: selected ? 'var(--node-llm)' : 'var(--border-default)',
        background: 'var(--bg-surface)' 
      }}
    >
      <Handle
        type="target"
        position={Position.Left}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#a855f7] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '28px', left: '-7px' }}
      />

      <div 
        className="flex items-center justify-between border-b border-[var(--border-subtle)]"
        style={{ padding: '12px 16px' }}
      >
        <div className="flex items-center overflow-hidden" style={{ gap: '12px' }}>
          <div className="flex-shrink-0 flex items-center justify-center w-7 h-7 rounded-lg bg-[#a855f7] text-white shadow-sm shadow-purple-500/20">
            <Sparkles size={16} strokeWidth={2.5} />
          </div>
          <div className="font-semibold text-[14px] text-[var(--text-primary)] tracking-tight truncate">{data.label}</div>
        </div>
        <div className="text-[var(--text-muted)] hover:text-[var(--text-primary)] cursor-pointer transition-colors rounded-md hover:bg-[var(--bg-elevated)]" style={{ padding: '4px' }}>
          <MoreHorizontal size={18} />
        </div>
      </div>
      
      <div className="flex flex-col" style={{ padding: '12px 16px' }}>
         <div 
            className="text-[12px] font-medium text-[var(--node-llm)] bg-[rgba(168,85,247,0.1)] rounded-md border border-[rgba(168,85,247,0.2)] truncate flex items-center" 
            style={{ padding: '6px 10px', gap: '6px' }}
         >
           <div className="w-1.5 h-1.5 rounded-full bg-[#a855f7] flex-shrink-0" />
           {modelId}
         </div>
      </div>

      <Handle
        type="source"
        position={Position.Right}
        className="!w-3.5 !h-3.5 !border-[2.5px] !border-[#a855f7] !bg-[var(--bg-base)] hover:!scale-125 transition-transform"
        style={{ top: '50%', right: '-7px' }}
      />
    </div>
  );
}

export default memo(LLMNode);
