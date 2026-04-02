"""
想法导航系统 - LLM智能分解引擎
LLM-powered Intelligent Task Decomposition Engine

基于大语言模型的智能任务分解，替代固定模板：
- 理解领域特定的任务模式
- 动态生成合适数量的任务
- 基于复杂度设置合理的时间估计
- 识别真实的依赖关系

核心原则：
- MECE（相互独立、完全穷尽）
- 完备性（覆盖所有必要工作）
- 独立性（任务之间低耦合）
- 可测量（每个任务有明确的完成标准）
- 原子性（任务足够小可单独执行）

作者: IdeaNavigatorSystem Team
"""

import json
import logging
from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass

from llm_service import LLMServiceInterface, LLMServiceError
from navigator import DecompositionEngine, Specification, Task

# 配置日志
logger = logging.getLogger(__name__)


# ============================================================================
# 系统提示词
# ============================================================================

DECOMPOSITION_SYSTEM_PROMPT = """你是一位专业的项目管理专家和任务分解顾问。你的工作是将高层目标分解为可执行的任务列表。

## 核心原则

### MECE原则（相互独立、完全穷尽）
- **相互独立（Mutually Exclusive）**：任务之间不重叠，避免重复工作
- **完全穷尽（Collectively Exhaustive）**：任务集合覆盖达成目标的所有必要工作

### 四大质量标准
1. **完备性（Completeness）**：所有达成目标必需的工作都被覆盖
2. **独立性（Independence）**：任务之间的依赖关系清晰且最小化
3. **可测量（Measurable）**：每个任务都有明确的、可验证的完成标准
4. **原子性（Atomic）**：任务足够小，可由一人独立完成，但不过于琐碎

## 分解策略

### 1. 目标分析
- 理解最终目标状态
- 识别关键成功因素
- 分析约束条件

### 2. 工作分解
- 自顶向下分解：从目标到子目标到任务
- 考虑时间顺序和逻辑依赖
- 识别并行执行的机会

### 3. 任务设计
- 每个任务应有明确的输入和输出
- 估算时间要考虑风险缓冲
- 依赖关系必须形成有向无环图（DAG）

### 4. 风险评估
- 高不确定性任务标记高风险
- 新技术/新领域的任务风险更高
- 外部依赖的任务风险更高

## 输出格式

输出必须是有效的JSON，格式如下：

```json
{
  "tasks": [
    {
      "id": "T1",
      "name": "任务名称（简洁明确）",
      "description": "任务详细描述（说明做什么、为什么）",
      "inputs": ["输入1", "输入2"],
      "outputs": ["输出1", "输出2"],
      "criteria": "明确的完成标准（可验证）",
      "dependencies": [],
      "estimated_hours": 8,
      "risk_level": 0.3
    }
  ],
  "rationale": "分解逻辑说明"
}
```

## 字段说明

- **id**: 唯一标识符，格式为 T1, T2, T3... 或有意义的短码如 PLAN, DEV, TEST
- **name**: 简洁的任务名称，5-15字
- **description**: 详细描述，说明任务内容和目的
- **inputs**: 任务开始所需的输入（文档、资源、前置任务输出等）
- **outputs**: 任务完成后产出的可交付物
- **criteria**: 完成标准，必须可验证
- **dependencies**: 依赖的任务ID列表，必须引用已定义的任务
- **estimated_hours**: 估计工时（小时），范围 1-200
- **risk_level**: 风险等级 0.0-1.0，0.5 为中等风险

## 注意事项

1. **不要**生成固定的4阶段模板（A1,B1,C1,D1），根据实际目标动态设计
2. **不要**低估时间，保守估计，加入20-30%的缓冲
3. **不要**遗漏测试、文档、部署等常被忽视的工作
4. **依赖必须形成DAG**：如果 T2 依赖 T1，则 T1 不能依赖 T2（无循环）
5. 任务数量要适中：复杂项目 8-15 个，简单项目 3-6 个
6. 高风险任务应排在前面，便于早期识别问题

现在，请根据用户提供的规格说明进行任务分解。"""


# ============================================================================
# LLM分解引擎
# ============================================================================

class LLMDecompositionEngine:
    """
    LLM智能分解引擎

    使用大语言模型进行目标驱动的智能任务分解，
    相比规则引擎能更好地理解领域上下文和实际需求。

    特性：
    - 动态任务数量（非固定模板）
    - 智能依赖识别
    - 基于复杂度的时间估算
    - DAG验证确保无循环依赖
    - LLM失败时回退到规则引擎
    """

    # 温度参数：略有创造性但保持一致性
    TEMPERATURE = 0.3

    # 最大token数
    MAX_TOKENS = 4096

    def __init__(
        self,
        llm_service: LLMServiceInterface,
        fallback_engine: Optional[DecompositionEngine] = None
    ):
        """
        初始化LLM分解引擎

        参数:
            llm_service: LLM服务接口（可以是缓存包装的）
            fallback_engine: 回退引擎，默认创建新的DecompositionEngine
        """
        self.llm_service = llm_service
        self.fallback_engine = fallback_engine or DecompositionEngine()

    def decompose(self, spec: Specification) -> List[Task]:
        """
        将规格分解为任务列表

        参数:
            spec: 精确规格说明

        返回:
            List[Task]: 任务列表，兼容原始接口
        """
        try:
            # 构建用户消息
            user_message = self._build_user_message(spec)

            # 调用LLM
            messages = [
                {"role": "system", "content": DECOMPOSITION_SYSTEM_PROMPT},
                {"role": "user", "content": user_message}
            ]

            logger.info("Calling LLM for task decomposition...")
            response = self.llm_service.complete(
                messages=messages,
                temperature=self.TEMPERATURE,
                max_tokens=self.MAX_TOKENS,
                json_mode=True
            )

            logger.debug(f"LLM response: {response.content[:500]}...")

            # 解析响应
            tasks = self._parse_response(response.content)

            # 验证DAG
            if not self._validate_dag(tasks):
                logger.warning("DAG validation failed, falling back to rule-based engine")
                return self.fallback_engine.decompose(spec)

            # 验证任务完整性
            tasks = self._validate_and_fix_tasks(tasks, spec)

            logger.info(f"Successfully decomposed into {len(tasks)} tasks")
            return tasks

        except LLMServiceError as e:
            logger.error(f"LLM service error: {e}, falling back to rule-based engine")
            return self.fallback_engine.decompose(spec)
        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error: {e}, falling back to rule-based engine")
            return self.fallback_engine.decompose(spec)
        except Exception as e:
            logger.error(f"Unexpected error during decomposition: {e}, falling back to rule-based engine")
            return self.fallback_engine.decompose(spec)

    def _build_user_message(self, spec: Specification) -> str:
        """
        构建用户消息

        将Specification转换为LLM可理解的文本描述
        """
        parts = []

        # 目标
        parts.append(f"## 目标状态\n{spec.goal_state}")

        # 成功标准
        if spec.success_criteria:
            criteria_text = "\n".join([
                f"- {c.get('name', '指标')}: {c.get('target', '待定')} {c.get('unit', '')}"
                if isinstance(c, dict) else f"- {c}"
                for c in spec.success_criteria
            ])
            parts.append(f"## 成功标准\n{criteria_text}")

        # 硬约束
        if spec.hard_constraints:
            constraints = "\n".join([f"- {c}" for c in spec.hard_constraints])
            parts.append(f"## 硬性约束（必须遵守）\n{constraints}")

        # 软约束
        if spec.soft_constraints:
            soft = "\n".join([f"- {c}" for c in spec.soft_constraints])
            parts.append(f"## 软性约束（尽量满足）\n{soft}")

        # 假设
        if spec.assumptions:
            assumptions_text = "\n".join([
                f"- {a.get('content', a)}" + (" [已验证]" if a.get('verified') else " [待验证]")
                if isinstance(a, dict) else f"- {a}"
                for a in spec.assumptions
            ])
            parts.append(f"## 假设条件\n{assumptions_text}")

        # 范围
        if spec.scope_in:
            scope_in = "\n".join([f"- {s}" for s in spec.scope_in])
            parts.append(f"## 范围内\n{scope_in}")

        if spec.scope_out:
            scope_out = "\n".join([f"- {s}" for s in spec.scope_out])
            parts.append(f"## 范围外\n{scope_out}")

        # 时间和预算
        if spec.deadline:
            parts.append(f"## 截止日期\n{spec.deadline.strftime('%Y-%m-%d')}")

        if spec.budget:
            parts.append(f"## 预算\n{spec.budget} 元")

        return "\n\n".join(parts) + "\n\n请根据以上信息，分解出完整的任务列表。"

    def _parse_response(self, content: str) -> List[Task]:
        """
        解析LLM响应为任务列表

        参数:
            content: LLM返回的JSON字符串

        返回:
            List[Task]: 解析后的任务列表
        """
        # 尝试提取JSON（处理可能的markdown代码块）
        json_content = self._extract_json(content)

        # 解析JSON
        data = json.loads(json_content)

        # 提取任务列表
        tasks_data = data.get("tasks", [])
        if not tasks_data:
            raise ValueError("No tasks found in LLM response")

        # 转换为Task对象
        tasks = []
        for t in tasks_data:
            task = Task(
                id=str(t.get("id", f"T{len(tasks)+1}")),
                name=str(t.get("name", "未命名任务")),
                description=str(t.get("description", "")),
                inputs=list(t.get("inputs", [])),
                outputs=list(t.get("outputs", [])),
                criteria=str(t.get("criteria", "完成即可")),
                dependencies=list(t.get("dependencies", [])),
                estimated_hours=float(t.get("estimated_hours", 8)),
                risk_level=float(t.get("risk_level", 0.5))
            )
            tasks.append(task)

        return tasks

    def _extract_json(self, content: str) -> str:
        """
        从LLM响应中提取JSON

        处理可能的markdown代码块包装
        """
        content = content.strip()

        # 尝试找到JSON代码块
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end != -1:
                return content[start:end].strip()

        # 尝试找到普通代码块
        if "```" in content:
            start = content.find("```") + 3
            # 跳过可能的语言标识符
            newline = content.find("\n", start)
            if newline != -1:
                start = newline + 1
            end = content.find("```", start)
            if end != -1:
                return content[start:end].strip()

        # 尝试找到JSON对象
        if "{" in content:
            start = content.find("{")
            # 找到匹配的结束括号
            depth = 0
            for i, char in enumerate(content[start:], start):
                if char == "{":
                    depth += 1
                elif char == "}":
                    depth -= 1
                    if depth == 0:
                        return content[start:i+1]

        # 返回原始内容
        return content

    def _validate_dag(self, tasks: List[Task]) -> bool:
        """
        验证任务依赖关系是否形成有向无环图（DAG）

        使用Kahn's算法检测环

        参数:
            tasks: 任务列表

        返回:
            bool: True如果是有效的DAG，False如果存在循环依赖
        """
        if not tasks:
            return True

        # 构建任务ID集合
        task_ids: Set[str] = {t.id for t in tasks}

        # 构建入度映射
        in_degree: Dict[str, int] = {t.id: 0 for t in tasks}

        # 构建邻接表
        adj: Dict[str, List[str]] = {t.id: [] for t in tasks}

        for task in tasks:
            for dep_id in task.dependencies:
                # 过滤无效依赖
                if dep_id in task_ids:
                    in_degree[task.id] += 1
                    adj[dep_id].append(task.id)

        # Kahn's算法
        queue = [tid for tid, degree in in_degree.items() if degree == 0]
        processed = 0

        while queue:
            current = queue.pop(0)
            processed += 1

            for neighbor in adj[current]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        # 如果处理的节点数等于任务数，则无环
        return processed == len(tasks)

    def _validate_and_fix_tasks(
        self,
        tasks: List[Task],
        spec: Specification
    ) -> List[Task]:
        """
        验证并修复任务

        - 确保所有必要字段有值
        - 修复无效的依赖引用
        - 约束时间估计到合理范围
        - 约束风险等级到 [0, 1]

        参数:
            tasks: 原始任务列表
            spec: 规格说明

        返回:
            List[Task]: 验证/修复后的任务列表
        """
        task_ids = {t.id for t in tasks}
        fixed_tasks = []

        for task in tasks:
            # 修复依赖：移除不存在的依赖引用
            valid_deps = [d for d in task.dependencies if d in task_ids and d != task.id]

            # 约束时间估计
            hours = max(1.0, min(200.0, task.estimated_hours))

            # 约束风险等级
            risk = max(0.0, min(1.0, task.risk_level))

            # 创建修复后的任务
            fixed_task = Task(
                id=task.id,
                name=task.name or "未命名任务",
                description=task.description or task.name,
                inputs=task.inputs or [],
                outputs=task.outputs or [],
                criteria=task.criteria or "完成即可",
                dependencies=valid_deps,
                estimated_hours=hours,
                risk_level=risk
            )

            fixed_tasks.append(fixed_task)

        return fixed_tasks


# ============================================================================
# 工厂函数
# ============================================================================

def create_llm_decomposition_engine(
    llm_service: LLMServiceInterface,
    use_fallback: bool = True
) -> LLMDecompositionEngine:
    """
    创建LLM分解引擎的便捷工厂函数

    参数:
        llm_service: LLM服务实例
        use_fallback: 是否启用回退引擎

    返回:
        LLMDecompositionEngine: 分解引擎实例
    """
    fallback = DecompositionEngine() if use_fallback else None
    return LLMDecompositionEngine(llm_service, fallback)


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    from datetime import datetime, timedelta

    print("=" * 60)
    print("LLM Decomposition Engine - 使用示例")
    print("=" * 60)

    # 创建规格说明示例
    spec = Specification(
        goal_state="开发一个在线教育平台MVP，支持视频课程和作业批改",
        success_criteria=[
            {"name": "用户注册", "target": 100, "unit": "人"},
            {"name": "课程数", "target": 5, "unit": "门"},
            {"name": "完课率", "target": 60, "unit": "%"}
        ],
        hard_constraints=["预算10万以内", "3个月内上线", "符合数据安全法规"],
        soft_constraints=["希望支持移动端", "最好有社交功能"],
        assumptions=[
            {"content": "目标用户有线上学习需求", "verified": True},
            {"content": "视频托管方案可行", "verified": False}
        ],
        scope_in=["用户系统", "课程系统", "支付系统", "作业系统"],
        scope_out=["直播功能", "1对1辅导", "线下活动"],
        deadline=datetime.now() + timedelta(days=90),
        budget=100000
    )

    print("\n规格说明:")
    print(f"  目标: {spec.goal_state}")
    print(f"  截止: {spec.deadline}")
    print(f"  预算: {spec.budget}")

    print("\n" + "-" * 40)
    print("注意：实际运行需要配置LLM服务")
    print("-" * 40)

    # 展示系统提示词结构
    print("\n系统提示词结构:")
    print("  1. 核心原则（MECE、四大质量标准）")
    print("  2. 分解策略（目标分析、工作分解、任务设计、风险评估）")
    print("  3. 输出格式（JSON Schema）")
    print("  4. 注意事项（避免模板化、DAG验证等）")

    # 展示DAG验证逻辑
    print("\nDAG验证示例:")

    # 有效的DAG
    valid_tasks = [
        Task(id="T1", name="需求分析", description="", inputs=[], outputs=["需求文档"],
             criteria="", dependencies=[], estimated_hours=16, risk_level=0.2),
        Task(id="T2", name="系统设计", description="", inputs=["需求文档"], outputs=["设计文档"],
             criteria="", dependencies=["T1"], estimated_hours=24, risk_level=0.3),
        Task(id="T3", name="开发", description="", inputs=["设计文档"], outputs=["代码"],
             criteria="", dependencies=["T2"], estimated_hours=80, risk_level=0.5),
    ]

    # 创建引擎（不带LLM服务）用于测试DAG验证
    class MockLLMService:
        provider = "mock"
        default_model = "mock"
        def complete(self, **kwargs):
            raise NotImplementedError("Mock service")
        def stream(self, **kwargs):
            raise NotImplementedError("Mock service")

    engine = LLMDecompositionEngine(MockLLMService())
    is_valid = engine._validate_dag(valid_tasks)
    print(f"  有效DAG（T1→T2→T3）: {is_valid}")

    # 无效的DAG（循环依赖）
    invalid_tasks = [
        Task(id="T1", name="A", description="", inputs=[], outputs=[],
             criteria="", dependencies=["T3"], estimated_hours=8, risk_level=0.3),
        Task(id="T2", name="B", description="", inputs=[], outputs=[],
             criteria="", dependencies=["T1"], estimated_hours=8, risk_level=0.3),
        Task(id="T3", name="C", description="", inputs=[], outputs=[],
             criteria="", dependencies=["T2"], estimated_hours=8, risk_level=0.3),
    ]

    is_valid = engine._validate_dag(invalid_tasks)
    print(f"  循环依赖（T1→T2→T3→T1）: {is_valid}")

    print("\n" + "=" * 60)
    print("LLM Decomposition Engine 模块加载完成")
    print("=" * 60)
