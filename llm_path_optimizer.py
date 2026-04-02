"""
想法导航系统 - LLM增强路径优化器
LLM-Enhanced Path Optimizer for IdeaNavigatorSystem

基于图算法的路径优化基础上，添加LLM语义风险分析：
- 第一阶段：调用原始PathOptimizer进行图论分析（拓扑排序、关键路径）
- 第二阶段：调用LLM进行语义风险分析，识别隐藏风险

作者: IdeaNavigatorSystem Team
"""

import json
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from copy import deepcopy

from llm_service import LLMServiceInterface, LLMServiceError
from navigator import PathOptimizer, Task, ExecutionPath, Milestone

# 配置日志
logger = logging.getLogger(__name__)


# ============================================================================
# 系统提示词定义
# ============================================================================

RISK_ANALYSIS_SYSTEM_PROMPT = """你是一位经验丰富的项目风险分析专家，擅长识别任务执行中的潜在风险。

你的任务是分析一组任务的语义风险，考虑以下风险类型：
1. 技术风险 - 技术实现的不确定性、技术债务、技术选型风险
2. 资源风险 - 人力、资金、设备、时间等资源的不确定性
3. 时间风险 - 工期估算偏差、外部依赖延迟、并行任务冲突
4. 依赖风险 - 任务间的隐性依赖、知识传递断层、前置条件不完整
5. 外部风险 - 市场变化、政策调整、第三方服务不可靠

特别关注：
- 任务描述中的隐藏风险（如"学习X技术后再做Y"暗示学习曲线风险）
- 跨任务风险（如任务A的输出质量直接影响任务B的成功率）
- 假设条件未被验证的风险
- 乐观估计导致的风险

请用JSON格式返回分析结果。"""

RISK_ANALYSIS_USER_PROMPT_TEMPLATE = """请分析以下任务列表的语义风险：

## 任务列表
{tasks_json}

## 关键路径
关键路径上的任务ID: {critical_path}

## 已识别的基础风险
{existing_risks}

请返回JSON格式的风险分析结果，格式如下：
```json
{{
  "task_risks": [
    {{
      "task_id": "任务ID",
      "risk_level": 0.0到1.0之间的风险值,
      "risk_factors": ["风险因素1", "风险因素2"],
      "risk_type": "技术风险|资源风险|时间风险|依赖风险|外部风险"
    }}
  ],
  "cross_task_risks": [
    {{
      "affected_tasks": ["任务ID1", "任务ID2"],
      "description": "跨任务风险描述",
      "risk_type": "风险类型",
      "severity": "高|中|低",
      "mitigation": "缓解建议"
    }}
  ],
  "overall_assessment": {{
    "total_risk_score": 0.0到1.0之间的整体风险评分,
    "key_concerns": ["主要关注点1", "主要关注点2"],
    "recommendations": ["建议1", "建议2"]
  }}
}}
```

只返回JSON，不要有其他文字。"""


# ============================================================================
# LLM增强路径优化器
# ============================================================================

class LLMPathOptimizer:
    """
    LLM增强路径优化器

    结合图算法和LLM语义分析的两阶段优化：
    1. 图算法阶段：拓扑排序、关键路径分析、基础风险识别
    2. LLM阶段：语义风险分析、隐藏风险识别、跨任务风险发现

    使用示例:
        llm_service = LLMServiceFactory.create("claude")
        path_optimizer = PathOptimizer()
        llm_optimizer = LLMPathOptimizer(llm_service, path_optimizer)

        enhanced_path = llm_optimizer.optimize(tasks)
    """

    def __init__(
        self,
        llm_service: LLMServiceInterface,
        path_optimizer: PathOptimizer
    ):
        """
        初始化LLM增强路径优化器

        参数:
            llm_service: LLM服务接口（支持Claude或OpenAI）
            path_optimizer: 原始路径优化器实例
        """
        self._llm_service = llm_service
        self._path_optimizer = path_optimizer

    def optimize(self, tasks: List[Task]) -> ExecutionPath:
        """
        执行两阶段路径优化

        阶段1：调用原始PathOptimizer进行图论分析
        阶段2：调用LLM进行语义风险分析

        参数:
            tasks: 任务列表

        返回:
            ExecutionPath: 增强后的执行路径，包含语义风险分析结果

        注意:
            如果LLM调用失败，会回退到原始PathOptimizer的结果
        """
        # 阶段1：图算法分析
        logger.info("阶段1：执行图算法路径优化...")
        base_path = self._path_optimizer.optimize(tasks)

        # 阶段2：LLM语义风险分析
        logger.info("阶段2：执行LLM语义风险分析...")
        try:
            enhanced_path = self._enhance_with_semantic_analysis(base_path)
            logger.info("LLM语义风险分析完成")
            return enhanced_path
        except LLMServiceError as e:
            logger.warning(f"LLM调用失败，回退到基础路径优化结果: {e}")
            return base_path
        except Exception as e:
            logger.warning(f"语义分析过程出现异常，回退到基础路径优化结果: {e}")
            return base_path

    def _enhance_with_semantic_analysis(self, path: ExecutionPath) -> ExecutionPath:
        """
        使用LLM增强路径的语义风险分析

        参数:
            path: 基础执行路径

        返回:
            ExecutionPath: 增强后的执行路径
        """
        # 深拷贝以避免修改原始数据
        enhanced_path = self._deep_copy_path(path)

        # 构建LLM请求
        tasks_json = self._format_tasks_for_llm(enhanced_path.tasks)
        critical_path_str = ", ".join(enhanced_path.critical_path) if enhanced_path.critical_path else "无"
        existing_risks_str = self._format_risks_for_llm(enhanced_path.risks)

        user_prompt = RISK_ANALYSIS_USER_PROMPT_TEMPLATE.format(
            tasks_json=tasks_json,
            critical_path=critical_path_str,
            existing_risks=existing_risks_str
        )

        messages = [
            {"role": "system", "content": RISK_ANALYSIS_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ]

        # 调用LLM（温度为0确保确定性输出）
        response = self._llm_service.complete(
            messages=messages,
            temperature=0,
            max_tokens=2048,
            json_mode=True
        )

        # 解析LLM响应
        analysis_result = self._parse_llm_response(response.content)

        if analysis_result:
            # 更新任务风险等级
            self._update_task_risks(enhanced_path, analysis_result)

            # 添加语义风险到路径
            self._add_semantic_risks(enhanced_path, analysis_result)

        return enhanced_path

    def _deep_copy_path(self, path: ExecutionPath) -> ExecutionPath:
        """
        深拷贝执行路径

        参数:
            path: 原始执行路径

        返回:
            ExecutionPath: 拷贝后的执行路径
        """
        # 深拷贝任务列表
        copied_tasks = []
        for task in path.tasks:
            copied_task = Task(
                id=task.id,
                name=task.name,
                description=task.description,
                inputs=list(task.inputs),
                outputs=list(task.outputs),
                criteria=task.criteria,
                dependencies=list(task.dependencies),
                estimated_hours=task.estimated_hours,
                actual_hours=task.actual_hours,
                status=task.status,
                progress=task.progress,
                risk_level=task.risk_level,
                started_at=task.started_at,
                completed_at=task.completed_at
            )
            copied_tasks.append(copied_task)

        # 深拷贝里程碑列表
        copied_milestones = []
        for ms in path.milestones:
            copied_ms = Milestone(
                id=ms.id,
                name=ms.name,
                target_date=ms.target_date,
                criteria=ms.criteria,
                tasks=list(ms.tasks),
                status=ms.status,
                achieved_date=ms.achieved_date
            )
            copied_milestones.append(copied_ms)

        # 深拷贝风险列表
        copied_risks = [dict(r) for r in path.risks]

        return ExecutionPath(
            tasks=copied_tasks,
            milestones=copied_milestones,
            critical_path=list(path.critical_path),
            total_duration=path.total_duration,
            risks=copied_risks
        )

    def _format_tasks_for_llm(self, tasks: List[Task]) -> str:
        """
        格式化任务列表为LLM可读的JSON字符串

        参数:
            tasks: 任务列表

        返回:
            str: JSON格式的任务描述
        """
        tasks_data = []
        for task in tasks:
            task_info = {
                "id": task.id,
                "name": task.name,
                "description": task.description,
                "inputs": task.inputs,
                "outputs": task.outputs,
                "criteria": task.criteria,
                "dependencies": task.dependencies,
                "estimated_hours": task.estimated_hours,
                "current_risk_level": task.risk_level
            }
            tasks_data.append(task_info)

        return json.dumps(tasks_data, ensure_ascii=False, indent=2)

    def _format_risks_for_llm(self, risks: List[Dict[str, Any]]) -> str:
        """
        格式化已有风险列表为LLM可读的字符串

        参数:
            risks: 风险列表

        返回:
            str: 格式化的风险描述
        """
        if not risks:
            return "无已识别的基础风险"

        risk_strs = []
        for risk in risks:
            risk_str = f"- 任务 {risk.get('task_name', 'N/A')}: " \
                       f"风险等级 {risk.get('risk_level', 'N/A')}, " \
                       f"影响 {risk.get('impact', 'N/A')}, " \
                       f"缓解措施: {risk.get('mitigation', 'N/A')}"
            risk_strs.append(risk_str)

        return "\n".join(risk_strs)

    def _parse_llm_response(self, content: str) -> Optional[Dict[str, Any]]:
        """
        解析LLM返回的JSON响应

        参数:
            content: LLM响应内容

        返回:
            Dict: 解析后的风险分析结果，解析失败返回None
        """
        try:
            # 尝试直接解析
            result = json.loads(content)
            return result
        except json.JSONDecodeError:
            # 尝试提取JSON块
            logger.warning("直接JSON解析失败，尝试提取JSON块...")
            try:
                # 查找JSON代码块
                start_markers = ['```json', '```']
                end_marker = '```'

                json_content = content
                for marker in start_markers:
                    if marker in content:
                        start_idx = content.find(marker) + len(marker)
                        end_idx = content.find(end_marker, start_idx)
                        if end_idx > start_idx:
                            json_content = content[start_idx:end_idx].strip()
                            break

                # 尝试找到第一个 { 和最后一个 }
                first_brace = json_content.find('{')
                last_brace = json_content.rfind('}')
                if first_brace != -1 and last_brace != -1:
                    json_content = json_content[first_brace:last_brace + 1]

                result = json.loads(json_content)
                return result
            except Exception as e:
                logger.error(f"JSON解析失败: {e}")
                return None

    def _update_task_risks(
        self,
        path: ExecutionPath,
        analysis: Dict[str, Any]
    ) -> None:
        """
        根据LLM分析结果更新任务风险等级

        参数:
            path: 执行路径（会被直接修改）
            analysis: LLM风险分析结果
        """
        task_risks = analysis.get("task_risks", [])

        for risk_info in task_risks:
            task_id = risk_info.get("task_id")
            new_risk_level = risk_info.get("risk_level")

            if task_id is None or new_risk_level is None:
                continue

            # 确保风险值在有效范围内
            new_risk_level = max(0.0, min(1.0, float(new_risk_level)))

            # 查找并更新对应任务
            task = path.get_task(task_id)
            if task:
                # 取原始风险和语义风险的较大值（保守策略）
                original_risk = task.risk_level
                task.risk_level = max(original_risk, new_risk_level)

                if task.risk_level > original_risk:
                    logger.info(
                        f"任务 {task_id} 风险等级从 {original_risk:.2f} "
                        f"更新为 {task.risk_level:.2f}"
                    )

    def _add_semantic_risks(
        self,
        path: ExecutionPath,
        analysis: Dict[str, Any]
    ) -> None:
        """
        将语义风险添加到执行路径的风险列表中

        参数:
            path: 执行路径（会被直接修改）
            analysis: LLM风险分析结果
        """
        # 添加任务级别的语义风险
        task_risks = analysis.get("task_risks", [])
        for risk_info in task_risks:
            task_id = risk_info.get("task_id")
            risk_factors = risk_info.get("risk_factors", [])
            risk_type = risk_info.get("risk_type", "未分类")

            if not risk_factors:
                continue

            task = path.get_task(task_id)
            task_name = task.name if task else task_id

            semantic_risk = {
                "task_id": task_id,
                "task_name": task_name,
                "risk_level": risk_info.get("risk_level", 0.5),
                "risk_type": risk_type,
                "risk_factors": risk_factors,
                "source": "semantic_analysis",
                "impact": self._determine_impact(
                    task_id,
                    path.critical_path,
                    risk_info.get("risk_level", 0.5)
                ),
                "mitigation": f"关注{risk_type}相关的{', '.join(risk_factors[:2])}"
            }
            path.risks.append(semantic_risk)

        # 添加跨任务风险
        cross_task_risks = analysis.get("cross_task_risks", [])
        for cross_risk in cross_task_risks:
            affected_tasks = cross_risk.get("affected_tasks", [])
            description = cross_risk.get("description", "")
            risk_type = cross_risk.get("risk_type", "跨任务风险")
            severity = cross_risk.get("severity", "中")
            mitigation = cross_risk.get("mitigation", "")

            if not affected_tasks or not description:
                continue

            cross_risk_entry = {
                "task_id": "_cross_task_",
                "task_name": f"跨任务: {' -> '.join(affected_tasks[:3])}",
                "risk_level": self._severity_to_level(severity),
                "risk_type": risk_type,
                "description": description,
                "affected_tasks": affected_tasks,
                "source": "semantic_analysis",
                "impact": severity,
                "mitigation": mitigation
            }
            path.risks.append(cross_risk_entry)

        # 添加整体评估信息
        overall = analysis.get("overall_assessment", {})
        if overall:
            key_concerns = overall.get("key_concerns", [])
            recommendations = overall.get("recommendations", [])
            total_risk = overall.get("total_risk_score", 0.5)

            if key_concerns or recommendations:
                overall_risk_entry = {
                    "task_id": "_overall_",
                    "task_name": "整体语义风险评估",
                    "risk_level": total_risk,
                    "risk_type": "整体评估",
                    "key_concerns": key_concerns,
                    "recommendations": recommendations,
                    "source": "semantic_analysis",
                    "impact": "高" if total_risk > 0.6 else ("中" if total_risk > 0.3 else "低"),
                    "mitigation": recommendations[0] if recommendations else "持续监控项目风险"
                }
                path.risks.append(overall_risk_entry)

    def _determine_impact(
        self,
        task_id: str,
        critical_path: List[str],
        risk_level: float
    ) -> str:
        """
        确定风险影响等级

        参数:
            task_id: 任务ID
            critical_path: 关键路径
            risk_level: 风险等级

        返回:
            str: 影响等级（高/中/低）
        """
        is_critical = task_id in critical_path

        if is_critical and risk_level > 0.6:
            return "高"
        elif is_critical or risk_level > 0.5:
            return "中"
        else:
            return "低"

    def _severity_to_level(self, severity: str) -> float:
        """
        将严重程度转换为风险等级数值

        参数:
            severity: 严重程度（高/中/低）

        返回:
            float: 风险等级（0.0-1.0）
        """
        severity_map = {
            "高": 0.8,
            "中": 0.5,
            "低": 0.3
        }
        return severity_map.get(severity, 0.5)


# ============================================================================
# 便捷函数
# ============================================================================

def create_llm_path_optimizer(
    llm_service: LLMServiceInterface,
    path_optimizer: Optional[PathOptimizer] = None
) -> LLMPathOptimizer:
    """
    创建LLM增强路径优化器的便捷函数

    参数:
        llm_service: LLM服务接口
        path_optimizer: 可选的路径优化器实例，不提供则创建新实例

    返回:
        LLMPathOptimizer: LLM增强路径优化器实例
    """
    if path_optimizer is None:
        path_optimizer = PathOptimizer()

    return LLMPathOptimizer(llm_service, path_optimizer)


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("LLM Path Optimizer - 使用示例")
    print("=" * 60)

    print("\n1. 架构概述")
    print("-" * 40)
    print("""
LLMPathOptimizer 实现两阶段路径优化：

阶段1 - 图算法分析（PathOptimizer）:
  - 拓扑排序：确定任务执行顺序
  - 关键路径分析：识别影响总工期的任务
  - 基础风险识别：基于任务属性的风险评估

阶段2 - LLM语义分析:
  - 技术风险：技术实现的不确定性
  - 资源风险：人力、资金、设备的不确定性
  - 时间风险：工期估算偏差
  - 依赖风险：任务间的隐性依赖
  - 外部风险：市场、政策等外部因素
  - 跨任务风险：任务间的关联风险
""")

    print("\n2. 使用示例代码")
    print("-" * 40)
    example_code = '''
from llm_service import LLMServiceFactory
from navigator import PathOptimizer, Task
from llm_path_optimizer import LLMPathOptimizer

# 创建LLM服务
llm_service = LLMServiceFactory.create("claude")

# 创建路径优化器
path_optimizer = PathOptimizer()

# 创建LLM增强路径优化器
llm_optimizer = LLMPathOptimizer(llm_service, path_optimizer)

# 定义任务列表
tasks = [
    Task(
        id="T1",
        name="学习React框架",
        description="学习React基础知识和最佳实践",
        inputs=["文档", "教程"],
        outputs=["学习笔记"],
        criteria="能独立开发简单组件",
        dependencies=[],
        estimated_hours=40,
        risk_level=0.3
    ),
    Task(
        id="T2",
        name="开发前端界面",
        description="使用React开发用户界面",
        inputs=["设计稿", "API文档"],
        outputs=["前端代码"],
        criteria="所有页面功能正常",
        dependencies=["T1"],
        estimated_hours=80,
        risk_level=0.5
    )
]

# 执行优化
enhanced_path = llm_optimizer.optimize(tasks)

# 查看结果
print(f"任务数: {len(enhanced_path.tasks)}")
print(f"总时长: {enhanced_path.total_duration}小时")
print(f"风险数: {len(enhanced_path.risks)}")

for risk in enhanced_path.risks:
    print(f"- {risk['task_name']}: {risk.get('risk_type', 'N/A')}")
'''
    print(example_code)

    print("\n3. 错误处理")
    print("-" * 40)
    print("""
LLMPathOptimizer 实现了优雅的错误降级：

- 如果LLM调用失败（网络错误、API错误等），
  自动回退到原始PathOptimizer的结果
- 如果JSON解析失败，会尝试多种提取策略
- 所有异常都会被记录到日志中
""")

    print("\n" + "=" * 60)
    print("LLM Path Optimizer 模块加载完成")
    print("=" * 60)
