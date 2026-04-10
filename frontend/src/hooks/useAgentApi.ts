import { useState, useCallback } from 'react';
import type {
  AgentPlanRequest,
  AgentPlanResponse,
  AgentApplyRequest,
  AgentApplyResponse,
  AgentCommitRequest,
  AgentCommitResponse,
  ChatMessageRequest,
  ChatMessageResponse,
  ConfirmEditRequest,
  ConfirmEditResponse,
} from '../types/agent';

const API_BASE = '/editor/agent';
const CHAT_API_BASE = '/chat';

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const raw = await response.text().catch(() => '');
    let detail = '';
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        detail = parsed?.detail || parsed?.message || raw;
      } catch {
        detail = raw;
      }
    }
    throw new Error(detail || `${response.status} ${response.statusText || 'Request failed'}`);
  }

  return response.json();
}

export function useAgentApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const planModification = useCallback(async (
    request: AgentPlanRequest
  ): Promise<AgentPlanResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<AgentPlanResponse>(`${API_BASE}/plan`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to plan modification';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const applyPatch = useCallback(async (
    request: AgentApplyRequest
  ): Promise<AgentApplyResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<AgentApplyResponse>(`${API_BASE}/apply`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to apply patch';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const dryRun = useCallback(async (
    request: AgentApplyRequest
  ): Promise<AgentApplyResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<AgentApplyResponse>(`${API_BASE}/dry-run`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to dry run';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const commitWorkflow = useCallback(async (
    request: AgentCommitRequest
  ): Promise<AgentCommitResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<AgentCommitResponse>(`${API_BASE}/commit`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to commit workflow';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const chatMessage = useCallback(async (
    request: ChatMessageRequest
  ): Promise<ChatMessageResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<ChatMessageResponse>(`${CHAT_API_BASE}/message`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to send chat message';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const confirmEdit = useCallback(async (
    request: ConfirmEditRequest
  ): Promise<ConfirmEditResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<ConfirmEditResponse>(`${CHAT_API_BASE}/confirm-edit`, {
        method: 'POST',
        body: JSON.stringify(request),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to confirm edit';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    loading,
    error,
    planModification,
    applyPatch,
    dryRun,
    commitWorkflow,
    chatMessage,
    confirmEdit,
  };
}
