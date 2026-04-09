import type {
  PatchOperation,
  UpdateNodeOp,
  AddNodeOp,
  RemoveNodeOp,
  AddEdgeOp,
  RemoveEdgeOp,
  RelinkEdgeOp,
} from '../types/agent';

export type NodeChangeType = 'add' | 'remove' | 'update';
export type EdgeChangeType = 'add' | 'remove' | 'relink';

export interface NodeChange {
  type: NodeChangeType;
  nodeId: string;
  oldData?: unknown;
  newData?: unknown;
}

export interface EdgeChange {
  type: EdgeChangeType;
  edgeId: string;
  oldEdge?: unknown;
  newEdge?: unknown;
}

export interface PatchPreview {
  nodeChanges: NodeChange[];
  edgeChanges: EdgeChange[];
}

interface EdgeLike {
  id: string;
  source: string;
  target: string;
  [key: string]: unknown;
}

/**
 * Apply patches to ReactFlow nodes and edges, returning a preview of changes
 */
export function previewPatch(
  nodes: unknown[],
  edges: unknown[],
  patch: PatchOperation[]
): PatchPreview {
  const nodeChanges: NodeChange[] = [];
  const edgeChanges: EdgeChange[] = [];

  // Clone for modification
  const nodesMap = new Map<string, unknown>();
  const edgesMap = new Map<string, unknown>();

  (nodes as Array<{ id: string }>).forEach(n => nodesMap.set(n.id, JSON.parse(JSON.stringify(n))));
  (edges as Array<{ id: string }>).forEach(e => edgesMap.set(e.id, JSON.parse(JSON.stringify(e))));

  for (const op of patch) {
    switch (op.op) {
      case 'update_node': {
        const updateOp = op as UpdateNodeOp;
        const existing = nodesMap.get(updateOp.id);
        if (existing) {
          const oldData = JSON.parse(JSON.stringify(existing));
          // Apply nested changes
          applyNestedChanges(existing as Record<string, unknown>, updateOp.changes as Record<string, unknown>);
          nodeChanges.push({ type: 'update', nodeId: updateOp.id, oldData, newData: existing });
          nodesMap.set(updateOp.id, existing);
        }
        break;
      }

      case 'add_node': {
        const addOp = op as AddNodeOp;
        nodeChanges.push({ type: 'add', nodeId: addOp.node.id, newData: addOp.node });
        nodesMap.set(addOp.node.id, JSON.parse(JSON.stringify(addOp.node)));
        break;
      }

      case 'remove_node': {
        const removeOp = op as RemoveNodeOp;
        const existing = nodesMap.get(removeOp.id);
        if (existing) {
          nodeChanges.push({ type: 'remove', nodeId: removeOp.id, oldData: existing });
          nodesMap.delete(removeOp.id);
          // Remove related edges
          edgesMap.forEach((edge, edgeId) => {
            const e = edge as { source?: string; target?: string };
            if (e.source === removeOp.id || e.target === removeOp.id) {
              edgeChanges.push({ type: 'remove', edgeId });
              edgesMap.delete(edgeId);
            }
          });
        }
        break;
      }

      case 'add_edge': {
        const addOp = op as AddEdgeOp;
        const edgeId = addOp.edge.id || `edge-${addOp.edge.source}-${addOp.edge.target}-${Date.now()}`;
        const newEdge = { ...addOp.edge, id: edgeId };
        edgeChanges.push({ type: 'add', edgeId, newEdge });
        edgesMap.set(edgeId, newEdge);
        break;
      }

      case 'remove_edge': {
        const removeOp = op as RemoveEdgeOp;
        const existing = edgesMap.get(removeOp.id);
        if (existing) {
          edgeChanges.push({ type: 'remove', edgeId: removeOp.id, oldEdge: existing });
          edgesMap.delete(removeOp.id);
        }
        break;
      }

      case 'relink_edge': {
        const relinkOp = op as RelinkEdgeOp;
        // Find edge by from coordinates
        let foundEdgeId: string | null = null;
        let foundEdge: EdgeLike | null = null;

        for (const [edgeId, edgeValue] of Array.from(edgesMap.entries())) {
          const edge = edgeValue as { source?: string; target?: string } & Record<string, unknown>;
          if (edge.source === relinkOp.from.source && edge.target === relinkOp.from.target) {
            foundEdgeId = edgeId;
            foundEdge = {
              ...edge,
              id: edgeId,
              source: edge.source || '',
              target: edge.target || '',
            };
            break;
          }
        }

        if (foundEdge && foundEdgeId) {
          const oldEdge: EdgeLike = { ...foundEdge };
          foundEdge.source = relinkOp.to.source;
          foundEdge.target = relinkOp.to.target;
          edgeChanges.push({ type: 'relink', edgeId: foundEdgeId, oldEdge, newEdge: foundEdge });
          edgesMap.set(foundEdgeId, foundEdge);
        }
        break;
      }
    }
  }

  return { nodeChanges, edgeChanges };
}

/**
 * Apply nested field changes to an object using dot notation paths
 */
function applyNestedChanges(
  target: Record<string, unknown>,
  changes: Record<string, unknown>
): void {
  for (const [path, value] of Object.entries(changes)) {
    const parts = path.split('.');
    let current = target;
    for (let i = 0; i < parts.length - 1; i++) {
      const part = parts[i];
      if (!(part in current) || typeof current[part] !== 'object' || current[part] === null) {
        current[part] = {};
      }
      current = current[part] as Record<string, unknown>;
    }
    current[parts[parts.length - 1]] = value;
  }
}

/**
 * Get highlighted node IDs for visualization
 */
export function getHighlightedNodeIds(
  nodeChanges: NodeChange[],
  patch: PatchOperation[]
): Set<string> {
  const highlighted = new Set<string>();

  for (const change of nodeChanges) {
    if (change.type === 'add') {
      highlighted.add(change.nodeId);
    } else if (change.type === 'remove') {
      highlighted.add(change.nodeId);
    } else if (change.type === 'update') {
      highlighted.add(change.nodeId);
    }
  }

  // Also highlight nodes that are targets of add_edge operations
  for (const op of patch) {
    if (op.op === 'add_edge') {
      highlighted.add((op as AddEdgeOp).edge.target);
    }
    if (op.op === 'relink_edge') {
      highlighted.add((op as RelinkEdgeOp).to.target);
    }
  }

  return highlighted;
}

/**
 * Get highlighted edge IDs for visualization
 */
export function getHighlightedEdgeIds(
  edgeChanges: EdgeChange[]
): Set<string> {
  const highlighted = new Set<string>();

  for (const change of edgeChanges) {
    highlighted.add(change.edgeId);
  }

  return highlighted;
}

/**
 * Get change color for a node/edge based on change type
 */
export function getChangeColor(type: 'add' | 'remove' | 'update'): string {
  switch (type) {
    case 'add':
      return '#22c55e'; // green-500
    case 'remove':
      return '#ef4444'; // red-500
    case 'update':
      return '#f59e0b'; // amber-500
    default:
      return '#6b7280'; // gray-500
  }
}

/**
 * Generate a human-readable description of a patch operation
 */
export function describePatchOperation(op: PatchOperation): string {
  switch (op.op) {
    case 'update_node':
      return `修改节点 ${op.id} 的属性`;
    case 'add_node':
      return `新增节点 ${op.node.id} (${op.node.type})`;
    case 'remove_node':
      return `删除节点 ${op.id}`;
    case 'add_edge':
      return `新增边从 ${op.edge.source} 到 ${op.edge.target}`;
    case 'remove_edge':
      return `删除边 ${op.id}`;
    case 'relink_edge':
      return `重连边从 ${op.from.source}→${op.from.target} 到 ${op.to.source}→${op.to.target}`;
    default:
      return '未知操作';
  }
}
