import React, { useState, useMemo, useEffect } from 'react';
import { 
  CheckCircle, XCircle, AlertCircle, Target, TrendingUp, 
  AlertTriangle, Calendar, ArrowRight, Play, BarChart3,
  Brain, Zap, RefreshCw, ChevronDown, ChevronUp, 
  Lightbulb, GitBranch, Activity, PieChart
} from 'lucide-react';

// ============================================================================
// 想法到现实导航系统 - 完整可视化版
// 整合 AI大师 七大模块: Python + 可视化 + 数学 + 矩阵 + 统计 + 数据科学 + 机器学习
// ============================================================================

// ================== 数据化层：结构定义 ==================

// 验证引擎（类型检查器）
const ValidationEngine = {
  check: (text) => {
    const checks = [];
    
    // CHECK 1: 结构检查 - 是否有主谓结构
    const hasSubject = /我|我们|这个|该|公司|团队|项目/.test(text);
    const hasVerb = /是|要|想|能|会|应该|做|完成|达到|实现|开发|创建|建立/.test(text);
    checks.push({
      name: '结构解析',
      code: 'STRUCT',
      result: hasSubject && hasVerb ? 'pass' : hasVerb ? 'warning' : 'fail',
      message: hasSubject && hasVerb ? 'f(x): 命题结构完整' : 
               hasVerb ? 'f(?): 主语缺失' : '无法解析为命题'
    });
    
    // CHECK 2: 类型检查 - 概念组合是否合理
    const typeError = (/重|轻|高|矮/.test(text) && /想法|概念|思想|理论/.test(text)) && 
                      !/隐喻|比喻/.test(text);
    checks.push({
      name: '类型匹配',
      code: 'TYPE',
      result: typeError ? 'fail' : 'pass',
      message: typeError ? 'τ₁ ≠ τ₂: 物理谓词用于抽象对象' : 'τ₁ = τ₂: 类型一致'
    });
    
    // CHECK 3: 完整性检查 - 必要参数是否齐全
    const hasQuantifier = /\d+|%|万|千|百|倍/.test(text);
    const hasDeadline = /月|周|年|天|内|前|季度/.test(text);
    const missing = [];
    if (!hasQuantifier) missing.push('量化指标');
    if (!hasDeadline) missing.push('时间限定');
    checks.push({
      name: '完整性',
      code: 'COMPLETE',
      result: missing.length === 0 ? 'pass' : 'warning',
      message: missing.length === 0 ? '∀x: bound(x)' : `缺少: ${missing.join(', ')}`
    });
    
    // CHECK 4: 可解性检查 - 是否存在判定条件
    const unsolvable = /本质是什么|意义是什么|为什么存在|真正的.*是什么/.test(text);
    checks.push({
      name: '可解性',
      code: 'SOLVABLE',
      result: unsolvable ? 'fail' : 'pass',
      message: unsolvable ? '∄solution: 形而上学问题' : '∃solution: 可判定'
    });
    
    // CHECK 5: 信息量检查 - 是否有实质内容
    const vacuousWords = ['真正的', '本质', '绝对', '完全', '根本'];
    const vacuousCount = vacuousWords.filter(w => text.includes(w)).length;
    const circular = /真正.*才是|好的.*是好的|成功.*是成功/.test(text);
    checks.push({
      name: '信息量',
      code: 'INFO',
      result: circular ? 'fail' : vacuousCount >= 2 ? 'warning' : 'pass',
      message: circular ? 'I(P) = 0: 循环定义' : 
               vacuousCount >= 2 ? `I(P) ≈ 0: ${vacuousCount}个空洞词` : 'I(P) > 0: 有实质内容'
    });
    
    // CHECK 6: 自洽性检查 - 是否矛盾
    const contradiction = /既要.*又要|同时.*但是|一边.*一边/.test(text);
    checks.push({
      name: '自洽性',
      code: 'CONSISTENT',
      result: contradiction ? 'warning' : 'pass',
      message: contradiction ? 'P ∧ ¬P ?: 存在内部张力' : '¬(P ∧ ¬P): 内部一致'
    });
    
    const hasFail = checks.some(c => c.result === 'fail');
    const hasWarning = checks.some(c => c.result === 'warning');
    
    let propType = 'contingent';
    if (hasFail) {
      propType = unsolvable ? 'unsolvable' : 'nonsense';
    } else if (circular) {
      propType = 'tautology';
    }
    
    return {
      checks,
      overall: hasFail ? 'fail' : hasWarning ? 'warning' : 'pass',
      type: propType,
      score: checks.filter(c => c.result === 'pass').length / checks.length
    };
  }
};

// 贝叶斯可行性评估器
const BayesianAssessor = {
  // 领域先验概率
  priors: {
    '创业': 0.10, '学习': 0.60, '健身': 0.30, '写作': 0.25,
    '转型': 0.35, '开发': 0.40, 'default': 0.50
  },
  
  assess: (spec) => {
    if (!spec.goal) return { probability: 0.5, confidence: 0.3, factors: {} };
    
    // 确定先验
    let prior = 0.5;
    for (const [key, val] of Object.entries(BayesianAssessor.priors)) {
      if (spec.goal.includes(key)) { prior = val; break; }
    }
    
    // 计算似然因子
    const factors = {};
    
    // 目标清晰度
    factors.goalClarity = {
      value: Math.min(1, spec.goal.length / 50),
      weight: 1.5,
      label: '目标清晰度'
    };
    
    // 标准明确度
    factors.criteriaClarity = {
      value: Math.min(1, spec.criteria.length / 3),
      weight: 1.2,
      label: '标准明确度'
    };
    
    // 时间合理性
    factors.timeAdequacy = {
      value: spec.deadline ? Math.min(1, parseInt(spec.deadline) / 12) : 0.5,
      weight: 1.0,
      label: '时间充裕度'
    };
    
    // 假设风险（假设越少越好）
    factors.assumptionRisk = {
      value: Math.max(0.2, 1 - spec.assumptions.length * 0.2),
      weight: 0.8,
      label: '假设可靠性'
    };
    
    // 贝叶斯更新
    let logOdds = Math.log(prior / (1 - prior));
    for (const f of Object.values(factors)) {
      logOdds += f.weight * (f.value - 0.5) * 2;
    }
    const posterior = 1 / (1 + Math.exp(-logOdds));
    
    // 置信度
    const confidence = Math.min(0.9, 0.3 + spec.criteria.length * 0.15);
    
    return { probability: posterior, confidence, factors, prior };
  }
};

// 蒙特卡洛模拟器
const MonteCarloSimulator = {
  simulate: (tasks, nSim = 500) => {
    const results = { times: [], successes: 0 };
    
    for (let i = 0; i < nSim; i++) {
      let totalTime = 0;
      let success = true;
      
      for (const task of tasks) {
        // 对数正态分布模拟任务时长
        const u1 = Math.random(), u2 = Math.random();
        const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
        const actualTime = task.estimated * Math.exp(0.3 * z);
        totalTime += actualTime;
        
        // 伯努利分布模拟失败
        if (Math.random() < task.risk * 0.2) success = false;
      }
      
      results.times.push(totalTime);
      if (success) results.successes++;
    }
    
    results.times.sort((a, b) => a - b);
    
    return {
      successRate: results.successes / nSim,
      timeMean: results.times.reduce((a, b) => a + b, 0) / nSim,
      timeP50: results.times[Math.floor(nSim * 0.5)],
      timeP90: results.times[Math.floor(nSim * 0.9)],
      distribution: results.times
    };
  }
};

// 任务分解器
const TaskDecomposer = {
  decompose: (spec) => {
    const phases = [
      { id: 'A', name: '验证期', color: '#3B82F6' },
      { id: 'B', name: '准备期', color: '#8B5CF6' },
      { id: 'C', name: '执行期', color: '#10B981' },
      { id: 'D', name: '优化期', color: '#F59E0B' }
    ];
    
    return [
      { id: 'A1', name: '需求验证', phase: 'A', estimated: 40, risk: 0.25, deps: [], critical: true },
      { id: 'A2', name: '竞品分析', phase: 'A', estimated: 25, risk: 0.15, deps: [], critical: false },
      { id: 'B1', name: '方案设计', phase: 'B', estimated: 35, risk: 0.30, deps: ['A1'], critical: true },
      { id: 'B2', name: '资源准备', phase: 'B', estimated: 20, risk: 0.20, deps: ['A1', 'A2'], critical: false },
      { id: 'C1', name: '核心开发', phase: 'C', estimated: 100, risk: 0.50, deps: ['B1', 'B2'], critical: true },
      { id: 'C2', name: '测试验证', phase: 'C', estimated: 40, risk: 0.35, deps: ['C1'], critical: true },
      { id: 'D1', name: '发布上线', phase: 'D', estimated: 30, risk: 0.40, deps: ['C2'], critical: true },
      { id: 'D2', name: '迭代优化', phase: 'D', estimated: 50, risk: 0.30, deps: ['D1'], critical: false }
    ].map(t => ({ ...t, status: 'pending', progress: 0 }));
  }
};

// ================== 可视化组件 ==================

// 圆环仪表盘
const GaugeChart = ({ value, label, sublabel, color = '#3B82F6', size = 100 }) => {
  const percentage = Math.round(value * 100);
  const radius = (size - 16) / 2;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (value * circumference);
  
  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: size, height: size }}>
        <svg className="transform -rotate-90" width={size} height={size}>
          <circle
            cx={size/2} cy={size/2} r={radius}
            fill="none" stroke="#E5E7EB" strokeWidth="8"
          />
          <circle
            cx={size/2} cy={size/2} r={radius}
            fill="none" stroke={color} strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            style={{ transition: 'stroke-dashoffset 0.8s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-bold" style={{ color }}>{percentage}%</span>
          {sublabel && <span className="text-xs text-gray-500">{sublabel}</span>}
        </div>
      </div>
      <span className="mt-2 text-sm font-medium text-gray-700">{label}</span>
    </div>
  );
};

// 验证检查图标
const CheckIcon = ({ result }) => {
  if (result === 'pass') return <CheckCircle className="w-5 h-5 text-green-500" />;
  if (result === 'fail') return <XCircle className="w-5 h-5 text-red-500" />;
  return <AlertCircle className="w-5 h-5 text-yellow-500" />;
};

// 迷你柱状图（用于因子分解）
const MiniBar = ({ value, label, color = '#3B82F6' }) => (
  <div className="flex items-center gap-2 text-sm">
    <span className="w-20 text-gray-600 truncate">{label}</span>
    <div className="flex-1 h-4 bg-gray-100 rounded-full overflow-hidden">
      <div 
        className="h-full rounded-full transition-all duration-500"
        style={{ width: `${value * 100}%`, backgroundColor: color }}
      />
    </div>
    <span className="w-10 text-right font-mono text-gray-700">{(value * 100).toFixed(0)}%</span>
  </div>
);

// 时间分布直方图
const DistributionChart = ({ data, mean, p90 }) => {
  if (!data || data.length === 0) return null;
  
  // 分箱
  const min = Math.min(...data);
  const max = Math.max(...data);
  const binCount = 20;
  const binWidth = (max - min) / binCount;
  const bins = Array(binCount).fill(0);
  
  data.forEach(v => {
    const idx = Math.min(binCount - 1, Math.floor((v - min) / binWidth));
    bins[idx]++;
  });
  
  const maxBin = Math.max(...bins);
  
  return (
    <div className="mt-4">
      <div className="text-sm font-medium text-gray-700 mb-2">时间分布 (蒙特卡洛模拟)</div>
      <div className="flex items-end h-24 gap-0.5">
        {bins.map((count, i) => (
          <div
            key={i}
            className="flex-1 bg-blue-400 rounded-t transition-all hover:bg-blue-500"
            style={{ height: `${(count / maxBin) * 100}%` }}
            title={`${Math.round(min + i * binWidth)}-${Math.round(min + (i + 1) * binWidth)}h: ${count}次`}
          />
        ))}
      </div>
      <div className="flex justify-between text-xs text-gray-500 mt-1">
        <span>{Math.round(min)}h</span>
        <span className="text-blue-600">μ={Math.round(mean)}h</span>
        <span className="text-orange-600">P90={Math.round(p90)}h</span>
        <span>{Math.round(max)}h</span>
      </div>
    </div>
  );
};

// 任务甘特图
const GanttChart = ({ tasks }) => {
  // 计算每个任务的开始时间
  const taskMap = {};
  tasks.forEach(t => { taskMap[t.id] = t; });
  
  const startTimes = {};
  const endTimes = {};
  
  const calcTimes = (taskId) => {
    if (startTimes[taskId] !== undefined) return;
    const task = taskMap[taskId];
    
    let start = 0;
    for (const dep of task.deps) {
      if (endTimes[dep] === undefined) calcTimes(dep);
      start = Math.max(start, endTimes[dep]);
    }
    
    startTimes[taskId] = start;
    endTimes[taskId] = start + task.estimated;
  };
  
  tasks.forEach(t => calcTimes(t.id));
  const maxTime = Math.max(...Object.values(endTimes));
  
  const phaseColors = {
    'A': '#3B82F6', 'B': '#8B5CF6', 'C': '#10B981', 'D': '#F59E0B'
  };
  
  return (
    <div className="space-y-2">
      {tasks.map(task => (
        <div key={task.id} className="flex items-center gap-2">
          <div className="w-24 text-sm truncate flex items-center gap-1">
            <span className="w-6 h-6 rounded text-white text-xs flex items-center justify-center"
              style={{ backgroundColor: phaseColors[task.phase] }}>
              {task.id}
            </span>
            <span className={task.critical ? 'font-medium' : 'text-gray-600'}>{task.name}</span>
          </div>
          <div className="flex-1 h-6 bg-gray-100 rounded relative">
            <div
              className="absolute h-full rounded transition-all duration-300"
              style={{
                left: `${(startTimes[task.id] / maxTime) * 100}%`,
                width: `${(task.estimated / maxTime) * 100}%`,
                backgroundColor: phaseColors[task.phase],
                opacity: task.status === 'completed' ? 1 : 0.6
              }}
            >
              {task.progress > 0 && (
                <div
                  className="absolute h-full bg-white/30 rounded-l"
                  style={{ width: `${task.progress * 100}%` }}
                />
              )}
            </div>
            {task.critical && (
              <div className="absolute right-1 top-1 text-xs text-red-500">★</div>
            )}
          </div>
          <div className="w-16 text-right text-sm text-gray-500">{task.estimated}h</div>
        </div>
      ))}
      <div className="flex justify-between text-xs text-gray-400 mt-2 ml-28">
        <span>0h</span>
        <span>关键路径: {tasks.filter(t => t.critical).map(t => t.id).join('→')}</span>
        <span>{Math.round(maxTime)}h</span>
      </div>
    </div>
  );
};

// 风险矩阵
const RiskMatrix = ({ tasks }) => {
  return (
    <div className="relative h-48 border-l-2 border-b-2 border-gray-300 ml-8 mb-6">
      {/* 背景网格 */}
      <div className="absolute inset-0 grid grid-cols-2 grid-rows-2">
        <div className="bg-yellow-50" />
        <div className="bg-red-50" />
        <div className="bg-green-50" />
        <div className="bg-yellow-50" />
      </div>
      
      {/* 轴标签 */}
      <div className="absolute -left-8 top-1/2 -translate-y-1/2 -rotate-90 text-xs text-gray-500 whitespace-nowrap">
        影响度
      </div>
      <div className="absolute bottom-[-20px] left-1/2 -translate-x-1/2 text-xs text-gray-500">
        发生概率
      </div>
      
      {/* 风险点 */}
      {tasks.filter(t => t.risk > 0.2).map(task => (
        <div
          key={task.id}
          className="absolute w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold
            cursor-pointer hover:scale-125 transition-transform shadow-lg"
          style={{
            left: `${task.risk * 85 + 5}%`,
            bottom: `${(task.critical ? 0.8 : 0.4) * 85 + 5}%`,
            backgroundColor: task.risk > 0.4 ? '#EF4444' : task.risk > 0.25 ? '#F59E0B' : '#10B981'
          }}
          title={`${task.name}: 风险${Math.round(task.risk * 100)}%`}
        >
          {task.id}
        </div>
      ))}
    </div>
  );
};

// 步骤指示器
const StepIndicator = ({ steps, currentStep, onStepClick }) => (
  <div className="flex items-center justify-between mb-6 px-4">
    {steps.map((step, idx) => (
      <React.Fragment key={step.key}>
        <button
          onClick={() => idx < currentStep && onStepClick(idx)}
          disabled={idx > currentStep}
          className={`flex flex-col items-center transition-all ${idx < currentStep ? 'cursor-pointer hover:scale-105' : ''}`}
        >
          <div className={`w-12 h-12 rounded-full flex items-center justify-center text-sm font-bold transition-all
            ${idx < currentStep ? 'bg-green-500 text-white' :
              idx === currentStep ? 'bg-blue-500 text-white ring-4 ring-blue-200' : 
              'bg-gray-200 text-gray-400'}`}>
            {idx < currentStep ? '✓' : step.icon}
          </div>
          <span className={`mt-2 text-xs font-medium ${idx <= currentStep ? 'text-gray-800' : 'text-gray-400'}`}>
            {step.label}
          </span>
        </button>
        {idx < steps.length - 1 && (
          <div className={`flex-1 h-1 mx-2 rounded ${idx < currentStep ? 'bg-green-500' : 'bg-gray-200'}`} />
        )}
      </React.Fragment>
    ))}
  </div>
);

// ================== 主应用 ==================

export default function IdeaNavigatorSystem() {
  const [step, setStep] = useState(0);
  const [ideaText, setIdeaText] = useState('');
  const [validation, setValidation] = useState(null);
  const [spec, setSpec] = useState({
    goal: '', criteria: [], constraints: [], assumptions: [], deadline: ''
  });
  const [newItem, setNewItem] = useState({ criterion: '', assumption: '' });
  const [tasks, setTasks] = useState([]);
  const [simulation, setSimulation] = useState(null);
  const [feasibility, setFeasibility] = useState(null);

  const steps = [
    { key: 'input', label: '输入想法', icon: '💡' },
    { key: 'validate', label: '验证命题', icon: '🔍' },
    { key: 'clarify', label: '澄清规格', icon: '📋' },
    { key: 'plan', label: '规划路径', icon: '🗺️' },
    { key: 'execute', label: '执行追踪', icon: '🚀' }
  ];

  // 验证想法
  const handleValidate = () => {
    const result = ValidationEngine.check(ideaText);
    setValidation(result);
    if (result.overall !== 'fail') {
      setSpec(prev => ({ ...prev, goal: ideaText }));
      setStep(1);
    }
  };

  // 生成计划
  const handleGeneratePlan = () => {
    const f = BayesianAssessor.assess(spec);
    setFeasibility(f);
    
    const t = TaskDecomposer.decompose(spec);
    setTasks(t);
    
    const sim = MonteCarloSimulator.simulate(t);
    setSimulation(sim);
    
    setStep(3);
  };

  // 更新任务进度
  const updateTaskProgress = (taskId, progress) => {
    setTasks(prev => prev.map(t => 
      t.id === taskId ? { 
        ...t, 
        progress: Math.min(1, Math.max(0, progress)),
        status: progress >= 1 ? 'completed' : progress > 0 ? 'in_progress' : 'pending'
      } : t
    ));
  };

  // 计算总进度
  const totalProgress = useMemo(() => {
    if (!tasks.length) return 0;
    return tasks.reduce((sum, t) => sum + t.progress, 0) / tasks.length;
  }, [tasks]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50 p-4">
      <div className="max-w-5xl mx-auto">
        {/* 标题 */}
        <div className="text-center mb-6">
          <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent flex items-center justify-center gap-3">
            <Brain className="w-8 h-8 text-blue-600" />
            想法 → 现实 导航系统
          </h1>
          <p className="text-sm text-gray-500 mt-2">
            基于《逻辑哲学论》形式化 | 贝叶斯评估 | 蒙特卡洛模拟 | 图论路径优化
          </p>
        </div>

        {/* 步骤指示器 */}
        <StepIndicator steps={steps} currentStep={step} onStepClick={setStep} />

        {/* ========== 步骤0: 输入想法 ========== */}
        {step === 0 && (
          <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
              <Lightbulb className="w-6 h-6 text-yellow-500" />
              输入你的想法
            </h2>
            
            <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-4 mb-4">
              <p className="text-sm text-gray-600">
                <strong>提示：</strong>好的想法应该包含：<span className="text-blue-600">主体</span> + 
                <span className="text-green-600">动作</span> + <span className="text-purple-600">量化目标</span> + 
                <span className="text-orange-600">时间限定</span>
              </p>
            </div>

            <textarea
              className="w-full h-36 p-4 border-2 border-gray-200 rounded-xl focus:ring-2 focus:ring-blue-500 
                focus:border-blue-500 text-lg transition-all"
              placeholder="例如：我想在6个月内开发一个SaaS产品，达到月收入1万元，获得100个付费用户..."
              value={ideaText}
              onChange={(e) => setIdeaText(e.target.value)}
            />

            <button
              onClick={handleValidate}
              disabled={!ideaText.trim()}
              className="mt-4 w-full py-4 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl 
                font-bold text-lg hover:from-blue-700 hover:to-purple-700 disabled:from-gray-300 
                disabled:to-gray-400 disabled:cursor-not-allowed flex items-center justify-center gap-2 
                transition-all shadow-lg hover:shadow-xl"
            >
              <Zap className="w-5 h-5" />
              开始验证
              <ArrowRight className="w-5 h-5" />
            </button>

            {validation && validation.overall === 'fail' && (
              <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-xl">
                <h3 className="font-bold text-red-800 mb-2 flex items-center gap-2">
                  <XCircle className="w-5 h-5" />
                  验证未通过
                </h3>
                <ul className="text-sm text-red-700 space-y-1">
                  {validation.checks.filter(c => c.result !== 'pass').map((c, i) => (
                    <li key={i}>• {c.name}: {c.message}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* ========== 步骤1: 验证结果 ========== */}
        {step === 1 && validation && (
          <div className="space-y-4">
            <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
                <Target className="w-6 h-6 text-green-500" />
                命题验证报告
              </h2>

              <div className="grid grid-cols-2 gap-4 mb-6">
                {validation.checks.map((check, idx) => (
                  <div key={idx} className={`p-4 rounded-xl border-2 transition-all
                    ${check.result === 'pass' ? 'bg-green-50 border-green-200' :
                      check.result === 'fail' ? 'bg-red-50 border-red-200' : 
                      'bg-yellow-50 border-yellow-200'}`}>
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-bold">{check.name}</span>
                      <CheckIcon result={check.result} />
                    </div>
                    <p className="text-sm font-mono text-gray-600">{check.message}</p>
                  </div>
                ))}
              </div>

              <div className="flex items-center justify-between p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl">
                <div>
                  <span className="text-sm text-gray-600">命题类型</span>
                  <div className="font-bold text-lg">
                    {validation.type === 'contingent' ? '✓ 偶然命题（可验证）' :
                     validation.type === 'unsolvable' ? '✗ 不可解问题' : 
                     validation.type === 'tautology' ? '⚠ 重言式（空命题）' : '✗ 类型错误'}
                  </div>
                </div>
                <GaugeChart value={validation.score} label="验证得分" size={80} color="#10B981" />
              </div>

              <button
                onClick={() => setStep(2)}
                className="mt-6 w-full py-3 bg-blue-600 text-white rounded-xl font-bold hover:bg-blue-700 
                  flex items-center justify-center gap-2 transition-all"
              >
                继续澄清规格 <ArrowRight className="w-5 h-5" />
              </button>
            </div>
          </div>
        )}

        {/* ========== 步骤2: 澄清规格 ========== */}
        {step === 2 && (
          <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
              <BarChart3 className="w-6 h-6 text-purple-500" />
              澄清规格
            </h2>

            <div className="space-y-5">
              {/* 目标 */}
              <div>
                <label className="block text-sm font-bold text-gray-700 mb-2">目标状态 S*</label>
                <textarea
                  className="w-full p-3 border-2 rounded-xl focus:ring-2 focus:ring-blue-500"
                  rows={2}
                  value={spec.goal}
                  onChange={(e) => setSpec(prev => ({ ...prev, goal: e.target.value }))}
                  placeholder="具体描述你想达成的最终状态..."
                />
              </div>

              {/* 成功标准 */}
              <div>
                <label className="block text-sm font-bold text-gray-700 mb-2">
                  成功标准 C（可测量）
                </label>
                <div className="flex gap-2">
                  <input
                    className="flex-1 p-3 border-2 rounded-xl"
                    value={newItem.criterion}
                    onChange={(e) => setNewItem(prev => ({ ...prev, criterion: e.target.value }))}
                    placeholder="如：月收入 ≥ 10000元"
                    onKeyPress={(e) => {
                      if (e.key === 'Enter' && newItem.criterion) {
                        setSpec(prev => ({ ...prev, criteria: [...prev.criteria, newItem.criterion] }));
                        setNewItem(prev => ({ ...prev, criterion: '' }));
                      }
                    }}
                  />
                  <button
                    onClick={() => {
                      if (newItem.criterion) {
                        setSpec(prev => ({ ...prev, criteria: [...prev.criteria, newItem.criterion] }));
                        setNewItem(prev => ({ ...prev, criterion: '' }));
                      }
                    }}
                    className="px-6 py-3 bg-green-100 text-green-700 rounded-xl font-bold hover:bg-green-200"
                  >+</button>
                </div>
                <div className="flex flex-wrap gap-2 mt-2">
                  {spec.criteria.map((c, i) => (
                    <span key={i} className="px-3 py-2 bg-green-100 text-green-700 rounded-lg text-sm font-medium flex items-center gap-2">
                      ✓ {c}
                      <button onClick={() => setSpec(prev => ({ 
                        ...prev, criteria: prev.criteria.filter((_, idx) => idx !== i) 
                      }))} className="text-green-500 hover:text-green-700 font-bold">×</button>
                    </span>
                  ))}
                </div>
              </div>

              {/* 时间 */}
              <div>
                <label className="block text-sm font-bold text-gray-700 mb-2">时间范围 T（月）</label>
                <input
                  type="number"
                  className="w-full p-3 border-2 rounded-xl"
                  value={spec.deadline}
                  onChange={(e) => setSpec(prev => ({ ...prev, deadline: e.target.value }))}
                  placeholder="如：6"
                />
              </div>

              {/* 假设 */}
              <div>
                <label className="block text-sm font-bold text-gray-700 mb-2">
                  关键假设 A（待验证）
                </label>
                <div className="flex gap-2">
                  <input
                    className="flex-1 p-3 border-2 rounded-xl"
                    value={newItem.assumption}
                    onChange={(e) => setNewItem(prev => ({ ...prev, assumption: e.target.value }))}
                    placeholder="如：目标市场存在足够需求"
                    onKeyPress={(e) => {
                      if (e.key === 'Enter' && newItem.assumption) {
                        setSpec(prev => ({ ...prev, assumptions: [...prev.assumptions, newItem.assumption] }));
                        setNewItem(prev => ({ ...prev, assumption: '' }));
                      }
                    }}
                  />
                  <button
                    onClick={() => {
                      if (newItem.assumption) {
                        setSpec(prev => ({ ...prev, assumptions: [...prev.assumptions, newItem.assumption] }));
                        setNewItem(prev => ({ ...prev, assumption: '' }));
                      }
                    }}
                    className="px-6 py-3 bg-yellow-100 text-yellow-700 rounded-xl font-bold hover:bg-yellow-200"
                  >+</button>
                </div>
                <div className="flex flex-wrap gap-2 mt-2">
                  {spec.assumptions.map((a, i) => (
                    <span key={i} className="px-3 py-2 bg-yellow-100 text-yellow-700 rounded-lg text-sm font-medium flex items-center gap-2">
                      ? {a}
                      <button onClick={() => setSpec(prev => ({ 
                        ...prev, assumptions: prev.assumptions.filter((_, idx) => idx !== i) 
                      }))} className="text-yellow-600 hover:text-yellow-800 font-bold">×</button>
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <button
              onClick={handleGeneratePlan}
              disabled={!spec.goal || spec.criteria.length === 0}
              className="mt-6 w-full py-4 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-xl 
                font-bold text-lg hover:from-purple-700 hover:to-pink-700 disabled:from-gray-300 
                disabled:to-gray-400 disabled:cursor-not-allowed flex items-center justify-center gap-2 
                transition-all shadow-lg"
            >
              <GitBranch className="w-5 h-5" />
              生成智能计划
              <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        )}

        {/* ========== 步骤3: 规划结果 ========== */}
        {step === 3 && feasibility && simulation && (
          <div className="space-y-4">
            {/* 智能评估 */}
            <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
                <TrendingUp className="w-6 h-6 text-blue-500" />
                智能评估（贝叶斯 + 蒙特卡洛）
              </h2>

              <div className="grid grid-cols-4 gap-4 mb-6">
                <GaugeChart 
                  value={feasibility.probability} 
                  label="可行性概率" 
                  sublabel="P(成功|特征)"
                  color={feasibility.probability > 0.5 ? '#10B981' : '#F59E0B'}
                />
                <GaugeChart 
                  value={simulation.successRate} 
                  label="模拟成功率" 
                  sublabel={`N=${500}`}
                  color={simulation.successRate > 0.5 ? '#10B981' : '#F59E0B'}
                />
                <GaugeChart 
                  value={feasibility.confidence} 
                  label="置信度" 
                  sublabel="数据充分性"
                  color="#3B82F6"
                />
                <GaugeChart 
                  value={feasibility.prior} 
                  label="领域基准率" 
                  sublabel="先验概率"
                  color="#8B5CF6"
                />
              </div>

              {/* 因子分解 */}
              <div className="bg-gray-50 rounded-xl p-4 mb-4">
                <h3 className="font-bold text-gray-700 mb-3">贝叶斯因子分解</h3>
                <div className="space-y-2">
                  {Object.entries(feasibility.factors).map(([key, f]) => (
                    <MiniBar key={key} value={f.value} label={f.label} 
                      color={f.value > 0.6 ? '#10B981' : f.value > 0.4 ? '#F59E0B' : '#EF4444'} />
                  ))}
                </div>
              </div>

              {/* 时间分布 */}
              <div className="bg-gray-50 rounded-xl p-4">
                <div className="grid grid-cols-4 gap-4 text-center mb-2">
                  <div>
                    <div className="text-2xl font-bold text-gray-800">{Math.round(simulation.timeMean)}h</div>
                    <div className="text-xs text-gray-500">期望时长 μ</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-blue-600">{Math.round(simulation.timeP50)}h</div>
                    <div className="text-xs text-gray-500">中位数 P50</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-orange-600">{Math.round(simulation.timeP90)}h</div>
                    <div className="text-xs text-gray-500">90%分位 P90</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-purple-600">
                      {spec.deadline ? Math.round(simulation.timeP50 / (parseInt(spec.deadline) * 160) * 100) : '-'}%
                    </div>
                    <div className="text-xs text-gray-500">时间利用率</div>
                  </div>
                </div>
                <DistributionChart data={simulation.distribution} mean={simulation.timeMean} p90={simulation.timeP90} />
              </div>
            </div>

            {/* 执行路径 */}
            <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
                <Calendar className="w-6 h-6 text-green-500" />
                执行路径（图论优化）
              </h2>
              <GanttChart tasks={tasks} />
            </div>

            {/* 风险矩阵 */}
            <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
              <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
                <AlertTriangle className="w-6 h-6 text-orange-500" />
                风险矩阵
              </h2>
              <RiskMatrix tasks={tasks} />
              <div className="grid grid-cols-3 gap-2 text-sm">
                {tasks.filter(t => t.risk > 0.3).map(t => (
                  <div key={t.id} className={`p-2 rounded-lg ${t.risk > 0.4 ? 'bg-red-50 text-red-700' : 'bg-yellow-50 text-yellow-700'}`}>
                    <strong>{t.id}</strong>: {t.name} ({Math.round(t.risk * 100)}%)
                  </div>
                ))}
              </div>
            </div>

            <button
              onClick={() => setStep(4)}
              className="w-full py-4 bg-gradient-to-r from-green-600 to-teal-600 text-white rounded-xl 
                font-bold text-lg hover:from-green-700 hover:to-teal-700 flex items-center justify-center gap-2 
                transition-all shadow-lg"
            >
              <Play className="w-5 h-5" />
              开始执行
              <ArrowRight className="w-5 h-5" />
            </button>
          </div>
        )}

        {/* ========== 步骤4: 执行追踪 ========== */}
        {step === 4 && (
          <div className="space-y-4">
            {/* 总进度 */}
            <div className="bg-gradient-to-r from-blue-600 via-purple-600 to-pink-600 rounded-2xl shadow-xl p-6 text-white">
              <div className="flex justify-between items-center mb-4">
                <div>
                  <h2 className="text-xl font-bold">执行追踪</h2>
                  <p className="text-sm opacity-80">状态机管理 | 实时反馈</p>
                </div>
                <div className="text-right">
                  <div className="text-4xl font-bold">{Math.round(totalProgress * 100)}%</div>
                  <div className="text-sm opacity-80">整体进度</div>
                </div>
              </div>
              
              <div className="w-full h-4 bg-white/20 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-white rounded-full transition-all duration-500"
                  style={{ width: `${totalProgress * 100}%` }}
                />
              </div>

              <div className="grid grid-cols-4 gap-4 mt-4 text-center">
                <div>
                  <div className="text-2xl font-bold">{tasks.filter(t => t.status === 'completed').length}/{tasks.length}</div>
                  <div className="text-xs opacity-80">任务完成</div>
                </div>
                <div>
                  <div className="text-2xl font-bold">{Math.round(tasks.reduce((s, t) => s + t.progress * t.estimated, 0))}h</div>
                  <div className="text-xs opacity-80">已投入</div>
                </div>
                <div>
                  <div className="text-2xl font-bold">{Math.round(tasks.reduce((s, t) => s + (1 - t.progress) * t.estimated, 0))}h</div>
                  <div className="text-xs opacity-80">剩余预估</div>
                </div>
                <div>
                  <div className="text-2xl font-bold">
                    {simulation ? Math.round((totalProgress * 100) / (simulation.successRate * 100) * 100) : 0}%
                  </div>
                  <div className="text-xs opacity-80">相对进度</div>
                </div>
              </div>
            </div>

            {/* 任务列表 */}
            <div className="bg-white rounded-2xl shadow-xl p-6 border border-blue-100">
              <h3 className="font-bold text-gray-800 mb-4">任务进度控制</h3>
              <div className="space-y-3">
                {tasks.map(task => (
                  <div key={task.id} className={`p-4 rounded-xl border-2 transition-all
                    ${task.status === 'completed' ? 'bg-green-50 border-green-300' :
                      task.status === 'in_progress' ? 'bg-blue-50 border-blue-300' : 
                      'bg-white border-gray-200'}`}>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center text-white font-bold
                          ${task.status === 'completed' ? 'bg-green-500' :
                            task.status === 'in_progress' ? 'bg-blue-500' : 'bg-gray-300'}`}>
                          {task.status === 'completed' ? '✓' : task.id}
                        </div>
                        <div>
                          <div className="font-bold">{task.name}</div>
                          <div className="text-xs text-gray-500">
                            {task.estimated}h | 风险 {Math.round(task.risk * 100)}%
                            {task.critical && <span className="ml-2 text-red-500 font-bold">★关键</span>}
                          </div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-xl font-bold">{Math.round(task.progress * 100)}%</div>
                      </div>
                    </div>
                    
                    <input
                      type="range"
                      min="0" max="100"
                      value={task.progress * 100}
                      onChange={(e) => updateTaskProgress(task.id, parseInt(e.target.value) / 100)}
                      className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-500"
                    />
                  </div>
                ))}
              </div>

              {totalProgress >= 1 && (
                <div className="mt-6 p-6 bg-gradient-to-r from-green-100 to-teal-100 rounded-xl text-center">
                  <CheckCircle className="w-16 h-16 text-green-600 mx-auto mb-3" />
                  <h3 className="text-2xl font-bold text-green-800">🎉 目标达成！</h3>
                  <p className="text-green-700">想法已成功转化为现实</p>
                  <p className="text-sm text-green-600 mt-2">f(x) = T ✓</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* 底部 */}
        <div className="mt-6 text-center text-xs text-gray-400 pb-4">
          想法是方程 f(x)=T，现实是解 x=a，导航是求解过程 | 
          基于维特根斯坦《逻辑哲学论》 | AI大师七模块融合
        </div>
      </div>
    </div>
  );
}
