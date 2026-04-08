export { default as StartNode } from './StartNode';
export { default as EndNode } from './EndNode';
export { default as LLMNode } from './LLMNode';
export { default as JudgeNode } from './JudgeNode';
export { default as ScriptNode } from './ScriptNode';
export { default as VariableHandleNode } from './VariableHandleNode';
export { default as UnknownNode } from './UnknownNode';

import StartNode from './StartNode';
import EndNode from './EndNode';
import LLMNode from './LLMNode';
import JudgeNode from './JudgeNode';
import ScriptNode from './ScriptNode';
import VariableHandleNode from './VariableHandleNode';
import UnknownNode from './UnknownNode';

export const nodeTypes = {
  Start: StartNode,
  End: EndNode,
  LLM: LLMNode,
  Judge: JudgeNode,
  Script: ScriptNode,
  VariableHandle: VariableHandleNode,
  Unknown: UnknownNode,
};