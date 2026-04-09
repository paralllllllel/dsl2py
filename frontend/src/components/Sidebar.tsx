import { Play, Square, Cpu, GitBranch, Variable, Code2 } from 'lucide-react';

export const nodePalette = [
  { type: 'Start', label: 'Start (入口)', icon: Play, color: 'text-green-400', bg: 'bg-green-400/10', border: 'border-green-400/20' },
  { type: 'End', label: 'End (出口)', icon: Square, color: 'text-red-400', bg: 'bg-red-400/10', border: 'border-red-400/20' },
  { type: 'LLM', label: 'LLM (大语言模型)', icon: Cpu, color: 'text-purple-400', bg: 'bg-purple-400/10', border: 'border-purple-400/20' },
  { type: 'Judge', label: 'Judge (逻辑分支)', icon: GitBranch, color: 'text-amber-400', bg: 'bg-amber-400/10', border: 'border-amber-400/20' },
  { type: 'VariableHandle', label: 'Variable (变量处理)', icon: Variable, color: 'text-cyan-400', bg: 'bg-cyan-400/10', border: 'border-cyan-400/20' },
  { type: 'Script', label: 'Script (Python脚本)', icon: Code2, color: 'text-blue-400', bg: 'bg-blue-400/10', border: 'border-blue-400/20' },
];

export default function Sidebar() {
  const onDragStart = (event: React.DragEvent, nodeType: string, label: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.setData('application/label', label);
    event.dataTransfer.effectAllowed = 'move';
  };

  return (
    <div className="side-panel">
      <div className="side-panel-header">
        <h3>组件库 COMPONENTS</h3>
      </div>
      <div className="side-panel-content" style={{ display: 'flex', flexDirection: 'column', gap: '12px', padding: '16px' }}>
        {nodePalette.map((n) => (
          <div
            key={n.type}
            className={`flex items-center rounded-xl cursor-grab active:cursor-grabbing border ${n.border} ${n.bg} hover:bg-[var(--bg-elevated)] transition-all duration-300 hover:shadow-lg hover:-translate-y-0.5 group`}
            style={{ padding: '12px 16px', gap: '14px' }}
            onDragStart={(e) => onDragStart(e, n.type, n.label)}
            draggable
          >
            <div 
              className={`rounded-lg border ${n.border} bg-[var(--bg-base)] ${n.color} shadow-inner transition-transform duration-300 group-hover:scale-110 flex items-center justify-center`}
              style={{ padding: '8px', width: '34px', height: '34px' }}
            >
              <n.icon size={18} strokeWidth={2.5} />
            </div>
            <span className="text-[13px] font-semibold tracking-wide text-[var(--text-primary)]">{n.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
