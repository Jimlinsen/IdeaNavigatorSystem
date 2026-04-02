"""
想法导航系统 - LLM反馈引擎
Intelligent Feedback Engine for Semantic Experience Extraction

使用LLM从执行历史中提取语义化的经验教训：
- 分析执行日志
- 比较实际与估算时间
- 识别成功与失败因素
- 生成可转移的洞见

作者: IdeaNavigatorSystem Team
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

# 配置日志
logger = logging.getLogger(__name__)

# 导入依赖
from llm_service import LLMServiceInterface, LLMServiceError
from navigator import Idea, IdeaStatus

# 类型提示：HistoricalLearner 是可选依赖
try:
    from ml_engine import HistoricalLearner
except ImportError:
    HistoricalLearner = None


# ============================================================================
# 系统提示词定义
# ============================================================================

FEEDBACK_SYSTEM_PROMPT = """你是一位资深的项目复盘专家和经验萃取师。

你的任务是分析项目执行数据，从中提取有价值的经验教训和可操作的建议。

分析原则：
1. 客观性：基于数据说话，避免主观臆断
2. 可操作性：建议要具体、可执行
3. 可迁移性：经验要能应用到类似项目
4. 平衡性：既关注成功因素，也分析失败原因

输出要求：
- 使用中文回答
- 保持简洁，每条经验/建议控制在50字以内
- 按重要性排序
- 区分通用经验和项目特定经验

你必须以JSON格式输出，严格遵循指定的结构。"""


LESSON_EXTRACTION_PROMPT_TEMPLATE = """请分析以下项目执行数据，提取经验教训。

## 项目概况
- 项目描述: {raw_text}
- 最终状态: {status}
- 执行结果: {success_label}
- 可行性评分: {feasibility_score:.2%}

## 规格信息
{specification_text}

## 时间统计
- 总估算时间: {total_estimated_hours:.1f} 小时
- 总实际时间: {total_actual_hours:.1f} 小时
- 时间偏差率: {time_deviation:.1%}

## 任务执行情况
{tasks_summary}

## 执行日志摘要
{execution_log_summary}

---

请根据以上信息，输出以下JSON格式的分析结果：

```json
{{
    "lessons": [
        "经验教训1",
        "经验教训2",
        "经验教训3"
    ],
    "estimation_bias": 估算偏差值(实际/估算的比值),
    "success_patterns": [
        "成功因素1",
        "成功因素2"
    ],
    "failure_patterns": [
        "失败因素1",
        "失败因素2"
    ],
    "recommendations": [
        "未来建议1",
        "未来建议2",
        "未来建议3"
    ]
}}
```

注意：
1. lessons 至少包含3条，最多5条
2. success_patterns 和 failure_patterns 根据实际情况填写，可以为空数组
3. recommendations 至少包含2条，最多4条
4. 所有文字使用中文
5. 仅输出JSON，不要有其他内容"""


# ============================================================================
# LLM反馈引擎
# ============================================================================

class LLMFeedbackEngine:
    """
    LLM反馈引擎 - 从项目执行中提取语义化经验

    功能：
    1. 分析执行日志，提取关键事件
    2. 计算估算偏差
    3. 使用LLM提取成功/失败模式
    4. 生成可操作的改进建议
    5. 更新历史学习器（如果提供）

    使用示例：
        engine = LLMFeedbackEngine(llm_service, historical_learner)
        result = engine.extract_lessons(idea, success=True)
        print(result['lessons'])
        print(result['recommendations'])
    """

    # 配置常量
    TEMPERATURE = 0.3  # 结构化分析使用较低温度
    MAX_TOKENS = 2048
    MAX_LOG_ENTRIES = 50  # 最多处理的日志条目数

    def __init__(
        self,
        llm_service: LLMServiceInterface,
        historical_learner: Optional[Any] = None
    ):
        """
        初始化LLM反馈引擎

        参数：
            llm_service: LLM服务接口实例
            historical_learner: 历史学习器实例（可选）
                               如果提供，会自动更新先验数据
        """
        self.llm_service = llm_service
        self.historical_learner = historical_learner

        logger.info(
            f"LLMFeedbackEngine initialized with provider: {llm_service.provider}, "
            f"historical_learner: {'enabled' if historical_learner else 'disabled'}"
        )

    def extract_lessons(self, idea: Idea, success: bool) -> Dict:
        """
        从想法执行中提取经验教训

        参数：
            idea: Idea实例，包含完整的执行历史
            success: 项目是否成功

        返回：
            {
                "lessons": List[str],              # 学到的经验教训
                "estimation_bias": float,          # 估算偏差 (actual/estimated)
                "success_patterns": List[str],     # 成功因素
                "failure_patterns": List[str],     # 失败因素
                "recommendations": List[str]       # 未来建议
            }
        """
        try:
            # 1. 准备分析数据
            analysis_data = self._prepare_analysis_data(idea, success)

            # 2. 构建提示词
            prompt = self._build_prompt(analysis_data)

            # 3. 调用LLM进行分析
            result = self._call_llm_for_analysis(prompt)

            # 4. 验证并修正结果
            validated_result = self._validate_and_fix_result(result, analysis_data)

            # 5. 更新历史学习器（如果提供）
            if self.historical_learner is not None:
                self._update_historical_learner(idea, success, validated_result)

            logger.info(
                f"Lessons extracted for idea {idea.id}: "
                f"{len(validated_result['lessons'])} lessons, "
                f"bias={validated_result['estimation_bias']:.2f}"
            )

            return validated_result

        except Exception as e:
            logger.error(f"Error extracting lessons for idea {idea.id}: {e}")
            # 返回基于统计的降级结果
            return self._generate_fallback_result(idea, success)

    def _prepare_analysis_data(self, idea: Idea, success: bool) -> Dict:
        """准备用于分析的结构化数据"""
        data = {
            'id': idea.id,
            'raw_text': idea.raw_text or '未提供描述',
            'status': idea.status.value if isinstance(idea.status, IdeaStatus) else str(idea.status),
            'success': success,
            'success_label': '成功' if success else '失败',
            'feasibility_score': idea.feasibility_score or 0.5,
        }

        # 处理规格信息
        if idea.specification:
            spec = idea.specification
            data['specification_text'] = self._format_specification(spec)
        else:
            data['specification_text'] = '无详细规格信息'

        # 处理任务和时间统计
        total_estimated = 0.0
        total_actual = 0.0
        tasks_info = []

        if idea.execution_path and idea.execution_path.tasks:
            for task in idea.execution_path.tasks:
                total_estimated += task.estimated_hours
                total_actual += task.actual_hours

                # 计算单任务偏差
                task_bias = (
                    task.actual_hours / task.estimated_hours
                    if task.estimated_hours > 0 else 1.0
                )

                tasks_info.append({
                    'id': task.id,
                    'name': task.name,
                    'status': task.status,
                    'progress': task.progress,
                    'estimated': task.estimated_hours,
                    'actual': task.actual_hours,
                    'bias': task_bias,
                    'risk_level': task.risk_level
                })

        data['total_estimated_hours'] = total_estimated
        data['total_actual_hours'] = total_actual
        data['time_deviation'] = (
            (total_actual - total_estimated) / total_estimated
            if total_estimated > 0 else 0.0
        )
        data['tasks'] = tasks_info
        data['tasks_summary'] = self._format_tasks_summary(tasks_info)

        # 处理执行日志
        data['execution_log'] = idea.execution_log or []
        data['execution_log_summary'] = self._format_execution_log(idea.execution_log)

        return data

    def _format_specification(self, spec) -> str:
        """格式化规格信息为文本"""
        lines = []

        if spec.goal_state:
            lines.append(f"- 目标状态: {spec.goal_state}")

        if spec.success_criteria:
            criteria_str = ', '.join(
                f"{c.get('name', '指标')}: {c.get('target', '?')}{c.get('unit', '')}"
                for c in spec.success_criteria[:3]
            )
            lines.append(f"- 成功标准: {criteria_str}")

        if spec.hard_constraints:
            lines.append(f"- 硬约束: {', '.join(spec.hard_constraints[:3])}")

        if spec.assumptions:
            verified = sum(1 for a in spec.assumptions if a.get('verified', False))
            lines.append(f"- 假设: {len(spec.assumptions)}个 (已验证{verified}个)")

        if spec.deadline:
            lines.append(f"- 截止日期: {spec.deadline.strftime('%Y-%m-%d')}")

        if spec.budget:
            lines.append(f"- 预算: {spec.budget}元")

        return '\n'.join(lines) if lines else '无详细规格'

    def _format_tasks_summary(self, tasks_info: List[Dict]) -> str:
        """格式化任务摘要"""
        if not tasks_info:
            return '无任务数据'

        lines = []
        for task in tasks_info:
            status_emoji = {
                'completed': '[完成]',
                'in_progress': '[进行中]',
                'blocked': '[阻塞]',
                'pending': '[待开始]'
            }.get(task['status'], '[?]')

            bias_note = ''
            if task['actual'] > 0:
                if task['bias'] > 1.3:
                    bias_note = f' (超时{(task["bias"]-1)*100:.0f}%)'
                elif task['bias'] < 0.7:
                    bias_note = f' (提前{(1-task["bias"])*100:.0f}%)'

            lines.append(
                f"- {status_emoji} {task['name']}: "
                f"估{task['estimated']:.0f}h, 实{task['actual']:.0f}h{bias_note}"
            )

        return '\n'.join(lines)

    def _format_execution_log(self, log: List[Dict]) -> str:
        """格式化执行日志摘要"""
        if not log:
            return '无执行日志'

        # 只取最近的日志条目
        recent_log = log[-self.MAX_LOG_ENTRIES:]

        # 按事件类型统计
        event_counts = {}
        blocked_reasons = []
        progress_notes = []

        for entry in recent_log:
            event = entry.get('event', 'unknown')
            event_counts[event] = event_counts.get(event, 0) + 1

            data = entry.get('data', {})

            if event == 'task_blocked' and 'reason' in data:
                blocked_reasons.append(data['reason'])

            if event == 'progress_updated' and 'notes' in data and data['notes']:
                progress_notes.append(data['notes'])

        lines = []

        # 事件统计
        event_summary = ', '.join(
            f"{event}: {count}次"
            for event, count in sorted(event_counts.items())
        )
        lines.append(f"- 事件统计: {event_summary}")

        # 阻塞原因
        if blocked_reasons:
            lines.append(f"- 阻塞原因: {'; '.join(blocked_reasons[:3])}")

        # 关键进展备注
        if progress_notes:
            lines.append(f"- 关键进展: {'; '.join(progress_notes[:3])}")

        return '\n'.join(lines)

    def _build_prompt(self, analysis_data: Dict) -> str:
        """构建LLM提示词"""
        return LESSON_EXTRACTION_PROMPT_TEMPLATE.format(**analysis_data)

    def _call_llm_for_analysis(self, prompt: str) -> Dict:
        """调用LLM进行分析"""
        messages = [
            {"role": "system", "content": FEEDBACK_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]

        try:
            response = self.llm_service.complete(
                messages=messages,
                temperature=self.TEMPERATURE,
                max_tokens=self.MAX_TOKENS,
                json_mode=True  # 请求JSON输出
            )

            # 解析JSON响应
            content = response.content.strip()

            # 处理可能的markdown代码块
            if content.startswith('```'):
                # 移除代码块标记
                lines = content.split('\n')
                content = '\n'.join(
                    line for line in lines
                    if not line.startswith('```')
                )

            result = json.loads(content)

            logger.debug(f"LLM response parsed successfully: {list(result.keys())}")
            return result

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {e}")
            raise LLMServiceError(
                f"Invalid JSON response from LLM: {e}",
                provider=self.llm_service.provider
            )
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise

    def _validate_and_fix_result(self, result: Dict, analysis_data: Dict) -> Dict:
        """验证并修正LLM返回的结果"""
        validated = {}

        # 验证 lessons
        lessons = result.get('lessons', [])
        if not isinstance(lessons, list) or len(lessons) < 1:
            lessons = ['需要更多数据来提取经验教训']
        validated['lessons'] = [str(l) for l in lessons[:5]]

        # 验证 estimation_bias
        bias = result.get('estimation_bias')
        if bias is None or not isinstance(bias, (int, float)):
            # 使用实际计算的偏差
            if analysis_data['total_estimated_hours'] > 0:
                bias = analysis_data['total_actual_hours'] / analysis_data['total_estimated_hours']
            else:
                bias = 1.0
        validated['estimation_bias'] = float(bias)

        # 验证 success_patterns
        success_patterns = result.get('success_patterns', [])
        if not isinstance(success_patterns, list):
            success_patterns = []
        validated['success_patterns'] = [str(p) for p in success_patterns[:5]]

        # 验证 failure_patterns
        failure_patterns = result.get('failure_patterns', [])
        if not isinstance(failure_patterns, list):
            failure_patterns = []
        validated['failure_patterns'] = [str(p) for p in failure_patterns[:5]]

        # 验证 recommendations
        recommendations = result.get('recommendations', [])
        if not isinstance(recommendations, list) or len(recommendations) < 1:
            recommendations = ['建立更完善的进度追踪机制']
        validated['recommendations'] = [str(r) for r in recommendations[:4]]

        return validated

    def _generate_fallback_result(self, idea: Idea, success: bool) -> Dict:
        """生成降级的统计结果（当LLM调用失败时）"""
        logger.warning(f"Generating fallback result for idea {idea.id}")

        # 计算基本统计
        total_estimated = 0.0
        total_actual = 0.0
        blocked_count = 0
        completed_count = 0

        if idea.execution_path and idea.execution_path.tasks:
            for task in idea.execution_path.tasks:
                total_estimated += task.estimated_hours
                total_actual += task.actual_hours
                if task.status == 'blocked':
                    blocked_count += 1
                elif task.status == 'completed':
                    completed_count += 1

        bias = total_actual / total_estimated if total_estimated > 0 else 1.0

        # 基于统计生成通用经验
        lessons = []
        if bias > 1.2:
            lessons.append(f'时间估算偏乐观，实际用时是估算的{bias:.1f}倍')
        elif bias < 0.8:
            lessons.append(f'时间估算偏保守，实际用时仅为估算的{bias:.1f}倍')

        if blocked_count > 0:
            lessons.append(f'有{blocked_count}个任务曾被阻塞，需要提前识别依赖风险')

        if not lessons:
            lessons.append('项目执行数据有限，需要更详细的记录')

        # 基于结果生成模式
        success_patterns = []
        failure_patterns = []

        if success:
            success_patterns.append('按计划完成了核心交付')
            if bias <= 1.1:
                success_patterns.append('时间估算较为准确')
        else:
            if blocked_count > 0:
                failure_patterns.append('任务阻塞影响了整体进度')
            if bias > 1.5:
                failure_patterns.append('严重低估了所需时间')

        recommendations = [
            '建立每日进度追踪习惯',
            '记录阻塞原因以便复盘'
        ]

        return {
            'lessons': lessons,
            'estimation_bias': bias,
            'success_patterns': success_patterns,
            'failure_patterns': failure_patterns,
            'recommendations': recommendations
        }

    def _update_historical_learner(
        self,
        idea: Idea,
        success: bool,
        result: Dict
    ) -> None:
        """更新历史学习器"""
        if self.historical_learner is None:
            return

        try:
            # 计算时间统计
            total_estimated = 0.0
            total_actual = 0.0

            if idea.execution_path and idea.execution_path.tasks:
                for task in idea.execution_path.tasks:
                    total_estimated += task.estimated_hours
                    total_actual += task.actual_hours

            # 提取领域信息
            domain = 'default'
            raw_text = idea.raw_text or ''
            domain_keywords = {
                '创业': 'startup',
                '学习': 'learning',
                '开发': 'development',
                '产品': 'product',
                '健身': 'fitness',
                '写作': 'writing'
            }
            for keyword, domain_name in domain_keywords.items():
                if keyword in raw_text:
                    domain = domain_name
                    break

            # 构建项目记录
            project_data = {
                'id': idea.id,
                'type': domain,
                'estimated_time': total_estimated,
                'actual_time': total_actual,
                'success': success,
                'feasibility_score': idea.feasibility_score,
                'estimation_bias': result['estimation_bias'],
                'lessons': result['lessons'],
                'success_patterns': result['success_patterns'],
                'failure_patterns': result['failure_patterns'],
                'completed_at': datetime.now().isoformat()
            }

            # 调用历史学习器的add_project方法
            self.historical_learner.add_project(project_data)

            logger.info(
                f"Historical learner updated with project {idea.id}, "
                f"domain={domain}, success={success}"
            )

        except Exception as e:
            logger.warning(f"Failed to update historical learner: {e}")
            # 不抛出异常，因为这是可选功能


# ============================================================================
# 便捷函数
# ============================================================================

def quick_extract_lessons(
    idea: Idea,
    success: bool,
    llm_service: LLMServiceInterface,
    historical_learner: Optional[Any] = None
) -> Dict:
    """
    快速提取经验教训的便捷函数

    参数：
        idea: Idea实例
        success: 项目是否成功
        llm_service: LLM服务实例
        historical_learner: 可选的历史学习器

    返回：
        经验教训字典
    """
    engine = LLMFeedbackEngine(llm_service, historical_learner)
    return engine.extract_lessons(idea, success)


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("LLM Feedback Engine - 使用示例")
    print("=" * 60)

    print("\n1. 基本用法")
    print("-" * 40)
    example_code = '''
# 创建LLM服务
from llm_service import LLMServiceFactory
llm_service = LLMServiceFactory.create("claude")

# 创建反馈引擎
from llm_feedback_engine import LLMFeedbackEngine
engine = LLMFeedbackEngine(llm_service)

# 提取经验教训
result = engine.extract_lessons(idea, success=True)

print(f"经验教训: {result['lessons']}")
print(f"估算偏差: {result['estimation_bias']:.2f}")
print(f"成功因素: {result['success_patterns']}")
print(f"改进建议: {result['recommendations']}")
'''
    print(example_code)

    print("\n2. 与历史学习器集成")
    print("-" * 40)
    integration_code = '''
# 创建历史学习器
from ml_engine import HistoricalLearner
learner = HistoricalLearner()

# 创建带学习器的反馈引擎
engine = LLMFeedbackEngine(llm_service, historical_learner=learner)

# 提取经验会自动更新学习器
result = engine.extract_lessons(idea, success=False)

# 查看学习器的模式
print(f"估算偏差模式: {learner.patterns.get('estimation_bias')}")
print(f"基准成功率: {learner.patterns.get('base_success_rate')}")
'''
    print(integration_code)

    print("\n3. 返回数据结构")
    print("-" * 40)
    print("""
{
    "lessons": [
        "经验教训1: 需要更早进行用户验证",
        "经验教训2: 技术选型影响开发效率",
        "经验教训3: 持续沟通减少返工"
    ],
    "estimation_bias": 1.35,  # 实际用时是估算的1.35倍
    "success_patterns": [
        "清晰的目标定义",
        "有效的每日站会"
    ],
    "failure_patterns": [
        "依赖外部API导致阻塞",
        "需求变更未及时同步"
    ],
    "recommendations": [
        "建立风险预警机制",
        "增加30%的时间缓冲",
        "记录决策过程便于复盘"
    ]
}
""")

    print("\n" + "=" * 60)
    print("LLM Feedback Engine 初始化完成")
    print("=" * 60)
