"""
想法导航系统 - LLM澄清引擎
LLM Clarification Engine for IdeaNavigatorSystem

通过对话式交互澄清想法，提取结构化规格：
- 多轮对话状态管理
- 中文系统提示词
- 从自然对话中提取结构化信息
- 模糊回答时追问

作者: IdeaNavigatorSystem Team
"""

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Optional

from llm_service import LLMServiceInterface, LLMResponse
from navigator import Idea, Specification

# 配置日志
logger = logging.getLogger(__name__)


# ============================================================================
# 数据结构定义
# ============================================================================

class ClarificationPhase(Enum):
    """澄清阶段"""
    GOAL = "goal"                    # 询问目标
    SUCCESS_CRITERIA = "criteria"    # 询问成功标准
    CONSTRAINTS = "constraints"      # 询问约束条件
    ASSUMPTIONS = "assumptions"      # 询问假设
    SUMMARY = "summary"              # 总结确认
    COMPLETE = "complete"            # 完成


@dataclass
class ConversationState:
    """对话状态"""
    idea_id: str
    idea_raw_text: str
    phase: ClarificationPhase = ClarificationPhase.GOAL
    messages: List[Dict[str, str]] = field(default_factory=list)

    # 提取的信息
    extracted_goal: str = ""
    extracted_criteria: List[Dict[str, Any]] = field(default_factory=list)
    extracted_hard_constraints: List[str] = field(default_factory=list)
    extracted_soft_constraints: List[str] = field(default_factory=list)
    extracted_assumptions: List[Dict[str, Any]] = field(default_factory=list)
    extracted_scope_in: List[str] = field(default_factory=list)
    extracted_scope_out: List[str] = field(default_factory=list)
    extracted_deadline: Optional[datetime] = None
    extracted_budget: Optional[float] = None

    # 追问计数（防止无限循环）
    follow_up_count: int = 0
    max_follow_ups: int = 2

    def get_progress(self) -> float:
        """计算进度 0.0 - 1.0"""
        phase_progress = {
            ClarificationPhase.GOAL: 0.0,
            ClarificationPhase.SUCCESS_CRITERIA: 0.2,
            ClarificationPhase.CONSTRAINTS: 0.4,
            ClarificationPhase.ASSUMPTIONS: 0.6,
            ClarificationPhase.SUMMARY: 0.9,
            ClarificationPhase.COMPLETE: 1.0
        }
        return phase_progress.get(self.phase, 0.0)


# ============================================================================
# 系统提示词
# ============================================================================

SYSTEM_PROMPT_GOAL = """你是一位专业的项目规划顾问，帮助用户澄清他们的想法和目标。

用户的原始想法是：
{idea_text}

当前任务：理解用户真正想要达成的目标状态。

请用中文友好地询问用户：
1. 他们最终想要达到的状态是什么
2. 为什么这个目标对他们重要
3. 如果成功了，最理想的结果是什么样的

保持对话自然、简洁，一次只问1-2个问题。不要使用列表格式，像正常聊天一样对话。"""

SYSTEM_PROMPT_CRITERIA = """你是一位专业的项目规划顾问，帮助用户定义成功标准。

用户的原始想法是：{idea_text}
用户描述的目标是：{goal}

当前任务：帮助用户明确可衡量的成功标准。

请用中文友好地询问用户：
1. 怎样才算真正"成功"了
2. 有没有具体的数字或指标来衡量
3. 在什么时间范围内达成

引导用户给出具体、可量化的标准。保持对话自然、简洁。"""

SYSTEM_PROMPT_CONSTRAINTS = """你是一位专业的项目规划顾问，帮助用户识别约束条件。

用户的原始想法是：{idea_text}
用户的目标是：{goal}
成功标准是：{criteria}

当前任务：了解用户面临的限制和约束。

请用中文友好地询问用户：
1. 有哪些是绝对不能突破的限制（如预算上限、时间截止日）
2. 有哪些是希望尽量满足但可以商量的条件
3. 什么是不打算做的（范围外）

保持对话自然、简洁，帮助用户全面思考约束。"""

SYSTEM_PROMPT_ASSUMPTIONS = """你是一位专业的项目规划顾问，帮助用户识别隐含假设。

用户的原始想法是：{idea_text}
用户的目标是：{goal}
成功标准是：{criteria}
约束条件是：{constraints}

当前任务：挖掘用户方案背后的假设。

请用中文友好地询问用户：
1. 这个计划能成功，前提是什么必须成立
2. 有没有什么外部条件是你假定会发生的
3. 最担心哪些不确定因素

帮助用户意识到潜在风险。保持对话自然、简洁。"""

SYSTEM_PROMPT_SUMMARY = """你是一位专业的项目规划顾问，帮助用户确认理解。

请基于以下信息，用中文给用户一个简洁的总结：

**原始想法**：{idea_text}

**目标状态**：{goal}

**成功标准**：{criteria}

**约束条件**：
- 硬约束：{hard_constraints}
- 软约束：{soft_constraints}

**假设**：{assumptions}

**范围**：
- 范围内：{scope_in}
- 范围外：{scope_out}

请用自然的中文总结上述内容，并询问用户：
1. 这个理解是否准确
2. 有没有需要补充或修正的地方

保持友好、专业的语气。"""

SYSTEM_PROMPT_EXTRACT = """你是一个信息提取专家。请从用户的回答中提取结构化信息。

当前阶段：{phase}
用户回答：{user_input}

请以JSON格式返回提取的信息。根据阶段不同，返回格式如下：

如果阶段是goal，返回：
{{"goal_state": "提取的目标描述", "is_clear": true/false}}

如果阶段是criteria，返回：
{{"criteria": [{{"name": "指标名", "target": 数值或描述, "unit": "单位"}}], "deadline": "截止日期或null", "is_clear": true/false}}

如果阶段是constraints，返回：
{{"hard_constraints": ["硬约束1", "硬约束2"], "soft_constraints": ["软约束1"], "scope_out": ["不做的事"], "budget": 数字或null, "is_clear": true/false}}

如果阶段是assumptions，返回：
{{"assumptions": [{{"content": "假设内容", "risk": "高/中/低"}}], "scope_in": ["范围内的事"], "is_clear": true/false}}

如果阶段是summary，返回：
{{"confirmed": true/false, "corrections": "需要修正的内容或null"}}

只返回JSON，不要其他解释。如果信息不够明确，将is_clear设为false。"""

SYSTEM_PROMPT_FOLLOW_UP = """你是一位专业的项目规划顾问。用户的回答比较模糊，需要追问。

用户原始想法：{idea_text}
当前阶段：{phase}
用户的回答：{user_input}

请用中文友好地追问，帮助用户给出更具体的信息。不要重复已知信息，只追问不清楚的部分。

保持对话自然、简洁，像朋友聊天一样。"""


# ============================================================================
# LLM澄清引擎
# ============================================================================

class LLMClarificationEngine:
    """
    LLM驱动的澄清引擎

    通过对话式交互，将模糊的想法转换为结构化的规格说明。

    使用方法：
    1. 调用 start_clarification(idea) 开始澄清流程
    2. 循环调用 process_user_input(idea_id, user_input) 处理用户输入
    3. 当返回 type="complete" 时，获取生成的 Specification
    """

    # 配置
    TEMPERATURE = 0.7  # 对话多样性
    MAX_TOKENS = 1024

    def __init__(self, llm_service: LLMServiceInterface):
        """
        初始化澄清引擎

        Args:
            llm_service: LLM服务实例（实现LLMServiceInterface接口）
        """
        self._llm = llm_service
        self._conversations: Dict[str, ConversationState] = {}

    def start_clarification(self, idea: Idea) -> Dict[str, Any]:
        """
        开始澄清流程

        Args:
            idea: 待澄清的想法

        Returns:
            Dict: {
                "type": "question",
                "message": "第一个问题...",
                "progress": 0.0
            }
        """
        # 初始化对话状态
        state = ConversationState(
            idea_id=idea.id,
            idea_raw_text=idea.raw_text
        )
        self._conversations[idea.id] = state

        # 生成第一个问题（关于目标）
        question = self._generate_question(state)

        return {
            "type": "question",
            "message": question,
            "progress": state.get_progress()
        }

    def process_user_input(self, idea_id: str, user_input: str) -> Dict[str, Any]:
        """
        处理用户输入

        Args:
            idea_id: 想法ID
            user_input: 用户输入的文本

        Returns:
            Dict: 三种可能的返回类型
            - {"type": "question", "message": "下一个问题...", "progress": 0.5}
            - {"type": "summary", "message": "总结内容...", "progress": 0.9}
            - {"type": "complete", "specification": Specification对象, "progress": 1.0}
        """
        state = self._conversations.get(idea_id)
        if not state:
            raise ValueError(f"No conversation found for idea {idea_id}")

        # 记录用户消息
        state.messages.append({"role": "user", "content": user_input})

        # 从用户回答中提取信息
        extracted = self._extract_information(state, user_input)

        # 判断是否需要追问
        if not extracted.get("is_clear", True) and state.follow_up_count < state.max_follow_ups:
            state.follow_up_count += 1
            follow_up = self._generate_follow_up(state, user_input)
            state.messages.append({"role": "assistant", "content": follow_up})
            return {
                "type": "question",
                "message": follow_up,
                "progress": state.get_progress()
            }

        # 保存提取的信息
        self._save_extracted_info(state, extracted)

        # 重置追问计数
        state.follow_up_count = 0

        # 进入下一阶段
        state.phase = self._next_phase(state.phase)

        # 根据阶段返回结果
        if state.phase == ClarificationPhase.SUMMARY:
            summary = self._generate_summary(state)
            state.messages.append({"role": "assistant", "content": summary})
            return {
                "type": "summary",
                "message": summary,
                "progress": state.get_progress()
            }

        if state.phase == ClarificationPhase.COMPLETE:
            spec = self._build_specification(state)
            return {
                "type": "complete",
                "specification": spec,
                "progress": 1.0
            }

        # 生成下一个问题
        question = self._generate_question(state)
        state.messages.append({"role": "assistant", "content": question})

        return {
            "type": "question",
            "message": question,
            "progress": state.get_progress()
        }

    def get_conversation_state(self, idea_id: str) -> Optional[ConversationState]:
        """获取对话状态（用于调试）"""
        return self._conversations.get(idea_id)

    def reset_conversation(self, idea_id: str) -> bool:
        """重置对话"""
        if idea_id in self._conversations:
            del self._conversations[idea_id]
            return True
        return False

    # =========================================================================
    # 私有方法
    # =========================================================================

    def _generate_question(self, state: ConversationState) -> str:
        """生成当前阶段的问题"""
        prompts = {
            ClarificationPhase.GOAL: SYSTEM_PROMPT_GOAL.format(
                idea_text=state.idea_raw_text
            ),
            ClarificationPhase.SUCCESS_CRITERIA: SYSTEM_PROMPT_CRITERIA.format(
                idea_text=state.idea_raw_text,
                goal=state.extracted_goal or "（尚未明确）"
            ),
            ClarificationPhase.CONSTRAINTS: SYSTEM_PROMPT_CONSTRAINTS.format(
                idea_text=state.idea_raw_text,
                goal=state.extracted_goal,
                criteria=self._format_criteria(state.extracted_criteria)
            ),
            ClarificationPhase.ASSUMPTIONS: SYSTEM_PROMPT_ASSUMPTIONS.format(
                idea_text=state.idea_raw_text,
                goal=state.extracted_goal,
                criteria=self._format_criteria(state.extracted_criteria),
                constraints=self._format_constraints(state)
            )
        }

        system_prompt = prompts.get(state.phase, "")

        messages = [
            {"role": "system", "content": system_prompt}
        ]

        # 添加历史对话（最近几轮）
        recent_messages = state.messages[-6:] if len(state.messages) > 6 else state.messages
        messages.extend(recent_messages)

        # 如果是第一个问题，添加触发消息
        if not state.messages:
            messages.append({"role": "user", "content": "请开始帮我澄清这个想法"})

        response = self._llm.complete(
            messages=messages,
            temperature=self.TEMPERATURE,
            max_tokens=self.MAX_TOKENS
        )

        return response.content.strip()

    def _generate_follow_up(self, state: ConversationState, user_input: str) -> str:
        """生成追问"""
        phase_names = {
            ClarificationPhase.GOAL: "目标",
            ClarificationPhase.SUCCESS_CRITERIA: "成功标准",
            ClarificationPhase.CONSTRAINTS: "约束条件",
            ClarificationPhase.ASSUMPTIONS: "假设"
        }

        system_prompt = SYSTEM_PROMPT_FOLLOW_UP.format(
            idea_text=state.idea_raw_text,
            phase=phase_names.get(state.phase, "当前阶段"),
            user_input=user_input
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]

        response = self._llm.complete(
            messages=messages,
            temperature=self.TEMPERATURE,
            max_tokens=self.MAX_TOKENS
        )

        return response.content.strip()

    def _generate_summary(self, state: ConversationState) -> str:
        """生成总结"""
        system_prompt = SYSTEM_PROMPT_SUMMARY.format(
            idea_text=state.idea_raw_text,
            goal=state.extracted_goal,
            criteria=self._format_criteria(state.extracted_criteria),
            hard_constraints=", ".join(state.extracted_hard_constraints) or "无",
            soft_constraints=", ".join(state.extracted_soft_constraints) or "无",
            assumptions=self._format_assumptions(state.extracted_assumptions),
            scope_in=", ".join(state.extracted_scope_in) or "待定",
            scope_out=", ".join(state.extracted_scope_out) or "无"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "请给我总结一下"}
        ]

        response = self._llm.complete(
            messages=messages,
            temperature=0.5,  # 总结时降低随机性
            max_tokens=self.MAX_TOKENS
        )

        return response.content.strip()

    def _extract_information(self, state: ConversationState, user_input: str) -> Dict[str, Any]:
        """从用户输入中提取结构化信息"""
        phase_names = {
            ClarificationPhase.GOAL: "goal",
            ClarificationPhase.SUCCESS_CRITERIA: "criteria",
            ClarificationPhase.CONSTRAINTS: "constraints",
            ClarificationPhase.ASSUMPTIONS: "assumptions",
            ClarificationPhase.SUMMARY: "summary"
        }

        system_prompt = SYSTEM_PROMPT_EXTRACT.format(
            phase=phase_names.get(state.phase, "goal"),
            user_input=user_input
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]

        try:
            response = self._llm.complete(
                messages=messages,
                temperature=0.2,  # 提取信息时降低随机性
                max_tokens=1024,
                json_mode=True
            )

            # 解析JSON
            content = response.content.strip()
            # 处理可能的markdown代码块
            if content.startswith("```"):
                content = re.sub(r'^```(?:json)?\n?', '', content)
                content = re.sub(r'\n?```$', '', content)

            extracted = json.loads(content)
            logger.debug(f"Extracted info: {extracted}")
            return extracted

        except (json.JSONDecodeError, Exception) as e:
            logger.warning(f"Failed to extract information: {e}")
            # 如果提取失败，返回基本信息
            return {"is_clear": False, "error": str(e)}

    def _save_extracted_info(self, state: ConversationState, extracted: Dict[str, Any]) -> None:
        """保存提取的信息到状态"""
        phase = state.phase

        if phase == ClarificationPhase.GOAL:
            if "goal_state" in extracted:
                state.extracted_goal = extracted["goal_state"]

        elif phase == ClarificationPhase.SUCCESS_CRITERIA:
            if "criteria" in extracted:
                state.extracted_criteria.extend(extracted["criteria"])
            if "deadline" in extracted and extracted["deadline"]:
                try:
                    # 尝试解析日期
                    deadline_str = extracted["deadline"]
                    # 简单处理：如果是相对时间（如"6个月"），转换为绝对日期
                    if "个月" in deadline_str:
                        months = int(re.search(r'(\d+)', deadline_str).group(1))
                        from datetime import timedelta
                        state.extracted_deadline = datetime.now() + timedelta(days=months * 30)
                    elif "年" in deadline_str:
                        years = int(re.search(r'(\d+)', deadline_str).group(1))
                        from datetime import timedelta
                        state.extracted_deadline = datetime.now() + timedelta(days=years * 365)
                    else:
                        # 尝试直接解析日期
                        state.extracted_deadline = datetime.fromisoformat(deadline_str)
                except Exception:
                    pass

        elif phase == ClarificationPhase.CONSTRAINTS:
            if "hard_constraints" in extracted:
                state.extracted_hard_constraints.extend(extracted["hard_constraints"])
            if "soft_constraints" in extracted:
                state.extracted_soft_constraints.extend(extracted["soft_constraints"])
            if "scope_out" in extracted:
                state.extracted_scope_out.extend(extracted["scope_out"])
            if "budget" in extracted and extracted["budget"]:
                try:
                    state.extracted_budget = float(extracted["budget"])
                except (ValueError, TypeError):
                    pass

        elif phase == ClarificationPhase.ASSUMPTIONS:
            if "assumptions" in extracted:
                state.extracted_assumptions.extend(extracted["assumptions"])
            if "scope_in" in extracted:
                state.extracted_scope_in.extend(extracted["scope_in"])

        elif phase == ClarificationPhase.SUMMARY:
            # 如果用户确认了，直接进入完成状态
            if extracted.get("confirmed"):
                pass  # 会在下一阶段处理
            elif extracted.get("corrections"):
                # 如果有修正，可以考虑回退到相应阶段
                logger.info(f"User corrections: {extracted['corrections']}")

    def _next_phase(self, current: ClarificationPhase) -> ClarificationPhase:
        """获取下一阶段"""
        phase_order = [
            ClarificationPhase.GOAL,
            ClarificationPhase.SUCCESS_CRITERIA,
            ClarificationPhase.CONSTRAINTS,
            ClarificationPhase.ASSUMPTIONS,
            ClarificationPhase.SUMMARY,
            ClarificationPhase.COMPLETE
        ]

        try:
            current_idx = phase_order.index(current)
            if current_idx < len(phase_order) - 1:
                return phase_order[current_idx + 1]
        except ValueError:
            pass

        return ClarificationPhase.COMPLETE

    def _build_specification(self, state: ConversationState) -> Specification:
        """构建Specification对象"""
        # 确保成功标准格式正确
        success_criteria = []
        for criterion in state.extracted_criteria:
            if isinstance(criterion, dict):
                success_criteria.append(criterion)
            else:
                success_criteria.append({"description": str(criterion)})

        # 确保假设格式正确
        assumptions = []
        for assumption in state.extracted_assumptions:
            if isinstance(assumption, dict):
                assumptions.append(assumption)
            else:
                assumptions.append({"content": str(assumption), "verified": False})

        return Specification(
            goal_state=state.extracted_goal or state.idea_raw_text,
            success_criteria=success_criteria,
            hard_constraints=list(set(state.extracted_hard_constraints)),  # 去重
            soft_constraints=list(set(state.extracted_soft_constraints)),
            assumptions=assumptions,
            scope_in=list(set(state.extracted_scope_in)) or ["待定"],
            scope_out=list(set(state.extracted_scope_out)),
            deadline=state.extracted_deadline,
            budget=state.extracted_budget
        )

    def _format_criteria(self, criteria: List[Dict[str, Any]]) -> str:
        """格式化成功标准为字符串"""
        if not criteria:
            return "（尚未明确）"

        parts = []
        for c in criteria:
            if "name" in c and "target" in c:
                unit = c.get("unit", "")
                parts.append(f"{c['name']}达到{c['target']}{unit}")
            elif "description" in c:
                parts.append(c["description"])

        return "；".join(parts) if parts else "（尚未明确）"

    def _format_constraints(self, state: ConversationState) -> str:
        """格式化约束条件为字符串"""
        parts = []
        if state.extracted_hard_constraints:
            parts.append(f"硬约束: {', '.join(state.extracted_hard_constraints)}")
        if state.extracted_soft_constraints:
            parts.append(f"软约束: {', '.join(state.extracted_soft_constraints)}")
        return "；".join(parts) if parts else "（尚未明确）"

    def _format_assumptions(self, assumptions: List[Dict[str, Any]]) -> str:
        """格式化假设为字符串"""
        if not assumptions:
            return "（尚未识别）"

        parts = []
        for a in assumptions:
            if isinstance(a, dict) and "content" in a:
                risk = a.get("risk", "未评估")
                parts.append(f"{a['content']}（风险: {risk}）")
            else:
                parts.append(str(a))

        return "；".join(parts)


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    from llm_service import LLMServiceFactory

    print("=" * 60)
    print("LLM Clarification Engine - 演示")
    print("=" * 60)

    # 这里需要实际的LLM服务
    # 示例代码展示如何使用
    example_code = '''
# 创建LLM服务
llm_service = LLMServiceFactory.create("claude")

# 创建澄清引擎
engine = LLMClarificationEngine(llm_service)

# 创建想法
from navigator import Idea
idea = Idea(raw_text="我想开发一个AI助手应用")

# 开始澄清
result = engine.start_clarification(idea)
print(f"问题: {result['message']}")
print(f"进度: {result['progress']:.0%}")

# 循环处理用户输入
while result["type"] != "complete":
    user_input = input("你的回答: ")
    result = engine.process_user_input(idea.id, user_input)

    if result["type"] == "question":
        print(f"问题: {result['message']}")
    elif result["type"] == "summary":
        print(f"总结: {result['message']}")
    elif result["type"] == "complete":
        spec = result["specification"]
        print(f"澄清完成！")
        print(f"目标: {spec.goal_state}")
        print(f"成功标准: {spec.success_criteria}")

    print(f"进度: {result['progress']:.0%}")
'''

    print("\n使用示例:")
    print(example_code)

    print("\n" + "=" * 60)
    print("澄清流程阶段:")
    print("=" * 60)
    for phase in ClarificationPhase:
        print(f"  - {phase.value}: {phase.name}")

    print("\n配置:")
    print(f"  - 温度: {LLMClarificationEngine.TEMPERATURE}")
    print(f"  - 最大Token: {LLMClarificationEngine.MAX_TOKENS}")
    print(f"  - 缓存: 禁用（上下文相关）")
