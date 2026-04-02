# 想法导航系统 (Idea-to-Reality Navigator)
# 完整项目档案 v2.0

> **项目代号**: IRNS (Idea-to-Reality Navigation System)
> **哲学基础**: 维特根斯坦《逻辑哲学论》形式化重构
> **核心理念**: 想法是方程 f(x)=T，现实是解 x=a，导航是求解过程

---

## 目录

1. [项目概述](#1-项目概述)
2. [系统架构](#2-系统架构)
3. [已完成模块](#3-已完成模块)
4. [待开发功能](#4-待开发功能)
5. [数据结构定义](#5-数据结构定义)
6. [API设计规范](#6-api设计规范)
7. [开发路线图](#7-开发路线图)
8. [技术栈](#8-技术栈)

---

## 1. 项目概述

### 1.1 愿景

将任何"想法"通过严格的形式化验证、智能评估、路径规划、执行追踪，最终转化为"现实"。

### 1.2 核心流程

```
想法 ──▶ 验证 ──▶ 澄清 ──▶ 分解 ──▶ 路径 ──▶ 执行 ──▶ 反馈 ──▶ 现实
  │        │        │        │        │        │        │
  │        │        │        │        │        │        │
  ▼        ▼        ▼        ▼        ▼        ▼        ▼
f(x)=T  类型检查  精确规格  任务树   最优序列  状态机   学习器   x=a
```

### 1.3 理论基础

```
维特根斯坦形式化:
├── 对象 (Gegenstand)    := 值域 V 中的元素
├── 事态 (Sachverhalt)   := n元函项 f: V^n → {T,F}
├── 事实 (Tatsache)      := 饱和且值为T的实例
├── 世界 (Welt)          := 所有事实的集合
├── 命题 (Satz)          := 事态的逻辑图像
└── 哲学                  := 类型检查器（不生产命题，验证命题）

系统映射:
├── 想法 = 待解方程
├── 目标 = 期望状态 f(x) = T
├── 现实 = 方程的解 x = a
├── 验证 = 类型检查
├── 规划 = 求解路径
└── 执行 = 求解过程
```

---

## 2. 系统架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         想法导航系统 (IRNS v2.0)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         用户界面层 (UI Layer)                        │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │ 输入面板 │ │ 验证面板 │ │ 规划面板 │ │ 执行面板 │ │ 反馈面板 │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  │  ┌──────────────────────────────────────────────────────────────┐  │   │
│  │  │                    可视化仪表盘 (Dashboard)                   │  │   │
│  │  │  仪表盘 | 甘特图 | 风险矩阵 | 分布图 | 进度追踪 | 对比分析   │  │   │
│  │  └──────────────────────────────────────────────────────────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         核心引擎层 (Core Engine)                     │   │
│  │                                                                     │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐           │   │
│  │  │  验证引擎     │  │  评估引擎     │  │  规划引擎     │           │   │
│  │  │  Validator    │  │  Assessor     │  │  Planner      │           │   │
│  │  │               │  │               │  │               │           │   │
│  │  │ - 类型检查    │  │ - 贝叶斯评估  │  │ - 任务分解    │           │   │
│  │  │ - 完整性检查  │  │ - 蒙特卡洛    │  │ - 拓扑排序    │           │   │
│  │  │ - 可解性检查  │  │ - 因子分析    │  │ - 关键路径    │           │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘           │   │
│  │                                                                     │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐           │   │
│  │  │  执行引擎     │  │  反馈引擎     │  │  建议引擎     │           │   │
│  │  │  Executor     │  │  Feedback     │  │  Advisor      │           │   │
│  │  │               │  │               │  │               │           │   │
│  │  │ - 状态机      │  │ - 差异分析    │  │ - 纠正建议    │           │   │
│  │  │ - 进度追踪    │  │ - 模型更新    │  │ - 风险预警    │           │   │
│  │  │ - 阻塞检测    │  │ - 学习提取    │  │ - 优化推荐    │           │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘           │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         智能层 (Intelligence Layer)                  │   │
│  │                                                                     │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐           │   │
│  │  │  大数据对比   │  │  预测模型     │  │  知识图谱     │           │   │
│  │  │  Comparator   │  │  Predictor    │  │  KnowledgeGraph│          │   │
│  │  │               │  │               │  │               │           │   │
│  │  │ - 历史项目库  │  │ - 成功预测    │  │ - 领域知识    │           │   │
│  │  │ - 相似度匹配  │  │ - 时间预测    │  │ - 最佳实践    │           │   │
│  │  │ - 基准对比    │  │ - 风险预测    │  │ - 失败模式    │           │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘           │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                      │                                      │
│                                      ▼                                      │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         数据层 (Data Layer)                          │   │
│  │                                                                     │   │
│  │  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐           │   │
│  │  │  项目数据库   │  │  历史数据库   │  │  知识库       │           │   │
│  │  │  ProjectDB    │  │  HistoryDB    │  │  KnowledgeBase│           │   │
│  │  └───────────────┘  └───────────────┘  └───────────────┘           │   │
│  │                                                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 模块依赖图

```
                    ┌──────────────┐
                    │   用户输入   │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   验证引擎   │
                    └──────┬───────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
        ┌──────────┐ ┌──────────┐ ┌──────────┐
        │ 评估引擎 │ │ 大数据   │ │ 知识图谱 │
        │          │ │ 对比引擎 │ │          │
        └────┬─────┘ └────┬─────┘ └────┬─────┘
             │            │            │
             └────────────┼────────────┘
                          ▼
                    ┌──────────────┐
                    │   规划引擎   │
                    └──────┬───────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   执行引擎   │◀────────┐
                    └──────┬───────┘         │
                           │                 │
              ┌────────────┼────────────┐    │
              ▼            ▼            ▼    │
        ┌──────────┐ ┌──────────┐ ┌─────────┴┐
        │ 进度追踪 │ │ 反馈引擎 │ │ 建议引擎 │
        └──────────┘ └──────────┘ └──────────┘
```

---

## 3. 已完成模块

### 3.1 核心引擎 (core/navigator.py)

```python
# 已实现的类
class ValidationEngine:
    """验证引擎 - 6项类型检查"""
    def validate(idea: Idea) -> ValidationReport
    def _check_structure(text) -> ValidationCheck      # 结构检查
    def _check_types(text) -> ValidationCheck          # 类型检查
    def _check_completeness(text) -> ValidationCheck   # 完整性检查
    def _check_solvability(text) -> ValidationCheck    # 可解性检查
    def _check_information(text) -> ValidationCheck    # 信息量检查
    def _check_consistency(text) -> ValidationCheck    # 自洽性检查

class FeasibilityAssessor:
    """可行性评估器 - 贝叶斯模型"""
    def assess(idea: Idea) -> Tuple[float, float, Dict]
    
class DecompositionEngine:
    """任务分解器"""
    def decompose(spec: Specification) -> List[Task]

class PathOptimizer:
    """路径优化器 - 图论方法"""
    def optimize(tasks: List[Task]) -> ExecutionPath
    def _topological_sort(tasks) -> List[Task]
    def _find_critical_path(tasks) -> List[str]

class ExecutionTracker:
    """执行追踪器 - 状态机"""
    def start_task(task_id: str) -> bool
    def update_progress(task_id: str, progress: float) -> bool
    def complete_task(task_id: str, actual_hours: float) -> bool
    def get_status() -> Dict

class IdeaNavigator:
    """统一入口"""
    def create_idea(raw_text: str) -> Idea
    def validate(idea_id: str) -> ValidationReport
    def clarify(idea_id: str, specification: Specification) -> float
    def decompose_and_plan(idea_id: str) -> ExecutionPath
    def get_tracker(idea_id: str) -> ExecutionTracker
```

### 3.2 智能增强模块 (core/ml_engine.py)

```python
# 已实现的类
class BayesianFeasibilityModel:
    """贝叶斯可行性模型"""
    def compute_features(idea_data: Dict) -> Dict[str, float]
    def compute_posterior(features: Dict) -> Tuple[float, float, Dict]
    def update_from_outcome(features: Dict, success: bool)

class MonteCarloProgressSimulator:
    """蒙特卡洛模拟器"""
    def simulate(tasks: List[Dict], n: int) -> Dict
    def generate_confidence_cone(tasks: List[Dict]) -> Dict

class RiskPredictor:
    """风险预测模型"""
    def predict_task_risk(task: Dict) -> Dict
    def predict_project_risk(tasks: List[Dict]) -> Dict

class HistoricalLearner:
    """历史学习器"""
    def add_project(project: Dict)
    def adjust_estimate(raw_estimate: float) -> Dict
    def get_similar_projects(new_project: Dict, n: int) -> List[Dict]

class VisualizationDataGenerator:
    """可视化数据生成器"""
    def generate_gantt_data(tasks: List[Dict]) -> List[Dict]
    def generate_risk_heatmap(tasks: List[Dict]) -> Dict
    def generate_progress_chart(execution_log: List[Dict]) -> Dict
```

### 3.3 前端组件 (ui/)

```javascript
// 已实现的组件
- IdeaNavigatorSystem.jsx      // 完整交互应用
- IdeaNavigatorDashboard.jsx   // 仪表盘组件
- IdeaNavigatorApp.jsx         // 简化版应用

// 已实现的可视化组件
- GaugeChart                   // 圆环仪表盘
- MiniBar                      // 迷你柱状图
- DistributionChart            // 分布直方图
- GanttChart                   // 甘特图
- RiskMatrix                   // 风险矩阵
- StepIndicator                // 步骤指示器
```

---

## 4. 待开发功能

### 4.1 大数据对比功能 (Comparator)

**目标**: 将当前想法/项目与历史数据库中的相似项目进行对比，提供基准参考。

```python
class BigDataComparator:
    """
    大数据对比引擎
    
    功能:
    1. 相似项目匹配 - 基于多维特征向量的相似度计算
    2. 基准对比 - 与行业/领域基准数据对比
    3. 成功/失败模式识别 - 从历史数据中提取模式
    4. 统计分析 - 提供统计置信区间
    """
    
    def __init__(self, database: ProjectDatabase):
        self.db = database
        self.feature_extractor = FeatureExtractor()
        self.similarity_model = SimilarityModel()
    
    def find_similar_projects(self, idea: Idea, n: int = 10) -> List[SimilarProject]:
        """
        找到相似的历史项目
        
        算法:
        1. 提取当前想法的特征向量
        2. 在向量空间中进行KNN搜索
        3. 返回最相似的n个项目及相似度分数
        
        特征维度:
        - 领域/行业 (one-hot)
        - 规模 (预算、时长、团队)
        - 复杂度 (任务数、依赖深度)
        - 风险特征
        - 目标类型
        """
        pass
    
    def compare_with_benchmark(self, idea: Idea, domain: str) -> BenchmarkReport:
        """
        与领域基准对比
        
        返回:
        - 成功率对比 (当前预测 vs 领域平均)
        - 时间对比 (预估时长 vs 领域平均)
        - 资源对比 (预算 vs 领域平均)
        - 风险对比 (风险分布 vs 领域平均)
        """
        pass
    
    def identify_patterns(self, idea: Idea) -> PatternAnalysis:
        """
        识别成功/失败模式
        
        返回:
        - 匹配的成功模式
        - 匹配的失败模式
        - 建议的规避措施
        """
        pass
    
    def get_statistics(self, idea: Idea) -> StatisticalAnalysis:
        """
        统计分析
        
        返回:
        - 成功概率置信区间
        - 时长分布
        - 关键风险因素排名
        """
        pass


class FeatureExtractor:
    """特征提取器"""
    
    def extract(self, idea: Idea) -> np.ndarray:
        """
        提取想法的特征向量
        
        特征组成:
        1. 文本特征 (TF-IDF / Embedding)
        2. 结构特征 (任务数、依赖关系)
        3. 数值特征 (预算、时长)
        4. 类别特征 (领域、类型)
        """
        pass


class SimilarityModel:
    """相似度模型"""
    
    def compute_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        计算相似度
        
        方法:
        - 余弦相似度
        - 欧氏距离
        - 加权组合
        """
        pass
    
    def build_index(self, projects: List[Project]):
        """构建向量索引 (使用FAISS或Annoy)"""
        pass
```

**数据库设计**:

```sql
-- 历史项目表
CREATE TABLE projects (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    domain TEXT,
    description TEXT,
    
    -- 规格
    goal_state TEXT,
    criteria JSONB,
    constraints JSONB,
    assumptions JSONB,
    
    -- 执行数据
    estimated_hours FLOAT,
    actual_hours FLOAT,
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    
    -- 结果
    success BOOLEAN,
    success_score FLOAT,  -- 0-1
    
    -- 特征向量
    feature_vector VECTOR(256),
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 任务执行记录表
CREATE TABLE task_records (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id),
    task_name TEXT,
    estimated_hours FLOAT,
    actual_hours FLOAT,
    risk_level FLOAT,
    status TEXT,
    delay_hours FLOAT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 领域基准表
CREATE TABLE domain_benchmarks (
    domain TEXT PRIMARY KEY,
    avg_success_rate FLOAT,
    avg_duration_hours FLOAT,
    avg_budget FLOAT,
    risk_distribution JSONB,
    sample_size INT,
    updated_at TIMESTAMP DEFAULT NOW()
);
```

**UI组件**:

```javascript
// ComparisonPanel.jsx
function ComparisonPanel({ idea, similarProjects, benchmark }) {
  return (
    <div>
      {/* 相似项目卡片列表 */}
      <SimilarProjectList projects={similarProjects} />
      
      {/* 基准对比雷达图 */}
      <BenchmarkRadarChart idea={idea} benchmark={benchmark} />
      
      {/* 成功/失败模式匹配 */}
      <PatternMatchDisplay patterns={patterns} />
      
      {/* 统计分析图表 */}
      <StatisticalCharts statistics={statistics} />
    </div>
  );
}
```

---

### 4.2 现实反馈功能 (Feedback Engine)

**目标**: 收集执行过程中的实际数据，与预期对比，更新模型。

```python
class FeedbackEngine:
    """
    现实反馈引擎
    
    功能:
    1. 数据收集 - 收集执行过程中的实际数据
    2. 差异分析 - 预期vs实际的偏差分析
    3. 模型更新 - 基于反馈更新预测模型
    4. 学习提取 - 从结果中提取可复用的经验
    """
    
    def __init__(self, bayesian_model: BayesianFeasibilityModel,
                 learner: HistoricalLearner):
        self.model = bayesian_model
        self.learner = learner
    
    def record_actual(self, idea_id: str, task_id: str, data: ActualData):
        """
        记录实际执行数据
        
        ActualData:
        - actual_hours: 实际耗时
        - actual_cost: 实际成本
        - quality_score: 质量评分
        - blockers: 遇到的阻塞
        - notes: 备注
        """
        pass
    
    def analyze_deviation(self, idea_id: str) -> DeviationReport:
        """
        分析偏差
        
        返回:
        - 时间偏差: (actual - estimated) / estimated
        - 成本偏差
        - 进度偏差
        - 风险实现情况
        - 偏差原因分析 (基于模式匹配)
        """
        pass
    
    def update_models(self, idea_id: str, final_result: bool):
        """
        更新预测模型
        
        1. 更新贝叶斯先验
        2. 更新特征权重
        3. 更新估计偏差校正
        4. 添加到历史数据库
        """
        pass
    
    def extract_lessons(self, idea_id: str) -> List[Lesson]:
        """
        提取经验教训
        
        返回:
        - 成功因素
        - 失败因素
        - 可复用的模式
        - 应避免的模式
        """
        pass


@dataclass
class ActualData:
    task_id: str
    actual_hours: float
    actual_cost: Optional[float]
    quality_score: Optional[float]
    blockers: List[str]
    notes: str
    recorded_at: datetime


@dataclass
class DeviationReport:
    time_deviation: float        # 正值表示超时
    cost_deviation: float
    schedule_deviation: float    # 进度偏差
    risks_realized: List[str]    # 已发生的风险
    deviation_causes: List[str]  # 偏差原因
    severity: str                # low/medium/high/critical
```

**UI组件**:

```javascript
// FeedbackPanel.jsx
function FeedbackPanel({ idea, tasks }) {
  return (
    <div>
      {/* 实际数据输入表单 */}
      <ActualDataForm onSubmit={handleSubmit} />
      
      {/* 预期vs实际对比图 */}
      <ExpectedVsActualChart data={comparisonData} />
      
      {/* 偏差仪表盘 */}
      <DeviationDashboard deviations={deviations} />
      
      {/* 经验教训展示 */}
      <LessonsDisplay lessons={lessons} />
    </div>
  );
}

// ExpectedVsActualChart - 对比可视化
function ExpectedVsActualChart({ data }) {
  // 双柱状图: 预期 vs 实际
  // 折线图: 累计偏差趋势
  // 热力图: 各任务偏差程度
}
```

---

### 4.3 及时纠正和建议功能 (Advisor Engine)

**目标**: 实时监控执行状态，发现问题时提供纠正建议。

```python
class AdvisorEngine:
    """
    建议引擎
    
    功能:
    1. 实时监控 - 监控执行状态，检测异常
    2. 风险预警 - 提前预警可能的风险
    3. 纠正建议 - 针对问题提供具体建议
    4. 优化推荐 - 推荐更优的执行路径
    """
    
    def __init__(self, knowledge_base: KnowledgeBase,
                 predictor: RiskPredictor):
        self.kb = knowledge_base
        self.predictor = predictor
        self.alert_thresholds = {
            'time_deviation': 0.2,      # 20%超时预警
            'cost_deviation': 0.15,
            'risk_level': 0.6,
            'progress_delay': 0.15
        }
    
    def monitor(self, idea_id: str) -> List[Alert]:
        """
        实时监控
        
        检测项:
        - 进度是否落后
        - 时间是否超支
        - 风险是否升级
        - 依赖是否阻塞
        - 资源是否不足
        
        返回活跃的警报列表
        """
        pass
    
    def generate_alerts(self, idea_id: str) -> List[Alert]:
        """
        生成预警
        
        预警类型:
        - WARNING: 轻微偏差，需关注
        - CAUTION: 中度偏差，需调整
        - CRITICAL: 严重偏差，需立即行动
        """
        pass
    
    def suggest_correction(self, alert: Alert) -> List[Suggestion]:
        """
        生成纠正建议
        
        建议类型:
        - REPLAN: 重新规划
        - ADJUST: 调整估计
        - ADD_RESOURCE: 增加资源
        - REDUCE_SCOPE: 缩减范围
        - PARALLELIZE: 并行化
        - ESCALATE: 上报
        """
        pass
    
    def recommend_optimization(self, idea_id: str) -> List[Optimization]:
        """
        推荐优化
        
        优化方向:
        - 缩短关键路径
        - 降低风险暴露
        - 提高资源利用率
        - 改善任务分配
        """
        pass


@dataclass
class Alert:
    id: str
    type: str                    # warning/caution/critical
    category: str                # time/cost/risk/progress/resource
    message: str
    details: Dict
    suggested_actions: List[str]
    created_at: datetime


@dataclass 
class Suggestion:
    type: str
    title: str
    description: str
    impact: str                  # 预期影响
    effort: str                  # 实施难度
    priority: int                # 优先级 1-5
    steps: List[str]             # 具体步骤


class KnowledgeBase:
    """
    知识库 - 存储最佳实践和失败模式
    """
    
    def __init__(self):
        self.best_practices = []
        self.failure_patterns = []
        self.correction_templates = {}
    
    def match_pattern(self, situation: Dict) -> List[Pattern]:
        """匹配当前情况与已知模式"""
        pass
    
    def get_best_practice(self, context: Dict) -> List[Practice]:
        """获取相关的最佳实践"""
        pass
    
    def get_correction_template(self, alert_type: str) -> CorrectionTemplate:
        """获取纠正建议模板"""
        pass
```

**UI组件**:

```javascript
// AdvisorPanel.jsx
function AdvisorPanel({ idea, alerts, suggestions }) {
  return (
    <div>
      {/* 实时警报栏 */}
      <AlertBar alerts={alerts} />
      
      {/* 建议卡片列表 */}
      <SuggestionCards suggestions={suggestions} />
      
      {/* 优化推荐 */}
      <OptimizationRecommendations optimizations={optimizations} />
      
      {/* AI助手对话 */}
      <AIAssistantChat onQuery={handleQuery} />
    </div>
  );
}

// AlertBar - 警报通知栏
function AlertBar({ alerts }) {
  // 按优先级排序
  // 支持展开/折叠
  // 支持一键处理
}

// SuggestionCards - 建议卡片
function SuggestionCards({ suggestions }) {
  // 显示建议标题、描述
  // 显示影响和难度
  // 提供"应用建议"按钮
}
```

---

### 4.4 进度追踪和模拟功能 (Progress Tracker & Simulator)

**目标**: 实时追踪进度，提供多场景模拟预测。

```python
class AdvancedProgressTracker:
    """
    高级进度追踪器
    
    功能:
    1. 实时追踪 - 多维度进度追踪
    2. 挣值分析 (EVM) - 项目管理经典方法
    3. 燃尽图 - 敏捷管理可视化
    4. 预测完成时间 - 基于当前速度预测
    """
    
    def __init__(self, idea: Idea):
        self.idea = idea
        self.snapshots = []
    
    def track(self) -> ProgressSnapshot:
        """
        获取当前进度快照
        
        返回:
        - 整体完成百分比
        - 各任务进度
        - 时间消耗
        - 资源消耗
        """
        pass
    
    def earned_value_analysis(self) -> EVMMetrics:
        """
        挣值分析
        
        返回:
        - PV (Planned Value): 计划价值
        - EV (Earned Value): 挣值
        - AC (Actual Cost): 实际成本
        - SV (Schedule Variance): 进度偏差 = EV - PV
        - CV (Cost Variance): 成本偏差 = EV - AC
        - SPI (Schedule Performance Index): 进度绩效指数 = EV/PV
        - CPI (Cost Performance Index): 成本绩效指数 = EV/AC
        - EAC (Estimate at Completion): 完工估算
        - ETC (Estimate to Complete): 完工尚需
        """
        pass
    
    def generate_burndown(self) -> BurndownData:
        """
        生成燃尽图数据
        
        返回:
        - 理想燃尽线
        - 实际燃尽线
        - 预测燃尽线
        """
        pass
    
    def predict_completion(self) -> CompletionPrediction:
        """
        预测完成时间
        
        方法:
        - 基于当前速度线性外推
        - 基于历史模式加权
        - 蒙特卡洛模拟
        
        返回:
        - 最可能完成日期
        - 90%置信区间
        - 风险因素
        """
        pass


@dataclass
class EVMMetrics:
    planned_value: float
    earned_value: float
    actual_cost: float
    schedule_variance: float
    cost_variance: float
    spi: float  # Schedule Performance Index
    cpi: float  # Cost Performance Index
    eac: float  # Estimate at Completion
    etc: float  # Estimate to Complete
    interpretation: str  # 解读


class ScenarioSimulator:
    """
    场景模拟器
    
    功能:
    1. What-If 分析 - 假设不同条件下的结果
    2. 敏感性分析 - 哪些因素影响最大
    3. 蒙特卡洛模拟 - 随机模拟多种可能
    4. 情景规划 - 乐观/基准/悲观场景
    """
    
    def __init__(self, idea: Idea, mc_simulator: MonteCarloProgressSimulator):
        self.idea = idea
        self.mc = mc_simulator
    
    def what_if(self, changes: Dict) -> SimulationResult:
        """
        What-If 分析
        
        changes 示例:
        {
            'tasks.C1.estimated': 120,  # 增加20%时间
            'tasks.D1.risk': 0.6,       # 风险升级
            'add_resource': True         # 增加资源
        }
        
        返回:
        - 修改后的预测结果
        - 与原计划的对比
        """
        pass
    
    def sensitivity_analysis(self) -> SensitivityReport:
        """
        敏感性分析
        
        返回:
        - 各因素对成功概率的影响
        - 各因素对时间的影响
        - 龙卷风图数据
        """
        pass
    
    def scenario_planning(self) -> ScenarioComparison:
        """
        情景规划
        
        返回:
        - 乐观场景 (P10): 一切顺利
        - 基准场景 (P50): 正常情况
        - 悲观场景 (P90): 遇到困难
        
        每个场景包含:
        - 假设条件
        - 预测结果
        - 关键行动
        """
        pass
    
    def monte_carlo_simulation(self, n: int = 1000, 
                               with_correlation: bool = True) -> MCResult:
        """
        高级蒙特卡洛模拟
        
        增强:
        - 考虑任务间相关性
        - 考虑风险事件
        - 考虑学习曲线效应
        
        返回:
        - 完成时间分布
        - 成功概率分布
        - 置信区间
        - 关键风险因素
        """
        pass
```

**UI组件**:

```javascript
// ProgressTrackerPanel.jsx
function ProgressTrackerPanel({ idea, tracker }) {
  return (
    <div>
      {/* 整体进度仪表盘 */}
      <OverallProgressDashboard progress={tracker.getProgress()} />
      
      {/* 挣值分析图表 */}
      <EVMCharts metrics={tracker.getEVMMetrics()} />
      
      {/* 燃尽图 */}
      <BurndownChart data={tracker.getBurndownData()} />
      
      {/* 完成时间预测 */}
      <CompletionForecast prediction={tracker.getPrediction()} />
    </div>
  );
}

// SimulatorPanel.jsx
function SimulatorPanel({ idea, simulator }) {
  const [scenario, setScenario] = useState('baseline');
  
  return (
    <div>
      {/* What-If 控制面板 */}
      <WhatIfControls onSimulate={handleSimulate} />
      
      {/* 敏感性分析龙卷风图 */}
      <TornadoChart data={sensitivityData} />
      
      {/* 场景对比 */}
      <ScenarioComparison scenarios={scenarios} />
      
      {/* 蒙特卡洛分布图 */}
      <MonteCarloDistribution results={mcResults} />
    </div>
  );
}

// BurndownChart - 燃尽图
function BurndownChart({ data }) {
  // 显示:
  // - 理想燃尽线 (灰色虚线)
  // - 实际燃尽线 (蓝色实线)
  // - 预测燃尽线 (橙色虚线)
  // - 置信区间 (阴影区域)
}

// TornadoChart - 龙卷风图(敏感性分析)
function TornadoChart({ data }) {
  // 横向柱状图
  // 显示各因素的影响范围
  // 正负影响用不同颜色
}
```

---

## 5. 数据结构定义

### 5.1 核心数据结构

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum
import uuid


class IdeaStatus(Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    VALIDATED = "validated"
    CLARIFYING = "clarifying"
    CLARIFIED = "clarified"
    DECOMPOSING = "decomposing"
    DECOMPOSED = "decomposed"
    PLANNING = "planning"
    PLANNED = "planned"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    DISSOLVED = "dissolved"
    PAUSED = "paused"


class TaskStatus(Enum):
    PENDING = "pending"
    READY = "ready"          # 依赖已满足，可开始
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CAUTION = "caution"
    CRITICAL = "critical"


@dataclass
class Idea:
    """想法主体"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    raw_text: str = ""
    proposition_form: str = ""
    status: IdeaStatus = IdeaStatus.DRAFT
    
    # Phase 1: 验证
    validation_report: Optional['ValidationReport'] = None
    
    # Phase 2: 澄清
    specification: Optional['Specification'] = None
    
    # Phase 3-4: 分解与路径
    execution_path: Optional['ExecutionPath'] = None
    
    # Phase 5: 执行追踪
    current_task_id: Optional[str] = None
    execution_log: List[Dict] = field(default_factory=list)
    
    # Phase 6: 反馈
    feedback_records: List['FeedbackRecord'] = field(default_factory=list)
    lessons_learned: List[str] = field(default_factory=list)
    
    # 智能评估
    feasibility_score: float = 0.5
    confidence: float = 0.5
    similar_projects: List['SimilarProject'] = field(default_factory=list)
    
    # 警报
    active_alerts: List['Alert'] = field(default_factory=list)
    
    # 元数据
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    # 结果
    final_success: Optional[bool] = None
    final_score: Optional[float] = None


@dataclass
class Specification:
    """精确规格"""
    goal_state: str
    success_criteria: List[Dict[str, Any]]
    hard_constraints: List[str]
    soft_constraints: List[str]
    assumptions: List[Dict[str, Any]]
    scope_in: List[str]
    scope_out: List[str]
    deadline: Optional[datetime] = None
    budget: Optional[float] = None
    resources: List[str] = field(default_factory=list)


@dataclass
class Task:
    """任务"""
    id: str
    name: str
    description: str
    phase: str
    
    # 估计
    estimated_hours: float
    estimated_cost: float = 0
    
    # 实际
    actual_hours: float = 0
    actual_cost: float = 0
    
    # 状态
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0
    
    # 依赖
    dependencies: List[str] = field(default_factory=list)
    
    # 风险
    risk_level: float = 0.5
    risk_factors: List[str] = field(default_factory=list)
    
    # 标记
    is_critical: bool = False
    is_milestone: bool = False
    
    # 时间
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    
    # 阻塞
    blockers: List[str] = field(default_factory=list)
    
    # 输入输出
    inputs: List[str] = field(default_factory=list)
    outputs: List[str] = field(default_factory=list)
    criteria: str = ""


@dataclass
class ExecutionPath:
    """执行路径"""
    tasks: List[Task]
    milestones: List['Milestone']
    critical_path: List[str]
    total_duration: float
    total_cost: float
    risks: List[Dict[str, Any]]
    
    # 图结构
    adjacency_list: Dict[str, List[str]] = field(default_factory=dict)
    
    # 时间计算
    earliest_start: Dict[str, float] = field(default_factory=dict)
    earliest_finish: Dict[str, float] = field(default_factory=dict)
    latest_start: Dict[str, float] = field(default_factory=dict)
    latest_finish: Dict[str, float] = field(default_factory=dict)
    slack: Dict[str, float] = field(default_factory=dict)


@dataclass
class Milestone:
    """里程碑"""
    id: str
    name: str
    description: str
    target_date: datetime
    criteria: str
    tasks: List[str]
    status: str = "pending"
    achieved_date: Optional[datetime] = None


@dataclass
class ValidationReport:
    """验证报告"""
    checks: List['ValidationCheck']
    overall_result: str  # pass/warning/fail
    proposition_type: str  # contingent/tautology/contradiction/nonsense/unsolvable
    suggestions: List[str]
    score: float
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ValidationCheck:
    """单项验证检查"""
    name: str
    code: str
    result: str  # pass/warning/fail
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FeedbackRecord:
    """反馈记录"""
    id: str
    task_id: str
    recorded_at: datetime
    
    # 实际数据
    actual_hours: float
    actual_cost: Optional[float]
    quality_score: Optional[float]
    
    # 偏差
    time_deviation: float
    cost_deviation: Optional[float]
    
    # 问题
    blockers_encountered: List[str]
    risks_realized: List[str]
    
    # 备注
    notes: str


@dataclass
class Alert:
    """警报"""
    id: str
    level: AlertLevel
    category: str  # time/cost/risk/progress/resource/dependency
    title: str
    message: str
    details: Dict[str, Any]
    suggested_actions: List[str]
    
    # 状态
    is_active: bool = True
    acknowledged: bool = False
    resolved: bool = False
    
    # 时间
    created_at: datetime = field(default_factory=datetime.now)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None


@dataclass
class SimilarProject:
    """相似项目"""
    project_id: str
    name: str
    similarity_score: float
    domain: str
    
    # 结果
    success: bool
    success_score: float
    
    # 数据
    estimated_hours: float
    actual_hours: float
    time_deviation: float
    
    # 关键因素
    success_factors: List[str]
    failure_factors: List[str]


@dataclass
class Suggestion:
    """建议"""
    id: str
    type: str  # replan/adjust/add_resource/reduce_scope/parallelize/escalate
    priority: int  # 1-5
    title: str
    description: str
    
    # 影响
    expected_impact: str
    implementation_effort: str
    
    # 步骤
    steps: List[str]
    
    # 状态
    applied: bool = False
    applied_at: Optional[datetime] = None


@dataclass
class EVMMetrics:
    """挣值分析指标"""
    # 基础指标
    planned_value: float      # PV
    earned_value: float       # EV
    actual_cost: float        # AC
    
    # 偏差
    schedule_variance: float  # SV = EV - PV
    cost_variance: float      # CV = EV - AC
    
    # 绩效指数
    spi: float               # SPI = EV / PV
    cpi: float               # CPI = EV / AC
    
    # 预测
    eac: float               # Estimate at Completion
    etc: float               # Estimate to Complete
    vac: float               # Variance at Completion
    
    # 百分比完成
    percent_complete: float
    percent_spent: float
    
    # 健康状态
    schedule_health: str     # good/warning/critical
    cost_health: str
    
    # 解读
    interpretation: str


@dataclass
class ScenarioResult:
    """场景模拟结果"""
    scenario_name: str  # optimistic/baseline/pessimistic
    assumptions: Dict[str, Any]
    
    # 预测
    completion_probability: float
    estimated_duration: float
    estimated_cost: float
    
    # 分布
    duration_p10: float
    duration_p50: float
    duration_p90: float
    
    # 关键行动
    key_actions: List[str]
```

### 5.2 数据库Schema

```sql
-- PostgreSQL Schema

-- 想法表
CREATE TABLE ideas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    raw_text TEXT NOT NULL,
    proposition_form TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'draft',
    
    -- 评估
    feasibility_score FLOAT DEFAULT 0.5,
    confidence FLOAT DEFAULT 0.5,
    
    -- 结果
    final_success BOOLEAN,
    final_score FLOAT,
    
    -- 时间
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    completed_at TIMESTAMP,
    
    -- 索引
    feature_vector VECTOR(256)
);

-- 规格表
CREATE TABLE specifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idea_id UUID REFERENCES ideas(id) ON DELETE CASCADE,
    
    goal_state TEXT NOT NULL,
    success_criteria JSONB NOT NULL DEFAULT '[]',
    hard_constraints JSONB DEFAULT '[]',
    soft_constraints JSONB DEFAULT '[]',
    assumptions JSONB DEFAULT '[]',
    scope_in JSONB DEFAULT '[]',
    scope_out JSONB DEFAULT '[]',
    
    deadline TIMESTAMP,
    budget FLOAT,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 任务表
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idea_id UUID REFERENCES ideas(id) ON DELETE CASCADE,
    
    task_id VARCHAR(50) NOT NULL,  -- A1, B1, etc.
    name TEXT NOT NULL,
    description TEXT,
    phase VARCHAR(10),
    
    -- 估计
    estimated_hours FLOAT NOT NULL,
    estimated_cost FLOAT DEFAULT 0,
    
    -- 实际
    actual_hours FLOAT DEFAULT 0,
    actual_cost FLOAT DEFAULT 0,
    
    -- 状态
    status VARCHAR(50) DEFAULT 'pending',
    progress FLOAT DEFAULT 0,
    
    -- 标记
    is_critical BOOLEAN DEFAULT FALSE,
    is_milestone BOOLEAN DEFAULT FALSE,
    
    -- 风险
    risk_level FLOAT DEFAULT 0.5,
    risk_factors JSONB DEFAULT '[]',
    
    -- 依赖
    dependencies JSONB DEFAULT '[]',
    
    -- 时间
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    due_date TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 验证报告表
CREATE TABLE validation_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idea_id UUID REFERENCES ideas(id) ON DELETE CASCADE,
    
    checks JSONB NOT NULL,
    overall_result VARCHAR(20) NOT NULL,
    proposition_type VARCHAR(50) NOT NULL,
    suggestions JSONB DEFAULT '[]',
    score FLOAT,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 反馈记录表
CREATE TABLE feedback_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idea_id UUID REFERENCES ideas(id) ON DELETE CASCADE,
    task_id VARCHAR(50) NOT NULL,
    
    actual_hours FLOAT NOT NULL,
    actual_cost FLOAT,
    quality_score FLOAT,
    
    time_deviation FLOAT,
    cost_deviation FLOAT,
    
    blockers_encountered JSONB DEFAULT '[]',
    risks_realized JSONB DEFAULT '[]',
    notes TEXT,
    
    recorded_at TIMESTAMP DEFAULT NOW()
);

-- 警报表
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idea_id UUID REFERENCES ideas(id) ON DELETE CASCADE,
    
    level VARCHAR(20) NOT NULL,
    category VARCHAR(50) NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    details JSONB DEFAULT '{}',
    suggested_actions JSONB DEFAULT '[]',
    
    is_active BOOLEAN DEFAULT TRUE,
    acknowledged BOOLEAN DEFAULT FALSE,
    resolved BOOLEAN DEFAULT FALSE,
    
    created_at TIMESTAMP DEFAULT NOW(),
    acknowledged_at TIMESTAMP,
    resolved_at TIMESTAMP
);

-- 历史项目表 (用于大数据对比)
CREATE TABLE historical_projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    domain TEXT,
    description TEXT,
    
    -- 规格摘要
    goal_state TEXT,
    criteria_count INT,
    constraints_count INT,
    assumptions_count INT,
    
    -- 执行数据
    estimated_hours FLOAT,
    actual_hours FLOAT,
    time_deviation FLOAT,
    
    estimated_cost FLOAT,
    actual_cost FLOAT,
    cost_deviation FLOAT,
    
    -- 结果
    success BOOLEAN,
    success_score FLOAT,
    
    -- 因素
    success_factors JSONB DEFAULT '[]',
    failure_factors JSONB DEFAULT '[]',
    lessons_learned JSONB DEFAULT '[]',
    
    -- 特征向量
    feature_vector VECTOR(256),
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 领域基准表
CREATE TABLE domain_benchmarks (
    domain VARCHAR(100) PRIMARY KEY,
    
    avg_success_rate FLOAT,
    success_rate_std FLOAT,
    
    avg_duration_hours FLOAT,
    duration_std FLOAT,
    
    avg_time_deviation FLOAT,
    
    risk_distribution JSONB,
    
    sample_size INT,
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 建议模板表
CREATE TABLE suggestion_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alert_category VARCHAR(50) NOT NULL,
    alert_level VARCHAR(20) NOT NULL,
    
    suggestion_type VARCHAR(50) NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    steps JSONB DEFAULT '[]',
    
    expected_impact TEXT,
    implementation_effort TEXT,
    
    created_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_ideas_status ON ideas(status);
CREATE INDEX idx_ideas_created ON ideas(created_at);
CREATE INDEX idx_tasks_idea ON tasks(idea_id);
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_feedback_idea ON feedback_records(idea_id);
CREATE INDEX idx_alerts_idea ON alerts(idea_id);
CREATE INDEX idx_alerts_active ON alerts(is_active);
CREATE INDEX idx_historical_domain ON historical_projects(domain);

-- 向量索引 (需要pgvector扩展)
CREATE INDEX idx_ideas_vector ON ideas USING ivfflat (feature_vector vector_cosine_ops);
CREATE INDEX idx_historical_vector ON historical_projects USING ivfflat (feature_vector vector_cosine_ops);
```

---

## 6. API设计规范

### 6.1 REST API

```yaml
# OpenAPI 3.0 规范

openapi: 3.0.0
info:
  title: Idea Navigator API
  version: 2.0.0
  description: 想法导航系统API

paths:
  # ==================== 想法管理 ====================
  /api/ideas:
    post:
      summary: 创建新想法
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                raw_text:
                  type: string
                  description: 原始想法文本
      responses:
        201:
          description: 创建成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Idea'
    
    get:
      summary: 获取想法列表
      parameters:
        - name: status
          in: query
          schema:
            type: string
        - name: limit
          in: query
          schema:
            type: integer
            default: 20
        - name: offset
          in: query
          schema:
            type: integer
            default: 0
      responses:
        200:
          description: 成功
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Idea'

  /api/ideas/{id}:
    get:
      summary: 获取想法详情
      responses:
        200:
          description: 成功
    
    patch:
      summary: 更新想法
      responses:
        200:
          description: 成功
    
    delete:
      summary: 删除想法
      responses:
        204:
          description: 删除成功

  # ==================== 验证 ====================
  /api/ideas/{id}/validate:
    post:
      summary: 验证想法
      responses:
        200:
          description: 验证结果
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ValidationReport'

  # ==================== 规格 ====================
  /api/ideas/{id}/specification:
    post:
      summary: 设置规格
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/Specification'
      responses:
        200:
          description: 成功

  # ==================== 规划 ====================
  /api/ideas/{id}/plan:
    post:
      summary: 生成执行计划
      responses:
        200:
          description: 执行路径
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ExecutionPath'

  # ==================== 任务 ====================
  /api/ideas/{id}/tasks:
    get:
      summary: 获取任务列表
      responses:
        200:
          description: 成功

  /api/ideas/{id}/tasks/{taskId}:
    patch:
      summary: 更新任务
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                status:
                  type: string
                progress:
                  type: number
                actual_hours:
                  type: number
      responses:
        200:
          description: 成功

  /api/ideas/{id}/tasks/{taskId}/start:
    post:
      summary: 开始任务
      responses:
        200:
          description: 成功

  /api/ideas/{id}/tasks/{taskId}/complete:
    post:
      summary: 完成任务
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                actual_hours:
                  type: number
                quality_score:
                  type: number
                notes:
                  type: string
      responses:
        200:
          description: 成功

  # ==================== 评估 ====================
  /api/ideas/{id}/assess:
    get:
      summary: 获取可行性评估
      responses:
        200:
          description: 评估结果
          content:
            application/json:
              schema:
                type: object
                properties:
                  probability:
                    type: number
                  confidence:
                    type: number
                  factors:
                    type: object

  # ==================== 大数据对比 ====================
  /api/ideas/{id}/compare:
    get:
      summary: 大数据对比分析
      parameters:
        - name: limit
          in: query
          schema:
            type: integer
            default: 10
      responses:
        200:
          description: 对比结果
          content:
            application/json:
              schema:
                type: object
                properties:
                  similar_projects:
                    type: array
                    items:
                      $ref: '#/components/schemas/SimilarProject'
                  benchmark:
                    $ref: '#/components/schemas/Benchmark'
                  patterns:
                    $ref: '#/components/schemas/PatternAnalysis'

  # ==================== 反馈 ====================
  /api/ideas/{id}/feedback:
    post:
      summary: 记录反馈
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/FeedbackRecord'
      responses:
        201:
          description: 创建成功
    
    get:
      summary: 获取反馈记录
      responses:
        200:
          description: 成功

  /api/ideas/{id}/deviation:
    get:
      summary: 获取偏差分析
      responses:
        200:
          description: 偏差报告
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DeviationReport'

  # ==================== 建议 ====================
  /api/ideas/{id}/alerts:
    get:
      summary: 获取警报列表
      parameters:
        - name: active_only
          in: query
          schema:
            type: boolean
            default: true
      responses:
        200:
          description: 成功

  /api/ideas/{id}/alerts/{alertId}/acknowledge:
    post:
      summary: 确认警报
      responses:
        200:
          description: 成功

  /api/ideas/{id}/alerts/{alertId}/resolve:
    post:
      summary: 解决警报
      responses:
        200:
          description: 成功

  /api/ideas/{id}/suggestions:
    get:
      summary: 获取建议
      responses:
        200:
          description: 成功
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Suggestion'

  /api/ideas/{id}/suggestions/{suggestionId}/apply:
    post:
      summary: 应用建议
      responses:
        200:
          description: 成功

  # ==================== 进度追踪 ====================
  /api/ideas/{id}/progress:
    get:
      summary: 获取进度快照
      responses:
        200:
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ProgressSnapshot'

  /api/ideas/{id}/evm:
    get:
      summary: 获取挣值分析
      responses:
        200:
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/EVMMetrics'

  /api/ideas/{id}/burndown:
    get:
      summary: 获取燃尽图数据
      responses:
        200:
          description: 成功

  # ==================== 模拟 ====================
  /api/ideas/{id}/simulate:
    post:
      summary: 运行模拟
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                type:
                  type: string
                  enum: [monte_carlo, what_if, scenario]
                params:
                  type: object
      responses:
        200:
          description: 模拟结果

  /api/ideas/{id}/sensitivity:
    get:
      summary: 敏感性分析
      responses:
        200:
          description: 成功

  /api/ideas/{id}/scenarios:
    get:
      summary: 场景规划
      responses:
        200:
          description: 成功

components:
  schemas:
    Idea:
      type: object
      properties:
        id:
          type: string
        raw_text:
          type: string
        status:
          type: string
        feasibility_score:
          type: number
        confidence:
          type: number
        created_at:
          type: string
          format: date-time
    
    Specification:
      type: object
      properties:
        goal_state:
          type: string
        success_criteria:
          type: array
        hard_constraints:
          type: array
        soft_constraints:
          type: array
        assumptions:
          type: array
        deadline:
          type: string
          format: date-time
        budget:
          type: number
    
    ValidationReport:
      type: object
      properties:
        checks:
          type: array
        overall_result:
          type: string
        proposition_type:
          type: string
        suggestions:
          type: array
        score:
          type: number
    
    ExecutionPath:
      type: object
      properties:
        tasks:
          type: array
        milestones:
          type: array
        critical_path:
          type: array
        total_duration:
          type: number
    
    SimilarProject:
      type: object
      properties:
        project_id:
          type: string
        name:
          type: string
        similarity_score:
          type: number
        success:
          type: boolean
    
    FeedbackRecord:
      type: object
      properties:
        task_id:
          type: string
        actual_hours:
          type: number
        notes:
          type: string
    
    Suggestion:
      type: object
      properties:
        type:
          type: string
        title:
          type: string
        description:
          type: string
        priority:
          type: integer
        steps:
          type: array
    
    EVMMetrics:
      type: object
      properties:
        planned_value:
          type: number
        earned_value:
          type: number
        actual_cost:
          type: number
        spi:
          type: number
        cpi:
          type: number
```

---

## 7. 开发路线图

### Phase 1: 基础架构 (已完成)

- [x] 核心数据结构定义
- [x] 验证引擎
- [x] 贝叶斯评估器
- [x] 任务分解器
- [x] 路径优化器
- [x] 蒙特卡洛模拟器
- [x] 基础UI组件

### Phase 2: 大数据对比功能 (待开发)

```
Week 1-2: 数据基础设施
├── 设计数据库Schema
├── 实现特征提取器
├── 实现相似度模型
└── 构建向量索引

Week 3-4: 对比引擎
├── 实现相似项目匹配
├── 实现基准对比
├── 实现模式识别
└── 实现统计分析

Week 5: UI组件
├── 相似项目列表
├── 基准对比雷达图
├── 模式匹配展示
└── 统计分析图表
```

### Phase 3: 反馈功能 (待开发)

```
Week 6-7: 反馈引擎
├── 实际数据记录
├── 偏差分析
├── 模型更新
└── 经验提取

Week 8: UI组件
├── 数据输入表单
├── 预期vs实际对比图
├── 偏差仪表盘
└── 经验教训展示
```

### Phase 4: 建议功能 (待开发)

```
Week 9-10: 建议引擎
├── 实时监控
├── 警报生成
├── 纠正建议
├── 优化推荐
└── 知识库

Week 11: UI组件
├── 警报通知栏
├── 建议卡片
├── AI助手对话
└── 优化推荐展示
```

### Phase 5: 高级进度追踪 (待开发)

```
Week 12-13: 追踪引擎
├── 挣值分析
├── 燃尽图
├── 完成预测
└── 健康评估

Week 14: 模拟器
├── What-If分析
├── 敏感性分析
├── 场景规划
├── 高级蒙特卡洛

Week 15-16: UI组件
├── EVM图表
├── 燃尽图
├── 龙卷风图
├── 场景对比
└── 模拟控制面板
```

### Phase 6: 集成测试 & 优化

```
Week 17-18:
├── 端到端测试
├── 性能优化
├── 用户体验优化
└── 文档完善
```

---

## 8. 技术栈

### 8.1 后端

```yaml
语言: Python 3.11+

框架:
  - FastAPI: REST API
  - SQLAlchemy: ORM
  - Pydantic: 数据验证

数据库:
  - PostgreSQL 15+: 主数据库
  - pgvector: 向量索引
  - Redis: 缓存

机器学习:
  - NumPy: 数值计算
  - SciPy: 科学计算
  - scikit-learn: ML算法
  - PyTorch: 深度学习 (可选)

其他:
  - Celery: 任务队列
  - pytest: 测试
  - Alembic: 数据库迁移
```

### 8.2 前端

```yaml
框架: React 18+

UI库:
  - Tailwind CSS: 样式
  - Lucide React: 图标
  - Recharts: 图表
  - D3.js: 高级可视化

状态管理:
  - Zustand: 状态管理
  - React Query: 数据获取

其他:
  - TypeScript: 类型安全
  - Vite: 构建工具
```

### 8.3 部署

```yaml
容器: Docker + Docker Compose

云服务:
  - AWS / GCP / Azure
  - 或 Vercel (前端) + Railway (后端)

监控:
  - Prometheus: 指标
  - Grafana: 仪表盘
  - Sentry: 错误追踪
```

---

## 附录A: 文件结构

```
idea-navigator/
├── README.md                    # 本文件
├── PROJECT.md                   # 项目档案
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI 入口
│   │   ├── config.py           # 配置
│   │   │
│   │   ├── api/                # API路由
│   │   │   ├── __init__.py
│   │   │   ├── ideas.py
│   │   │   ├── tasks.py
│   │   │   ├── feedback.py
│   │   │   ├── comparison.py
│   │   │   └── simulation.py
│   │   │
│   │   ├── core/               # 核心引擎
│   │   │   ├── __init__.py
│   │   │   ├── validator.py    # 验证引擎
│   │   │   ├── assessor.py     # 评估引擎
│   │   │   ├── planner.py      # 规划引擎
│   │   │   ├── executor.py     # 执行引擎
│   │   │   ├── feedback.py     # 反馈引擎
│   │   │   └── advisor.py      # 建议引擎
│   │   │
│   │   ├── intelligence/       # 智能层
│   │   │   ├── __init__.py
│   │   │   ├── comparator.py   # 大数据对比
│   │   │   ├── predictor.py    # 预测模型
│   │   │   ├── simulator.py    # 模拟器
│   │   │   └── knowledge.py    # 知识库
│   │   │
│   │   ├── models/             # 数据模型
│   │   │   ├── __init__.py
│   │   │   ├── idea.py
│   │   │   ├── task.py
│   │   │   ├── feedback.py
│   │   │   └── alert.py
│   │   │
│   │   ├── db/                 # 数据库
│   │   │   ├── __init__.py
│   │   │   ├── database.py
│   │   │   ├── repositories/
│   │   │   └── migrations/
│   │   │
│   │   └── utils/              # 工具
│   │       ├── __init__.py
│   │       └── helpers.py
│   │
│   ├── tests/                  # 测试
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   │
│   │   ├── components/         # 组件
│   │   │   ├── common/         # 通用组件
│   │   │   ├── validation/     # 验证相关
│   │   │   ├── planning/       # 规划相关
│   │   │   ├── execution/      # 执行相关
│   │   │   ├── feedback/       # 反馈相关
│   │   │   ├── comparison/     # 对比相关
│   │   │   └── simulation/     # 模拟相关
│   │   │
│   │   ├── hooks/              # 自定义Hooks
│   │   ├── services/           # API服务
│   │   ├── stores/             # 状态管理
│   │   ├── types/              # TypeScript类型
│   │   └── utils/              # 工具函数
│   │
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── docs/                       # 文档
│   ├── api.md
│   ├── architecture.md
│   └── user-guide.md
│
├── scripts/                    # 脚本
│   ├── init_db.py
│   ├── seed_data.py
│   └── migrate.py
│
├── docker-compose.yml
└── .env.example
```

---

## 附录B: 快速启动

```bash
# 1. 克隆项目
git clone <repo>
cd idea-navigator

# 2. 环境配置
cp .env.example .env
# 编辑 .env 配置数据库等

# 3. 启动服务
docker-compose up -d

# 4. 初始化数据库
docker-compose exec backend python scripts/init_db.py

# 5. 访问
# 前端: http://localhost:3000
# API: http://localhost:8000/docs
```

---

**想法是方程，现实是解，导航是求解过程。**

*凡不可说的，必须沉默。凡可说的，必须实现。*
