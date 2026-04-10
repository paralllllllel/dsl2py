import { useState, useCallback, useRef, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { useAgentApi } from '../hooks/useAgentApi';
import { useEditorApi } from '../hooks/useApi';
import { useEditorStore } from '../hooks/useEditorStore';
import { previewPatch, getHighlightedNodeIds, getHighlightedEdgeIds, getChangeColor, describePatchOperation } from '../utils/patchEngine';
import type { AgentPlanRequest, AgentPlanResponse, ChatMessage, PatchOperation } from '../types/agent';
import type { DSL } from '../types/dsl';
import { Send, X, Check, AlertTriangle, Loader2, ChevronRight, Undo2, Bot } from 'lucide-react';

interface AgentChatPanelProps {
  isOpen: boolean;
  onClose: () => void;
  onHighlightChange?: (nodeIds: string[], edgeIds: string[]) => void;
}

export default function AgentChatPanel({ isOpen, onClose, onHighlightChange }: AgentChatPanelProps) {
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [currentPlan, setCurrentPlan] = useState<AgentPlanResponse | null>(null);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [isApplying, setIsApplying] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { chatMessage, confirmEdit, planModification, loading } = useAgentApi();
  const editorApi = useEditorApi();
  const store = useEditorStore();

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  const getCurrentDsl = useCallback(async (): Promise<DSL | null> => {
    if (!store.originalDsl) return null;
    const { rfToDsl } = await import('../utils/adapter');
    const { dsl } = rfToDsl(
      store.nodes as any,
      store.edges as any,
      store.originalDsl,
      store.viewport
    );
    return dsl;
  }, [store.nodes, store.edges, store.originalDsl, store.viewport]);

  const handleSend = useCallback(async () => {
    if (!input.trim() || !store.originalDsl) return;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: input.trim(),
      timestamp: Date.now(),
    };

    setMessages(prev => [...prev, userMessage]);
    setInput('');
    setCurrentPlan(null);

    // Add loading message
    const loadingMessage: ChatMessage = {
      id: `loading-${Date.now()}`,
      role: 'agent',
      content: '正在分析需求...',
      timestamp: Date.now(),
      isLoading: true,
    };
    setMessages(prev => [...prev, loadingMessage]);

    try {
      const currentDsl = await getCurrentDsl();
      if (!currentDsl) {
        throw new Error('当前工作流不可用');
      }

      const workflowKey = store.currentPath
        ? (store.currentPath.endsWith('.yml') || store.currentPath.endsWith('.yaml')
          ? store.currentPath.split('/').pop()?.replace(/\.(yml|yaml)$/i, '') || store.currentPath
          : store.currentPath)
        : (store.currentName || 'default_workflow');

      const chatResponse = await chatMessage({
        conversation_id: conversationId || undefined,
        workflow_key: workflowKey,
        message: userMessage.content,
        dsl: currentDsl,
      });

      // Replace loading message with actual response
      setMessages(prev => prev.map(msg =>
        msg.id === loadingMessage.id
          ? {
              ...msg,
              role: 'agent',
              content: chatResponse.reply,
              timestamp: Date.now(),
              isLoading: false,
            }
          : msg
      ));

      setConversationId(chatResponse.conversation_id);

      if (chatResponse.edit_instruction) {
        const request: AgentPlanRequest = {
          message: chatResponse.edit_instruction.goal,
          dsl: currentDsl,
          layout: store.currentLayout || undefined,
          selection: store.selectedNodeId ? { node_ids: [store.selectedNodeId] } : undefined,
        };
        const response = await planModification(request);
        setMessages(prev => prev.map(msg =>
          msg.id === loadingMessage.id
            ? {
                ...msg,
                role: 'agent',
                content: chatResponse.reply,
                timestamp: Date.now(),
                planResponse: response,
                isLoading: false,
              }
            : msg
        ));
        setCurrentPlan(response);
      } else {
        setCurrentPlan(null);
      }

      if (chatResponse.warnings?.length) {
        setMessages(prev => ([
          ...prev,
          {
            id: `warn-${Date.now()}`,
            role: 'system',
            content: chatResponse.warnings.join('\n'),
            timestamp: Date.now(),
              isLoading: false,
            }
        ]));
      }
    } catch (e) {
      // Replace loading message with error
      setMessages(prev => prev.map(msg =>
        msg.id === loadingMessage.id
          ? {
              ...msg,
              role: 'agent',
              content: `错误: ${e instanceof Error ? e.message : '未知错误'}`,
              timestamp: Date.now(),
              isLoading: false,
            }
          : msg
      ));
    }
  }, [input, store.originalDsl, store.currentPath, store.currentName, store.currentLayout, store.selectedNodeId, chatMessage, conversationId, planModification, getCurrentDsl]);

  const handleApply = useCallback(async () => {
    if (!conversationId || !store.originalDsl) return;

    setIsApplying(true);
    try {
      const response = await confirmEdit({
        conversation_id: conversationId,
        confirm: true,
        patch: currentPlan?.patch,
        patch_summary: currentPlan?.summary,
      });

      if (response.success) {
        if (store.currentPath) {
          const latest = await editorApi.readWorkflow(store.currentPath);
          const { dslToRf } = await import('../utils/adapter');
          const { nodes, edges, viewport } = dslToRf(latest.dsl, latest.layout || null);
          store.openWorkflow(
            latest.path,
            latest.name,
            latest.dsl,
            latest.layout || null,
            nodes,
            edges,
            viewport
          );
          // Agent 应用后自动触发排版，避免新增节点位置异常；不标记为未保存修改。
          store.autoLayout(false);
        }

        // Add success message
        const successMessage: ChatMessage = {
          id: `success-${Date.now()}`,
          role: 'agent',
          content: `修改已成功应用并保存！${response.patch_summary ? `\n\n${response.patch_summary}` : ''}`,
          timestamp: Date.now(),
        };
        setMessages(prev => [...prev, successMessage]);
        setCurrentPlan(null);
      } else {
        // Add failure message
        const errorMessage: ChatMessage = {
          id: `error-${Date.now()}`,
          role: 'agent',
          content: `应用失败: ${response.error || response.message}`,
          timestamp: Date.now(),
        };
        setMessages(prev => [...prev, errorMessage]);
      }
    } catch (e) {
      const errorMessage: ChatMessage = {
        id: `error-${Date.now()}`,
        role: 'agent',
        content: `应用失败: ${e instanceof Error ? e.message : '未知错误'}`,
        timestamp: Date.now(),
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsApplying(false);
    }
  }, [conversationId, currentPlan, store, confirmEdit, editorApi]);

  const handleDiscard = useCallback(() => {
    if (conversationId) {
      confirmEdit({ conversation_id: conversationId, confirm: false }).catch(() => {});
    }
    setCurrentPlan(null);
  }, [conversationId, confirmEdit]);

  const preview = currentPlan ? previewPatch(store.nodes, store.edges, currentPlan.patch) : null;
  const highlightedNodes = currentPlan && preview
    ? getHighlightedNodeIds(preview.nodeChanges, currentPlan.patch)
    : new Set<string>();
  const highlightedEdges = currentPlan && preview
    ? getHighlightedEdgeIds(preview.edgeChanges)
    : new Set<string>();

  useEffect(() => {
    if (!onHighlightChange) return;

    if (!isOpen) {
      onHighlightChange([], []);
      return;
    }

    onHighlightChange(
      Array.from(highlightedNodes),
      Array.from(highlightedEdges)
    );
  }, [isOpen, highlightedNodes, highlightedEdges, onHighlightChange]);

  if (!isOpen) return null;

  return createPortal(
    <div
      className="fixed bottom-5 right-5 w-[460px] max-w-[calc(100vw-28px)] h-[680px] max-h-[calc(100vh-100px)] bg-[var(--bg-glass)] backdrop-blur-2xl border border-[var(--border-default)] rounded-[24px] shadow-[var(--shadow-lg)] flex flex-col z-50 overflow-hidden"
    >
      {/* Header */}
      <div className="flex items-center justify-between bg-[var(--bg-surface)]/55 border-b border-[var(--border-subtle)] backdrop-blur-sm" style={{ padding: '16px 24px' }}>
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[var(--accent-amber)] flex items-center justify-center shadow-[var(--shadow-glow-amber)]">
            <Bot size={20} className="text-white" />
          </div>
          <div>
            <h3 className="text-[15px] font-semibold text-[var(--text-primary)]" style={{ fontFamily: "'Outfit', sans-serif" }}>DSL 修改助手</h3>
            <p className="text-[11px] text-[var(--text-muted)] tracking-wide uppercase mt-0.5">自然语言修改工作流</p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="w-8 h-8 flex items-center justify-center rounded-lg hover:bg-[var(--bg-elevated)] text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-all"
        >
          <X size={18} />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto" style={{ padding: '20px 28px', display: 'flex', flexDirection: 'column', gap: '24px' }}>
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center" style={{ padding: '40px 24px' }}>
            <div className="w-16 h-16 rounded-2xl bg-[var(--accent-amber)] flex items-center justify-center shadow-[var(--shadow-glow-amber)] opacity-90" style={{ marginBottom: '24px' }}>
              <Bot size={32} className="text-white" />
            </div>
            <h4 className="text-[15px] font-semibold text-[var(--text-primary)]" style={{ marginBottom: '8px' }}>有什么我可以帮忙的？</h4>
            <p className="text-[var(--text-muted)] text-[13px] leading-relaxed" style={{ marginBottom: '24px', padding: '0 16px' }}>
              描述你想要的工作流修改，AI 会自动为你生成可单独审阅的变更计划。
            </p>
            <div className="w-full" style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '8px', padding: '0 8px' }}>
              <button 
                className="w-full rounded-xl bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[13px] text-[var(--text-secondary)] text-left cursor-pointer hover:border-[var(--accent-amber)] hover:text-[var(--text-primary)] transition-all shadow-[var(--shadow-sm)]"
                style={{ padding: '14px 20px' }}
                onClick={() => setInput("在 Judge_1 后添加一个 Script 节点做数据清洗")}
              >
                "在 Judge_1 后添加一个 Script 节点..."
              </button>
              <button 
                className="w-full rounded-xl bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-[13px] text-[var(--text-secondary)] text-left cursor-pointer hover:border-[var(--accent-amber)] hover:text-[var(--text-primary)] transition-all shadow-[var(--shadow-sm)]"
                style={{ padding: '14px 20px' }}
                onClick={() => setInput("把 LLM 节点的模型改成 qwen-max-latest")}
              >
                "把 LLM 节点的模型改成 qwen-max-latest"
              </button>
            </div>
          </div>
        )}

        {messages.map(msg => {
          const isUser = msg.role === 'user';
          const isSystem = msg.role === 'system';
          const showAgentTag = msg.role === 'agent' && !msg.isLoading;

          return (
            <div key={msg.id} className={`w-full flex ${isUser ? 'justify-end' : 'justify-start'}`}>
              <div className="w-fit max-w-[78%]">
                {showAgentTag && (
                  <span className="text-[11px] text-[var(--text-muted)] inline-flex items-center font-medium" style={{ marginBottom: '4px', marginLeft: '4px', gap: '4px' }}>
                    <Bot size={12} />
                    AI 助手
                  </span>
                )}
                <div
                  className={`text-[13px] leading-7 shadow-[var(--shadow-sm)] ${
                    isUser
                      ? 'bg-[var(--accent-amber)] text-white rounded-2xl rounded-br-sm'
                      : isSystem
                      ? 'bg-[var(--accent-amber-glow)] text-[var(--accent-amber)] rounded-2xl border border-[var(--accent-amber)]/25'
                      : msg.isLoading
                      ? 'bg-[var(--bg-surface)] text-[var(--text-muted)] rounded-2xl rounded-bl-sm border border-[var(--border-subtle)]'
                      : 'bg-[var(--bg-surface)] text-[var(--text-primary)] rounded-2xl rounded-bl-sm border border-[var(--border-subtle)]'
                  }`}
                  style={{ padding: '14px 20px' }}
                >
                  {msg.isLoading ? (
                    <div className="flex items-center gap-2">
                      <Loader2 size={16} className="animate-spin text-[var(--accent-amber)]" />
                      <span>{msg.content}</span>
                    </div>
                  ) : (
                    <p className="whitespace-pre-wrap break-words">{msg.content}</p>
                  )}
                </div>
              </div>
            </div>
          );
        })}

        {currentPlan && (
          <div className="bg-[var(--bg-base)] rounded-xl border border-[var(--border-default)] shadow-[var(--shadow-sm)]" style={{ margin: '8px 4px 0', padding: '16px' }}>
            <div className="flex items-center justify-between" style={{ marginBottom: '12px' }}>
              <div className="flex items-center gap-2">
                <div className="rounded-md bg-[var(--accent-amber-glow)] flex items-center justify-center" style={{ width: '24px', height: '24px' }}>
                  <ChevronRight size={14} className="text-[var(--accent-amber)]" />
                </div>
                <span className="text-[13px] font-semibold text-[var(--text-primary)]">变更预览</span>
              </div>
              <span className="text-[11px] font-medium text-[var(--text-muted)] bg-[var(--bg-elevated)] rounded-full border border-[var(--border-subtle)]" style={{ padding: '2px 8px' }}>
                {currentPlan.patch.length} 项操作
              </span>
            </div>
            <div className="text-[11px] text-[var(--text-muted)]" style={{ marginBottom: '12px' }}>
              影响 {highlightedNodes.size} 个节点，{highlightedEdges.size} 条连线
            </div>

            <div className="overflow-y-auto" style={{ display: 'flex', flexDirection: 'column', gap: '8px', maxHeight: '192px' }}>
              {currentPlan.patch.map((op, idx) => (
                <div
                  key={idx}
                  className="flex items-center text-xs"
                  style={{ gap: '8px' }}
                >
                  <span
                    className="w-2 h-2 rounded-full flex-shrink-0"
                    style={{ backgroundColor: getChangeColor(getChangeType(op)) }}
                  />
                  <span className="text-[var(--text-secondary)]">
                    {describePatchOperation(op)}
                  </span>
                </div>
              ))}
            </div>

            {currentPlan.warnings.length > 0 && (
              <div className="bg-[var(--accent-amber-glow)] rounded-lg border border-[var(--accent-amber)]/20" style={{ marginTop: '12px', padding: '12px' }}>
                <div className="flex items-start" style={{ gap: '8px' }}>
                  <AlertTriangle size={14} className="text-[var(--accent-amber)] flex-shrink-0 mt-0.5" />
                  <div className="text-[11px] text-[var(--accent-amber)] leading-relaxed">
                    {currentPlan.warnings.map((w, i) => (
                      <p key={i}>{w}</p>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Apply/Discard buttons */}
            <div className="flex border-t border-[var(--border-subtle)]" style={{ gap: '8px', marginTop: '16px', paddingTop: '16px' }}>
              <button
                onClick={handleDiscard}
                disabled={isApplying}
                className="flex-1 flex items-center justify-center rounded-lg bg-[var(--bg-elevated)] hover:bg-[var(--bg-surface)] text-[var(--text-primary)] text-[13px] font-medium transition-all border border-[var(--border-default)] hover:border-[var(--border-strong)] disabled:opacity-50"
                style={{ gap: '8px', padding: '10px 12px' }}
              >
                <Undo2 size={14} />
                放弃
              </button>
              <button
                onClick={handleApply}
                disabled={isApplying}
                className="flex-1 flex items-center justify-center rounded-lg bg-[var(--accent-amber)] hover:bg-[#e69100] text-white text-[13px] font-medium transition-all shadow-[var(--shadow-md)] hover:shadow-[var(--shadow-glow-amber)] disabled:opacity-50"
                style={{ gap: '8px', padding: '10px 12px' }}
              >
                {isApplying ? (
                  <>
                    <Loader2 size={14} className="animate-spin" />
                    应用中...
                  </>
                ) : (
                  <>
                    <Check size={14} />
                    应用变更
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="bg-[var(--bg-surface)]/85 backdrop-blur-md border-t border-[var(--border-subtle)] rounded-none" style={{ padding: '12px 24px 20px' }}>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-end' }}>
          <div className="rounded-xl bg-[var(--bg-base)] border border-[var(--border-default)] shadow-[var(--shadow-sm)]" style={{ flex: 1, padding: '8px 16px' }}>
            <textarea
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder={store.originalDsl ? "描述你的修改需求..." : "请先打开一个工作流..."}
              disabled={!store.originalDsl}
              className="w-full bg-transparent text-[13px] leading-relaxed text-[var(--text-primary)] placeholder:text-[var(--text-muted)] resize-none focus:outline-none disabled:opacity-50"
              style={{ minHeight: '24px', maxHeight: '120px', border: 'none', padding: 0 }}
              rows={1}
            />
          </div>
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading || !store.originalDsl}
            className="bg-[var(--accent-amber)] text-white rounded-xl hover:bg-[#e69100] transition-all disabled:opacity-50 disabled:hover:bg-[var(--accent-amber)] shadow-[var(--shadow-md)] flex items-center justify-center"
            style={{ width: '44px', height: '44px', flexShrink: 0 }}
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>,
    document.body
  );
}

function getChangeType(op: PatchOperation): 'add' | 'remove' | 'update' {
  if (op.op === 'add_node' || op.op === 'add_edge') return 'add';
  if (op.op === 'remove_node' || op.op === 'remove_edge') return 'remove';
  if (op.op === 'update_node' || op.op === 'relink_edge') return 'update';
  return 'update';
}
