"""
想法导航系统 - 智能增强模块
使用统计和机器学习方法提升导航精度

模块：
1. 贝叶斯可行性评估器
2. 蒙特卡洛进度模拟器
3. 风险预测模型
4. 历史学习器
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import json

# ============================================================================
# 1. 贝叶斯可行性评估器（高级版）
# ============================================================================

class BayesianFeasibilityModel:
    """
    贝叶斯可行性评估模型
    
    模型结构：
    P(成功 | 特征) ∝ P(特征 | 成功) × P(成功)
    
    特征向量：
    - x1: 目标清晰度 (0-1)
    - x2: 资源充足度 (0-1)
    - x3: 时间合理性 (0-1)
    - x4: 能力匹配度 (0-1)
    - x5: 假设可靠性 (0-1)
    - x6: 外部支持度 (0-1)
    """
    
    def __init__(self):
        # 先验参数（Beta分布）
        self.prior_alpha = 2.0  # 先验成功次数
        self.prior_beta = 3.0   # 先验失败次数
        
        # 特征权重（似然比的对数）
        self.feature_weights = {
            'goal_clarity': 1.5,
            'resource_adequacy': 1.2,
            'time_reasonability': 1.0,
            'skill_match': 1.3,
            'assumption_reliability': 0.8,
            'external_support': 0.6
        }
        
        # 历史数据
        self.history = []
    
    def compute_features(self, idea_data: Dict) -> Dict[str, float]:
        """从想法数据提取特征"""
        features = {}
        
        # 目标清晰度
        spec = idea_data.get('specification', {})
        goal = spec.get('goal_state', '')
        criteria = spec.get('success_criteria', [])
        features['goal_clarity'] = min(1.0, (len(goal) / 100 + len(criteria) * 0.2))
        
        # 资源充足度
        budget = spec.get('budget', 0)
        hard_constraints = spec.get('hard_constraints', [])
        features['resource_adequacy'] = max(0.3, 1.0 - len(hard_constraints) * 0.15)
        
        # 时间合理性
        deadline = spec.get('deadline')
        if deadline:
            days = (deadline - datetime.now()).days
            features['time_reasonability'] = min(1.0, days / 180)
        else:
            features['time_reasonability'] = 0.5
        
        # 能力匹配度（需要用户输入或历史推断）
        features['skill_match'] = idea_data.get('skill_match', 0.6)
        
        # 假设可靠性
        assumptions = spec.get('assumptions', [])
        verified = sum(1 for a in assumptions if a.get('verified', False))
        total = max(1, len(assumptions))
        features['assumption_reliability'] = verified / total
        
        # 外部支持度
        features['external_support'] = idea_data.get('external_support', 0.5)
        
        return features
    
    def compute_posterior(self, features: Dict[str, float]) -> Tuple[float, float, Dict]:
        """
        计算后验概率
        
        返回：(后验概率, 置信区间宽度, 详细分解)
        """
        # 计算对数似然比
        log_likelihood_ratio = 0.0
        breakdown = {}
        
        for feature_name, feature_value in features.items():
            weight = self.feature_weights.get(feature_name, 1.0)
            # 特征贡献：高特征值增加成功概率
            contribution = weight * (feature_value - 0.5) * 2
            log_likelihood_ratio += contribution
            breakdown[feature_name] = {
                'value': feature_value,
                'weight': weight,
                'contribution': contribution
            }
        
        # 转换为似然比
        likelihood_ratio = np.exp(log_likelihood_ratio)
        
        # 贝叶斯更新
        prior_odds = self.prior_alpha / self.prior_beta
        posterior_odds = prior_odds * likelihood_ratio
        posterior_prob = posterior_odds / (1 + posterior_odds)
        
        # 计算不确定性（基于有效样本量）
        n_effective = self.prior_alpha + self.prior_beta + len(self.history)
        uncertainty = 1.96 * np.sqrt(posterior_prob * (1 - posterior_prob) / n_effective)
        
        return posterior_prob, uncertainty, breakdown
    
    def update_from_outcome(self, features: Dict[str, float], success: bool):
        """从结果中学习更新模型"""
        self.history.append({
            'features': features,
            'success': success,
            'timestamp': datetime.now().isoformat()
        })
        
        # 更新先验
        if success:
            self.prior_alpha += 1
        else:
            self.prior_beta += 1
        
        # 更新特征权重（简化的在线学习）
        if len(self.history) > 5:
            self._update_weights()
    
    def _update_weights(self):
        """基于历史数据更新特征权重"""
        if len(self.history) < 5:
            return
        
        # 收集数据
        X = []
        y = []
        for record in self.history[-20:]:  # 最近20条
            X.append(list(record['features'].values()))
            y.append(1 if record['success'] else 0)
        
        X = np.array(X)
        y = np.array(y)
        
        # 简单的逻辑回归更新权重
        if len(np.unique(y)) > 1:  # 需要两类数据
            from sklearn.linear_model import LogisticRegression
            model = LogisticRegression()
            model.fit(X, y)
            
            # 更新权重
            feature_names = list(self.history[0]['features'].keys())
            for i, name in enumerate(feature_names):
                self.feature_weights[name] = max(0.1, abs(model.coef_[0][i]))


# ============================================================================
# 2. 蒙特卡洛进度模拟器
# ============================================================================

class MonteCarloProgressSimulator:
    """
    蒙特卡洛模拟器 - 预测项目进度和成功概率
    
    模拟维度：
    1. 任务时长（对数正态分布）
    2. 任务失败概率（伯努利分布）
    3. 依赖延迟传播
    4. 风险事件触发
    """
    
    def __init__(self, n_simulations: int = 1000):
        self.n_simulations = n_simulations
    
    def simulate(self, tasks: List[Dict], risks: List[Dict] = None) -> Dict:
        """
        运行蒙特卡洛模拟
        
        参数：
            tasks: 任务列表，每个任务包含 {id, name, estimated, risk, dependencies}
            risks: 风险列表，每个风险包含 {probability, impact_hours, affected_tasks}
        
        返回：
            模拟结果统计
        """
        results = {
            'completion_times': [],
            'success_count': 0,
            'task_delays': {t['id']: [] for t in tasks},
            'risk_triggers': []
        }
        
        for sim_idx in range(self.n_simulations):
            sim_result = self._run_single_simulation(tasks, risks)
            
            results['completion_times'].append(sim_result['total_time'])
            if sim_result['success']:
                results['success_count'] += 1
            
            for task_id, delay in sim_result['delays'].items():
                results['task_delays'][task_id].append(delay)
            
            results['risk_triggers'].append(sim_result['risks_triggered'])
        
        # 统计汇总
        completion_times = np.array(results['completion_times'])
        
        return {
            'success_rate': results['success_count'] / self.n_simulations,
            'time_statistics': {
                'mean': np.mean(completion_times),
                'std': np.std(completion_times),
                'p10': np.percentile(completion_times, 10),
                'p50': np.percentile(completion_times, 50),
                'p90': np.percentile(completion_times, 90),
                'p95': np.percentile(completion_times, 95)
            },
            'task_delay_stats': {
                task_id: {
                    'mean_delay': np.mean(delays),
                    'max_delay': np.max(delays)
                }
                for task_id, delays in results['task_delays'].items()
            },
            'risk_frequency': self._compute_risk_frequency(results['risk_triggers']),
            'n_simulations': self.n_simulations
        }
    
    def _run_single_simulation(self, tasks: List[Dict], risks: List[Dict]) -> Dict:
        """单次模拟"""
        # 任务完成时间
        task_finish = {}
        task_delays = {}
        success = True
        risks_triggered = []
        
        # 按依赖顺序处理任务
        task_map = {t['id']: t for t in tasks}
        sorted_tasks = self._topological_sort(tasks)
        
        for task in sorted_tasks:
            # 计算开始时间
            start_time = 0
            for dep_id in task.get('dependencies', []):
                if dep_id in task_finish:
                    start_time = max(start_time, task_finish[dep_id])
            
            # 任务时长采样（对数正态分布）
            estimated = task['estimated']
            actual_time = np.random.lognormal(
                mean=np.log(estimated),
                sigma=0.3  # ~30%的变异系数
            )
            
            # 任务失败检查
            risk_level = task.get('risk', 0.3)
            if np.random.random() < risk_level * 0.2:  # 失败概率
                success = False
                actual_time *= 2  # 失败后需要更多时间
            
            task_finish[task['id']] = start_time + actual_time
            task_delays[task['id']] = actual_time - estimated
        
        # 风险事件
        if risks:
            for risk in risks:
                if np.random.random() < risk['probability']:
                    risks_triggered.append(risk.get('name', 'unknown'))
                    # 影响相关任务
                    for task_id in risk.get('affected_tasks', []):
                        if task_id in task_finish:
                            task_finish[task_id] += risk.get('impact_hours', 10)
        
        total_time = max(task_finish.values()) if task_finish else 0
        
        return {
            'total_time': total_time,
            'success': success,
            'delays': task_delays,
            'risks_triggered': risks_triggered
        }
    
    def _topological_sort(self, tasks: List[Dict]) -> List[Dict]:
        """拓扑排序"""
        in_degree = {t['id']: 0 for t in tasks}
        for task in tasks:
            for dep in task.get('dependencies', []):
                if dep in in_degree:
                    in_degree[task['id']] = in_degree.get(task['id'], 0) + 1
        
        queue = [t for t in tasks if in_degree[t['id']] == 0]
        result = []
        
        while queue:
            task = queue.pop(0)
            result.append(task)
            
            for other in tasks:
                if task['id'] in other.get('dependencies', []):
                    in_degree[other['id']] -= 1
                    if in_degree[other['id']] == 0:
                        queue.append(other)
        
        return result
    
    def _compute_risk_frequency(self, triggers: List[List[str]]) -> Dict[str, float]:
        """计算风险触发频率"""
        all_risks = [r for t in triggers for r in t]
        if not all_risks:
            return {}
        
        unique_risks = set(all_risks)
        return {
            risk: all_risks.count(risk) / self.n_simulations
            for risk in unique_risks
        }
    
    def generate_confidence_cone(self, tasks: List[Dict], time_points: int = 10) -> Dict:
        """
        生成进度置信锥 - 可视化用
        
        返回不同时间点的进度分布
        """
        total_estimated = sum(t['estimated'] for t in tasks)
        
        # 运行模拟获取完成时间分布
        sim_result = self.simulate(tasks)
        
        # 生成时间点
        max_time = sim_result['time_statistics']['p95']
        time_grid = np.linspace(0, max_time, time_points)
        
        # 对每个时间点，估计完成进度
        progress_distributions = []
        
        for t in time_grid:
            # 简化：假设线性进度
            expected_progress = min(1.0, t / sim_result['time_statistics']['mean'])
            std = 0.1 + 0.1 * expected_progress  # 后期不确定性更大
            
            progress_distributions.append({
                'time': t,
                'progress_mean': expected_progress,
                'progress_p10': max(0, expected_progress - 1.28 * std),
                'progress_p90': min(1, expected_progress + 1.28 * std)
            })
        
        return {
            'time_points': progress_distributions,
            'total_estimated': total_estimated
        }


# ============================================================================
# 3. 风险预测模型
# ============================================================================

class RiskPredictor:
    """
    风险预测模型
    
    基于任务特征预测风险等级
    """
    
    def __init__(self):
        # 风险因子权重
        self.risk_factors = {
            'novelty': 0.3,        # 新颖度（越新风险越高）
            'complexity': 0.25,    # 复杂度
            'dependency': 0.2,     # 依赖度（依赖越多风险越高）
            'duration': 0.15,      # 时长（越长风险越高）
            'external': 0.1        # 外部因素
        }
    
    def predict_task_risk(self, task: Dict) -> Dict:
        """预测单个任务的风险"""
        factors = {}
        
        # 新颖度（基于任务名称的启发式）
        novel_keywords = ['新', '创新', '研发', '探索', '尝试']
        factors['novelty'] = 0.3 + 0.4 * any(k in task.get('name', '') for k in novel_keywords)
        
        # 复杂度（基于估计时长）
        estimated = task.get('estimated', 10)
        factors['complexity'] = min(1.0, estimated / 100)
        
        # 依赖度
        deps = len(task.get('dependencies', []))
        factors['dependency'] = min(1.0, deps * 0.2)
        
        # 时长因子
        factors['duration'] = min(1.0, estimated / 80)
        
        # 外部因素（默认中等）
        factors['external'] = task.get('external_risk', 0.3)
        
        # 综合风险分数
        risk_score = sum(
            factors[f] * w 
            for f, w in self.risk_factors.items()
        )
        
        # 风险类别
        if risk_score > 0.6:
            category = 'high'
        elif risk_score > 0.35:
            category = 'medium'
        else:
            category = 'low'
        
        return {
            'risk_score': risk_score,
            'category': category,
            'factors': factors,
            'mitigation_priority': self._suggest_mitigation(factors)
        }
    
    def predict_project_risk(self, tasks: List[Dict]) -> Dict:
        """预测整体项目风险"""
        task_risks = [self.predict_task_risk(t) for t in tasks]
        
        # 整体风险（非线性组合）
        scores = [r['risk_score'] for r in task_risks]
        
        # 最大风险任务的影响更大
        max_risk = max(scores)
        mean_risk = np.mean(scores)
        overall_risk = 0.6 * max_risk + 0.4 * mean_risk
        
        # 风险热点
        high_risk_tasks = [
            tasks[i]['name'] 
            for i, r in enumerate(task_risks) 
            if r['category'] == 'high'
        ]
        
        return {
            'overall_risk': overall_risk,
            'task_risks': task_risks,
            'high_risk_tasks': high_risk_tasks,
            'risk_distribution': {
                'high': sum(1 for r in task_risks if r['category'] == 'high'),
                'medium': sum(1 for r in task_risks if r['category'] == 'medium'),
                'low': sum(1 for r in task_risks if r['category'] == 'low')
            }
        }
    
    def _suggest_mitigation(self, factors: Dict) -> str:
        """建议风险缓解措施"""
        max_factor = max(factors.items(), key=lambda x: x[1])
        
        mitigations = {
            'novelty': '进行原型验证，分阶段实施',
            'complexity': '拆分为更小的子任务',
            'dependency': '建立清晰的接口定义，准备备选方案',
            'duration': '设置中间检查点，预留缓冲时间',
            'external': '建立外部沟通机制，准备应急计划'
        }
        
        return mitigations.get(max_factor[0], '定期评估和调整')


# ============================================================================
# 4. 历史学习器
# ============================================================================

class HistoricalLearner:
    """
    历史学习器 - 从过往项目中学习模式
    """
    
    def __init__(self):
        self.projects = []
        self.patterns = {}
    
    def add_project(self, project: Dict):
        """添加历史项目"""
        self.projects.append({
            **project,
            'added_at': datetime.now().isoformat()
        })
        
        if len(self.projects) >= 3:
            self._extract_patterns()
    
    def _extract_patterns(self):
        """提取模式"""
        if len(self.projects) < 3:
            return
        
        # 估计准确率
        estimation_ratios = []
        for p in self.projects:
            if 'actual_time' in p and 'estimated_time' in p:
                ratio = p['actual_time'] / max(1, p['estimated_time'])
                estimation_ratios.append(ratio)
        
        if estimation_ratios:
            self.patterns['estimation_bias'] = np.mean(estimation_ratios)
            self.patterns['estimation_variance'] = np.std(estimation_ratios)
        
        # 成功率
        success_count = sum(1 for p in self.projects if p.get('success', False))
        self.patterns['base_success_rate'] = success_count / len(self.projects)
        
        # 风险因素关联
        # TODO: 更复杂的模式挖掘
    
    def adjust_estimate(self, raw_estimate: float) -> Dict:
        """基于历史调整估计"""
        bias = self.patterns.get('estimation_bias', 1.0)
        variance = self.patterns.get('estimation_variance', 0.3)
        
        adjusted = raw_estimate * bias
        
        return {
            'original': raw_estimate,
            'adjusted': adjusted,
            'range_low': adjusted * (1 - variance),
            'range_high': adjusted * (1 + variance),
            'confidence': min(0.9, 0.5 + len(self.projects) * 0.05)
        }
    
    def get_similar_projects(self, new_project: Dict, n: int = 3) -> List[Dict]:
        """找到相似的历史项目"""
        if not self.projects:
            return []
        
        # 简单的相似度：基于关键词和规模
        def similarity(p):
            score = 0
            # 规模相似
            if 'estimated_time' in p and 'estimated_time' in new_project:
                ratio = p['estimated_time'] / max(1, new_project['estimated_time'])
                score += 1 - abs(1 - ratio)
            
            # 类型相似
            if p.get('type') == new_project.get('type'):
                score += 0.5
            
            return score
        
        sorted_projects = sorted(self.projects, key=similarity, reverse=True)
        return sorted_projects[:n]


# ============================================================================
# 5. 数据可视化生成器
# ============================================================================

class VisualizationDataGenerator:
    """
    生成可视化所需的数据格式
    """
    
    @staticmethod
    def generate_gantt_data(tasks: List[Dict]) -> List[Dict]:
        """生成甘特图数据"""
        # 计算每个任务的开始时间
        task_map = {t['id']: t for t in tasks}
        task_start = {}
        task_end = {}
        
        # 拓扑排序处理
        processed = set()
        
        def process_task(task_id):
            if task_id in processed:
                return
            
            task = task_map[task_id]
            
            # 处理依赖
            for dep_id in task.get('dependencies', []):
                if dep_id not in processed:
                    process_task(dep_id)
            
            # 计算开始时间
            start = 0
            for dep_id in task.get('dependencies', []):
                if dep_id in task_end:
                    start = max(start, task_end[dep_id])
            
            task_start[task_id] = start
            task_end[task_id] = start + task['estimated']
            processed.add(task_id)
        
        for task in tasks:
            process_task(task['id'])
        
        # 生成甘特图数据
        gantt_data = []
        for task in tasks:
            gantt_data.append({
                'id': task['id'],
                'name': task['name'],
                'start': task_start.get(task['id'], 0),
                'end': task_end.get(task['id'], task['estimated']),
                'duration': task['estimated'],
                'progress': task.get('progress', 0),
                'status': task.get('status', 'pending'),
                'dependencies': task.get('dependencies', [])
            })
        
        return gantt_data
    
    @staticmethod
    def generate_risk_heatmap(tasks: List[Dict], risk_predictor: RiskPredictor) -> Dict:
        """生成风险热力图数据"""
        project_risk = risk_predictor.predict_project_risk(tasks)
        
        heatmap_data = []
        for i, task in enumerate(tasks):
            risk = project_risk['task_risks'][i]
            heatmap_data.append({
                'task': task['name'],
                'x': risk['factors'].get('complexity', 0),  # 复杂度
                'y': risk['factors'].get('novelty', 0),     # 新颖度
                'size': task['estimated'],                    # 规模
                'color': risk['risk_score'],                  # 风险分数
                'category': risk['category']
            })
        
        return {
            'data': heatmap_data,
            'x_label': '复杂度',
            'y_label': '新颖度',
            'color_label': '风险分数'
        }
    
    @staticmethod
    def generate_progress_chart(execution_log: List[Dict]) -> Dict:
        """生成进度曲线数据"""
        if not execution_log:
            return {'data': [], 'planned': [], 'actual': []}
        
        # 按时间排序
        sorted_log = sorted(execution_log, key=lambda x: x['timestamp'])
        
        progress_data = []
        cumulative_progress = 0
        
        for entry in sorted_log:
            if entry['event'] == 'progress_updated':
                data = entry.get('data', {})
                progress_data.append({
                    'timestamp': entry['timestamp'],
                    'progress': data.get('progress', 0),
                    'task': data.get('task_id', '')
                })
        
        return {
            'actual': progress_data,
            # 计划进度线（理想直线）
            'planned': [
                {'timestamp': progress_data[0]['timestamp'] if progress_data else '', 'progress': 0},
                {'timestamp': progress_data[-1]['timestamp'] if progress_data else '', 'progress': 1}
            ] if progress_data else []
        }
    
    @staticmethod
    def generate_dashboard_summary(idea_data: Dict, 
                                   bayesian_model: BayesianFeasibilityModel,
                                   mc_simulator: MonteCarloProgressSimulator,
                                   risk_predictor: RiskPredictor) -> Dict:
        """生成仪表盘摘要数据"""
        
        # 可行性评估
        features = bayesian_model.compute_features(idea_data)
        feasibility, uncertainty, breakdown = bayesian_model.compute_posterior(features)
        
        # 进度模拟
        tasks = idea_data.get('tasks', [])
        if tasks:
            mc_result = mc_simulator.simulate(tasks)
            risk_result = risk_predictor.predict_project_risk(tasks)
        else:
            mc_result = {}
            risk_result = {}
        
        return {
            'feasibility': {
                'score': feasibility,
                'uncertainty': uncertainty,
                'breakdown': breakdown
            },
            'progress_simulation': mc_result,
            'risk_assessment': risk_result,
            'status': idea_data.get('status', 'draft'),
            'last_updated': datetime.now().isoformat()
        }


# ============================================================================
# 使用示例
# ============================================================================

if __name__ == "__main__":
    # 示例数据
    idea_data = {
        'specification': {
            'goal_state': '开发一个SaaS产品',
            'success_criteria': [
                {'name': '月收入', 'target': 10000},
                {'name': '用户数', 'target': 100}
            ],
            'hard_constraints': ['预算5万'],
            'soft_constraints': [],
            'assumptions': [
                {'content': '市场存在需求', 'verified': True},
                {'content': '技术可行', 'verified': False}
            ],
            'deadline': datetime.now() + timedelta(days=180),
            'budget': 50000
        },
        'skill_match': 0.7,
        'external_support': 0.5,
        'tasks': [
            {'id': 'A1', 'name': '市场调研', 'estimated': 40, 'risk': 0.3, 'dependencies': []},
            {'id': 'B1', 'name': 'MVP开发', 'estimated': 100, 'risk': 0.5, 'dependencies': ['A1']},
            {'id': 'C1', 'name': '用户测试', 'estimated': 30, 'risk': 0.4, 'dependencies': ['B1']},
            {'id': 'D1', 'name': '正式上线', 'estimated': 20, 'risk': 0.3, 'dependencies': ['C1']}
        ]
    }
    
    # 1. 贝叶斯评估
    bayesian = BayesianFeasibilityModel()
    features = bayesian.compute_features(idea_data)
    prob, unc, breakdown = bayesian.compute_posterior(features)
    print(f"可行性概率: {prob:.2%} (±{unc:.2%})")
    print(f"特征分解: {breakdown}")
    
    # 2. 蒙特卡洛模拟
    mc = MonteCarloProgressSimulator(n_simulations=1000)
    sim_result = mc.simulate(idea_data['tasks'])
    print(f"\n蒙特卡洛模拟结果:")
    print(f"  成功率: {sim_result['success_rate']:.2%}")
    print(f"  预计时长: {sim_result['time_statistics']['mean']:.1f}h")
    print(f"  90%置信上限: {sim_result['time_statistics']['p90']:.1f}h")
    
    # 3. 风险预测
    risk_pred = RiskPredictor()
    risk_result = risk_pred.predict_project_risk(idea_data['tasks'])
    print(f"\n风险评估:")
    print(f"  整体风险: {risk_result['overall_risk']:.2%}")
    print(f"  高风险任务: {risk_result['high_risk_tasks']}")
    
    # 4. 可视化数据
    viz_gen = VisualizationDataGenerator()
    gantt_data = viz_gen.generate_gantt_data(idea_data['tasks'])
    print(f"\n甘特图数据: {gantt_data}")
