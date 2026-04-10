import unittest
from pathlib import Path

from backend.core.unified_parser import UnifiedParser
from backend.core.workflow import WorkflowGraph
from backend.core.engine import WorkflowEngine


class FakeLLMClient:
    def chat(self, messages, model, temperature=None, max_tokens=None):
        user_messages = [m for m in messages if m.get('role') == 'user']
        if not user_messages:
            return "no-user-message"

        content = user_messages[-1].get('content', '')
        if isinstance(content, list):
            text_parts = [item.get('text', '') for item in content if item.get('type') == 'text']
            return " | ".join(text_parts)
        return content


class CanonicalRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.repo_root = Path(__file__).resolve().parents[1]

    def test_canonical_example_executes(self):
        dsl_path = self.repo_root / "examples" / "simple_workflow_canonical.yml"
        dsl_dict = UnifiedParser.load(str(dsl_path))

        engine = WorkflowEngine(WorkflowGraph(dsl_dict), llm_client=FakeLLMClient())
        result = engine.run({"question": "你好"})

        self.assertEqual(result["type"], "text")
        self.assertEqual(result["result"], "你好")

    def test_legacy_example_still_executes_via_adapter(self):
        dsl_path = self.repo_root / "examples" / "simple_workflow.yml"
        dsl_dict = UnifiedParser.load(str(dsl_path))

        engine = WorkflowEngine(WorkflowGraph(dsl_dict), llm_client=FakeLLMClient())
        result = engine.run({"question": "兼容性验证"})

        self.assertEqual(result["type"], "text")
        self.assertEqual(result["result"], "兼容性验证")

    def test_canonical_judge_condition_sources_are_evaluated(self):
        dsl_dict = {
            "dsl_version": "dsl2py/v1alpha1",
            "kind": "workflow",
            "metadata": {"id": "judge_test", "name": "judge_test"},
            "workflow": {
                "graph": {
                    "nodes": [
                        {
                            "id": "start",
                            "type": "Start",
                            "name": "开始",
                            "outputs": [{"key": "count", "type": "number"}],
                            "data": {},
                        },
                        {
                            "id": "judge",
                            "type": "Judge",
                            "name": "判断",
                            "data": {
                                "branches": [
                                    {
                                        "key": "multi",
                                        "label": "多空",
                                        "logic": "and",
                                        "conditions": [
                                            {
                                                "operator": "greater",
                                                "left": {
                                                    "type": "number",
                                                    "source": {
                                                        "kind": "ref",
                                                        "value": "${start.count}",
                                                    },
                                                },
                                                "right": {
                                                    "type": "number",
                                                    "source": {
                                                        "kind": "literal",
                                                        "value": "1",
                                                    },
                                                },
                                            }
                                        ],
                                        "targets": ["end_multi"],
                                    },
                                    {
                                        "key": "default",
                                        "label": "默认",
                                        "is_default": True,
                                        "targets": ["end_single"],
                                    },
                                ]
                            },
                        },
                        {
                            "id": "end_multi",
                            "type": "End",
                            "name": "结束1",
                            "data": {
                                "response": {
                                    "mode": "text",
                                    "template": "multi",
                                }
                            },
                        },
                        {
                            "id": "end_single",
                            "type": "End",
                            "name": "结束2",
                            "data": {
                                "response": {
                                    "mode": "text",
                                    "template": "single",
                                }
                            },
                        },
                    ],
                    "edges": [
                        {"id": "e1", "source": "start", "target": "judge"},
                        {"id": "e2", "source": "judge", "target": "end_multi"},
                        {"id": "e3", "source": "judge", "target": "end_single"},
                    ],
                }
            },
        }

        engine = WorkflowEngine(WorkflowGraph(dsl_dict))
        result = engine.run({"count": 2})

        self.assertEqual(result["type"], "text")
        self.assertEqual(result["result"], "multi")


if __name__ == "__main__":
    unittest.main()
