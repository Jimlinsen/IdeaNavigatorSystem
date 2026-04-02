"""
LLM Service - 大模型服务
兼容 OpenAI API 格式，支持多种服务商
"""

import os
import json
import httpx
from typing import List, Dict, Optional, Generator
from dataclasses import dataclass
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

@dataclass
class ChatMessage:
    role: str  # system, user, assistant
    content: str

    def to_dict(self) -> Dict:
        return {"role": self.role, "content": self.content}

@dataclass
class LLMResponse:
    content: str
    model: str
    usage: Dict

class LLMService:
    """
    通用 LLM 服务（OpenAI 兼容接口）
    支持: OpenAI, DeepSeek, 智谱GLM, Moonshot, 通义千问 等
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None
    ):
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def chat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """同步聊天请求"""
        if not self.is_configured:
            raise ValueError("API Key 未配置，请在设置中配置 API Key")

        url = f"{self.base_url}/chat/completions"

        req_timeout = kwargs.pop("timeout", 60.0)
        payload = {
            "model": self.model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }

        with httpx.Client(timeout=req_timeout) as client:
            response = client.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            data = response.json()

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data["model"],
            usage=data.get("usage", {})
        )

    async def achat(
        self,
        messages: List[ChatMessage],
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """异步聊天请求"""
        if not self.is_configured:
            raise ValueError("API Key 未配置，请在设置中配置 API Key")

        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            **kwargs
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            data = response.json()

        return LLMResponse(
            content=data["choices"][0]["message"]["content"],
            model=data["model"],
            usage=data.get("usage", {})
        )

    def validate_idea(self, idea_text: str) -> Dict:
        """使用 LLM 验证想法"""
        system_prompt = """你是一个专业的想法验证专家。请从以下6个维度分析用户的想法：

1. **结构性** - 是否能表达为清晰的命题（主语+谓语+目标）
2. **类型匹配** - 概念组合是否合理，有无类型错误
3. **完整性** - 是否包含必要信息（目标、标准、时间）
4. **可解性** - 是否可操作、可验证、可衡量
5. **信息量** - 是否有实质内容，非空洞套话
6. **自洽性** - 内部是否矛盾

请以 JSON 格式返回分析结果：
{
  "checks": [
    {"name": "结构性", "result": "pass/warning/fail", "message": "分析说明"},
    ...
  ],
  "overall": "pass/warning/fail",
  "type": "contingent/tautology/nonsense/unsolvable",
  "suggestions": ["改进建议1", "改进建议2"],
  "refined_idea": "优化后的想法表述（如果需要）"
}"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"请验证这个想法：\n\n{idea_text}")
        ]

        response = self.chat(messages, temperature=0.3)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"raw_response": response.content, "error": "Failed to parse JSON"}

    def clarify_idea(self, idea_text: str, context: Optional[str] = None) -> Dict:
        """澄清想法，生成规格"""
        system_prompt = """你是一个专业的需求分析师。请帮助用户澄清他们的想法，生成完整的项目规格。

请通过提问引导用户思考以下方面：
1. 目标状态 - 最终想达到什么状态？
2. 成功标准 - 如何衡量成功？（具体、可测量）
3. 时间范围 - 期望在多长时间内完成？
4. 关键假设 - 这个想法成立的前提是什么？
5. 范围边界 - 什么在范围内，什么不在？

如果用户已提供足够信息，请直接生成规格：
{
  "goal_state": "目标状态描述",
  "success_criteria": [
    {"description": "标准1", "metric": "具体指标", "target": "目标值"},
    ...
  ],
  "deadline_months": 数字,
  "assumptions": [
    {"description": "假设1", "risk_if_wrong": "如果错误的风险"},
    ...
  ],
  "scope_in": ["范围内项目"],
  "scope_out": ["范围外项目"],
  "next_questions": ["还需要澄清的问题"]
}"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
        ]

        if context:
            messages.append(ChatMessage(role="assistant", content=context))

        messages.append(ChatMessage(role="user", content=idea_text))

        response = self.chat(messages, temperature=0.5)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"message": response.content}

    def decompose_idea(self, specification: Dict) -> Dict:
        """将规格分解为可执行任务"""
        system_prompt = """你是一个项目管理专家。请将用户的项目规格分解为可执行的任务列表。

遵循 MECE 原则（相互独立，完全穷尽）进行分解。

请返回 JSON 格式：
{
  "tasks": [
    {
      "id": "A1",
      "name": "任务名称",
      "description": "详细描述",
      "inputs": ["输入1"],
      "outputs": ["输出1"],
      "criteria": "完成标准",
      "dependencies": [],
      "estimated_hours": 数字,
      "risk_level": 0.0-1.0,
      "phase": "验证期/准备期/执行期/优化期"
    },
    ...
  ],
  "milestones": [
    {"name": "里程碑1", "tasks": ["A1", "A2"], "criteria": "达成标准"}
  ],
  "risks": [
    {"description": "风险描述", "probability": 0.0-1.0, "impact": "high/medium/low", "mitigation": "缓解措施"}
  ],
  "total_estimated_hours": 数字
}"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"请分解这个项目：\n\n{json.dumps(specification, ensure_ascii=False, indent=2)}")
        ]

        response = self.chat(messages, temperature=0.3, max_tokens=4000)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"raw_response": response.content, "error": "Failed to parse JSON"}

    def get_execution_advice(self, task: Dict, blocker: Optional[str] = None) -> Dict:
        """获取执行建议"""
        system_prompt = """你是一个执行教练。请根据当前任务状态提供具体的执行建议。

如果用户遇到阻塞，请提供解决方案。

返回 JSON 格式：
{
  "advice": "具体建议",
  "next_steps": ["步骤1", "步骤2"],
  "potential_blockers": ["可能的阻塞"],
  "resources": ["推荐资源"],
  "motivation": "鼓励的话"
}"""

        user_content = f"当前任务：\n{json.dumps(task, ensure_ascii=False, indent=2)}"
        if blocker:
            user_content += f"\n\n遇到的问题：{blocker}"

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=user_content)
        ]

        response = self.chat(messages, temperature=0.7)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"advice": response.content}

    def deep_analyze(self, idea_text: str, analysis_history: List[Dict] = None, stage: str = "initial") -> Dict:
        """
        递归深度分析 - 引导用户将想法转化为可验证的命题逻辑

        分析阶段：
        1. initial - 识别想法类型和核心意图
        2. proposition - 提取命题结构 (P -> Q)
        3. variables - 识别变量和可操作指标
        4. verification - 确定验证方法
        5. complete - 生成完整的可计算命题
        """
        history_context = ""
        if analysis_history:
            history_context = "\n\n之前的对话历史：\n"
            for h in analysis_history:
                if h.get('question'):
                    history_context += f"AI问：{h['question']}\n"
                if h.get('answer'):
                    history_context += f"用户答：{h['answer']}\n"

        system_prompt = """你是一个命题逻辑转换专家。你的任务是引导用户将模糊的想法一步步转化为精确的、可被现实验证的命题逻辑形式。

## 命题逻辑框架

任何可实现的想法都可以表达为：
```
如果 [前提条件P] 成立，并且我执行 [行动A]，那么 [结果Q] 将会发生
形式化：(P ∧ A) → Q
```

其中：
- P（Preconditions）：必须满足的前提条件，每个条件必须可验证
- A（Actions）：具体要执行的行动，必须可操作
- Q（Outcomes）：预期的结果，必须可衡量

## 你的任务

分析用户的想法，识别当前所处的阶段，然后引导用户填充上述框架。

### 阶段判断标准：

**Stage 1 - 识别意图**：如果用户的想法非常模糊，需要先理解核心意图
**Stage 2 - 构建命题**：意图清晰后，需要提取出 P、A、Q 三要素
**Stage 3 - 量化变量**：命题结构存在后，需要将变量具体化、可衡量化
**Stage 4 - 验证条件**：变量量化后，确定如何验证命题的真假
**Stage 5 - 完成**：所有要素齐全，可以开始执行

返回 JSON 格式：
{
  "stage": "initial/proposition/variables/verification/complete",
  "stage_name": "当前阶段的中文名称",
  "progress": 0-100,

  "current_understanding": {
    "raw_idea": "原始想法",
    "core_intent": "核心意图（如果已识别）",
    "proposition": {
      "P": ["前提条件1", "前提条件2"],
      "A": ["行动1", "行动2"],
      "Q": ["预期结果1", "预期结果2"]
    },
    "variables": [
      {"name": "变量名", "current_value": "当前值或未知", "target_value": "目标值", "measurable": true/false}
    ],
    "verification_method": "如何验证命题为真"
  },

  "missing_elements": ["缺失的要素1", "缺失的要素2"],

  "next_question": {
    "question": "下一个要问用户的问题",
    "purpose": "这个问题的目的",
    "expected_type": "期望的回答类型：condition/action/outcome/metric/verification"
  },

  "formal_proposition": "如果已足够完整，生成形式化的命题表达式",

  "is_computable": true/false,
  "is_verifiable": true/false,

  "guidance_message": "给用户的引导性消息，解释当前进度和下一步"
}"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"请分析这个想法并引导用户构建命题逻辑：\n\n{idea_text}{history_context}")
        ]

        response = self.chat(messages, temperature=0.4, max_tokens=3000)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"raw_response": response.content, "error": "Failed to parse JSON"}

    def decompose_task(self, task: Dict, context: str = None) -> Dict:
        """将单个任务分解为更小的子任务"""
        system_prompt = """你是任务分解专家。将给定的任务分解成更小、更具体的可执行步骤。

原则：
1. 每个子任务应该在2-4小时内可完成
2. 子任务应该有明确的完成标准
3. 保持依赖关系清晰
4. 标注需要额外资源或帮助的步骤

返回 JSON 格式：
{
  "parent_task": "原任务名",
  "subtasks": [
    {
      "id": "1.1",
      "name": "子任务名",
      "description": "详细描述",
      "estimated_minutes": 数字,
      "completion_criteria": "完成标准",
      "requires_help": true/false,
      "help_type": "技术/资源/人力/null",
      "dependencies": []
    }
  ],
  "total_estimated_hours": 数字,
  "parallel_opportunities": ["可并行的任务组合描述"],
  "risks": ["风险点"],
  "first_action": "立即可以开始的第一个动作"
}"""

        task_content = json.dumps(task, ensure_ascii=False, indent=2)
        if context:
            task_content += f"\n\n上下文：{context}"

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"请分解这个任务：\n\n{task_content}")
        ]

        response = self.chat(messages, temperature=0.3, max_tokens=2000)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"raw_response": response.content, "error": "Failed to parse JSON"}

    def answer_followup(self, idea_text: str, question: str, answer: str, history: List[Dict] = None) -> Dict:
        """处理用户对追问的回答，并继续分析"""
        history_context = ""
        if history:
            history_context = "\n\n对话历史：\n"
            for h in history:
                history_context += f"Q: {h.get('question', '')}\nA: {h.get('answer', '')}\n\n"

        system_prompt = """你是分析助手。根据用户对追问的回答，更新对想法的理解并判断是否需要继续追问。

返回 JSON 格式：
{
  "understanding_update": "基于回答的新理解",
  "clarity_score": 0-100,
  "still_unclear": ["仍然不清晰的点"],
  "next_questions": [
    {"question": "下一个追问", "priority": "high/medium/low"}
  ],
  "refined_idea": "更新后的想法表述",
  "ready_for_planning": true/false,
  "summary": "当前状态总结"
}"""

        messages = [
            ChatMessage(role="system", content=system_prompt),
            ChatMessage(role="user", content=f"""原始想法：{idea_text}
{history_context}
最新问题：{question}
用户回答：{answer}

请分析这个回答并决定下一步。""")
        ]

        response = self.chat(messages, temperature=0.4)

        try:
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            return json.loads(content)
        except:
            return {"summary": response.content}


# 单例实例
_llm_service = None

def get_llm_service() -> LLMService:
    """获取 LLM 服务单例"""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service
