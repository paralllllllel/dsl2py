import { useState, useCallback, useRef, useEffect } from 'react';
import { useAgentApi } from '../hooks/useAgentApi';
import { useEditorApi } from '../hooks/useApi';
import { useEditorStore } from '../hooks/useEditorStore';
import { previewPatch, getHighlightedNodeIds, getHighlightedEdgeIds, getChangeColor, describePatchOperation } from '../utils/patchEngine';
import type { AgentPlanRequest, AgentPlanResponse, ChatMessage, PatchOperation } from '../types/agent';
import type { DSL } from '../types/dsl';
import { Send, X, Check, AlertTriangle, Loader2, ChevronRight, Undo2 } from 'lucide-react';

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

  return (
    <div
      className="absolute bottom-4 right-4 w-[420px] h-[600px] bg-[var(--bg-elevated)] border border-[var(--border-default)] rounded-xl shadow-2xl flex flex-col z-50"
      style={{ maxHeight: 'calc(100vh - 100px)' }}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-[var(--border-subtle)]">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
            <span className="text-white text-sm font-bold">AI</span>
          </div>
          <div>
            <h3 className="text-sm font-semibold text-[var(--text-primary)]">DSL 修改助手</h3>
            <p className="text-xs text-[var(--text-muted)]">自然语言修改工作流</p>
          </div>
        </div>
        <button
          onClick={onClose}
          className="p-1.5 rounded-lg hover:bg-[var(--bg-surface)] text-[var(--text-muted)] transition-colors"
        >
          <X size={18} />
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center py-8">
            <p className="text-[var(--text-muted)] text-sm">
              描述你想要的工作流修改，AI 会生成可审阅的变更计划
            </p>
            <div className="mt-4 text-xs text-[var(--text-muted)] space-y-1">
              <p>示例：</p>
              <p>"在 Judge_1 后添加一个 Script 节点做数据清洗"</p>
              <p>"把 LLM 节点的模型改成 qwen-max-latest"</p>
            </div>
          </div>
        )}

        {messages.map(msg => (
          <div
            key={msg.id}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-2.5 ${
                msg.role === 'user'
                  ? 'bg-amber-500 text-white rounded-br-md'
                  : msg.isLoading
                  ? 'bg-[var(--bg-surface)] text-[var(--text-muted)]'
                  : 'bg-[var(--bg-surface)] text-[var(--text-primary)] rounded-bl-md'
              }`}
            >
              {msg.isLoading ? (
                <div className="flex items-center gap-2">
                  <Loader2 size={16} className="animate-spin" />
                  <span className="text-sm">{msg.content}</span>
                </div>
              ) : (
                <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
              )}
            </div>
          </div>
        ))}

        {/* Current Plan Preview */}
        {currentPlan && (
          <div className="mt-4 p-4 bg-[var(--bg-base)] rounded-xl border border-[var(--border-default)]">
            <div className="flex items-center gap-2 mb-3">
              <ChevronRight size={16} className="text-amber-500" />
              <span className="text-sm font-semibold text-[var(--text-primary)]">变更预览</span>
              <span className="text-xs text-[var(--text-muted)]">
                ({currentPlan.patch.length} 项操作)
              </span>
            </div>
            <div className="mb-3 text-xs text-[var(--text-muted)]">
              受影响节点 {highlightedNodes.size} 个，受影响连线 {highlightedEdges.size} 条
            </div>

            <div className="space-y-2 max-h-48 overflow-y-auto">
              {currentPlan.patch.map((op, idx) => (
                <div
                  key={idx}
                  className="flex items-center gap-2 text-xs"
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
              <div className="mt-3 p-2 bg-amber-500/10 rounded-lg border border-amber-500/20">
                <div className="flex items-start gap-2">
                  <AlertTriangle size={14} className="text-amber-500 flex-shrink-0 mt-0.5" />
                  <div className="text-xs text-amber-500/90">
                    {currentPlan.warnings.map((w, i) => (
                      <p key={i}>{w}</p>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {/* Apply/Discard buttons */}
            <div className="flex gap-2 mt-4">
              <button
                onClick={handleDiscard}
                disabled={isApplying}
                className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-[var(--bg-surface)] hover:bg-[var(--bg-elevated)] text-[var(--text-secondary)] text-sm font-medium transition-colors border border-[var(--border-default)]"
              >
                <Undo2 size={14} />
                放弃
              </button>
              <button
                onClick={handleApply}
                disabled={isApplying}
                className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-amber-500 hover:bg-amber-600 text-white text-sm font-medium transition-colors disabled:opacity-50"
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
      <div className="p-4 border-t border-[var(--border-subtle)]">
        <div className="flex gap-2">
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder="描述你的修改需求..."
            className="flex-1 bg-[var(--bg-base)] border border-[var(--border-default)] rounded-xl px-3 py-2 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] resize-none focus:outline-none focus:ring-2 focus:ring-amber-500/30 focus:border-amber-500"
            rows={2}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className="px-4 py-2 rounded-xl bg-amber-500 hover:bg-amber-600 text-white transition-colors disabled:opacity-50 self-end"
          >
            <Send size={18} />
          </button>
        </div>
        {!store.originalDsl && (
          <p className="text-xs text-[var(--text-muted)] mt-2">
            请先打开一个工作流再使用 AI 修改功能
          </p>
        )}
      </div>
    </div>
  );
}

function getChangeType(op: PatchOperation): 'add' | 'remove' | 'update' {
  if (op.op === 'add_node' || op.op === 'add_edge') return 'add';
  if (op.op === 'remove_node' || op.op === 'remove_edge') return 'remove';
  if (op.op === 'update_node' || op.op === 'relink_edge') return 'update';
  return 'update';
}
