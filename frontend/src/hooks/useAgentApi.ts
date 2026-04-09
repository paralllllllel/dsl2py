import { useState, useCallback } from 'react';
import type {
  AgentPlanRequest,
  AgentPlanResponse,
  AgentApplyRequest,
  AgentApplyResponse,
  AgentCommitRequest,
  AgentCommitResponse,
} from '../types/agent';

const API_BASE = '/editor/agent';

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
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

  return {
    loading,
    error,
    planModification,
    applyPatch,
    dryRun,
    commitWorkflow,
  };
}