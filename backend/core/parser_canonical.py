"""Canonical DSL Parser (dsl2py/v1alpha1)

Parses and validates the new Canonical DSL format.
"""

import logging
from typing import Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class CanonicalParser:
    """Parser for dsl2py/v1alpha1 Canonical DSL"""

    SUPPORTED_DSL_VERSION = 'dsl2py/v1alpha1'

    @classmethod
    def load(cls, file_path: str) -> Dict[str, Any]:
        """Load and parse Canonical DSL file

        Args:
            file_path: Path to YAML file

        Returns:
            Parsed DSL dictionary

        Raises:
            FileNotFoundError: File does not exist
            ValueError: Invalid DSL format
        """
        import yaml

        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"DSL file not found: {file_path}")

        logger.info(f"Loading Canonical DSL file: {file_path}")

        try:
            with open(path, 'r', encoding='utf-8') as f:
                dsl_dict = yaml.safe_load(f)

            logger.info(f"Canonical DSL file loaded successfully")
            return dsl_dict

        except yaml.YAMLError as e:
            logger.error(f"Failed to parse YAML file: {e}")
            raise ValueError(f"YAML parse error: {e}")

    @classmethod
    def detect_format(cls, dsl_dict: Dict[str, Any]) -> str:
        """Auto-detect DSL format

        Args:
            dsl_dict: DSL dictionary

        Returns:
            'canonical' or 'ali_bailian'
        """
        if 'dsl_version' in dsl_dict:
            return 'canonical'
        if 'app' in dsl_dict and 'kind' in dsl_dict:
            return 'ali_bailian'
        raise ValueError("Unknown DSL format: missing dsl_version or app field")

    @classmethod
    def validate(cls, dsl_dict: Dict[str, Any]) -> bool:
        """Validate Canonical DSL structure

        Args:
            dsl_dict: Canonical DSL dictionary

        Returns:
            True if valid

        Raises:
            ValueError: Validation errors
        """
        errors = []

        # 1. Check dsl_version
        dsl_version = dsl_dict.get('dsl_version')
        if not dsl_version:
            errors.append("Missing required field: 'dsl_version'")
        elif dsl_version != cls.SUPPORTED_DSL_VERSION:
            errors.append(f"Unsupported dsl_version: {dsl_version}. Expected: {cls.SUPPORTED_DSL_VERSION}")

        # 2. Check kind
        kind = dsl_dict.get('kind')
        if not kind:
            errors.append("Missing required field: 'kind'")

        # 3. Check metadata
        metadata = dsl_dict.get('metadata', {})
        if not metadata:
            errors.append("Missing required field: 'metadata'")
        else:
            if 'id' not in metadata:
                errors.append("Missing required field: 'metadata.id'")
            if 'name' not in metadata:
                errors.append("Missing required field: 'metadata.name'")

        # 4. Check workflow
        workflow = dsl_dict.get('workflow', {})
        if not workflow:
            errors.append("Missing required field: 'workflow'")

        # 5. Check workflow.graph
        graph = workflow.get('graph', {})
        if 'nodes' not in graph:
            errors.append("Missing required field: 'workflow.graph.nodes'")
        if 'edges' not in graph:
            errors.append("Missing required field: 'workflow.graph.edges'")

        # 6. Validate nodes
        nodes = graph.get('nodes', [])
        node_errors = cls._validate_nodes(nodes)
        errors.extend(node_errors)

        # 7. Validate edges
        edges = graph.get('edges', [])
        edge_errors = cls._validate_edges(edges, nodes)
        errors.extend(edge_errors)

        # 8. Validate graph structure (Start/End)
        start_end_errors = cls._validate_start_end(nodes)
        errors.extend(start_end_errors)

        # 9. Validate reachability
        reachability_errors = cls._validate_reachability(nodes, edges)
        errors.extend(reachability_errors)

        if errors:
            error_msg = "Canonical DSL validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
            logger.error(error_msg)
            raise ValueError(error_msg)

        logger.info("Canonical DSL validation passed")
        return True

    @classmethod
    def _validate_nodes(cls, nodes: List[Dict[str, Any]]) -> List[str]:
        """Validate node list"""
        errors = []

        if not isinstance(nodes, list):
            return ["'nodes' must be a list"]

        node_ids = set()
        for i, node in enumerate(nodes):
            if 'id' not in node:
                errors.append(f"Node at index {i}: missing 'id' field")
            elif node['id'] in node_ids:
                errors.append(f"Duplicate node id: '{node['id']}'")
            else:
                node_ids.add(node['id'])

            if 'type' not in node:
                errors.append(f"Node '{node.get('id', i)}': missing 'type' field")

        return errors

    @classmethod
    def _validate_edges(cls, edges: List[Dict[str, Any]], nodes: List[Dict[str, Any]]) -> List[str]:
        """Validate edge list"""
        errors = []

        if not isinstance(edges, list):
            return ["'edges' must be a list"]

        node_ids = {n['id'] for n in nodes if 'id' in n}

        for i, edge in enumerate(edges):
            edge_id = edge.get('id', f'edge_{i}')

            if 'source' not in edge:
                errors.append(f"Edge '{edge_id}': missing 'source' field")
            elif edge['source'] not in node_ids:
                errors.append(f"Edge '{edge_id}': source node '{edge['source']}' not found")

            if 'target' not in edge:
                errors.append(f"Edge '{edge_id}': missing 'target' field")
            elif edge['target'] not in node_ids:
                errors.append(f"Edge '{edge_id}': target node '{edge['target']}' not found")

        return errors

    @classmethod
    def _validate_start_end(cls, nodes: List[Dict[str, Any]]) -> List[str]:
        """Validate Start and End nodes"""
        errors = []

        start_nodes = [n for n in nodes if n.get('type') == 'Start']
        end_nodes = [n for n in nodes if n.get('type') == 'End']

        if len(start_nodes) != 1:
            errors.append(f"Workflow must have exactly one Start node, found {len(start_nodes)}")

        if len(end_nodes) < 1:
            errors.append("Workflow must have at least one End node")

        return errors

    @classmethod
    def _validate_reachability(cls, nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> List[str]:
        """Validate that End nodes are reachable from Start node"""
        errors = []

        start_nodes = [n for n in nodes if n.get('type') == 'Start']
        end_nodes = [n for n in nodes if n.get('type') == 'End']

        if not start_nodes or not end_nodes:
            return errors  # Already reported in _validate_start_end

        start_id = start_nodes[0].get('id')
        end_ids = {n['id'] for n in end_nodes}

        # Build adjacency list
        adjacency = {}
        for node in nodes:
            adjacency[node.get('id', '')] = []

        for edge in edges:
            source = edge.get('source')
            target = edge.get('target')
            if source in adjacency:
                adjacency[source].append(target)

        # BFS from start
        visited = set()
        queue = [start_id]

        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            for neighbor in adjacency.get(current, []):
                if neighbor not in visited:
                    queue.append(neighbor)

        # Check all end nodes are reachable
        unreachable = end_ids - visited
        if unreachable:
            errors.append(f"End nodes not reachable from Start: {unreachable}")

        return errors

    @classmethod
    def validate_judge_branches(cls, branches: List[Dict[str, Any]]) -> List[str]:
        """Validate Judge node branches structure"""
        errors = []

        if not isinstance(branches, list):
            return ["Judge branches must be a list"]

        has_default = False
        for i, branch in enumerate(branches):
            if 'key' not in branch:
                errors.append(f"Branch at index {i}: missing 'key' field")
            if 'targets' not in branch:
                errors.append(f"Branch '{branch.get('key', i)}': missing 'targets' field")

            if branch.get('is_default'):
                has_default = True
            elif branch.get('key') == 'default':
                has_default = True

        # Note: is_default is optional, will be inferred from key == 'default'
        # So we don't require explicit is_default flag

        return errors
