"""
想法到现实导航系统 - 核心引擎
Idea-to-Reality Navigation System (IRNS)

基于维特根斯坦《逻辑哲学论》的形式化重构：
- 想法 = 待解方程 f(x) = T
- 现实 = 方程的解
- 导航 = 求解过程

七大模块协同：
1. 数据化：结构化表示想法、命题、任务
2. 验证引擎：类型检查 + 可解性检查
3. 智能评估：贝叶斯概率评估可行性
4. 路径优化：图论方法规划最优路径
5. 执行追踪：状态机管理执行流程
6. 反馈学习：更新先验概率
7. 可视化：全流程仪表盘
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any, Callable
from enum import Enum
from datetime import datetime, timedelta
import json
import uuid

# ============================================================================
# PART 1: 数据结构定义
# ============================================================================

class IdeaStatus(Enum):
    """想法状态枚举"""
    DRAFT = "draft"              # 草稿
    VALIDATING = "validating"    # 验证中
    VALIDATED = "validated"      # 已验证
    CLARIFYING = "clarifying"    # 澄清中
    CLARIFIED = "clarified"      # 已澄清
    DECOMPOSING = "decomposing"  # 分解中
    DECOMPOSED = "decomposed"    # 已分解
    PLANNING = "planning"        # 规划中
    PLANNED = "planned"          # 已规划
    EXECUTING = "executing"      # 执行中
    COMPLETED = "completed"      # 已完成
    FAILED = "failed"            # 失败
    DISSOLVED = "dissolved"      # 已消解

class CheckResult(Enum):
    """检查结果枚举"""
    PASS = "pass"
    FAIL = "fail"
    WARNING = "warning"
    PENDING = "pending"

class PropositionType(Enum):
    """命题类型"""
    CONTINGENT = "contingent"     # 偶然命题（有实质内容）
    TAUTOLOGY = "tautology"       # 重言式（空命题）
    CONTRADICTION = "contradiction"  # 矛盾式
    NONSENSE = "nonsense"         # 胡说（类型错误）
    UNSOLVABLE = "unsolvable"     # 不可解

@dataclass
class ValidationCheck:
    """单项验证检查"""
    name: str
    result: CheckResult
    message: str
    details: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ValidationReport:
    """验证报告"""
    checks: List[ValidationCheck]
    overall_result: CheckResult
    proposition_type: PropositionType
    suggestions: List[str]
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def passed(self) -> bool:
        return self.overall_result == CheckResult.PASS
    
    def to_dict(self) -> Dict:
        return {
            "checks": [{"name": c.name, "result": c.result.value, 
                       "message": c.message} for c in self.checks],
            "overall": self.overall_result.value,
            "type": self.proposition_type.value,
            "suggestions": self.suggestions
        }

@dataclass
class Specification:
    """精确规格"""
    goal_state: str                          # 目标状态描述
    success_criteria: List[Dict[str, Any]]   # 成功标准（可测量）
    hard_constraints: List[str]              # 硬约束
    soft_constraints: List[str]              # 软约束
    assumptions: List[Dict[str, Any]]        # 假设（待验证）
    scope_in: List[str]                      # 范围内
    scope_out: List[str]                     # 范围外
    deadline: Optional[datetime] = None
    budget: Optional[float] = None
    
    def completeness_score(self) -> float:
        """计算规格完整度"""
        scores = []
        scores.append(1.0 if self.goal_state else 0.0)
        scores.append(min(len(self.success_criteria) / 3, 1.0))
        scores.append(1.0 if self.assumptions else 0.5)
        scores.append(1.0 if self.deadline else 0.5)
        return np.mean(scores)

@dataclass
class Task:
    """任务节点"""
    id: str
    name: str
    description: str
    inputs: List[str]
    outputs: List[str]
    criteria: str                      # 完成标准
    dependencies: List[str]            # 依赖的任务ID
    estimated_hours: float
    actual_hours: float = 0
    status: str = "pending"            # pending/in_progress/completed/blocked
    progress: float = 0.0              # 0-1
    risk_level: float = 0.5            # 0-1
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "progress": self.progress,
            "estimated_hours": self.estimated_hours,
            "dependencies": self.dependencies
        }

@dataclass
class Milestone:
    """里程碑"""
    id: str
    name: str
    target_date: datetime
    criteria: str
    tasks: List[str]                   # 相关任务ID
    status: str = "pending"
    achieved_date: Optional[datetime] = None

@dataclass 
class ExecutionPath:
    """执行路径"""
    tasks: List[Task]
    milestones: List[Milestone]
    critical_path: List[str]           # 关键路径上的任务ID
    total_duration: float              # 总时长（小时）
    risks: List[Dict[str, Any]]
    
    def get_task(self, task_id: str) -> Optional[Task]:
        for t in self.tasks:
            if t.id == task_id:
                return t
        return None

@dataclass
class Idea:
    """想法主体"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    raw_text: str = ""                          # 原始想法文本
    proposition_form: str = ""                  # 命题形式
    status: IdeaStatus = IdeaStatus.DRAFT
    
    # Phase 1: 验证
    validation_report: Optional[ValidationReport] = None
    
    # Phase 2: 澄清  
    specification: Optional[Specification] = None
    
    # Phase 3-4: 分解与路径
    execution_path: Optional[ExecutionPath] = None
    
    # Phase 5: 执行追踪
    current_task_id: Optional[str] = None
    execution_log: List[Dict] = field(default_factory=list)
    
    # Phase 6: 反馈
    lessons_learned: List[str] = field(default_factory=list)
    
    # 元数据
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # 概率评估
    feasibility_score: float = 0.5             # 可行性概率
    confidence: float = 0.5                     # 置信度
    
    def update_status(self, new_status: IdeaStatus):
        self.status = new_status
        self.updated_at = datetime.now()


# ============================================================================
# PART 2: 验证引擎
# ============================================================================

class ValidationEngine:
    """
    验证引擎 - 维特根斯坦式类型检查器
    
    检查序列：
    1. 结构检查：能否表达为命题形式
    2. 类型检查：概念之间的关系是否合理
    3. 完整检查：所有必要条件都明确了吗
    4. 可解检查：存在使其为真的可能世界吗
    5. 信息检查：是否有实质内容
    6. 自洽检查：内部是否矛盾
    """
    
    # 类型系统
    TYPE_CATEGORIES = {
        "physical": ["物体", "物质", "空间", "时间", "能量"],
        "abstract": ["概念", "想法", "理论", "方法", "策略"],
        "mental": ["情感", "思想", "意识", "记忆", "感受"],
        "social": ["关系", "组织", "制度", "文化", "规则"],
        "quantitative": ["数量", "比例", "程度", "速度", "频率"]
    }
    
    # 谓词类型约束
    PREDICATE_CONSTRAINTS = {
        "重": ["physical"],
        "快": ["physical", "quantitative"],
        "美": ["mental", "abstract"],
        "善": ["mental", "social"],
        "高": ["physical", "quantitative"],
        "复杂": ["abstract", "physical"],
        "成功": ["abstract", "social"],
        "有效": ["abstract"]
    }
    
    # 空洞词汇（警告标志）
    VACUOUS_MARKERS = [
        "真正的", "本质", "根本", "绝对", "完全",
        "总是", "从不", "所有", "没有任何"
    ]
    
    def __init__(self):
        self.checks = []
    
    def validate(self, idea: Idea) -> ValidationReport:
        """执行完整验证"""
        self.checks = []
        text = idea.raw_text
        
        # CHECK 1: 结构检查
        struct_check = self._check_structure(text)
        self.checks.append(struct_check)
        
        if struct_check.result == CheckResult.FAIL:
            return self._generate_report(PropositionType.NONSENSE)
        
        # CHECK 2: 类型检查
        type_check = self._check_types(text)
        self.checks.append(type_check)
        
        # CHECK 3: 完整性检查
        complete_check = self._check_completeness(text)
        self.checks.append(complete_check)
        
        # CHECK 4: 可解性检查
        solvable_check = self._check_solvability(text)
        self.checks.append(solvable_check)
        
        if solvable_check.result == CheckResult.FAIL:
            return self._generate_report(PropositionType.UNSOLVABLE)
        
        # CHECK 5: 信息量检查
        info_check = self._check_information(text)
        self.checks.append(info_check)
        
        if info_check.details.get("is_tautology"):
            return self._generate_report(PropositionType.TAUTOLOGY)
        
        # CHECK 6: 自洽性检查
        consistent_check = self._check_consistency(text)
        self.checks.append(consistent_check)
        
        if consistent_check.result == CheckResult.FAIL:
            return self._generate_report(PropositionType.CONTRADICTION)
        
        # 确定最终类型
        if type_check.result == CheckResult.FAIL:
            prop_type = PropositionType.NONSENSE
        elif all(c.result == CheckResult.PASS for c in self.checks):
            prop_type = PropositionType.CONTINGENT
        else:
            prop_type = PropositionType.CONTINGENT  # 有警告但仍可处理
            
        return self._generate_report(prop_type)
    
    def _check_structure(self, text: str) -> ValidationCheck:
        """检查1：结构解析"""
        # 简单启发式：检查是否有主谓结构
        has_subject = any(w in text for w in ["我", "我们", "这个", "该"])
        has_verb = any(w in text for w in ["是", "要", "想", "能", "会", "应该"])
        
        if has_subject and has_verb:
            return ValidationCheck(
                name="structure",
                result=CheckResult.PASS,
                message="命题结构可解析",
                details={"has_subject": True, "has_verb": True}
            )
        elif has_verb:
            return ValidationCheck(
                name="structure", 
                result=CheckResult.WARNING,
                message="主语不明确",
                details={"has_subject": False, "has_verb": True}
            )
        else:
            return ValidationCheck(
                name="structure",
                result=CheckResult.FAIL,
                message="无法识别命题结构",
                details={"has_subject": has_subject, "has_verb": has_verb}
            )
    
    def _check_types(self, text: str) -> ValidationCheck:
        """检查2：类型匹配"""
        # 检测常见类型错误
        type_errors = []
        
        # 物理谓词+抽象对象
        if any(p in text for p in ["重", "轻"]) and any(o in text for o in ["想法", "概念", "思想"]):
            if "隐喻" not in text and "比喻" not in text:
                type_errors.append("物理谓词用于抽象对象")
        
        # 感官谓词+抽象对象
        if any(p in text for p in ["甜", "苦", "辣"]) and any(o in text for o in ["记忆", "经历"]):
            if "隐喻" not in text:
                type_errors.append("感官谓词用于抽象对象（除非是隐喻）")
        
        if type_errors:
            return ValidationCheck(
                name="type",
                result=CheckResult.FAIL,
                message=f"类型错误: {'; '.join(type_errors)}",
                details={"errors": type_errors}
            )
        return ValidationCheck(
            name="type",
            result=CheckResult.PASS,
            message="类型检查通过"
        )
    
    def _check_completeness(self, text: str) -> ValidationCheck:
        """检查3：完整性"""
        missing = []
        
        # 检查是否有未指定的关键要素
        if "提高" in text or "增加" in text or "减少" in text:
            if not any(c.isdigit() for c in text) and "%" not in text:
                missing.append("缺少量化指标")
        
        if "成功" in text or "有效" in text:
            if "标准" not in text and "指标" not in text and "目标" not in text:
                missing.append("缺少成功标准定义")
        
        if "应该" in text or "必须" in text:
            if "因为" not in text and "基于" not in text:
                missing.append("缺少依据/理由")
        
        if missing:
            return ValidationCheck(
                name="completeness",
                result=CheckResult.WARNING,
                message=f"不完整: {'; '.join(missing)}",
                details={"missing": missing}
            )
        return ValidationCheck(
            name="completeness",
            result=CheckResult.PASS,
            message="完整性检查通过"
        )
    
    def _check_solvability(self, text: str) -> ValidationCheck:
        """检查4：可解性"""
        unsolvable_markers = ["本质是什么", "意义是什么", "为什么存在"]
        
        for marker in unsolvable_markers:
            if marker in text:
                return ValidationCheck(
                    name="solvability",
                    result=CheckResult.FAIL,
                    message=f"不可解：'{marker}'类问题无经验判定条件",
                    details={"marker": marker}
                )
        
        return ValidationCheck(
            name="solvability",
            result=CheckResult.PASS,
            message="可解性检查通过"
        )
    
    def _check_information(self, text: str) -> ValidationCheck:
        """检查5：信息量"""
        vacuous_count = sum(1 for m in self.VACUOUS_MARKERS if m in text)
        
        # 检测循环定义
        is_circular = False
        if "真正" in text and ("才是" in text or "就是" in text):
            is_circular = True
        
        is_tautology = vacuous_count >= 2 or is_circular
        
        if is_tautology:
            return ValidationCheck(
                name="information",
                result=CheckResult.FAIL,
                message="空命题：可能是伪装的重言式",
                details={"vacuous_count": vacuous_count, "is_circular": is_circular, "is_tautology": True}
            )
        elif vacuous_count > 0:
            return ValidationCheck(
                name="information",
                result=CheckResult.WARNING,
                message=f"包含{vacuous_count}个空洞词汇，需检查是否有实质内容",
                details={"vacuous_count": vacuous_count, "is_tautology": False}
            )
        
        return ValidationCheck(
            name="information",
            result=CheckResult.PASS,
            message="信息量检查通过",
            details={"is_tautology": False}
        )
    
    def _check_consistency(self, text: str) -> ValidationCheck:
        """检查6：自洽性"""
        # 简单检测明显矛盾
        contradictions = [
            ("既要", "又要"),
            ("同时", "但是"),
            ("完全", "部分")
        ]
        
        for c1, c2 in contradictions:
            if c1 in text and c2 in text:
                return ValidationCheck(
                    name="consistency",
                    result=CheckResult.WARNING,
                    message=f"可能存在内部张力：同时包含'{c1}'和'{c2}'",
                    details={"conflict": [c1, c2]}
                )
        
        return ValidationCheck(
            name="consistency",
            result=CheckResult.PASS,
            message="自洽性检查通过"
        )
    
    def _generate_report(self, prop_type: PropositionType) -> ValidationReport:
        """生成验证报告"""
        failed = [c for c in self.checks if c.result == CheckResult.FAIL]
        warnings = [c for c in self.checks if c.result == CheckResult.WARNING]
        
        if failed:
            overall = CheckResult.FAIL
        elif warnings:
            overall = CheckResult.WARNING
        else:
            overall = CheckResult.PASS
        
        # 生成建议
        suggestions = []
        for c in failed + warnings:
            if c.name == "structure":
                suggestions.append("请将想法改写为'我要[做什么]以[达成什么]'的形式")
            elif c.name == "type":
                suggestions.append("请检查概念组合是否合理，或明确标记隐喻")
            elif c.name == "completeness":
                for m in c.details.get("missing", []):
                    suggestions.append(f"请补充: {m}")
            elif c.name == "solvability":
                suggestions.append("请将问题重构为可操作、可验证的形式")
            elif c.name == "information":
                suggestions.append("请添加具体的、可证伪的条件")
        
        return ValidationReport(
            checks=self.checks,
            overall_result=overall,
            proposition_type=prop_type,
            suggestions=suggestions
        )


# ============================================================================
# PART 3: 智能评估引擎（贝叶斯）
# ============================================================================

class FeasibilityAssessor:
    """
    可行性评估器 - 贝叶斯概率模型
    
    P(成功|证据) = P(证据|成功) * P(成功) / P(证据)
    
    评估维度：
    1. 目标清晰度
    2. 资源充足度  
    3. 能力匹配度
    4. 时间合理性
    5. 假设可靠性
    6. 历史基准率
    """
    
    # 领域基准成功率（先验概率）
    DOMAIN_BASE_RATES = {
        "创业": 0.1,
        "学习技能": 0.6,
        "健身减肥": 0.3,
        "写作出版": 0.2,
        "职业转型": 0.4,
        "产品开发": 0.3,
        "default": 0.5
    }
    
    def __init__(self):
        self.factors = {}
        self.prior = 0.5
        
    def assess(self, idea: Idea) -> Tuple[float, float, Dict]:
        """
        评估可行性
        返回：(可行性概率, 置信度, 详细因子)
        """
        if not idea.specification:
            return 0.5, 0.3, {"error": "缺少规格"}
        
        spec = idea.specification
        
        # 1. 确定先验概率
        self.prior = self._get_prior(idea.raw_text)
        
        # 2. 计算各因子的似然比
        factors = {}
        
        # 目标清晰度 
        goal_clarity = spec.completeness_score()
        factors["goal_clarity"] = {
            "score": goal_clarity,
            "likelihood_ratio": 1 + goal_clarity  # [1, 2]
        }
        
        # 成功标准明确度
        criteria_score = min(len(spec.success_criteria) / 3, 1.0)
        factors["criteria_clarity"] = {
            "score": criteria_score,
            "likelihood_ratio": 1 + criteria_score * 0.5
        }
        
        # 约束合理性
        constraint_tension = len(spec.hard_constraints) * 0.1
        factors["constraint_reasonability"] = {
            "score": max(0, 1 - constraint_tension),
            "likelihood_ratio": max(0.5, 1 - constraint_tension * 0.5)
        }
        
        # 假设数量（假设越少越好）
        assumption_risk = len(spec.assumptions) * 0.15
        factors["assumption_risk"] = {
            "score": max(0, 1 - assumption_risk),
            "likelihood_ratio": max(0.3, 1 - assumption_risk)
        }
        
        # 时间合理性
        if spec.deadline:
            days_available = (spec.deadline - datetime.now()).days
            time_score = min(days_available / 180, 1.0)  # 6个月为满分
            factors["time_adequacy"] = {
                "score": time_score,
                "likelihood_ratio": 0.5 + time_score
            }
        
        # 3. 贝叶斯更新
        posterior = self.prior
        for factor_name, factor_data in factors.items():
            lr = factor_data["likelihood_ratio"]
            # 简化的贝叶斯更新
            odds = posterior / (1 - posterior + 1e-10)
            odds *= lr
            posterior = odds / (1 + odds)
        
        # 4. 计算置信度（基于数据量）
        confidence = min(len(factors) / 5, 1.0) * spec.completeness_score()
        
        self.factors = factors
        return posterior, confidence, factors
    
    def _get_prior(self, text: str) -> float:
        """根据领域确定先验概率"""
        for domain, rate in self.DOMAIN_BASE_RATES.items():
            if domain in text:
                return rate
        return self.DOMAIN_BASE_RATES["default"]
    
    def monte_carlo_simulation(self, idea: Idea, n_simulations: int = 1000) -> Dict:
        """蒙特卡洛模拟预测结果分布"""
        if not idea.execution_path:
            return {"error": "缺少执行路径"}
        
        results = []
        
        for _ in range(n_simulations):
            # 模拟每个任务的完成情况
            total_time = 0
            success = True
            
            for task in idea.execution_path.tasks:
                # 任务时长服从对数正态分布
                actual_time = np.random.lognormal(
                    mean=np.log(task.estimated_hours),
                    sigma=0.3
                )
                total_time += actual_time
                
                # 任务失败概率
                failure_prob = task.risk_level * 0.3
                if np.random.random() < failure_prob:
                    success = False
                    break
            
            results.append({
                "success": success,
                "total_time": total_time
            })
        
        success_rate = np.mean([r["success"] for r in results])
        time_dist = [r["total_time"] for r in results if r["success"]]
        
        return {
            "success_rate": success_rate,
            "time_mean": np.mean(time_dist) if time_dist else None,
            "time_std": np.std(time_dist) if time_dist else None,
            "time_p90": np.percentile(time_dist, 90) if time_dist else None,
            "n_simulations": n_simulations
        }


# ============================================================================
# PART 4: 任务分解与路径优化引擎
# ============================================================================

class DecompositionEngine:
    """
    分解引擎 - 将大目标分解为可执行的任务树
    """
    
    def decompose(self, spec: Specification) -> List[Task]:
        """
        基于规格自动分解任务
        这里使用启发式规则，实际应用中可接入LLM
        """
        tasks = []
        
        # Phase A: 验证阶段
        tasks.append(Task(
            id="A1",
            name="需求/市场验证",
            description="验证核心假设是否成立",
            inputs=["假设列表"],
            outputs=["验证报告"],
            criteria="所有核心假设有数据支持",
            dependencies=[],
            estimated_hours=40,
            risk_level=0.3
        ))
        
        # Phase B: 准备阶段
        tasks.append(Task(
            id="B1", 
            name="资源准备",
            description="准备所需资源和工具",
            inputs=["资源清单"],
            outputs=["就绪确认"],
            criteria="所有必要资源到位",
            dependencies=["A1"],
            estimated_hours=20,
            risk_level=0.2
        ))
        
        # Phase C: 执行阶段
        tasks.append(Task(
            id="C1",
            name="核心交付",
            description="完成主要工作内容",
            inputs=["资源", "计划"],
            outputs=["核心产出"],
            criteria=spec.success_criteria[0]["description"] if spec.success_criteria else "核心功能完成",
            dependencies=["B1"],
            estimated_hours=100,
            risk_level=0.5
        ))
        
        # Phase D: 迭代阶段
        tasks.append(Task(
            id="D1",
            name="优化迭代",
            description="根据反馈优化",
            inputs=["核心产出", "反馈"],
            outputs=["优化版本"],
            criteria="达到目标标准",
            dependencies=["C1"],
            estimated_hours=60,
            risk_level=0.4
        ))
        
        return tasks


class PathOptimizer:
    """
    路径优化器 - 使用图论方法规划最优执行路径
    """
    
    def __init__(self):
        self.adj_matrix = None
        self.task_map = {}
        
    def optimize(self, tasks: List[Task]) -> ExecutionPath:
        """优化执行路径"""
        n = len(tasks)
        self.task_map = {t.id: i for i, t in enumerate(tasks)}
        
        # 构建邻接矩阵
        self.adj_matrix = np.zeros((n, n))
        for task in tasks:
            task_idx = self.task_map[task.id]
            for dep_id in task.dependencies:
                if dep_id in self.task_map:
                    dep_idx = self.task_map[dep_id]
                    self.adj_matrix[dep_idx, task_idx] = task.estimated_hours
        
        # 拓扑排序
        sorted_tasks = self._topological_sort(tasks)
        
        # 关键路径分析
        critical_path = self._find_critical_path(sorted_tasks)
        
        # 计算总时长
        total_duration = self._calculate_duration(sorted_tasks)
        
        # 生成里程碑
        milestones = self._generate_milestones(sorted_tasks)
        
        # 识别风险
        risks = self._identify_risks(sorted_tasks, critical_path)
        
        return ExecutionPath(
            tasks=sorted_tasks,
            milestones=milestones,
            critical_path=critical_path,
            total_duration=total_duration,
            risks=risks
        )
    
    def _topological_sort(self, tasks: List[Task]) -> List[Task]:
        """拓扑排序"""
        in_degree = {t.id: 0 for t in tasks}
        for task in tasks:
            for dep in task.dependencies:
                if dep in in_degree:
                    in_degree[task.id] += 1
        
        queue = [t for t in tasks if in_degree[t.id] == 0]
        result = []
        
        while queue:
            task = queue.pop(0)
            result.append(task)
            
            for other in tasks:
                if task.id in other.dependencies:
                    in_degree[other.id] -= 1
                    if in_degree[other.id] == 0:
                        queue.append(other)
        
        return result
    
    def _find_critical_path(self, sorted_tasks: List[Task]) -> List[str]:
        """找关键路径"""
        # 简化实现：找最长路径
        earliest_start = {t.id: 0 for t in sorted_tasks}
        
        for task in sorted_tasks:
            for dep_id in task.dependencies:
                dep_task = next((t for t in sorted_tasks if t.id == dep_id), None)
                if dep_task:
                    earliest_start[task.id] = max(
                        earliest_start[task.id],
                        earliest_start[dep_id] + dep_task.estimated_hours
                    )
        
        # 回溯找关键路径
        max_end = 0
        end_task = sorted_tasks[-1]
        for task in sorted_tasks:
            end_time = earliest_start[task.id] + task.estimated_hours
            if end_time > max_end:
                max_end = end_time
                end_task = task
        
        # 简化：返回所有任务（实际应回溯）
        return [t.id for t in sorted_tasks]
    
    def _calculate_duration(self, sorted_tasks: List[Task]) -> float:
        """计算总时长"""
        earliest_finish = {}
        
        for task in sorted_tasks:
            start = 0
            for dep_id in task.dependencies:
                if dep_id in earliest_finish:
                    start = max(start, earliest_finish[dep_id])
            earliest_finish[task.id] = start + task.estimated_hours
        
        return max(earliest_finish.values()) if earliest_finish else 0
    
    def _generate_milestones(self, tasks: List[Task]) -> List[Milestone]:
        """生成里程碑"""
        milestones = []
        cumulative_hours = 0
        
        for i, task in enumerate(tasks):
            cumulative_hours += task.estimated_hours
            
            if (i + 1) % 2 == 0 or i == len(tasks) - 1:  # 每2个任务或最后一个
                milestones.append(Milestone(
                    id=f"MS{len(milestones)+1}",
                    name=f"阶段{len(milestones)+1}完成",
                    target_date=datetime.now() + timedelta(hours=cumulative_hours),
                    criteria=task.criteria,
                    tasks=[t.id for t in tasks[:i+1]]
                ))
        
        return milestones
    
    def _identify_risks(self, tasks: List[Task], critical_path: List[str]) -> List[Dict]:
        """识别风险"""
        risks = []
        
        for task in tasks:
            if task.risk_level > 0.5:
                impact = "高" if task.id in critical_path else "中"
                risks.append({
                    "task_id": task.id,
                    "task_name": task.name,
                    "risk_level": task.risk_level,
                    "impact": impact,
                    "mitigation": f"为{task.name}准备备选方案"
                })
        
        return risks


# ============================================================================
# PART 5: 执行追踪引擎
# ============================================================================

class ExecutionTracker:
    """
    执行追踪器 - 状态机管理执行流程
    """
    
    def __init__(self, idea: Idea):
        self.idea = idea
        
    def start_task(self, task_id: str):
        """开始任务"""
        if not self.idea.execution_path:
            return False
        
        task = self.idea.execution_path.get_task(task_id)
        if task:
            task.status = "in_progress"
            task.started_at = datetime.now()
            self.idea.current_task_id = task_id
            self._log("task_started", {"task_id": task_id})
            return True
        return False
    
    def update_progress(self, task_id: str, progress: float, notes: str = ""):
        """更新进度"""
        task = self.idea.execution_path.get_task(task_id)
        if task:
            task.progress = min(1.0, max(0.0, progress))
            self._log("progress_updated", {
                "task_id": task_id, 
                "progress": progress,
                "notes": notes
            })
            return True
        return False
    
    def complete_task(self, task_id: str, actual_hours: float):
        """完成任务"""
        task = self.idea.execution_path.get_task(task_id)
        if task:
            task.status = "completed"
            task.progress = 1.0
            task.completed_at = datetime.now()
            task.actual_hours = actual_hours
            self._log("task_completed", {
                "task_id": task_id,
                "actual_hours": actual_hours,
                "estimated_hours": task.estimated_hours
            })
            
            # 检查是否可以开始下一个任务
            self._update_dependent_tasks(task_id)
            return True
        return False
    
    def block_task(self, task_id: str, reason: str):
        """阻塞任务"""
        task = self.idea.execution_path.get_task(task_id)
        if task:
            task.status = "blocked"
            self._log("task_blocked", {"task_id": task_id, "reason": reason})
            return True
        return False
    
    def get_status(self) -> Dict:
        """获取整体状态"""
        if not self.idea.execution_path:
            return {"error": "无执行路径"}
        
        tasks = self.idea.execution_path.tasks
        completed = sum(1 for t in tasks if t.status == "completed")
        in_progress = sum(1 for t in tasks if t.status == "in_progress")
        blocked = sum(1 for t in tasks if t.status == "blocked")
        
        overall_progress = sum(t.progress for t in tasks) / len(tasks) if tasks else 0
        
        return {
            "total_tasks": len(tasks),
            "completed": completed,
            "in_progress": in_progress,
            "blocked": blocked,
            "pending": len(tasks) - completed - in_progress - blocked,
            "overall_progress": overall_progress,
            "current_task": self.idea.current_task_id,
            "milestones": [
                {"name": m.name, "status": m.status, "target": m.target_date.isoformat()}
                for m in self.idea.execution_path.milestones
            ]
        }
    
    def _update_dependent_tasks(self, completed_task_id: str):
        """更新依赖任务状态"""
        for task in self.idea.execution_path.tasks:
            if completed_task_id in task.dependencies:
                # 检查是否所有依赖都完成
                all_deps_complete = all(
                    self.idea.execution_path.get_task(dep_id).status == "completed"
                    for dep_id in task.dependencies
                    if self.idea.execution_path.get_task(dep_id)
                )
                if all_deps_complete and task.status == "pending":
                    # 任务变为可执行
                    self._log("task_ready", {"task_id": task.id})
    
    def _log(self, event_type: str, data: Dict):
        """记录日志"""
        self.idea.execution_log.append({
            "timestamp": datetime.now().isoformat(),
            "event": event_type,
            "data": data
        })


# ============================================================================
# PART 6: 导航系统主类
# ============================================================================

class IdeaNavigator:
    """
    想法导航系统 - 统一入口
    
    流程：想法 → 验证 → 澄清 → 分解 → 路径 → 执行 → 反馈
    """
    
    def __init__(self):
        self.validation_engine = ValidationEngine()
        self.feasibility_assessor = FeasibilityAssessor()
        self.decomposition_engine = DecompositionEngine()
        self.path_optimizer = PathOptimizer()
        self.ideas: Dict[str, Idea] = {}
    
    def create_idea(self, raw_text: str) -> Idea:
        """创建新想法"""
        idea = Idea(raw_text=raw_text)
        self.ideas[idea.id] = idea
        return idea
    
    def validate(self, idea_id: str) -> ValidationReport:
        """Phase 1: 验证"""
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")
        
        idea.update_status(IdeaStatus.VALIDATING)
        report = self.validation_engine.validate(idea)
        idea.validation_report = report
        
        if report.passed:
            idea.update_status(IdeaStatus.VALIDATED)
        elif report.proposition_type == PropositionType.UNSOLVABLE:
            idea.update_status(IdeaStatus.DISSOLVED)
        
        return report
    
    def clarify(self, idea_id: str, specification: Specification) -> float:
        """Phase 2: 澄清"""
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")
        
        idea.update_status(IdeaStatus.CLARIFYING)
        idea.specification = specification
        
        # 评估可行性
        feasibility, confidence, factors = self.feasibility_assessor.assess(idea)
        idea.feasibility_score = feasibility
        idea.confidence = confidence
        
        idea.update_status(IdeaStatus.CLARIFIED)
        return feasibility
    
    def decompose_and_plan(self, idea_id: str) -> ExecutionPath:
        """Phase 3-4: 分解与规划"""
        idea = self.ideas.get(idea_id)
        if not idea or not idea.specification:
            raise ValueError(f"Idea {idea_id} not found or not clarified")
        
        idea.update_status(IdeaStatus.DECOMPOSING)
        tasks = self.decomposition_engine.decompose(idea.specification)
        
        idea.update_status(IdeaStatus.PLANNING)
        execution_path = self.path_optimizer.optimize(tasks)
        idea.execution_path = execution_path
        
        idea.update_status(IdeaStatus.PLANNED)
        return execution_path
    
    def get_tracker(self, idea_id: str) -> ExecutionTracker:
        """Phase 5: 获取执行追踪器"""
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")
        
        idea.update_status(IdeaStatus.EXECUTING)
        return ExecutionTracker(idea)
    
    def add_lesson(self, idea_id: str, lesson: str):
        """Phase 6: 添加经验教训"""
        idea = self.ideas.get(idea_id)
        if idea:
            idea.lessons_learned.append(lesson)
    
    def get_idea(self, idea_id: str) -> Optional[Idea]:
        """获取想法"""
        return self.ideas.get(idea_id)
    
    def export_idea(self, idea_id: str) -> Dict:
        """导出想法为字典"""
        idea = self.ideas.get(idea_id)
        if not idea:
            return {}
        
        return {
            "id": idea.id,
            "raw_text": idea.raw_text,
            "status": idea.status.value,
            "feasibility_score": idea.feasibility_score,
            "confidence": idea.confidence,
            "validation": idea.validation_report.to_dict() if idea.validation_report else None,
            "tasks": [t.to_dict() for t in idea.execution_path.tasks] if idea.execution_path else [],
            "created_at": idea.created_at.isoformat(),
            "updated_at": idea.updated_at.isoformat()
        }


# ============================================================================
# PART 7: 数据导出（用于可视化）
# ============================================================================

def export_for_visualization(navigator: IdeaNavigator, idea_id: str) -> Dict:
    """导出用于可视化的完整数据"""
    idea = navigator.get_idea(idea_id)
    if not idea:
        return {}
    
    data = {
        "meta": {
            "id": idea.id,
            "title": idea.raw_text[:50],
            "status": idea.status.value,
            "created": idea.created_at.isoformat(),
            "updated": idea.updated_at.isoformat()
        },
        "scores": {
            "feasibility": idea.feasibility_score,
            "confidence": idea.confidence,
            "completeness": idea.specification.completeness_score() if idea.specification else 0
        },
        "validation": None,
        "tasks": [],
        "milestones": [],
        "gantt_data": [],
        "risk_matrix": [],
        "progress_timeline": []
    }
    
    # 验证数据
    if idea.validation_report:
        data["validation"] = {
            "checks": [
                {
                    "name": c.name,
                    "result": c.result.value,
                    "message": c.message
                }
                for c in idea.validation_report.checks
            ],
            "type": idea.validation_report.proposition_type.value,
            "suggestions": idea.validation_report.suggestions
        }
    
    # 任务数据
    if idea.execution_path:
        for task in idea.execution_path.tasks:
            data["tasks"].append({
                "id": task.id,
                "name": task.name,
                "status": task.status,
                "progress": task.progress,
                "estimated": task.estimated_hours,
                "actual": task.actual_hours,
                "risk": task.risk_level,
                "dependencies": task.dependencies,
                "is_critical": task.id in idea.execution_path.critical_path
            })
            
            # 甘特图数据
            data["gantt_data"].append({
                "task": task.name,
                "start": 0,  # 需要根据依赖计算
                "duration": task.estimated_hours,
                "progress": task.progress
            })
        
        # 里程碑
        for ms in idea.execution_path.milestones:
            data["milestones"].append({
                "id": ms.id,
                "name": ms.name,
                "target": ms.target_date.isoformat(),
                "status": ms.status
            })
        
        # 风险矩阵
        for risk in idea.execution_path.risks:
            data["risk_matrix"].append({
                "task": risk["task_name"],
                "probability": risk["risk_level"],
                "impact": 0.8 if risk["impact"] == "高" else 0.4,
                "mitigation": risk["mitigation"]
            })
    
    # 执行日志
    for log in idea.execution_log[-20:]:  # 最近20条
        data["progress_timeline"].append({
            "time": log["timestamp"],
            "event": log["event"],
            "data": log["data"]
        })
    
    return data


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    # 创建导航器
    nav = IdeaNavigator()
    
    # 创建想法
    idea = nav.create_idea("我想在6个月内开发一个SaaS产品，达到月收入1万元")
    print(f"创建想法: {idea.id}")
    
    # Phase 1: 验证
    report = nav.validate(idea.id)
    print(f"验证结果: {report.overall_result.value}")
    print(f"命题类型: {report.proposition_type.value}")
    for s in report.suggestions:
        print(f"  建议: {s}")
    
    # Phase 2: 澄清
    spec = Specification(
        goal_state="上线一个库存管理SaaS，有稳定付费用户",
        success_criteria=[
            {"name": "月收入", "target": 10000, "unit": "元"},
            {"name": "付费用户", "target": 10, "unit": "家"}
        ],
        hard_constraints=["启动资金≤5万", "不辞职"],
        soft_constraints=["希望不融资"],
        assumptions=[
            {"content": "市场存在需求", "verified": False},
            {"content": "6个月能完成MVP", "verified": False}
        ],
        scope_in=["产品开发", "基础运营"],
        scope_out=["硬件", "大企业客户"],
        deadline=datetime.now() + timedelta(days=180),
        budget=50000
    )
    
    feasibility = nav.clarify(idea.id, spec)
    print(f"可行性评分: {feasibility:.2%}")
    
    # Phase 3-4: 分解与规划
    path = nav.decompose_and_plan(idea.id)
    print(f"任务数: {len(path.tasks)}")
    print(f"总时长: {path.total_duration}小时")
    print(f"关键路径: {path.critical_path}")
    
    # Phase 5: 执行追踪
    tracker = nav.get_tracker(idea.id)
    tracker.start_task("A1")
    tracker.update_progress("A1", 0.5, "完成了10家客户访谈")
    status = tracker.get_status()
    print(f"执行状态: {status}")
    
    # 导出可视化数据
    viz_data = export_for_visualization(nav, idea.id)
    print(f"可视化数据导出完成，包含 {len(viz_data['tasks'])} 个任务")


# ============================================================================
# PART 8: LLM增强导航系统
# ============================================================================

class LLMEnhancedIdeaNavigator(IdeaNavigator):
    """
    LLM增强的想法导航系统

    继承原有IdeaNavigator，将所有引擎替换为LLM驱动版本，
    并添加新的交互式澄清和执行建议功能。

    新增功能：
    - 语义级别的想法验证（6维度分析）
    - 交互式对话澄清（自动生成Specification）
    - 智能MECE任务分解
    - 风险增强路径优化
    - 实时执行建议
    - 智能经验提取

    使用示例：
        nav = LLMEnhancedIdeaNavigator(
            llm_provider="claude",  # 或 "openai"
            api_key="your-api-key",
            enable_cache=True
        )
        idea = nav.create_idea("我想开发一个财务管理App")
        report = nav.validate(idea.id)
    """

    def __init__(
        self,
        llm_provider: str = "claude",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        enable_cache: bool = True,
        cache_ttl: int = 3600
    ):
        """
        初始化LLM增强导航器

        Args:
            llm_provider: LLM提供商，"claude" 或 "openai"
            api_key: API密钥，如果为None则从环境变量读取
            model: 模型名称，如果为None则使用默认模型
            enable_cache: 是否启用缓存
            cache_ttl: 缓存过期时间（秒）
        """
        # 调用父类初始化
        super().__init__()

        # 延迟导入LLM模块（避免循环依赖）
        from llm_service import LLMServiceFactory
        from llm_validation_engine import LLMValidationEngine
        from llm_clarification_engine import LLMClarificationEngine
        from llm_decomposition_engine import LLMDecompositionEngine
        from llm_path_optimizer import LLMPathOptimizer
        from llm_execution_advisor import LLMExecutionAdvisor
        from llm_feedback_engine import LLMFeedbackEngine

        # 创建LLM服务
        if enable_cache:
            self.llm_service = LLMServiceFactory.create_cached(
                provider=llm_provider,
                api_key=api_key,
                default_model=model,
                ttl=cache_ttl
            )
        else:
            self.llm_service = LLMServiceFactory.create(
                provider=llm_provider,
                api_key=api_key,
                default_model=model
            )

        # 保存原有引擎作为回退
        self._fallback_validation_engine = self.validation_engine
        self._fallback_decomposition_engine = self.decomposition_engine
        self._fallback_path_optimizer = self.path_optimizer

        # 替换为LLM引擎
        self.validation_engine = LLMValidationEngine(
            llm_service=self.llm_service,
            fallback_engine=self._fallback_validation_engine
        )
        self.clarification_engine = LLMClarificationEngine(
            llm_service=self.llm_service
        )
        self.decomposition_engine = LLMDecompositionEngine(
            llm_service=self.llm_service,
            fallback_engine=self._fallback_decomposition_engine
        )
        self.path_optimizer = LLMPathOptimizer(
            llm_service=self.llm_service,
            fallback_optimizer=self._fallback_path_optimizer
        )
        self.execution_advisor = LLMExecutionAdvisor(
            llm_service=self.llm_service
        )
        self.feedback_engine = LLMFeedbackEngine(
            llm_service=self.llm_service
        )

        # 存储澄清会话状态
        self._clarification_sessions: Dict[str, Dict] = {}

    # ==========================================================================
    # 新增方法：交互式澄清
    # ==========================================================================

    def start_clarification(self, idea_id: str) -> Dict:
        """
        开始交互式澄清流程

        Args:
            idea_id: 想法ID

        Returns:
            Dict: {
                "type": "question",
                "phase": "goal",
                "message": "第一个问题...",
                "progress": 0.0
            }
        """
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        idea.update_status(IdeaStatus.CLARIFYING)

        # 初始化澄清会话
        result = self.clarification_engine.start_clarification(idea)
        self._clarification_sessions[idea_id] = {
            "idea": idea,
            "started_at": datetime.now()
        }

        return result

    def continue_clarification(self, idea_id: str, user_input: str) -> Dict:
        """
        继续澄清对话

        Args:
            idea_id: 想法ID
            user_input: 用户的回答

        Returns:
            Dict: {
                "type": "question" | "summary" | "complete",
                "phase": "...",
                "message": "...",
                "progress": 0.0-1.0,
                "specification": Specification (当type为complete时)
            }
        """
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        if idea_id not in self._clarification_sessions:
            raise ValueError(f"No active clarification session for idea {idea_id}")

        result = self.clarification_engine.process_user_input(user_input)

        # 如果澄清完成，更新想法状态
        if result.get("type") == "complete" and result.get("specification"):
            spec = result["specification"]
            idea.specification = spec
            idea.update_status(IdeaStatus.CLARIFIED)

            # 评估可行性
            feasibility, confidence, factors = self.feasibility_assessor.assess(idea)
            idea.feasibility_score = feasibility
            idea.confidence = confidence

            result["feasibility"] = {
                "score": feasibility,
                "confidence": confidence,
                "factors": factors
            }

            # 清理会话
            del self._clarification_sessions[idea_id]

        return result

    def abort_clarification(self, idea_id: str) -> bool:
        """
        中止澄清会话

        Args:
            idea_id: 想法ID

        Returns:
            bool: 是否成功中止
        """
        idea = self.ideas.get(idea_id)
        if idea and idea_id in self._clarification_sessions:
            idea.update_status(IdeaStatus.VALIDATED)  # 回退到验证完成状态
            self.clarification_engine.reset()
            del self._clarification_sessions[idea_id]
            return True
        return False

    # ==========================================================================
    # 新增方法：执行建议
    # ==========================================================================

    def get_execution_advice(self, idea_id: str) -> Dict:
        """
        获取当前执行建议

        Args:
            idea_id: 想法ID

        Returns:
            Dict: {
                "alerts": [...],
                "recommendations": [...],
                "next_focus": "...",
                "confidence": 0.0-1.0
            }
        """
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        if not idea.execution_path:
            return {
                "error": "想法尚未分解规划",
                "suggestion": "请先调用 decompose_and_plan() 方法"
            }

        # 获取当前任务
        current_task = None
        if idea.current_task_id:
            current_task = idea.execution_path.get_task(idea.current_task_id)
        else:
            # 找第一个pending或in_progress的任务
            for task in idea.execution_path.tasks:
                if task.status in ["pending", "in_progress"]:
                    current_task = task
                    break

        if not current_task:
            return {
                "message": "所有任务已完成",
                "alerts": [],
                "recommendations": ["考虑进行回顾总结"],
                "next_focus": "收尾与反馈"
            }

        return self.execution_advisor.get_advice(idea, current_task)

    def handle_blocker(self, idea_id: str, task_id: str, blocker: str) -> Dict:
        """
        处理任务阻塞

        Args:
            idea_id: 想法ID
            task_id: 被阻塞的任务ID
            blocker: 阻塞原因描述

        Returns:
            Dict: {
                "solutions": [...],
                "alternative_paths": [...],
                "escalation_needed": bool
            }
        """
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        if not idea.execution_path:
            raise ValueError(f"Idea {idea_id} has no execution path")

        task = idea.execution_path.get_task(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        return self.execution_advisor.handle_blocker(task, blocker)

    # ==========================================================================
    # 新增方法：智能反馈
    # ==========================================================================

    def complete_idea(self, idea_id: str, success: bool) -> Dict:
        """
        完成想法并提取经验

        Args:
            idea_id: 想法ID
            success: 是否成功

        Returns:
            Dict: {
                "lessons": [...],
                "estimation_bias": {...},
                "success_patterns": [...],
                "failure_patterns": [...],
                "recommendations": [...]
            }
        """
        idea = self.ideas.get(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        # 更新状态
        if success:
            idea.update_status(IdeaStatus.COMPLETED)
        else:
            idea.update_status(IdeaStatus.FAILED)

        # 提取经验
        lessons = self.feedback_engine.extract_lessons(idea, success)

        # 存储关键经验到想法
        if lessons.get("lessons"):
            idea.lessons_learned.extend(lessons["lessons"])

        return lessons

    # ==========================================================================
    # 重写方法：增强的分解与规划
    # ==========================================================================

    def decompose_and_plan(self, idea_id: str) -> ExecutionPath:
        """
        Phase 3-4: 智能分解与风险增强规划

        继承父类方法但使用LLM引擎
        """
        idea = self.ideas.get(idea_id)
        if not idea or not idea.specification:
            raise ValueError(f"Idea {idea_id} not found or not clarified")

        idea.update_status(IdeaStatus.DECOMPOSING)

        # 使用LLM分解（已替换为LLMDecompositionEngine）
        tasks = self.decomposition_engine.decompose(idea.specification)

        idea.update_status(IdeaStatus.PLANNING)

        # 使用LLM风险增强路径优化（已替换为LLMPathOptimizer）
        execution_path = self.path_optimizer.optimize(tasks)
        idea.execution_path = execution_path

        idea.update_status(IdeaStatus.PLANNED)
        return execution_path

    # ==========================================================================
    # 实用方法
    # ==========================================================================

    def get_llm_stats(self) -> Dict:
        """
        获取LLM使用统计

        Returns:
            Dict: {
                "total_calls": int,
                "cache_hits": int,
                "total_tokens": int,
                "provider": str
            }
        """
        # 从缓存服务获取统计（如果启用了缓存）
        try:
            from llm_service import CachedLLMService
            if isinstance(self.llm_service, CachedLLMService):
                return {
                    "cache_enabled": True,
                    "cache_size": len(self.llm_service._cache),
                    "provider": self.llm_service._service.__class__.__name__
                }
        except Exception:
            pass

        return {
            "cache_enabled": False,
            "provider": self.llm_service.__class__.__name__
        }

    def export_idea(self, idea_id: str) -> Dict:
        """
        导出想法为字典（扩展版）
        """
        # 调用父类方法获取基础数据
        data = super().export_idea(idea_id)

        if not data:
            return data

        idea = self.ideas.get(idea_id)
        if idea:
            # 添加LLM增强信息
            data["llm_enhanced"] = True
            data["lessons_learned"] = idea.lessons_learned

            # 添加执行日志摘要
            if idea.execution_log:
                data["execution_summary"] = {
                    "total_events": len(idea.execution_log),
                    "last_event": idea.execution_log[-1] if idea.execution_log else None
                }

        return data
