"""
想法导航系统 - LLM验证引擎
LLM-powered Validation Engine for IdeaNavigatorSystem

使用大语言模型进行语义理解的验证引擎，替代基于关键词匹配的规则验证。
支持六维度深度分析：结构完整性、类型兼容性、完整性、可解性、信息量、自洽性。

当LLM调用失败时，自动回退到原始的规则引擎(ValidationEngine)。

作者: IdeaNavigatorSystem Team
"""

import json
import logging
from typing import List, Dict, Any, Optional

from llm_service import LLMServiceInterface, LLMServiceError
from navigator import (
    ValidationEngine, ValidationReport, ValidationCheck,
    CheckResult, PropositionType, Idea
)

# 配置日志
logger = logging.getLogger(__name__)


# ============================================================================
# 系统提示词
# ============================================================================

VALIDATION_SYSTEM_PROMPT = """你是一位专业的命题分析师，基于维特根斯坦逻辑哲学论的框架，对用户的想法/命题进行深度语义分析。

## 分析任务

请从以下六个维度对给定的想法进行严格分析：

### 1. 结构完整性 (structure)
- 命题是否具有基本的主谓结构
- 是否能解析出明确的主体、行为、对象
- 句法是否完整，能否被理解

### 2. 类型兼容性 (type_compatibility)
- 概念之间的搭配是否合理
- 谓词是否可以应用于主语（例如："想法很重"是类型错误）
- 是否存在范畴错误
- 隐喻使用是否恰当

### 3. 完整性 (completeness)
- 实现目标所需的关键要素是否都已明确
- 是否有模糊不清的指代
- 量化指标是否明确（如提到"提高"但没有目标值）
- 成功标准是否清晰

### 4. 可解性 (solvability)
- 命题是否可以通过经验/行动来验证或实现
- 是否为形而上学问题（如"存在的意义是什么"）
- 是否有可操作的判定条件
- 是否可以被证伪

### 5. 信息量 (information_content)
- 命题是否有实质内容
- 是否为重言式/套话（如"好的产品就是好的"）
- 是否包含过多空洞词汇（如"本质"、"真正的"、"绝对"）
- 是否有具体可检验的内容

### 6. 自洽性 (consistency)
- 命题内部是否存在矛盾
- 不同部分是否相互冲突
- 约束条件是否可同时满足
- 假设是否相互兼容

## 输出格式

必须返回以下JSON格式（不要有其他文字）：

```json
{
  "checks": [
    {
      "name": "structure",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {}
    },
    {
      "name": "type_compatibility",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {}
    },
    {
      "name": "completeness",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {"missing": ["缺失项1", "缺失项2"]}
    },
    {
      "name": "solvability",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {}
    },
    {
      "name": "information_content",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {"is_tautology": false, "vacuous_terms": []}
    },
    {
      "name": "consistency",
      "result": "pass|fail|warning",
      "message": "具体分析说明",
      "details": {"conflicts": []}
    }
  ],
  "proposition_type": "CONTINGENT|TAUTOLOGY|CONTRADICTION|NONSENSE|UNSOLVABLE",
  "suggestions": ["建议1", "建议2"]
}
```

## 命题类型判定规则

- **CONTINGENT**: 有实质内容、可验证、逻辑自洽的命题（正常可执行的想法）
- **TAUTOLOGY**: 重言式，看似有内容实则空洞（如"成功就是成功"）
- **CONTRADICTION**: 内部矛盾，无法同时满足所有条件
- **NONSENSE**: 类型错误或语法不通，无法理解的表达
- **UNSOLVABLE**: 形而上学问题或无法经验验证的命题

## 注意事项

1. 分析要基于语义理解，而非简单的关键词匹配
2. 考虑语境和常见用法，不要过于教条
3. 对于有改进空间的命题，给出具体可操作的建议
4. 保持分析的建设性，目的是帮助用户完善想法
5. 如果命题整体合理但有小问题，使用warning而非fail"""


# ============================================================================
# LLM验证引擎
# ============================================================================

class LLMValidationEngine:
    """
    LLM驱动的验证引擎

    使用大语言模型进行语义级别的命题分析，
    相比基于规则的ValidationEngine具有更强的理解能力。

    特性：
    - 六维度深度分析
    - 语义理解而非关键词匹配
    - 自动回退到规则引擎
    - 确定性输出（temperature=0）

    使用示例:
        llm_service = LLMServiceFactory.create("claude")
        engine = LLMValidationEngine(llm_service)
        report = engine.validate(idea)
    """

    def __init__(
        self,
        llm_service: LLMServiceInterface,
        fallback_engine: Optional[ValidationEngine] = None
    ):
        """
        初始化LLM验证引擎

        参数:
            llm_service: LLM服务接口（可以是带缓存的）
            fallback_engine: 可选的回退引擎，不提供则自动创建
        """
        self._llm_service = llm_service
        self._fallback_engine = fallback_engine or ValidationEngine()

    @property
    def llm_service(self) -> LLMServiceInterface:
        """获取LLM服务"""
        return self._llm_service

    @property
    def fallback_engine(self) -> ValidationEngine:
        """获取回退引擎"""
        return self._fallback_engine

    def validate(self, idea: Idea) -> ValidationReport:
        """
        执行LLM驱动的验证

        参数:
            idea: 待验证的想法对象

        返回:
            ValidationReport: 验证报告，与原始接口兼容

        说明:
            - 优先使用LLM进行语义分析
            - 如果LLM调用失败，自动回退到规则引擎
            - 温度设为0以确保输出确定性
        """
        try:
            return self._llm_validate(idea)
        except Exception as e:
            logger.warning(
                f"LLM validation failed, falling back to rule-based engine: {e}"
            )
            return self._fallback_engine.validate(idea)

    def _llm_validate(self, idea: Idea) -> ValidationReport:
        """
        使用LLM执行验证

        参数:
            idea: 待验证的想法对象

        返回:
            ValidationReport: 验证报告

        异常:
            LLMServiceError: LLM服务错误
            ValueError: 响应解析错误
        """
        # 构建用户消息
        user_message = self._build_user_message(idea)

        # 调用LLM
        messages = [
            {"role": "system", "content": VALIDATION_SYSTEM_PROMPT},
            {"role": "user", "content": user_message}
        ]

        response = self._llm_service.complete(
            messages=messages,
            temperature=0,  # 确定性输出
            max_tokens=2048,
            json_mode=True
        )

        # 解析响应
        return self._parse_response(response.content)

    def _build_user_message(self, idea: Idea) -> str:
        """
        构建发送给LLM的用户消息

        参数:
            idea: 待验证的想法对象

        返回:
            str: 格式化的用户消息
        """
        parts = [
            "请分析以下想法/命题：",
            "",
            f"【原始文本】{idea.raw_text}"
        ]

        # 如果有命题形式，也包含进去
        if idea.proposition_form:
            parts.append(f"【命题形式】{idea.proposition_form}")

        return "\n".join(parts)

    def _parse_response(self, content: str) -> ValidationReport:
        """
        解析LLM响应为ValidationReport

        参数:
            content: LLM返回的JSON字符串

        返回:
            ValidationReport: 验证报告

        异常:
            ValueError: JSON解析失败或格式不正确
        """
        try:
            data = json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse LLM response as JSON: {e}")

        # 解析检查项
        checks = []
        for check_data in data.get("checks", []):
            check = self._parse_check(check_data)
            checks.append(check)

        # 解析命题类型
        prop_type_str = data.get("proposition_type", "CONTINGENT")
        proposition_type = self._parse_proposition_type(prop_type_str)

        # 解析建议
        suggestions = data.get("suggestions", [])

        # 确定整体结果
        overall_result = self._determine_overall_result(checks)

        return ValidationReport(
            checks=checks,
            overall_result=overall_result,
            proposition_type=proposition_type,
            suggestions=suggestions
        )

    def _parse_check(self, check_data: Dict[str, Any]) -> ValidationCheck:
        """
        解析单个检查项

        参数:
            check_data: 检查项数据字典

        返回:
            ValidationCheck: 检查项对象
        """
        name = check_data.get("name", "unknown")
        result_str = check_data.get("result", "pending").lower()
        message = check_data.get("message", "")
        details = check_data.get("details", {})

        # 映射结果字符串到枚举
        result_map = {
            "pass": CheckResult.PASS,
            "fail": CheckResult.FAIL,
            "warning": CheckResult.WARNING,
            "pending": CheckResult.PENDING
        }
        result = result_map.get(result_str, CheckResult.PENDING)

        return ValidationCheck(
            name=name,
            result=result,
            message=message,
            details=details
        )

    def _parse_proposition_type(self, type_str: str) -> PropositionType:
        """
        解析命题类型字符串

        参数:
            type_str: 命题类型字符串

        返回:
            PropositionType: 命题类型枚举
        """
        type_map = {
            "CONTINGENT": PropositionType.CONTINGENT,
            "TAUTOLOGY": PropositionType.TAUTOLOGY,
            "CONTRADICTION": PropositionType.CONTRADICTION,
            "NONSENSE": PropositionType.NONSENSE,
            "UNSOLVABLE": PropositionType.UNSOLVABLE
        }
        return type_map.get(type_str.upper(), PropositionType.CONTINGENT)

    def _determine_overall_result(self, checks: List[ValidationCheck]) -> CheckResult:
        """
        根据所有检查项确定整体结果

        参数:
            checks: 检查项列表

        返回:
            CheckResult: 整体结果
        """
        if not checks:
            return CheckResult.PENDING

        has_fail = any(c.result == CheckResult.FAIL for c in checks)
        has_warning = any(c.result == CheckResult.WARNING for c in checks)

        if has_fail:
            return CheckResult.FAIL
        elif has_warning:
            return CheckResult.WARNING
        else:
            return CheckResult.PASS


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("LLM Validation Engine - 使用示例")
    print("=" * 60)

    print("\n1. 创建引擎")
    print("-" * 40)
    example_code = '''
# 创建LLM服务（需要设置ANTHROPIC_API_KEY或OPENAI_API_KEY）
from llm_service import LLMServiceFactory

llm_service = LLMServiceFactory.create("claude")
# 或者使用带缓存的服务
llm_service = LLMServiceFactory.create_cached("claude", ttl=3600)

# 创建LLM验证引擎
engine = LLMValidationEngine(llm_service)
'''
    print(example_code)

    print("\n2. 验证想法")
    print("-" * 40)
    example_code = '''
from navigator import Idea

# 创建想法
idea = Idea(raw_text="我想在3个月内学会Python并开发一个Web应用")

# 执行验证
report = engine.validate(idea)

# 查看结果
print(f"整体结果: {report.overall_result.value}")
print(f"命题类型: {report.proposition_type.value}")
print(f"是否通过: {report.passed}")

# 查看各维度检查
for check in report.checks:
    print(f"  {check.name}: {check.result.value} - {check.message}")

# 查看建议
for suggestion in report.suggestions:
    print(f"  建议: {suggestion}")
'''
    print(example_code)

    print("\n3. 六维度分析说明")
    print("-" * 40)
    dimensions = [
        ("structure", "结构完整性", "命题是否有主谓结构，语法是否完整"),
        ("type_compatibility", "类型兼容性", "概念搭配是否合理，是否有范畴错误"),
        ("completeness", "完整性", "关键要素是否齐全，量化指标是否明确"),
        ("solvability", "可解性", "是否可通过经验验证，是否有判定条件"),
        ("information_content", "信息量", "是否有实质内容，是否为重言式"),
        ("consistency", "自洽性", "内部是否矛盾，约束是否兼容")
    ]
    for name, cn_name, desc in dimensions:
        print(f"  - {name} ({cn_name}): {desc}")

    print("\n4. 命题类型说明")
    print("-" * 40)
    types = [
        ("CONTINGENT", "偶然命题", "有实质内容、可验证、可执行的想法"),
        ("TAUTOLOGY", "重言式", "空洞的命题，看似有内容实则无"),
        ("CONTRADICTION", "矛盾式", "内部矛盾，无法同时满足"),
        ("NONSENSE", "胡说", "类型错误或语法不通"),
        ("UNSOLVABLE", "不可解", "形而上学问题，无法经验验证")
    ]
    for name, cn_name, desc in types:
        print(f"  - {name} ({cn_name}): {desc}")

    print("\n5. 错误处理")
    print("-" * 40)
    print("  - LLM调用失败时自动回退到规则引擎")
    print("  - 回退时会记录警告日志")
    print("  - 保证validate方法总是返回有效的ValidationReport")

    print("\n" + "=" * 60)
    print("LLM Validation Engine 初始化完成")
    print("=" * 60)
