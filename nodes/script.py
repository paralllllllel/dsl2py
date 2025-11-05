"""Script 节点

执行 Python 脚本代码的节点
"""

import logging
import json
from typing import Dict, Any
from .base import BaseNode
from core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('Script')
class ScriptNode(BaseNode):
    """Script 节点
    
    执行用户提供的 Python 脚本代码
    支持输入输出参数映射、错误处理和重试机制
    """
    
    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行 Script 节点
        
        Args:
            context: WorkflowContext 上下文对象
            **kwargs: 额外参数
            
        Returns:
            执行结果字典
        """
        logger.info(f"[{self.id}] Script node executing")
        
        try:
            # 获取节点参数
            node_param = self.config.get('nodeParam', {})
            script_content = node_param.get('scriptContent', '')
            script_type = node_param.get('scriptType', 'python')
            
            # 目前只支持 Python
            if script_type != 'python':
                raise ValueError(f"Unsupported script type: {script_type}")
            
            # 获取输入参数
            input_params = self._get_input_params(context)
            
            # 获取重试配置
            retry_config = node_param.get('retryConfig', {})
            retry_enabled = retry_config.get('retryEnabled', False)
            max_retries = retry_config.get('maxRetries', 3) if retry_enabled else 1
            
            # 获取错误处理配置
            try_catch_config = node_param.get('tryCatchConfig', {})
            error_strategy = try_catch_config.get('strategy', 'noop')  # noop/fallback/throw
            
            # 执行脚本（带重试）
            result = None
            last_error = None
            
            for attempt in range(max_retries):
                try:
                    result = self._execute_script(script_content, input_params)
                    break  # 成功则跳出重试循环
                except Exception as e:
                    last_error = e
                    if attempt < max_retries - 1:
                        logger.warning(f"[{self.id}] Script execution failed (attempt {attempt + 1}/{max_retries}): {e}")
                    else:
                        logger.error(f"[{self.id}] Script execution failed after {max_retries} attempts: {e}")
            
            # 如果所有重试都失败
            if result is None:
                if error_strategy == 'noop':
                    # 返回空结果
                    result = {'result': None}
                    logger.warning(f"[{self.id}] Using noop strategy, returning null result")
                elif error_strategy == 'fallback':
                    # 使用降级值
                    fallback_value = try_catch_config.get('fallbackValue', {})
                    result = {'result': fallback_value}
                    logger.warning(f"[{self.id}] Using fallback strategy, returning: {fallback_value}")
                else:  # throw
                    raise last_error
            
            # 保存输出到上下文
            self._save_outputs(context, result)
            
            logger.info(f"[{self.id}] Script node completed")
            return result
            
        except Exception as e:
            logger.error(f"[{self.id}] Script node failed: {e}", exc_info=True)
            raise
    
    def _execute_script(self, script_content: str, input_params: Dict[str, Any]) -> Dict[str, Any]:
        """执行 Python 脚本
        
        Args:
            script_content: Python 脚本代码
            input_params: 输入参数字典
            
        Returns:
            脚本执行结果
        """
        # 准备脚本执行环境
        script_globals = {
            '__builtins__': __builtins__,
            'json': json,
            'params': input_params,  # 将输入参数作为 params 变量传入
        }
        
        script_locals = {}
        
        # 执行脚本代码
        exec(script_content, script_globals, script_locals)
        
        # 调用 main 函数
        if 'main' not in script_locals:
            raise ValueError("Script must define a 'main()' function")
        
        main_func = script_locals['main']
        result = main_func()
        
        # 确保返回值是字典格式
        if not isinstance(result, dict):
            raise ValueError(f"Script main() must return a dict, got {type(result)}")
        
        return result
