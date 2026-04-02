"""
想法导航系统 - LLM执行顾问
LLM Execution Advisor for IdeaNavigatorSystem

实时执行顾问，提供上下文感知的建议：
- 根据想法目标和进度提供建议
- 考虑任务依赖和下游影响
- 基于执行日志历史进行分析
- 帮助解决执行障碍

作者: IdeaNavigatorSystem Team
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from llm_service import LLMServiceInterface, LLMServiceError
from navigator import Idea, Task, IdeaStatus

# 配置日志
logger = logging.getLogger(__name__)


class LLMExecutionAdvisor:
    """
    LLM执行顾问

    提供实时的执行建议和障碍解决方案。
    使用中文提示词，专注于可操作的实用建议。

    温度设置: 0.5 (平衡创造性和一致性)
    缓存: 禁用 (上下文特定，每次需要新鲜响应)
    """

    # 建议系统提示词
    ADVICE_SYSTEM_PROMPT = """你是一位经验丰富的项目执行顾问，专注于帮助用户推进想法落地。

你的职责：
1. 分析当前执行状态，识别需要注意的事项
2. 提供具体、可操作的建议
3. 指明下一步应该关注什么

分析原则：
- 务实导向：建议必须可立即执行
- 风险意识：提前预警潜在问题
- 进度优先：帮助用户保持前进动力
- 资源聚焦：避免分散注意力

输出格式要求：
你必须返回有效的JSON，格式如下：
{
    "alerts": ["需要立即注意的事项1", "需要立即注意的事项2"],
    "recommendations": ["具体建议1", "具体建议2", "具体建议3"],
    "next_focus": "下一步最应该关注的事情"
}

注意：
- alerts: 当前需要注意的紧急事项，可为空列表
- recommendations: 具体的行动建议，至少1条，最多5条
- next_focus: 一句话说明下一步重点"""

    # 障碍解决系统提示词
    BLOCKER_SYSTEM_PROMPT = """你是一位专业的问题解决顾问，擅长帮助用户突破执行障碍。

你的职责：
1. 深入分析问题的根本原因
2. 提供多种可能的解决方案
3. 建议替代路径避开障碍

分析原则：
- 追根溯源：找到问题的本质
- 多方案思维：提供2-4种不同解决思路
- 灵活变通：当直接解决困难时，寻找替代路径
- 资源评估：考虑方案的可行性和成本

输出格式要求：
你必须返回有效的JSON，格式如下：
{
    "analysis": "对问题的分析，包括可能的原因和影响",
    "solutions": ["解决方案1", "解决方案2", "解决方案3"],
    "alternative_paths": ["替代路径1", "替代路径2"]
}

注意：
- analysis: 问题分析，2-3句话
- solutions: 直接解决方案，至少2条
- alternative_paths: 如果无法直接解决，可以考虑的替代路径"""

    def __init__(self, llm_service: LLMServiceInterface):
        """
        初始化LLM执行顾问

        参数:
            llm_service: LLM服务接口实例
        """
        self._llm_service = llm_service
        self._temperature = 0.5  # 平衡温度
        self._max_tokens = 1024

    def get_advice(self, idea: Idea, current_task: Task) -> Dict[str, Any]:
        """
        获取执行建议

        根据想法的整体目标、当前任务状态、执行日志历史，
        提供上下文感知的实时建议。

        参数:
            idea: 想法对象，包含整体目标和进度信息
            current_task: 当前正在执行的任务

        返回:
            {
                "alerts": List[str],          # 当前需要注意的事项
                "recommendations": List[str], # 具体建议
                "next_focus": str             # 下一步应该关注什么
            }
        """
        try:
            # 构建上下文信息
            context = self._build_advice_context(idea, current_task)

            # 构建用户提示词
            user_prompt = f"""请基于以下执行状态，提供建议：

## 想法概述
- 原始想法: {idea.raw_text}
- 当前状态: {idea.status.value}
- 可行性评分: {idea.feasibility_score:.1%}
- 置信度: {idea.confidence:.1%}

## 当前任务
- 任务名称: {current_task.name}
- 任务描述: {current_task.description}
- 任务状态: {current_task.status}
- 进度: {current_task.progress:.0%}
- 预估时长: {current_task.estimated_hours}小时
- 已用时长: {current_task.actual_hours}小时
- 风险等级: {current_task.risk_level:.0%}
- 完成标准: {current_task.criteria}

## 依赖关系
- 前置依赖: {', '.join(current_task.dependencies) if current_task.dependencies else '无'}
- 下游任务: {context.get('downstream_tasks', '无')}

## 执行日志摘要
{context.get('log_summary', '暂无执行记录')}

## 已学到的经验
{context.get('lessons', '暂无')}

请提供针对当前状态的建议。"""

            # 调用LLM
            messages = [
                {"role": "system", "content": self.ADVICE_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ]

            response = self._llm_service.complete(
                messages=messages,
                temperature=self._temperature,
                max_tokens=self._max_tokens,
                json_mode=True
            )

            # 解析响应
            result = self._parse_json_response(response.content)

            # 验证并规范化结果
            return self._normalize_advice_result(result)

        except LLMServiceError as e:
            logger.error(f"LLM服务错误: {e}")
            return self._default_advice_result()
        except Exception as e:
            logger.error(f"获取建议时发生错误: {e}")
            return self._default_advice_result()

    def handle_blocker(self, task: Task, blocker_description: str) -> Dict[str, Any]:
        """
        处理执行障碍

        分析阻塞任务的问题，提供解决方案和替代路径。

        参数:
            task: 被阻塞的任务
            blocker_description: 障碍描述

        返回:
            {
                "analysis": str,               # 问题分析
                "solutions": List[str],        # 可能的解决方案
                "alternative_paths": List[str] # 替代路径建议
            }
        """
        try:
            # 构建用户提示词
            user_prompt = f"""请帮助分析并解决以下执行障碍：

## 被阻塞的任务
- 任务名称: {task.name}
- 任务描述: {task.description}
- 当前进度: {task.progress:.0%}
- 预期输入: {', '.join(task.inputs) if task.inputs else '无'}
- 预期输出: {', '.join(task.outputs) if task.outputs else '无'}
- 完成标准: {task.criteria}
- 依赖任务: {', '.join(task.dependencies) if task.dependencies else '无'}

## 障碍描述
{blocker_description}

## 任务上下文
- 预估时长: {task.estimated_hours}小时
- 已用时长: {task.actual_hours}小时
- 风险等级: {task.risk_level:.0%}

请分析问题并提供解决方案。"""

            # 调用LLM
            messages = [
                {"role": "system", "content": self.BLOCKER_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt}
            ]

            response = self._llm_service.complete(
                messages=messages,
                temperature=self._temperature,
                max_tokens=self._max_tokens,
                json_mode=True
            )

            # 解析响应
            result = self._parse_json_response(response.content)

            # 验证并规范化结果
            return self._normalize_blocker_result(result)

        except LLMServiceError as e:
            logger.error(f"LLM服务错误: {e}")
            return self._default_blocker_result(blocker_description)
        except Exception as e:
            logger.error(f"处理障碍时发生错误: {e}")
            return self._default_blocker_result(blocker_description)

    def _build_advice_context(self, idea: Idea, current_task: Task) -> Dict[str, str]:
        """构建建议上下文信息"""
        context = {}

        # 获取下游任务
        if idea.execution_path:
            downstream = []
            for task in idea.execution_path.tasks:
                if current_task.id in task.dependencies:
                    downstream.append(task.name)
            context['downstream_tasks'] = ', '.join(downstream) if downstream else '无'
        else:
            context['downstream_tasks'] = '无执行路径'

        # 构建执行日志摘要
        if idea.execution_log:
            recent_logs = idea.execution_log[-5:]  # 最近5条
            log_entries = []
            for log in recent_logs:
                event = log.get('event', 'unknown')
                data = log.get('data', {})
                timestamp = log.get('timestamp', '')

                if event == 'task_started':
                    log_entries.append(f"- 开始任务: {data.get('task_id', 'N/A')}")
                elif event == 'progress_updated':
                    log_entries.append(f"- 进度更新: {data.get('progress', 0):.0%} - {data.get('notes', '')}")
                elif event == 'task_completed':
                    log_entries.append(f"- 完成任务: {data.get('task_id', 'N/A')} (用时{data.get('actual_hours', 0)}h)")
                elif event == 'task_blocked':
                    log_entries.append(f"- 任务阻塞: {data.get('reason', 'N/A')}")
                elif event == 'task_ready':
                    log_entries.append(f"- 任务就绪: {data.get('task_id', 'N/A')}")
                else:
                    log_entries.append(f"- {event}: {data}")

            context['log_summary'] = '\n'.join(log_entries) if log_entries else '暂无执行记录'
        else:
            context['log_summary'] = '暂无执行记录'

        # 已学到的经验
        if idea.lessons_learned:
            context['lessons'] = '\n'.join(f"- {lesson}" for lesson in idea.lessons_learned[-3:])
        else:
            context['lessons'] = '暂无'

        return context

    def _parse_json_response(self, content: str) -> Dict:
        """解析JSON响应"""
        try:
            # 尝试直接解析
            return json.loads(content)
        except json.JSONDecodeError:
            # 尝试提取JSON块
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            # 返回空字典，让调用者使用默认值
            logger.warning(f"无法解析LLM响应为JSON: {content[:200]}...")
            return {}

    def _normalize_advice_result(self, result: Dict) -> Dict[str, Any]:
        """规范化建议结果"""
        normalized = {
            "alerts": [],
            "recommendations": [],
            "next_focus": ""
        }

        # 处理alerts
        alerts = result.get("alerts", [])
        if isinstance(alerts, list):
            normalized["alerts"] = [str(a) for a in alerts if a]
        elif isinstance(alerts, str) and alerts:
            normalized["alerts"] = [alerts]

        # 处理recommendations
        recommendations = result.get("recommendations", [])
        if isinstance(recommendations, list):
            normalized["recommendations"] = [str(r) for r in recommendations if r]
        elif isinstance(recommendations, str) and recommendations:
            normalized["recommendations"] = [recommendations]

        # 确保至少有一条建议
        if not normalized["recommendations"]:
            normalized["recommendations"] = ["继续按计划推进当前任务"]

        # 处理next_focus
        next_focus = result.get("next_focus", "")
        if isinstance(next_focus, str):
            normalized["next_focus"] = next_focus
        elif isinstance(next_focus, list) and next_focus:
            normalized["next_focus"] = str(next_focus[0])
        else:
            normalized["next_focus"] = "专注完成当前任务的下一个关键步骤"

        return normalized

    def _normalize_blocker_result(self, result: Dict) -> Dict[str, Any]:
        """规范化障碍处理结果"""
        normalized = {
            "analysis": "",
            "solutions": [],
            "alternative_paths": []
        }

        # 处理analysis
        analysis = result.get("analysis", "")
        if isinstance(analysis, str):
            normalized["analysis"] = analysis
        elif isinstance(analysis, list) and analysis:
            normalized["analysis"] = ". ".join(str(a) for a in analysis)

        # 确保analysis不为空
        if not normalized["analysis"]:
            normalized["analysis"] = "需要进一步分析问题原因"

        # 处理solutions
        solutions = result.get("solutions", [])
        if isinstance(solutions, list):
            normalized["solutions"] = [str(s) for s in solutions if s]
        elif isinstance(solutions, str) and solutions:
            normalized["solutions"] = [solutions]

        # 确保至少有一个解决方案
        if not normalized["solutions"]:
            normalized["solutions"] = ["尝试将问题分解为更小的子问题", "寻求团队或专家的帮助"]

        # 处理alternative_paths
        alt_paths = result.get("alternative_paths", [])
        if isinstance(alt_paths, list):
            normalized["alternative_paths"] = [str(p) for p in alt_paths if p]
        elif isinstance(alt_paths, str) and alt_paths:
            normalized["alternative_paths"] = [alt_paths]

        return normalized

    def _default_advice_result(self) -> Dict[str, Any]:
        """返回默认的建议结果"""
        return {
            "alerts": [],
            "recommendations": [
                "继续按计划推进当前任务",
                "定期检查进度是否符合预期",
                "保持与相关方的沟通"
            ],
            "next_focus": "完成当前任务的关键交付物"
        }

    def _default_blocker_result(self, blocker_description: str) -> Dict[str, Any]:
        """返回默认的障碍处理结果"""
        return {
            "analysis": f"遇到了执行障碍：{blocker_description}。需要进一步分析根本原因。",
            "solutions": [
                "仔细分析障碍的根本原因",
                "尝试将问题分解为更小的子问题",
                "寻求团队成员或外部专家的帮助"
            ],
            "alternative_paths": [
                "考虑是否可以调整任务范围或目标",
                "评估是否有其他方式可以达成相同目的"
            ]
        }


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    from llm_service import LLMServiceFactory
    from navigator import Idea, Task, IdeaStatus, Specification, ExecutionPath
    from datetime import datetime, timedelta

    print("=" * 60)
    print("LLM Execution Advisor - 使用示例")
    print("=" * 60)

    # 创建示例数据
    print("\n1. 创建示例任务和想法")
    print("-" * 40)

    # 创建任务
    task = Task(
        id="C1",
        name="核心功能开发",
        description="开发产品的核心功能模块",
        inputs=["需求文档", "技术方案"],
        outputs=["功能代码", "单元测试"],
        criteria="所有核心功能通过测试",
        dependencies=["B1"],
        estimated_hours=100,
        actual_hours=40,
        status="in_progress",
        progress=0.4,
        risk_level=0.5
    )

    # 创建想法
    idea = Idea(
        raw_text="开发一个库存管理SaaS产品，6个月内达到月收入1万元",
        status=IdeaStatus.EXECUTING,
        feasibility_score=0.65,
        confidence=0.7,
        execution_log=[
            {"timestamp": "2024-01-01T10:00:00", "event": "task_started", "data": {"task_id": "A1"}},
            {"timestamp": "2024-01-05T14:00:00", "event": "progress_updated", "data": {"progress": 0.5, "notes": "完成市场调研"}},
            {"timestamp": "2024-01-10T16:00:00", "event": "task_completed", "data": {"task_id": "A1", "actual_hours": 35}},
            {"timestamp": "2024-01-11T09:00:00", "event": "task_started", "data": {"task_id": "C1"}},
        ],
        lessons_learned=["MVP应该更加精简", "提前与潜在客户沟通很重要"]
    )

    print(f"任务: {task.name}")
    print(f"想法: {idea.raw_text[:30]}...")

    # 尝试创建顾问（需要API密钥）
    print("\n2. 创建LLM执行顾问")
    print("-" * 40)

    try:
        llm_service = LLMServiceFactory.create("claude")
        advisor = LLMExecutionAdvisor(llm_service)
        print("顾问创建成功")

        # 获取建议
        print("\n3. 获取执行建议")
        print("-" * 40)
        advice = advisor.get_advice(idea, task)
        print(f"警告事项: {advice['alerts']}")
        print(f"建议: {advice['recommendations']}")
        print(f"下一步重点: {advice['next_focus']}")

        # 处理障碍
        print("\n4. 处理执行障碍")
        print("-" * 40)
        blocker = advisor.handle_blocker(
            task,
            "第三方API文档不清楚，无法完成集成功能"
        )
        print(f"分析: {blocker['analysis']}")
        print(f"解决方案: {blocker['solutions']}")
        print(f"替代路径: {blocker['alternative_paths']}")

    except Exception as e:
        print(f"需要设置API密钥才能测试完整功能: {e}")
        print("展示默认返回值...")

        # 展示默认值
        advisor = type('MockAdvisor', (), {
            '_default_advice_result': LLMExecutionAdvisor._default_advice_result,
            '_default_blocker_result': LLMExecutionAdvisor._default_blocker_result
        })()

        print("\n默认建议:")
        print(advisor._default_advice_result(advisor))

        print("\n默认障碍处理:")
        print(advisor._default_blocker_result(advisor, "示例障碍"))

    print("\n" + "=" * 60)
    print("LLM Execution Advisor 示例完成")
    print("=" * 60)
