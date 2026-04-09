import { memo } from 'react';
import { useReactFlow } from '@xyflow/react';
import { useEditorStore } from '../hooks/useEditorStore';
import { Wand2 } from 'lucide-react';

interface CustomToolbarProps {
  theme: 'dark' | 'light';
  onThemeToggle: () => void;
}

function CustomToolbar({ theme, onThemeToggle }: CustomToolbarProps) {
  const { zoomIn, zoomOut, fitView } = useReactFlow();
  const autoLayout = useEditorStore(state => state.autoLayout);

  return (
    <div className="custom-toolbar">
      <button
        className="toolbar-btn text-[var(--accent-amber)]"
        onClick={() => {
          autoLayout();
          setTimeout(() => fitView({ duration: 600, padding: 0.2 }), 50); // wait for state update to finish
        }}
        title="自动排版 (一键重组布局)"
      >
        <Wand2 size={16} strokeWidth={2.5} />
      </button>
      <div className="toolbar-divider" />
      <button
        className="toolbar-btn"
        onClick={() => zoomIn()}
        title="放大"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <circle cx="11" cy="11" r="8" />
          <path d="M21 21l-4.35-4.35M11 8v6M8 11h6" />
        </svg>
      </button>
      <button
        className="toolbar-btn"
        onClick={() => zoomOut()}
        title="缩小"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <circle cx="11" cy="11" r="8" />
          <path d="M21 21l-4.35-4.35M8 11h6" />
        </svg>
      </button>
      <button
        className="toolbar-btn"
        onClick={() => fitView({ duration: 400, padding: 0.2 })}
        title="适应画布"
      >
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7" />
        </svg>
      </button>
      <div className="toolbar-divider" />
      <button
        className="toolbar-btn theme-toggle"
        onClick={onThemeToggle}
        title={theme === 'dark' ? '切换亮色主题' : '切换暗色主题'}
      >
        {theme === 'dark' ? (
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <circle cx="12" cy="12" r="5" />
            <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
          </svg>
        )}
      </button>
    </div>
  );
}

export default memo(CustomToolbar);
