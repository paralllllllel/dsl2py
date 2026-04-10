"""Ali Bailian to Canonical DSL Adapter

Converts legacy Ali Bailian YAML DSL to dsl2py/v1alpha1 Canonical DSL.
"""

import logging
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)


class AliBailianAdapter:
    """Import adapter for Ali Bailian DSL"""

    SUPPORTED_SOURCE_VERSION = '0.1.0'

    @classmethod
    def adapt(cls, dsl_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Convert Ali Bailian DSL to Canonical DSL

        Args:
            dsl_dict: Ali Bailian format DSL dictionary

        Returns:
            Canonical DSL dictionary
        """
        logger.info("Converting Ali Bailian DSL to Canonical format")

        # Generate workflow ID from app name or use default
        app_name = dsl_dict.get('app', {}).get('name', 'unnamed')
        workflow_id = cls._sanitize_id(app_name)

        canonical = {
            'dsl_version': 'dsl2py/v1alpha1',
            'kind': dsl_dict.get('kind', 'workflow'),
            'metadata': {
                'id': workflow_id,
                'name': app_name,
                'description': '',
                'tags': [],
                'source': {
                    'platform': 'ali_bailian',
                    'imported_from': None
                },
                'created_at': datetime.utcnow().isoformat() + 'Z',
                'updated_at': datetime.utcnow().isoformat() + 'Z'
            },
            'workflow': {}
        }

        # Copy original version info
        if 'version' in dsl_dict:
            canonical['metadata']['source']['original_version'] = dsl_dict['version']

        # Adapt globals (globalConfig -> globals, camelCase -> snake_case)
        global_config = dsl_dict.get('workflow', {}).get('globalConfig', {})
        canonical['workflow']['globals'] = cls._adapt_globals(global_config)

        # Adapt graph (nodes + edges)
        graph = dsl_dict.get('workflow', {}).get('graph', {})
        adapted_graph = {
            'nodes': [cls._adapt_node(n) for n in graph.get('nodes', [])],
            'edges': [cls._adapt_edge(e) for e in graph.get('edges', [])]
        }
        canonical['workflow']['graph'] = adapted_graph

        # Preserve UI info (x, y positions)
        canonical['workflow']['ui'] = cls._adapt_ui(graph.get('nodes', []))

        logger.info(f"Conversion complete: {len(adapted_graph['nodes'])} nodes, {len(adapted_graph['edges'])} edges")
        return canonical

    @classmethod
    def _sanitize_id(cls, name: str) -> str:
        """Convert name to valid ID (alphanumeric + underscore)"""
        import re
        # Convert spaces and special chars to underscores, keep alphanumeric and underscores
        sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        # Remove consecutive underscores
        sanitized = re.sub(r'_+', '_', sanitized)
        # Lowercase
        return sanitized.lower().strip('_')

    @classmethod
    def _adapt_globals(cls, global_config: Dict[str, Any]) -> Dict[str, Any]:
        """Convert globalConfig camelCase to snake_case"""
        globals_dict = {}

        # Map Ali Bailian globals to Canonical
        mapping = {
            'historyMaxRound': 'history_max_round',
            'retryMaxAttempts': 'retry_max_attempts',
            'modelProvider': 'model_provider',
            'defaultModel': 'default_model',
        }

        for key, value in global_config.items():
            canonical_key = mapping.get(key, cls._camel_to_snake(key))
            globals_dict[canonical_key] = value

        return globals_dict

    @classmethod
    def _camel_to_snake(cls, name: str) -> str:
        """Convert camelCase to snake_case"""
        import re
        # Insert underscore before uppercase letters, then lowercase
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
        return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

    @classmethod
    def _adapt_node(cls, node: Dict[str, Any]) -> Dict[str, Any]:
        """Convert node structure from Ali Bailian to Canonical"""
        result = {
            'id': node['id'],
            'type': node['type'],
            'name': node.get('name', node['id']),
        }

        config = node.get('config', {})

        # inputs: convert from inputParams with valueFrom
        result['inputs'] = cls._adapt_inputs(config.get('inputParams', []))

        # outputs: rename outputParams -> outputs
        result['outputs'] = config.get('outputParams', [])

        # data: rename nodeParam -> data
        node_param = config.get('nodeParam', {})

        # Special handling for Judge nodes: convert branch format
        if node['type'] == 'Judge':
            if 'branches' in node_param:
                node_param = dict(node_param)  # Copy to avoid modifying original
                node_param['branches'] = cls._adapt_judge_branches(node_param['branches'])

        result['data'] = node_param

        # runtime: extract retry config if present
        if 'retryConfig' in config:
            result['runtime'] = {'retry': config['retryConfig']}

        return result

    @classmethod
    def _adapt_inputs(cls, input_params: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert input params: valueFrom -> source.{kind}"""
        adapted = []
        for param in input_params:
            value_from = param.get('valueFrom', 'input')
            value = param.get('value', '')

            # Determine source kind
            if value_from == 'refer':
                source = {
                    'kind': 'ref',
                    'value': value
                }
            else:
                # 'input' or any other value -> literal
                source = {
                    'kind': 'literal',
                    'value': value
                }

            adapted_param = {
                'key': param.get('key'),
                'source': source,
            }

            # Preserve type if present
            if 'type' in param:
                adapted_param['type'] = param['type']

            adapted.append(adapted_param)

        return adapted

    @classmethod
    def _adapt_judge_branches(cls, branches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert Judge branches: id -> key, targetIds -> targets, infer is_default"""
        adapted = []
        for branch in branches:
            branch_id = branch.get('id', '')
            is_default = (branch_id == 'default')

            adapted_branch = {
                'key': branch_id,
                'label': branch.get('label', branch_id),
                'logic': branch.get('logic', 'and'),
                'conditions': branch.get('conditions', []),
                'targets': branch.get('targetIds', []),
                'is_default': is_default
            }

            # Add target if present (some branches have targetId singular)
            if 'targetId' in branch and not adapted_branch['targets']:
                adapted_branch['targets'] = [branch['targetId']]

            adapted.append(adapted_branch)

        return adapted

    @classmethod
    def _adapt_edge(cls, edge: Dict[str, Any]) -> Dict[str, Any]:
        """Convert edge: sourceHandle -> source_handle, targetHandle -> target_handle"""
        return {
            'id': edge.get('id', f"{edge['source']}-{edge['target']}"),
            'source': edge['source'],
            'target': edge['target'],
            'source_handle': edge.get('sourceHandle'),
            'target_handle': edge.get('targetHandle'),
            'branch_key': edge.get('branch_key'),
            'metadata': edge.get('metadata', {})
        }

    @classmethod
    def _adapt_ui(cls, nodes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract UI info (x, y positions) from nodes"""
        ui = {
            'viewport': {'x': 0, 'y': 0, 'zoom': 1},
            'nodes': {}
        }

        for node in nodes:
            node_id = node['id']
            x = node.get('x')
            y = node.get('y')

            if x is not None or y is not None:
                ui['nodes'][node_id] = {
                    'position': {
                        'x': x or 0,
                        'y': y or 0
                    }
                }

        return ui
