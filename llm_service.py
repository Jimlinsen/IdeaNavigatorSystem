"""
想法导航系统 - LLM服务层
Unified LLM Service Layer for IdeaNavigatorSystem

统一的LLM抽象层，支持Claude和OpenAI：
- LLMServiceInterface: 抽象基类
- ClaudeService: Anthropic Claude实现
- OpenAIService: OpenAI GPT实现
- CachedLLMService: 带缓存的装饰器
- LLMServiceFactory: 工厂类

作者: IdeaNavigatorSystem Team
"""

import os
import json
import hashlib
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import (
    List, Dict, Any, Optional, Generator,
    Union, Literal, TypeVar, Generic, Tuple, NoReturn
)
import threading
import logging

# 配置日志
logger = logging.getLogger(__name__)
from enum import Enum
from datetime import datetime


# ============================================================================
# 异常定义
# ============================================================================

class LLMServiceError(Exception):
    """LLM服务基础异常"""

    def __init__(self, message: str, provider: str = "unknown", details: Dict = None):
        self.message = message
        self.provider = provider
        self.details = details or {}
        super().__init__(self.message)

    def __str__(self):
        return f"[{self.provider}] {self.message}"


class RateLimitError(LLMServiceError):
    """API速率限制异常"""

    def __init__(
        self,
        message: str,
        provider: str = "unknown",
        retry_after: Optional[float] = None,
        details: Dict = None
    ):
        super().__init__(message, provider, details)
        self.retry_after = retry_after


class AuthenticationError(LLMServiceError):
    """认证失败异常"""
    pass


class InvalidRequestError(LLMServiceError):
    """无效请求异常"""
    pass


class ModelNotFoundError(LLMServiceError):
    """模型不存在异常"""
    pass


class ServiceUnavailableError(LLMServiceError):
    """服务不可用异常"""
    pass


class ContentFilterError(LLMServiceError):
    """内容过滤异常"""
    pass


class ContextLengthExceededError(LLMServiceError):
    """上下文长度超限异常"""

    def __init__(
        self,
        message: str,
        provider: str = "unknown",
        max_tokens: Optional[int] = None,
        requested_tokens: Optional[int] = None,
        details: Dict = None
    ):
        super().__init__(message, provider, details)
        self.max_tokens = max_tokens
        self.requested_tokens = requested_tokens


# ============================================================================
# 数据结构定义
# ============================================================================

class MessageRole(Enum):
    """消息角色"""
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


@dataclass
class Message:
    """消息结构"""
    role: str  # "system", "user", "assistant"
    content: str

    def to_dict(self) -> Dict[str, str]:
        return {"role": self.role, "content": self.content}

    @classmethod
    def from_dict(cls, data: Dict[str, str]) -> "Message":
        return cls(role=data["role"], content=data["content"])


@dataclass
class TokenUsage:
    """Token使用统计"""
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> Dict[str, int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens
        }


@dataclass
class LLMResponse:
    """LLM响应结构"""
    content: str
    usage: TokenUsage
    model: str
    cached: bool = False
    finish_reason: Optional[str] = None
    latency_ms: Optional[float] = None
    raw_response: Optional[Dict] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "usage": self.usage.to_dict(),
            "model": self.model,
            "cached": self.cached,
            "finish_reason": self.finish_reason,
            "latency_ms": self.latency_ms
        }


@dataclass
class StreamChunk:
    """流式响应块"""
    content: str
    is_final: bool = False
    finish_reason: Optional[str] = None


@dataclass
class CacheEntry:
    """缓存条目"""
    response: LLMResponse
    created_at: float
    ttl: float

    def is_expired(self) -> bool:
        return time.time() - self.created_at > self.ttl


# ============================================================================
# 抽象接口定义
# ============================================================================

class LLMServiceInterface(ABC):
    """
    LLM服务抽象接口

    所有LLM实现必须继承此类并实现以下方法：
    - complete(): 同步完成请求
    - stream(): 流式完成请求
    """

    @property
    @abstractmethod
    def provider(self) -> str:
        """返回服务提供商名称"""
        pass

    @property
    @abstractmethod
    def default_model(self) -> str:
        """返回默认模型名称"""
        pass

    @abstractmethod
    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """
        同步完成请求

        参数:
            messages: 消息列表，格式为 [{"role": "user|assistant|system", "content": "..."}]
            temperature: 温度参数，控制随机性 (0.0-2.0)
            max_tokens: 最大生成token数
            json_mode: 是否启用JSON模式（强制输出有效JSON）
            model: 可选的模型名称，不指定则使用默认模型
            **kwargs: 其他模型特定参数

        返回:
            LLMResponse: 包含内容、用量统计等的响应对象

        异常:
            LLMServiceError: 服务错误
            RateLimitError: 速率限制
            AuthenticationError: 认证失败
        """
        pass

    @abstractmethod
    def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: Optional[str] = None,
        **kwargs
    ) -> Generator[StreamChunk, None, None]:
        """
        流式完成请求

        参数:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大生成token数
            model: 可选的模型名称
            **kwargs: 其他参数

        生成:
            StreamChunk: 流式响应块
        """
        pass

    def validate_messages(self, messages: List[Dict[str, str]]) -> bool:
        """验证消息格式"""
        valid_roles = {"system", "user", "assistant"}
        for msg in messages:
            if not isinstance(msg, dict):
                return False
            if "role" not in msg or "content" not in msg:
                return False
            if msg["role"] not in valid_roles:
                return False
        return True


# ============================================================================
# Claude服务实现
# ============================================================================

class ClaudeService(LLMServiceInterface):
    """
    Anthropic Claude服务实现

    支持的模型:
    - claude-3-opus-20240229
    - claude-3-sonnet-20240229
    - claude-3-haiku-20240307
    - claude-3-5-sonnet-20240620
    """

    DEFAULT_MODEL = "claude-sonnet-4-20250514"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout: float = 60.0
    ):
        """
        初始化Claude服务

        参数:
            api_key: API密钥，不提供则从环境变量ANTHROPIC_API_KEY读取
            base_url: 可选的自定义API地址
            default_model: 默认模型名称
            timeout: 请求超时时间（秒）
        """
        self._api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self._base_url = base_url
        self._default_model = default_model or self.DEFAULT_MODEL
        self._timeout = timeout
        self._client = None

        if not self._api_key:
            raise AuthenticationError(
                "API key not provided. Set ANTHROPIC_API_KEY environment variable or pass api_key parameter.",
                provider="claude"
            )

    @property
    def provider(self) -> str:
        return "claude"

    @property
    def default_model(self) -> str:
        return self._default_model

    def _get_client(self):
        """延迟初始化客户端"""
        if self._client is None:
            try:
                import anthropic

                client_kwargs = {
                    "api_key": self._api_key,
                    "timeout": self._timeout
                }
                if self._base_url:
                    client_kwargs["base_url"] = self._base_url

                self._client = anthropic.Anthropic(**client_kwargs)
            except ImportError:
                raise LLMServiceError(
                    "anthropic library not installed. Install with: pip install anthropic",
                    provider="claude"
                )
        return self._client

    def _convert_messages(
        self,
        messages: List[Dict[str, str]]
    ) -> Tuple[Optional[str], List[Dict[str, str]]]:
        """
        转换消息格式为Claude API格式
        Claude需要单独的system参数，不支持在messages中包含system角色

        返回: (system_message, user_messages)
        """
        system_msg = None
        user_messages = []

        for msg in messages:
            if msg["role"] == "system":
                # Claude只支持一个system message
                system_msg = msg["content"]
            else:
                user_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

        return system_msg, user_messages

    def _handle_error(self, e: Exception) -> NoReturn:
        """统一处理Anthropic异常 - 总是抛出异常"""
        import anthropic

        if isinstance(e, anthropic.RateLimitError):
            raise RateLimitError(
                str(e),
                provider="claude",
                details={"original_error": str(e)}
            )
        elif isinstance(e, anthropic.AuthenticationError):
            raise AuthenticationError(
                str(e),
                provider="claude",
                details={"original_error": str(e)}
            )
        elif isinstance(e, anthropic.BadRequestError):
            error_msg = str(e)
            if "context_length" in error_msg.lower() or "too many tokens" in error_msg.lower():
                raise ContextLengthExceededError(
                    error_msg,
                    provider="claude",
                    details={"original_error": str(e)}
                )
            raise InvalidRequestError(
                error_msg,
                provider="claude",
                details={"original_error": str(e)}
            )
        elif isinstance(e, anthropic.NotFoundError):
            raise ModelNotFoundError(
                str(e),
                provider="claude",
                details={"original_error": str(e)}
            )
        elif isinstance(e, anthropic.APIStatusError):
            raise ServiceUnavailableError(
                str(e),
                provider="claude",
                details={"original_error": str(e)}
            )
        else:
            raise LLMServiceError(
                str(e),
                provider="claude",
                details={"original_error": str(e)}
            )

    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """同步完成请求"""
        if not self.validate_messages(messages):
            raise InvalidRequestError(
                "Invalid message format",
                provider="claude"
            )

        if not 0.0 <= temperature <= 2.0:
            raise InvalidRequestError(
                f"Temperature must be between 0.0 and 2.0, got {temperature}",
                provider="claude"
            )

        client = self._get_client()
        system_msg, user_messages = self._convert_messages(messages)
        model_name = model or self._default_model

        # 构建请求参数
        request_kwargs = {
            "model": model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": user_messages
        }

        if system_msg:
            request_kwargs["system"] = system_msg

        # JSON模式处理 - Claude通过提示词实现
        if json_mode:
            json_instruction = "\n\nIMPORTANT: You must respond with valid JSON only. No other text or explanation."
            if system_msg:
                request_kwargs["system"] = system_msg + json_instruction
            else:
                request_kwargs["system"] = json_instruction.strip()

        # 添加其他参数
        request_kwargs.update(kwargs)

        start_time = time.time()

        try:
            response = client.messages.create(**request_kwargs)
            latency_ms = (time.time() - start_time) * 1000

            # 提取内容
            content = ""
            if response.content:
                for block in response.content:
                    if hasattr(block, 'text'):
                        content += block.text

            # 构建使用统计
            usage = TokenUsage(
                prompt_tokens=response.usage.input_tokens,
                completion_tokens=response.usage.output_tokens
            )

            return LLMResponse(
                content=content,
                usage=usage,
                model=response.model,
                cached=False,
                finish_reason=response.stop_reason,
                latency_ms=latency_ms,
                raw_response={
                    "id": response.id,
                    "type": response.type,
                    "stop_reason": response.stop_reason
                }
            )

        except Exception as e:
            self._handle_error(e)

    def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: Optional[str] = None,
        **kwargs
    ) -> Generator[StreamChunk, None, None]:
        """流式完成请求"""
        if not self.validate_messages(messages):
            raise InvalidRequestError(
                "Invalid message format",
                provider="claude"
            )

        client = self._get_client()
        system_msg, user_messages = self._convert_messages(messages)
        model_name = model or self._default_model

        request_kwargs = {
            "model": model_name,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": user_messages,
            "stream": True
        }

        if system_msg:
            request_kwargs["system"] = system_msg

        request_kwargs.update(kwargs)

        try:
            with client.messages.stream(**request_kwargs) as stream:
                for text in stream.text_stream:
                    yield StreamChunk(content=text, is_final=False)

                # 最后一个chunk标记结束
                yield StreamChunk(
                    content="",
                    is_final=True,
                    finish_reason=stream.get_final_message().stop_reason
                )

        except Exception as e:
            self._handle_error(e)


# ============================================================================
# OpenAI服务实现
# ============================================================================

class OpenAIService(LLMServiceInterface):
    """
    OpenAI GPT服务实现

    支持的模型:
    - gpt-4
    - gpt-4-turbo
    - gpt-4o
    - gpt-3.5-turbo
    """

    DEFAULT_MODEL = "gpt-4o"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        organization: Optional[str] = None,
        default_model: Optional[str] = None,
        timeout: float = 60.0
    ):
        """
        初始化OpenAI服务

        参数:
            api_key: API密钥，不提供则从环境变量OPENAI_API_KEY读取
            base_url: 可选的自定义API地址（兼容OpenAI API的服务）
            organization: 可选的组织ID
            default_model: 默认模型名称
            timeout: 请求超时时间（秒）
        """
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._base_url = base_url
        self._organization = organization
        self._default_model = default_model or self.DEFAULT_MODEL
        self._timeout = timeout
        self._client = None

        if not self._api_key:
            raise AuthenticationError(
                "API key not provided. Set OPENAI_API_KEY environment variable or pass api_key parameter.",
                provider="openai"
            )

    @property
    def provider(self) -> str:
        return "openai"

    @property
    def default_model(self) -> str:
        return self._default_model

    def _get_client(self):
        """延迟初始化客户端"""
        if self._client is None:
            try:
                import openai

                client_kwargs = {
                    "api_key": self._api_key,
                    "timeout": self._timeout
                }
                if self._base_url:
                    client_kwargs["base_url"] = self._base_url
                if self._organization:
                    client_kwargs["organization"] = self._organization

                self._client = openai.OpenAI(**client_kwargs)
            except ImportError:
                raise LLMServiceError(
                    "openai library not installed. Install with: pip install openai",
                    provider="openai"
                )
        return self._client

    def _handle_error(self, e: Exception) -> NoReturn:
        """统一处理OpenAI异常 - 总是抛出异常"""
        import openai

        if isinstance(e, openai.RateLimitError):
            raise RateLimitError(
                str(e),
                provider="openai",
                details={"original_error": str(e)}
            )
        elif isinstance(e, openai.AuthenticationError):
            raise AuthenticationError(
                str(e),
                provider="openai",
                details={"original_error": str(e)}
            )
        elif isinstance(e, openai.BadRequestError):
            error_msg = str(e)
            if "context_length" in error_msg.lower() or "maximum context" in error_msg.lower():
                raise ContextLengthExceededError(
                    error_msg,
                    provider="openai",
                    details={"original_error": str(e)}
                )
            raise InvalidRequestError(
                error_msg,
                provider="openai",
                details={"original_error": str(e)}
            )
        elif isinstance(e, openai.NotFoundError):
            raise ModelNotFoundError(
                str(e),
                provider="openai",
                details={"original_error": str(e)}
            )
        elif isinstance(e, openai.APIStatusError):
            raise ServiceUnavailableError(
                str(e),
                provider="openai",
                details={"original_error": str(e)}
            )
        else:
            raise LLMServiceError(
                str(e),
                provider="openai",
                details={"original_error": str(e)}
            )

    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """同步完成请求"""
        if not self.validate_messages(messages):
            raise InvalidRequestError(
                "Invalid message format",
                provider="openai"
            )

        if not 0.0 <= temperature <= 2.0:
            raise InvalidRequestError(
                f"Temperature must be between 0.0 and 2.0, got {temperature}",
                provider="openai"
            )

        client = self._get_client()
        model_name = model or self._default_model

        # 构建请求参数
        request_kwargs = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        # JSON模式 - OpenAI原生支持
        if json_mode:
            request_kwargs["response_format"] = {"type": "json_object"}
            # 确保system message中包含JSON指令
            has_json_instruction = any(
                "json" in msg.get("content", "").lower()
                for msg in messages
                if msg.get("role") == "system"
            )
            if not has_json_instruction:
                # 添加JSON指令到第一条system消息或创建新的
                modified_messages = list(messages)
                json_instruction = "You must respond with valid JSON only."

                system_idx = next(
                    (i for i, m in enumerate(modified_messages) if m["role"] == "system"),
                    None
                )
                if system_idx is not None:
                    modified_messages[system_idx] = {
                        "role": "system",
                        "content": modified_messages[system_idx]["content"] + f"\n\n{json_instruction}"
                    }
                else:
                    modified_messages.insert(0, {"role": "system", "content": json_instruction})

                request_kwargs["messages"] = modified_messages

        # 添加其他参数
        request_kwargs.update(kwargs)

        start_time = time.time()

        try:
            response = client.chat.completions.create(**request_kwargs)
            latency_ms = (time.time() - start_time) * 1000

            # 提取内容
            content = response.choices[0].message.content or ""

            # 构建使用统计
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens
            )

            return LLMResponse(
                content=content,
                usage=usage,
                model=response.model,
                cached=False,
                finish_reason=response.choices[0].finish_reason,
                latency_ms=latency_ms,
                raw_response={
                    "id": response.id,
                    "created": response.created,
                    "system_fingerprint": getattr(response, 'system_fingerprint', None)
                }
            )

        except Exception as e:
            self._handle_error(e)

    def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: Optional[str] = None,
        **kwargs
    ) -> Generator[StreamChunk, None, None]:
        """流式完成请求"""
        if not self.validate_messages(messages):
            raise InvalidRequestError(
                "Invalid message format",
                provider="openai"
            )

        client = self._get_client()
        model_name = model or self._default_model

        request_kwargs = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True
        }

        request_kwargs.update(kwargs)

        try:
            stream = client.chat.completions.create(**request_kwargs)

            for chunk in stream:
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    content = delta.content or ""
                    finish_reason = chunk.choices[0].finish_reason

                    yield StreamChunk(
                        content=content,
                        is_final=finish_reason is not None,
                        finish_reason=finish_reason
                    )

        except Exception as e:
            self._handle_error(e)


# ============================================================================
# 缓存装饰器实现
# ============================================================================

class CachedLLMService(LLMServiceInterface):
    """
    带缓存的LLM服务装饰器

    使用内存字典缓存响应，支持可配置的TTL（生存时间）。
    缓存键基于请求参数的哈希值生成。
    """

    def __init__(
        self,
        service: LLMServiceInterface,
        ttl: float = 3600.0,
        max_cache_size: int = 1000
    ):
        """
        初始化缓存服务

        参数:
            service: 被包装的LLM服务
            ttl: 缓存生存时间（秒），默认1小时
            max_cache_size: 最大缓存条目数
        """
        self._service = service
        self._ttl = ttl
        self._max_cache_size = max_cache_size
        self._cache: Dict[str, CacheEntry] = {}
        self._hit_count = 0
        self._miss_count = 0
        self._lock = threading.Lock()  # 线程安全锁

    @property
    def provider(self) -> str:
        return f"cached_{self._service.provider}"

    @property
    def default_model(self) -> str:
        return self._service.default_model

    @property
    def wrapped_service(self) -> LLMServiceInterface:
        """获取被包装的原始服务"""
        return self._service

    @property
    def cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        total = self._hit_count + self._miss_count
        return {
            "hit_count": self._hit_count,
            "miss_count": self._miss_count,
            "hit_rate": self._hit_count / total if total > 0 else 0.0,
            "cache_size": len(self._cache),
            "max_cache_size": self._max_cache_size,
            "ttl": self._ttl
        }

    def _generate_cache_key(
        self,
        messages: List[Dict[str, str]],
        temperature: float,
        max_tokens: int,
        json_mode: bool,
        model: Optional[str],
        **kwargs
    ) -> str:
        """生成缓存键"""
        # 构建可哈希的请求表示
        key_data = {
            "messages": tuple(
                (msg["role"], msg["content"]) for msg in messages
            ),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "json_mode": json_mode,
            "model": model or self._service.default_model,
            "provider": self._service.provider
        }

        # 添加其他参数
        for k, v in sorted(kwargs.items()):
            if isinstance(v, (str, int, float, bool, type(None))):
                key_data[k] = v

        # 生成哈希
        key_str = json.dumps(key_data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(key_str.encode()).hexdigest()

    def _cleanup_expired(self) -> None:
        """清理过期缓存"""
        expired_keys = [
            key for key, entry in self._cache.items()
            if entry.is_expired()
        ]
        for key in expired_keys:
            del self._cache[key]

    def _evict_if_needed(self) -> None:
        """如果缓存已满，移除最旧的条目"""
        if len(self._cache) >= self._max_cache_size:
            # 先清理过期的
            self._cleanup_expired()

            # 如果还是满的，移除最旧的
            if len(self._cache) >= self._max_cache_size:
                oldest_key = min(
                    self._cache.keys(),
                    key=lambda k: self._cache[k].created_at
                )
                del self._cache[oldest_key]

    def clear_cache(self) -> int:
        """清空缓存，返回清除的条目数（线程安全）"""
        with self._lock:
            count = len(self._cache)
            self._cache.clear()
            return count

    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        json_mode: bool = False,
        model: Optional[str] = None,
        **kwargs
    ) -> LLMResponse:
        """带缓存的同步完成请求（线程安全）"""
        # 只有低温度的请求才缓存（高温度请求结果不确定性大）
        use_cache = temperature < 0.3

        if use_cache:
            cache_key = self._generate_cache_key(
                messages, temperature, max_tokens, json_mode, model, **kwargs
            )

            # 检查缓存（线程安全）
            with self._lock:
                if cache_key in self._cache:
                    entry = self._cache[cache_key]
                    if not entry.is_expired():
                        self._hit_count += 1
                        # 返回缓存的响应，标记为cached
                        cached_response = entry.response
                        logger.debug(f"Cache hit for key: {cache_key[:16]}...")
                        return LLMResponse(
                            content=cached_response.content,
                            usage=cached_response.usage,
                            model=cached_response.model,
                            cached=True,
                            finish_reason=cached_response.finish_reason,
                            latency_ms=0.0,  # 缓存命中无延迟
                            raw_response=cached_response.raw_response
                        )
                    else:
                        # 移除过期条目
                        del self._cache[cache_key]

        # 缓存未命中，调用实际服务（在锁外部执行，避免阻塞）
        with self._lock:
            self._miss_count += 1

        logger.debug(f"Cache miss, calling LLM service")
        response = self._service.complete(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
            model=model,
            **kwargs
        )

        # 存入缓存（线程安全）
        if use_cache:
            with self._lock:
                self._evict_if_needed()
                self._cache[cache_key] = CacheEntry(
                    response=response,
                    created_at=time.time(),
                    ttl=self._ttl
                )

        return response

    def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024,
        model: Optional[str] = None,
        **kwargs
    ) -> Generator[StreamChunk, None, None]:
        """流式请求（不缓存，直接透传）"""
        # 流式响应不适合缓存
        yield from self._service.stream(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            model=model,
            **kwargs
        )


# ============================================================================
# 工厂类
# ============================================================================

class LLMServiceFactory:
    """
    LLM服务工厂

    根据提供商名称创建相应的服务实例。

    使用示例:
        service = LLMServiceFactory.create("claude", api_key="...")
        service = LLMServiceFactory.create("openai")  # 从环境变量读取key
        cached_service = LLMServiceFactory.create_cached("claude", ttl=3600)
    """

    # 支持的提供商及其服务类
    PROVIDERS = {
        "claude": ClaudeService,
        "anthropic": ClaudeService,  # 别名
        "openai": OpenAIService,
        "gpt": OpenAIService,  # 别名
    }

    @classmethod
    def create(
        cls,
        provider: str,
        **kwargs
    ) -> LLMServiceInterface:
        """
        创建LLM服务实例

        参数:
            provider: 提供商名称 ("claude", "anthropic", "openai", "gpt")
            **kwargs: 传递给服务构造函数的参数

        返回:
            LLMServiceInterface: 服务实例

        异常:
            ValueError: 不支持的提供商
        """
        provider_lower = provider.lower()

        if provider_lower not in cls.PROVIDERS:
            supported = list(set(cls.PROVIDERS.keys()))
            raise ValueError(
                f"Unsupported provider: {provider}. "
                f"Supported providers: {supported}"
            )

        service_class = cls.PROVIDERS[provider_lower]
        return service_class(**kwargs)

    @classmethod
    def create_cached(
        cls,
        provider: str,
        ttl: float = 3600.0,
        max_cache_size: int = 1000,
        **kwargs
    ) -> CachedLLMService:
        """
        创建带缓存的LLM服务实例

        参数:
            provider: 提供商名称
            ttl: 缓存生存时间（秒）
            max_cache_size: 最大缓存条目数
            **kwargs: 传递给服务构造函数的参数

        返回:
            CachedLLMService: 带缓存的服务实例
        """
        base_service = cls.create(provider, **kwargs)
        return CachedLLMService(
            service=base_service,
            ttl=ttl,
            max_cache_size=max_cache_size
        )

    @classmethod
    def list_providers(cls) -> List[str]:
        """列出所有支持的提供商"""
        return list(set(cls.PROVIDERS.keys()))


# ============================================================================
# 便捷函数
# ============================================================================

def quick_complete(
    prompt: str,
    provider: str = "claude",
    system_prompt: Optional[str] = None,
    temperature: float = 0.7,
    max_tokens: int = 1024,
    **kwargs
) -> str:
    """
    快速完成请求的便捷函数

    参数:
        prompt: 用户提示词
        provider: 提供商名称
        system_prompt: 可选的系统提示词
        temperature: 温度参数
        max_tokens: 最大token数
        **kwargs: 其他参数

    返回:
        str: 生成的文本内容
    """
    service = LLMServiceFactory.create(provider, **kwargs)

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = service.complete(
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens
    )

    return response.content


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    # 示例代码 - 展示各种用法
    print("=" * 60)
    print("LLM Service Layer - 使用示例")
    print("=" * 60)

    # 注意：运行示例需要设置环境变量
    # export ANTHROPIC_API_KEY="your-key"
    # export OPENAI_API_KEY="your-key"

    print("\n1. 工厂创建服务")
    print("-" * 40)
    print("支持的提供商:", LLMServiceFactory.list_providers())

    print("\n2. 数据结构示例")
    print("-" * 40)

    # 消息结构
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"}
    ]
    print(f"消息格式: {messages}")

    # 响应结构
    mock_usage = TokenUsage(prompt_tokens=10, completion_tokens=20)
    mock_response = LLMResponse(
        content="Hello! How can I help you?",
        usage=mock_usage,
        model="claude-3-sonnet",
        cached=False,
        finish_reason="end_turn",
        latency_ms=500.0
    )
    print(f"响应格式: {mock_response.to_dict()}")

    print("\n3. 异常类型")
    print("-" * 40)
    exception_types = [
        "LLMServiceError - 基础异常",
        "RateLimitError - 速率限制",
        "AuthenticationError - 认证失败",
        "InvalidRequestError - 无效请求",
        "ModelNotFoundError - 模型不存在",
        "ServiceUnavailableError - 服务不可用",
        "ContentFilterError - 内容过滤",
        "ContextLengthExceededError - 上下文超限"
    ]
    for exc in exception_types:
        print(f"  - {exc}")

    print("\n4. 使用示例代码")
    print("-" * 40)
    example_code = '''
# 创建Claude服务
claude = LLMServiceFactory.create("claude")

# 创建OpenAI服务
openai = LLMServiceFactory.create("openai")

# 创建带缓存的服务
cached_service = LLMServiceFactory.create_cached(
    "claude",
    ttl=3600,  # 1小时缓存
    max_cache_size=1000
)

# 发送请求
response = claude.complete(
    messages=[
        {"role": "user", "content": "你好"}
    ],
    temperature=0.7,
    max_tokens=1024
)
print(response.content)

# 流式请求
for chunk in claude.stream(messages):
    print(chunk.content, end="")
'''
    print(example_code)

    print("\n" + "=" * 60)
    print("LLM Service Layer 初始化完成")
    print("=" * 60)
