"""LLM 客户端封装

统一封装多厂商 LLM API 调用
"""

from typing import Dict, Any, List, Optional
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)


class LLMClient:
    """LLM 客户端

    支持 OpenAI 兼容的 API（包括 DashScope、Azure 等）
    """

    def __init__(
        self,
        api_key: str,
        base_url: str,
        default_model: str = "qwen-max",
        timeout: int = 120
    ):
        """初始化 LLM 客户端

        Args:
            api_key: API 密钥
            base_url: API 基础 URL
            default_model: 默认模型名称
            timeout: 请求超时时间（秒）
        """
        self.api_key = api_key
        self.base_url = base_url
        self.default_model = default_model
        self.timeout = timeout

        # 创建 OpenAI 客户端
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout
        )

        logger.info(f"LLM Client initialized with base_url={base_url}")

    def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """发送聊天请求

        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}]
            model: 模型名称，如果为 None 则使用默认模型
            temperature: 温度参数
            max_tokens: 最大生成 token 数
            **kwargs: 其他参数

        Returns:
            模型生成的文本

        Raises:
            Exception: API 调用失败
        """
        if model is None:
            model = self.default_model

        try:
            logger.debug(f"Calling LLM API: model={model}, messages={len(messages)}")

            # 构建请求参数
            request_params = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
            }

            if max_tokens:
                request_params["max_tokens"] = max_tokens

            # 合并额外参数
            request_params.update(kwargs)

            # 调用 API
            response = self.client.chat.completions.create(**request_params)

            # 提取响应内容
            result = response.choices[0].message.content

            logger.debug(f"LLM API response: {len(result)} characters")
            return result

        except Exception as e:
            logger.error(f"LLM API call failed: {e}")
            raise

    def chat_with_retry(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        max_retries: int = 3,
        retry_interval: int = 1,
        **kwargs
    ) -> str:
        """带重试的聊天请求

        Args:
            messages: 消息列表
            model: 模型名称
            max_retries: 最大重试次数
            retry_interval: 重试间隔（秒）
            **kwargs: 其他参数

        Returns:
            模型生成的文本

        Raises:
            Exception: 重试后仍然失败
        """
        import time

        last_error = None

        for attempt in range(max_retries):
            try:
                return self.chat(messages=messages, model=model, **kwargs)
            except Exception as e:
                last_error = e
                logger.warning(f"LLM API call failed (attempt {attempt + 1}/{max_retries}): {e}")

                if attempt < max_retries - 1:
                    time.sleep(retry_interval)

        # 所有重试都失败
        logger.error(f"LLM API call failed after {max_retries} attempts")
        raise last_error

    def chat_with_vision(
        self,
        text: str,
        image_url: str,
        model: Optional[str] = None,
        **kwargs
    ) -> str:
        """带视觉输入的聊天请求

        Args:
            text: 文本提示
            image_url: 图片 URL
            model: 模型名称（需要是视觉模型）
            **kwargs: 其他参数

        Returns:
            模型生成的文本
        """
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": text},
                    {"type": "image_url", "image_url": {"url": image_url}}
                ]
            }
        ]

        return self.chat(messages=messages, model=model, **kwargs)
