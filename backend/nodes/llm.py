"""LLM 节点

大语言模型调用节点，支持文本和视觉模型
"""

from typing import Dict, Any, List, Optional
import logging
from .base import BaseNode
from backend.core.registry import NodeRegistry

logger = logging.getLogger(__name__)


@NodeRegistry.register('LLM')
class LLMNode(BaseNode):
    """LLM 节点

    调用大语言模型进行推理
    """

    def __init__(self, id: str, name: str, config: Dict[str, Any]):
        """初始化 LLM 节点

        Args:
            id: 节点ID
            name: 节点名称
            config: 节点配置
        """
        super().__init__(id, name, config)
        self.llm_client = None  # 将在执行时从全局配置获取

    def execute(self, context, **kwargs) -> Dict[str, Any]:
        """执行 LLM 节点

        Args:
            context: WorkflowContext 上下文对象

        Returns:
            LLM 输出结果
        """
        logger.info(f"[{self.id}] LLM node executing")

        # 获取 LLM 客户端（从 kwargs 传入）
        llm_client = kwargs.get('llm_client')
        if not llm_client:
            raise ValueError("LLM client not provided")

        # 获取节点参数
        node_param = self.config.get('nodeParam', {})

        # 解析提示词
        sys_prompt = self._get_system_prompt(node_param)
        user_prompt = self._get_user_prompt(node_param)

        sys_prompt = self._resolve_template(sys_prompt, context)
        user_prompt = self._resolve_template(user_prompt, context)

        # 获取模型配置
        model_config = self._get_model_config(node_param)
        model_id = model_config.get('modelId', 'qwen-max')
        params = model_config.get('params', {})
        refer_params = model_config.get('referParams', [])
        capabilities = model_config.get('capabilities', [])

        # 处理引用参数（如图片URL）
        resolved_refer_params = {}
        for param in refer_params:
            key = param.get('key')
            value = param.get('value', '')
            resolved_refer_params[key] = self._resolve_template(value, context)

        # 判断是否为视觉模型
        # 判断条件：
        # 1. capabilities 包含 'VU'
        # 2. 有 vlImageUrl 参数
        # 3. 模型名包含 'vl' 或 'vision'
        is_vision_model = (
            'VU' in capabilities or
            'vlImageUrl' in resolved_refer_params or
            'vl' in model_id.lower() or
            'vision' in model_id.lower()
        )

        try:
            # 构建消息
            if is_vision_model and 'vlImageUrl' in resolved_refer_params:
                # 视觉模型调用
                image_url = resolved_refer_params['vlImageUrl']
                logger.info(f"[{self.id}] Calling vision model: {model_id}, image_url={image_url[:100]}...")
                result = self._call_vision_llm(
                    llm_client=llm_client,
                    sys_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    image_url=image_url,
                    model_id=model_id,
                    params=params
                )
            else:
                # 普通文本模型调用
                logger.info(f"[{self.id}] Calling text model: {model_id}")
                if not is_vision_model:
                    logger.debug(f"[{self.id}] Not detected as vision model (capabilities={capabilities}, has_vlImageUrl={'vlImageUrl' in resolved_refer_params})")
                result = self._call_text_llm(
                    llm_client=llm_client,
                    sys_prompt=sys_prompt,
                    user_prompt=user_prompt,
                    model_id=model_id,
                    params=params
                )

            # 保存结果到上下文
            context.set_value(self.id, 'result', result)

            logger.info(f"[{self.id}] LLM node completed")
            return {'result': result}

        except Exception as e:
            logger.error(f"[{self.id}] LLM call failed: {e}")

            # 处理错误策略
            try_catch_config = node_param.get('tryCatchConfig', {})
            strategy = try_catch_config.get('strategy', 'throw')

            if strategy == 'noop':
                # 使用默认值
                default_values = try_catch_config.get('defaultValues', [])
                for default_val in default_values:
                    if default_val.get('key') == 'result':
                        default_result = default_val.get('value', '')
                        context.set_value(self.id, 'result', default_result)
                        logger.warning(f"[{self.id}] Using default value due to error")
                        return {'result': default_result}

            # 重新抛出异常
            raise

    def _get_system_prompt(self, node_param: Dict[str, Any]) -> str:
        """兼容获取系统提示词"""
        if 'sysPromptContent' in node_param:
            return node_param.get('sysPromptContent', '')

        prompt = node_param.get('prompt', {})
        return prompt.get('system', '')

    def _get_user_prompt(self, node_param: Dict[str, Any]) -> str:
        """兼容获取用户提示词"""
        if 'promptContent' in node_param:
            return node_param.get('promptContent', '')

        prompt = node_param.get('prompt', {})
        return prompt.get('user', '')

    def _get_model_config(self, node_param: Dict[str, Any]) -> Dict[str, Any]:
        """兼容获取模型配置"""
        if 'modelConfig' in node_param:
            return node_param.get('modelConfig', {})

        model = node_param.get('model', {})
        refer_params = (
            model.get('refer_params') or
            model.get('referParams') or
            []
        )
        capabilities = model.get('capabilities', [])

        return {
            'modelId': model.get('model', 'qwen-max'),
            'params': model.get('params', {}),
            'referParams': refer_params,
            'capabilities': capabilities,
        }

    def _call_text_llm(
        self,
        llm_client,
        sys_prompt: str,
        user_prompt: str,
        model_id: str,
        params: Dict[str, Any]
    ) -> str:
        """调用文本 LLM

        Args:
            llm_client: LLM 客户端
            sys_prompt: 系统提示词
            user_prompt: 用户提示词
            model_id: 模型ID
            params: 模型参数

        Returns:
            模型输出
        """
        messages = []

        if sys_prompt:
            messages.append({"role": "system", "content": sys_prompt})

        if user_prompt:
            messages.append({"role": "user", "content": user_prompt})

        # 提取温度参数
        temperature = params.get('temperature', 0.7)
        max_tokens = params.get('maxTokens')

        # 调用 API
        result = llm_client.chat(
            messages=messages,
            model=model_id,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return result

    def _call_vision_llm(
        self,
        llm_client,
        sys_prompt: str,
        user_prompt: str,
        image_url: str,
        model_id: str,
        params: Dict[str, Any]
    ) -> str:
        """调用视觉 LLM

        Args:
            llm_client: LLM 客户端
            sys_prompt: 系统提示词
            user_prompt: 用户提示词
            image_url: 图片 URL
            model_id: 模型ID
            params: 模型参数

        Returns:
            模型输出
        """
        messages = []

        if sys_prompt:
            messages.append({"role": "system", "content": sys_prompt})

        # 构建包含图片的用户消息
        user_content = []

        if user_prompt:
            user_content.append({"type": "text", "text": user_prompt})

        if image_url:
            user_content.append({
                "type": "image_url",
                "image_url": {"url": image_url}
            })

        messages.append({
            "role": "user",
            "content": user_content
        })

        # 提取温度参数
        temperature = params.get('temperature', 0.7)
        max_tokens = params.get('maxTokens')

        # 调用 API
        result = llm_client.chat(
            messages=messages,
            model=model_id,
            temperature=temperature,
            max_tokens=max_tokens
        )

        return result
