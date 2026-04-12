import { Play, Square, Cpu, GitBranch, Variable, Code2 } from 'lucide-react';

export const nodePalette = [
  { type: 'Start', label: '入口 (Start)', icon: Play, color: '#10b981' },
  { type: 'End', label: '出口 (End)', icon: Square, color: '#f43f5e' },
  { type: 'LLM', label: '大语言模型 (LLM)', icon: Cpu, color: '#a855f7' },
  { type: 'Judge', label: '逻辑分支 (Judge)', icon: GitBranch, color: '#f59e0b' },
  { type: 'VariableHandle', label: '变量处理 (Variable)', icon: Variable, color: '#06b6d4' },
  { type: 'Script', label: 'Python脚本 (Script)', icon: Code2, color: '#3b82f6' },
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
            className="flex items-center rounded-xl cursor-grab active:cursor-grabbing hover:bg-[var(--bg-elevated)] transition-all duration-300 hover:shadow-md hover:-translate-y-0.5 group bg-[var(--bg-base)]"
            style={{ 
              padding: '12px 16px', 
              gap: '14px',
              border: '1px solid var(--border-default)',
              width: '240px'
            }}
            onDragStart={(e) => onDragStart(e, n.type, n.label)}
            draggable
          >
            <div 
              className="rounded-lg shadow-inner transition-transform duration-300 group-hover:scale-110 flex items-center justify-center text-white"
              style={{ 
                padding: '8px', 
                width: '34px', 
                height: '34px',
                backgroundColor: n.color
              }}
            >
              <n.icon size={18} strokeWidth={3} />
            </div>
            <span className="text-[14px] font-medium tracking-wide text-[var(--text-primary)]">{n.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
