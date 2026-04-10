import { useState, useCallback } from 'react';
import type { DSL, DSLLayout } from '../types/dsl';

const API_BASE = '/editor';

interface WorkflowInfo {
  name: string;
  path: string;
  directory: string;
}

interface WorkflowListResponse {
  workflows: WorkflowInfo[];
}

interface WorkflowReadResponse {
  path: string;
  name: string;
  dsl: DSL;
  layout: DSLLayout | null;
}

interface SaveResponse {
  success: boolean;
  path: string;
  message: string;
}

interface ValidateResponse {
  valid: boolean;
  errors: string[];
}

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

export function useEditorApi() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const listWorkflows = useCallback(async (): Promise<WorkflowInfo[]> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<WorkflowListResponse>(`${API_BASE}/workflows`);
      return response.workflows;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to list workflows';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const readWorkflow = useCallback(async (path: string): Promise<WorkflowReadResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<WorkflowReadResponse>(
        `${API_BASE}/workflow?path=${encodeURIComponent(path)}`
      );
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to read workflow';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const saveWorkflow = useCallback(async (
    path: string,
    dsl: DSL,
    layout?: DSLLayout | null
  ): Promise<SaveResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<SaveResponse>(`${API_BASE}/workflow`, {
        method: 'POST',
        body: JSON.stringify({ path, dsl, layout }),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to save workflow';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  const validateWorkflow = useCallback(async (dsl: DSL): Promise<ValidateResponse> => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetchJson<ValidateResponse>(`${API_BASE}/validate`, {
        method: 'POST',
        body: JSON.stringify({ dsl }),
      });
      return response;
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Failed to validate workflow';
      setError(msg);
      throw e;
    } finally {
      setLoading(false);
    }
  }, []);

  return {
    loading,
    error,
    listWorkflows,
    readWorkflow,
    saveWorkflow,
    validateWorkflow,
  };
}
