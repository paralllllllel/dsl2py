/**
 * WorkflowAdapter - DSL <-> React Flow 数据转换器
 *
 * Round-trip 设计原则：
 * 1. 读取 YAML 后转换为 React Flow 数据时，节点 id、type、边关系必须可逆
 * 2. Judge 节点的条件分支与默认分支需要有稳定映射
 * 3. 如果用户未修改某节点的高级字段，保存时应尽量原样保留
 * 4. 若前端无法识别某节点类型，应允许以"未知节点"方式展示
 */

import type { Node, Edge, XYPosition } from '@xyflow/react';
import type { DSL, DSLNode, DSLEdge, DSLLayout } from '../types/dsl';
import type { DSLNodeData, DSLNodeType, ViewportState } from '../types/reactflow';

// 内置节点类型
const BUILTIN_TYPES: DSLNodeType[] = ['Start', 'LLM', 'Judge', 'Script', 'VariableHandle', 'End'];

/**
 * 判断是否为 canonical DSL 格式
 */
function isCanonicalNode(node: DSLNode): boolean {
  return node.data !== undefined || node.inputs !== undefined || node.outputs !== undefined;
}

/**
 * 获取节点类型标签
 */
function getNodeTypeLabel(node: DSLNode): string {
  // Canonical: inputs/outputs
  if (node.inputs !== undefined || node.outputs !== undefined) {
    return node.type || 'Unknown';
  }
  // Legacy: config with nodeParam
  if (node.config?.nodeParam) {
    return node.type || 'Unknown';
  }
  return node.type || 'Unknown';
}

/**
 * 获取节点显示名称
 */
function getNodeLabel(node: DSLNode): string {
  return node.name || node.id;
}

/**
 * 获取节点配置数据
 * Canonical 格式使用 data 字段，Legacy 使用 config
 */
function getNodeConfig(node: DSLNode): Record<string, unknown> {
  if (isCanonicalNode(node)) {
    return {
      nodeParam: (node.data as Record<string, unknown>) || {},
      inputParams: node.inputs || [],
      outputParams: node.outputs || [],
      runtime: (node as DSLNode & { runtime?: Record<string, unknown> }).runtime || {},
    };
  }

  const legacyConfig = (node.config as Record<string, unknown>) || {};
  const legacyNodeParam = (legacyConfig.nodeParam as Record<string, unknown>) || {};

  if (node.type === 'LLM') {
    const prompt = (legacyNodeParam.prompt as Record<string, unknown>) || {
      system: (legacyNodeParam.sysPromptContent as string) || '',
      user: (legacyNodeParam.promptContent as string) || '',
    };
    const modelConfig = (legacyNodeParam.modelConfig as Record<string, unknown>) || {};
    const model = (legacyNodeParam.model as Record<string, unknown>) || {
      model: (modelConfig.modelId as string) || '',
      params: (modelConfig.params as Record<string, unknown>) || {},
      referParams: (modelConfig.referParams as unknown[]) || [],
      capabilities: (modelConfig.capabilities as unknown[]) || [],
    };

    return {
      ...legacyConfig,
      nodeParam: {
        ...legacyNodeParam,
        prompt,
        model,
      },
    };
  }

  if (node.type === 'Script') {
    return {
      ...legacyConfig,
      nodeParam: {
        ...legacyNodeParam,
        code: (legacyNodeParam.code as string) || (legacyNodeParam.scriptContent as string) || '',
      },
    };
  }

  return legacyConfig;
}

function toCanonicalNodeConfig(_nodeType: string, config: Record<string, unknown>, raw: DSLNode): DSLNode {
  const nodeParam = (config.nodeParam as Record<string, unknown>) || {};
  const runtime = (config.runtime as Record<string, unknown>) || undefined;
  const canonicalNode: DSLNode = {
    ...raw,
    data: { ...(raw.data || {}), ...nodeParam },
  };

  if (config.inputParams !== undefined) {
    canonicalNode.inputs = config.inputParams as DSLNode['inputs'];
  }
  if (config.outputParams !== undefined) {
    canonicalNode.outputs = config.outputParams as DSLNode['outputs'];
  }
  if (runtime && Object.keys(runtime).length > 0) {
    (canonicalNode as DSLNode & { runtime?: Record<string, unknown> }).runtime = runtime;
  }

  delete canonicalNode.config;
  return canonicalNode;
}

function toLegacyNodeConfig(nodeType: string, config: Record<string, unknown>, raw: DSLNode): DSLNode {
  const nodeParam = { ...(((config.nodeParam as Record<string, unknown>) || {})) };
  const legacyConfig: Record<string, unknown> = {
    ...((raw.config as Record<string, unknown>) || {}),
  };
  const legacyNode: DSLNode = {
    ...raw,
    config: legacyConfig,
  };

  if (config.inputParams !== undefined) {
    legacyConfig.inputParams = config.inputParams;
  }
  if (config.outputParams !== undefined) {
    legacyConfig.outputParams = config.outputParams;
  }
  if (config.runtime !== undefined) {
    legacyConfig.runtime = config.runtime;
  }
  legacyConfig.nodeParam = nodeParam;

  if (nodeType === 'LLM') {
    const prompt = (nodeParam.prompt as Record<string, unknown>) || {};
    const model = (nodeParam.model as Record<string, unknown>) || {};
    const currentNodeParam = legacyConfig.nodeParam as Record<string, unknown>;
    legacyConfig.nodeParam = {
      ...currentNodeParam,
      sysPromptContent: prompt.system || currentNodeParam?.sysPromptContent || '',
      promptContent: prompt.user || currentNodeParam?.promptContent || '',
      modelConfig: {
        ...((currentNodeParam?.modelConfig as Record<string, unknown>) || {}),
        modelId: model.model || ((currentNodeParam?.modelConfig as Record<string, unknown> | undefined)?.modelId) || '',
        params: (model.params as Record<string, unknown>) || ((currentNodeParam?.modelConfig as Record<string, unknown> | undefined)?.params as Record<string, unknown>) || {},
        referParams: (model.referParams as unknown[]) || ((currentNodeParam?.modelConfig as Record<string, unknown> | undefined)?.referParams as unknown[]) || [],
        capabilities: (model.capabilities as unknown[]) || ((currentNodeParam?.modelConfig as Record<string, unknown> | undefined)?.capabilities as unknown[]) || [],
      },
    };
    delete (legacyConfig.nodeParam as Record<string, unknown>).prompt;
    delete (legacyConfig.nodeParam as Record<string, unknown>).model;
  }

  if (nodeType === 'Script') {
    const currentNodeParam = legacyConfig.nodeParam as Record<string, unknown>;
    legacyConfig.nodeParam = {
      ...currentNodeParam,
      scriptContent: nodeParam.code || currentNodeParam?.scriptContent || '',
    };
    delete (legacyConfig.nodeParam as Record<string, unknown>).code;
  }

  return legacyNode;
}

/**
 * 从 DSL 节点转换为 React Flow 节点
 */
function dslNodeToRfNode(
  dslNode: DSLNode,
  position: XYPosition
): Node<DSLNodeData> {
  const nodeType = (getNodeTypeLabel(dslNode) as DSLNodeType) || 'Unknown';
  const isBuiltin = BUILTIN_TYPES.includes(nodeType);

  return {
    id: dslNode.id,
    type: isBuiltin ? nodeType : 'Unknown',
    position,
    data: {
      label: getNodeLabel(dslNode),
      nodeType: isBuiltin ? nodeType : 'Unknown',
      config: getNodeConfig(dslNode),
      dslFormat: isCanonicalNode(dslNode) ? 'canonical' : 'legacy',
      raw: dslNode as unknown as Record<string, unknown>,
    },
  };
}

/**
 * 从 React Flow 边转换为 DSL 边
 */
function rfEdgeToDslEdge(
  rfEdge: Edge,
  originalDslEdge?: DSLEdge
): DSLEdge {
  // 优先使用 original DSL 数据
  if (originalDslEdge) {
    return {
      ...originalDslEdge,
      source: rfEdge.source,
      target: rfEdge.target,
      source_handle: rfEdge.sourceHandle || originalDslEdge.source_handle,
      target_handle: rfEdge.targetHandle || originalDslEdge.target_handle,
    };
  }

  // 使用 canonical 格式 (snake_case)
  return {
    id: rfEdge.id,
    source: rfEdge.source,
    target: rfEdge.target,
    source_handle: rfEdge.sourceHandle || 'out',
    target_handle: rfEdge.targetHandle || 'in',
  };
}

function normalizeHandleValue(
  handle: string | undefined,
  nodeId: string
): string | undefined {
  if (!handle) {
    return undefined;
  }

  // Legacy files often use node id itself as handle id for default single-handle nodes.
  if (handle === nodeId) {
    return undefined;
  }

  // Judge legacy format: "Judge_xxx_default" -> "default"
  const prefix = `${nodeId}_`;
  if (handle.startsWith(prefix)) {
    return handle.slice(prefix.length) || undefined;
  }

  return handle;
}

function buildAutoLayout(
  nodes: DSLNode[],
  edges: DSLEdge[]
): Record<string, XYPosition> {
  const positions: Record<string, XYPosition> = {};
  if (nodes.length === 0) {
    return positions;
  }

  const incoming = new Map<string, number>();
  const adjacency = new Map<string, string[]>();
  const nodeIds = new Set(nodes.map((n) => n.id));

  nodes.forEach((node) => {
    incoming.set(node.id, 0);
    adjacency.set(node.id, []);
  });

  edges.forEach((edge) => {
    if (!nodeIds.has(edge.source) || !nodeIds.has(edge.target)) {
      return;
    }
    adjacency.get(edge.source)?.push(edge.target);
    incoming.set(edge.target, (incoming.get(edge.target) || 0) + 1);
  });

  const queue: string[] = [];
  incoming.forEach((deg, nodeId) => {
    if (deg === 0) {
      queue.push(nodeId);
    }
  });

  if (queue.length === 0) {
    queue.push(nodes[0].id);
  }

  const level = new Map<string, number>();
  queue.forEach((id) => level.set(id, 0));

  const visited = new Set<string>();
  while (queue.length > 0) {
    const current = queue.shift() as string;
    if (visited.has(current)) {
      continue;
    }
    visited.add(current);

    const currentLevel = level.get(current) || 0;
    const nextNodes = adjacency.get(current) || [];
    for (const next of nextNodes) {
      const nextLevel = Math.max(level.get(next) || 0, currentLevel + 1);
      level.set(next, nextLevel);
      incoming.set(next, (incoming.get(next) || 1) - 1);
      if ((incoming.get(next) || 0) <= 0) {
        queue.push(next);
      }
    }
  }

  // Fallback for disconnected nodes
  nodes.forEach((node) => {
    if (!level.has(node.id)) {
      level.set(node.id, 0);
    }
  });

  const byLevel = new Map<number, string[]>();
  nodes.forEach((node) => {
    const l = level.get(node.id) || 0;
    if (!byLevel.has(l)) {
      byLevel.set(l, []);
    }
    byLevel.get(l)?.push(node.id);
  });

  const xGap = 320;
  const yGap = 170;
  const xStart = 120;
  const yCenter = 420;

  Array.from(byLevel.keys())
    .sort((a, b) => a - b)
    .forEach((lvl) => {
      const ids = byLevel.get(lvl) || [];
      const totalHeight = (ids.length - 1) * yGap;
      const yStart = yCenter - totalHeight / 2;
      ids.forEach((id, index) => {
        positions[id] = {
          x: xStart + lvl * xGap,
          y: yStart + index * yGap,
        };
      });
    });

  return positions;
}

/**
 * 从 DSL 转换为 React Flow 数据
 */
export function dslToRf(
  dsl: DSL,
  layout?: DSLLayout | null
): { nodes: Node<DSLNodeData>[]; edges: Edge[]; viewport: ViewportState } {
  const graph = dsl.workflow.graph;

  // 处理 viewport
  const viewport: ViewportState = layout?.viewport
    ? { x: layout.viewport.x, y: layout.viewport.y, zoom: layout.viewport.zoom }
    : { x: 0, y: 0, zoom: 1 };

  // 提取节点位置
  const positions: Record<string, XYPosition> = {};
  if (layout?.nodes) {
    for (const [nodeId, nodeLayout] of Object.entries(layout.nodes)) {
      if (nodeLayout.position) {
        positions[nodeId] = {
          x: nodeLayout.position.x,
          y: nodeLayout.position.y,
        };
      }
    }
  }

  // 如果没有布局信息，使用 DAG 自动布局（树状）
  const autoPositions = buildAutoLayout(graph.nodes, graph.edges);
  graph.nodes.forEach((node) => {
    if (!positions[node.id]) {
      positions[node.id] = autoPositions[node.id] || { x: 100, y: 200 };
    }
  });

  // 转换节点
  const rfNodes = graph.nodes.map((node) =>
    dslNodeToRfNode(node, positions[node.id] || { x: 0, y: 0 })
  );

  // 转换边
  const rfEdges: Edge[] = graph.edges.map((edge, index) => {
    const rawSourceHandle = edge.source_handle || (edge as unknown as { sourceHandle?: string }).sourceHandle || undefined;
    const rawTargetHandle = edge.target_handle || (edge as unknown as { targetHandle?: string }).targetHandle || undefined;
    const sourceHandle = normalizeHandleValue(rawSourceHandle, edge.source);
    const targetHandle = normalizeHandleValue(rawTargetHandle, edge.target);

    return {
      id: edge.id || `edge-${index}`,
      source: edge.source,
      target: edge.target,
      sourceHandle,
      targetHandle,
      // 保存原始 DSL 边用于 round-trip
      data: { originalEdge: edge },
    };
  });

  return { nodes: rfNodes, edges: rfEdges, viewport };
}

/**
 * 从 React Flow 数据转换回 DSL
 */
export function rfToDsl(
  rfNodes: Node<DSLNodeData>[],
  rfEdges: Edge[],
  originalDsl: DSL,
  viewport?: ViewportState
): { dsl: DSL; layout: DSLLayout } {
  // 提取布局信息
  const layout: DSLLayout = {
    viewport: viewport || { x: 0, y: 0, zoom: 1 },
    nodes: {},
  };

  // 构建节点映射
  const nodeMap = new Map<string, DSLNode>();
  for (const rfNode of rfNodes) {
    // 提取位置
    layout.nodes![rfNode.id] = {
      position: { x: rfNode.position.x, y: rfNode.position.y },
    };

    // 使用原始 raw 数据作为基础
    const raw = rfNode.data.raw as unknown as DSLNode;
    const updatedNode: DSLNode = {
      ...raw,
      id: rfNode.id,
      name: rfNode.data.label,
    };

    // 更新 config/data
    if (rfNode.data.dslFormat === 'canonical') {
      Object.assign(updatedNode, toCanonicalNodeConfig(updatedNode.type, rfNode.data.config, raw));
    } else {
      Object.assign(updatedNode, toLegacyNodeConfig(updatedNode.type, rfNode.data.config, raw));
    }

    nodeMap.set(rfNode.id, updatedNode);
  }

  // 构建边
  const dslEdges: DSLEdge[] = rfEdges.map((rfEdge) => {
    const originalEdge = (rfEdge.data as { originalEdge?: DSLEdge })?.originalEdge;
    return rfEdgeToDslEdge(rfEdge, originalEdge);
  });

  // 构建新的 DSL
  const newDsl: DSL = { ...originalDsl };
  newDsl.workflow = {
    ...newDsl.workflow,
    graph: {
      nodes: Array.from(nodeMap.values()),
      edges: dslEdges,
    },
  };

  return { dsl: newDsl, layout };
}

/**
 * 验证 DSL 节点类型是否支持
 */
export function isSupportedNodeType(type: string): boolean {
  return BUILTIN_TYPES.includes(type as DSLNodeType);
}

/**
 * 获取节点类型的默认配置
 */
export function getDefaultNodeConfig(type: DSLNodeType): Record<string, unknown> {
  switch (type) {
    case 'Start':
      return { outputParams: [] };
    case 'End':
      return { nodeParam: { outputType: 'text' } };
    case 'LLM':
      return {
        nodeParam: {
          prompt: { system: '', user: '' },
          model: { provider: 'dashscope', model: 'qwen-max', params: {} },
        },
      };
    case 'Judge':
      return { nodeParam: { branches: [] } };
    case 'Script':
      return { nodeParam: { code: '', retryConfig: { maxRetries: 0 } } };
    case 'VariableHandle':
      return { nodeParam: { operations: [] } };
    default:
      return {};
  }
}

/**
 * 创建新节点的默认数据
 */
export function createDefaultNode(
  type: DSLNodeType,
  id: string,
  position: XYPosition
): Node<DSLNodeData> {
  return {
    id,
    type: BUILTIN_TYPES.includes(type) ? type : 'Unknown',
    position,
    data: {
      label: `${type}_${id}`,
      nodeType: type,
      config: getDefaultNodeConfig(type),
      dslFormat: 'canonical',
      raw: {
        id,
        type,
        name: `${type}_${id}`,
        config: getDefaultNodeConfig(type),
      },
    },
  };
}
