import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import {
  Brain, Send, CheckCircle, ChevronRight, ChevronDown, Lightbulb,
  GitBranch, Clock, Loader2, MessageSquare, Bot, HelpCircle, Rocket, ArrowRight,
  Settings, X, Key, Globe, Cpu, ExternalLink, Check, AlertCircle,
  Target, Zap, BarChart3, FlaskConical, CheckSquare, ArrowDown,
  Link, Shield, TrendingUp, Eye, AlertTriangle, Activity,
  Save, FolderOpen, Download, Trash2, RefreshCw, FileText
} from 'lucide-react';
import html2pdf from 'html2pdf.js';

// ================== 设置弹窗 ==================
function SettingsModal({ isOpen, onClose }) {
  const [providers, setProviders] = useState({});
  const [selectedProvider, setSelectedProvider] = useState('zhipu');
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('https://api.openai.com/v1');
  const [model, setModel] = useState('gpt-4o-mini');
  const [customModel, setCustomModel] = useState('');
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [currentConfig, setCurrentConfig] = useState(null);

  useEffect(() => {
    if (isOpen) {
      fetch('/api/llm/providers').then(r => r.json()).then(d => setProviders(d.providers || {})).catch(() => { });
      fetch('/api/llm/config').then(r => r.json()).then(d => {
        setCurrentConfig(d);
        if (d.base_url) setBaseUrl(d.base_url);
        if (d.model) setModel(d.model);
      }).catch(() => { });
      const saved = localStorage.getItem('api_config');
      if (saved) {
        try {
          const config = JSON.parse(saved);
          if (config.provider) setSelectedProvider(config.provider);
          if (config.apiKey) setApiKey(config.apiKey);
          if (config.baseUrl) setBaseUrl(config.baseUrl);
          if (config.model) setModel(config.model);
        } catch { }
      }
    }
  }, [isOpen]);

  const handleProviderChange = (provider) => {
    setSelectedProvider(provider);
    setTestResult(null);
    if (providers[provider]) {
      setBaseUrl(providers[provider].base_url || '');
      setModel(providers[provider].models?.[0] || '');
    }
  };

  const handleSave = async () => {
    if (!apiKey.trim()) { setTestResult({ success: false, message: '请输入 API Key' }); return; }
    setIsTesting(true);
    setTestResult(null);
    try {
      const finalModel = selectedProvider === 'custom' && customModel ? customModel : model;
      const response = await fetch('/api/llm/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ api_key: apiKey, base_url: baseUrl, model: finalModel })
      });
      const data = await response.json();
      if (response.ok && data.success) {
        localStorage.setItem('api_config', JSON.stringify({ provider: selectedProvider, apiKey, baseUrl, model: finalModel }));
        setTestResult({ success: true, message: '✅ 配置成功！' });
        setTimeout(() => onClose(), 1500);
      } else {
        setTestResult({ success: false, message: data.detail || '配置失败' });
      }
    } catch (error) {
      setTestResult({ success: false, message: '连接失败: ' + error.message });
    } finally { setIsTesting(false); }
  };

  if (!isOpen) return null;
  const currentProvider = providers[selectedProvider];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={onClose} />
      <div className="relative bg-slate-900 rounded-2xl border border-white/10 w-full max-w-lg max-h-[90vh] overflow-y-auto shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500 to-purple-500 flex items-center justify-center">
              <Settings className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="font-bold text-lg text-white">API 配置</h2>
              <p className="text-xs text-gray-400">选择 AI 服务商并填入 API Key</p>
            </div>
          </div>
          <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg"><X className="w-5 h-5 text-gray-400" /></button>
        </div>
        <div className="p-6 space-y-5">
          {currentConfig && (
            <div className={`flex items-center gap-3 p-3 rounded-lg ${currentConfig.has_key ? 'bg-green-500/10 border border-green-500/30' : 'bg-yellow-500/10 border border-yellow-500/30'}`}>
              {currentConfig.has_key ? <Check className="w-5 h-5 text-green-400" /> : <AlertCircle className="w-5 h-5 text-yellow-400" />}
              <div className="flex-1">
                <div className={`text-sm font-medium ${currentConfig.has_key ? 'text-green-300' : 'text-yellow-300'}`}>
                  {currentConfig.has_key ? '已配置' : '未配置 API Key'}
                </div>
                {currentConfig.model && <div className="text-xs text-gray-400">当前模型: {currentConfig.model}</div>}
              </div>
            </div>
          )}
          <div>
            <label className="text-sm text-gray-400 mb-2 block">选择服务商</label>
            <div className="grid grid-cols-3 gap-2">
              {Object.entries(providers).map(([key, provider]) => (
                <button key={key} onClick={() => handleProviderChange(key)}
                  className={`p-3 rounded-xl text-sm font-medium transition-all text-left ${selectedProvider === key ? 'bg-cyan-500/20 border-2 border-cyan-500 text-cyan-300' : 'bg-slate-800 border-2 border-transparent text-gray-300 hover:bg-slate-700'}`}>
                  {provider.name}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-sm text-gray-400 mb-2 flex items-center gap-2">
              <Key className="w-4 h-4" /> API Key
              {currentProvider?.docs && (
                <a href={currentProvider.docs} target="_blank" rel="noopener noreferrer" className="text-cyan-400 hover:underline flex items-center gap-1 ml-auto">
                  获取 Key <ExternalLink className="w-3 h-3" />
                </a>
              )}
            </label>
            <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="sk-..."
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-cyan-500" />
          </div>
          <div>
            <label className="text-sm text-gray-400 mb-2 flex items-center gap-2"><Globe className="w-4 h-4" /> API 地址</label>
            <input type="text" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://api.example.com/v1"
              className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-cyan-500" />
          </div>
          <div>
            <label className="text-sm text-gray-400 mb-2 flex items-center gap-2"><Cpu className="w-4 h-4" /> 模型</label>
            {currentProvider?.models?.length > 0 ? (
              <select value={model} onChange={(e) => setModel(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 text-white focus:outline-none focus:border-cyan-500">
                {currentProvider.models.map(m => <option key={m} value={m}>{m}</option>)}
              </select>
            ) : (
              <input type="text" value={customModel} onChange={(e) => setCustomModel(e.target.value)} placeholder="输入模型名称"
                className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-cyan-500" />
            )}
          </div>
          {testResult && (
            <div className={`p-3 rounded-lg ${testResult.success ? 'bg-green-500/20 text-green-300' : 'bg-red-500/20 text-red-300'}`}>{testResult.message}</div>
          )}
        </div>
        <div className="px-6 py-4 border-t border-white/10 flex gap-3">
          <button onClick={onClose} className="flex-1 py-3 bg-slate-800 text-gray-300 rounded-xl font-medium hover:bg-slate-700">取消</button>
          <button onClick={handleSave} disabled={isTesting}
            className="flex-1 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white rounded-xl font-medium disabled:opacity-50 flex items-center justify-center gap-2">
            {isTesting ? <><Loader2 className="w-5 h-5 animate-spin" />测试中...</> : <><Check className="w-5 h-5" />保存配置</>}
          </button>
        </div>
      </div>
    </div>
  );
}

// ================== 命题逻辑展示卡片 ==================
function PropositionCard({ data }) {
  const prop = data.current_understanding?.proposition;
  const variables = data.current_understanding?.variables || [];

  const stageIcons = {
    initial: Target,
    proposition: GitBranch,
    variables: BarChart3,
    verification: FlaskConical,
    complete: CheckSquare
  };
  const StageIcon = stageIcons[data.stage] || Target;

  return (
    <div className="bg-slate-800/80 backdrop-blur rounded-2xl overflow-hidden border border-slate-700">
      {/* 进度指示器 */}
      <div className="px-5 py-3 border-b border-slate-700 bg-slate-900/50">
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-2">
            <StageIcon className="w-5 h-5 text-cyan-400" />
            <span className="font-medium text-white">{data.stage_name || '分析中'}</span>
          </div>
          <span className="text-sm text-cyan-400">{data.progress || 0}%</span>
        </div>
        <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
          <div className="h-full bg-gradient-to-r from-cyan-500 to-purple-500 transition-all duration-700"
            style={{ width: `${data.progress || 0}%` }} />
        </div>
        {/* 阶段进度条 */}
        <div className="flex items-center gap-1 mt-3">
          {['initial', 'proposition', 'variables', 'verification', 'complete'].map((s, i) => (
            <React.Fragment key={s}>
              <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold transition-all ${data.stage === s ? 'bg-cyan-500 text-white scale-110' :
                i < ['initial', 'proposition', 'variables', 'verification', 'complete'].indexOf(data.stage)
                  ? 'bg-green-500 text-white' : 'bg-slate-700 text-gray-500'
                }`}>{i + 1}</div>
              {i < 4 && <div className={`flex-1 h-0.5 ${i < ['initial', 'proposition', 'variables', 'verification', 'complete'].indexOf(data.stage)
                ? 'bg-green-500' : 'bg-slate-700'
                }`} />}
            </React.Fragment>
          ))}
        </div>
      </div>

      <div className="p-5 space-y-4">
        {/* 命题结构 (P ∧ A) → Q */}
        {prop && (prop.P?.length > 0 || prop.A?.length > 0 || prop.Q?.length > 0) && (
          <div className="space-y-3">
            <div className="text-xs text-gray-400 font-medium">📐 命题结构</div>

            {/* P - 前提条件 */}
            <div className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-3">
              <div className="text-xs text-blue-400 mb-2 flex items-center gap-1">
                <span className="w-5 h-5 rounded bg-blue-500/30 flex items-center justify-center font-bold">P</span>
                前提条件
              </div>
              <div className="space-y-1">
                {prop.P?.length > 0 ? prop.P.map((p, i) => (
                  <div key={i} className="text-sm text-blue-200 flex items-start gap-2">
                    <Check className="w-4 h-4 text-blue-400 flex-shrink-0 mt-0.5" />
                    {p}
                  </div>
                )) : <div className="text-sm text-blue-300/50 italic">等待识别...</div>}
              </div>
            </div>

            <div className="flex justify-center"><ArrowDown className="w-4 h-4 text-gray-500" /></div>

            {/* A - 行动 */}
            <div className="bg-purple-500/10 border border-purple-500/30 rounded-xl p-3">
              <div className="text-xs text-purple-400 mb-2 flex items-center gap-1">
                <span className="w-5 h-5 rounded bg-purple-500/30 flex items-center justify-center font-bold">A</span>
                执行行动
              </div>
              <div className="space-y-1">
                {prop.A?.length > 0 ? prop.A.map((a, i) => (
                  <div key={i} className="text-sm text-purple-200 flex items-start gap-2">
                    <Zap className="w-4 h-4 text-purple-400 flex-shrink-0 mt-0.5" />
                    {a}
                  </div>
                )) : <div className="text-sm text-purple-300/50 italic">等待识别...</div>}
              </div>
            </div>

            <div className="flex justify-center"><ArrowDown className="w-4 h-4 text-gray-500" /></div>

            {/* Q - 结果 */}
            <div className="bg-green-500/10 border border-green-500/30 rounded-xl p-3">
              <div className="text-xs text-green-400 mb-2 flex items-center gap-1">
                <span className="w-5 h-5 rounded bg-green-500/30 flex items-center justify-center font-bold">Q</span>
                预期结果
              </div>
              <div className="space-y-1">
                {prop.Q?.length > 0 ? prop.Q.map((q, i) => (
                  <div key={i} className="text-sm text-green-200 flex items-start gap-2">
                    <Target className="w-4 h-4 text-green-400 flex-shrink-0 mt-0.5" />
                    {q}
                  </div>
                )) : <div className="text-sm text-green-300/50 italic">等待识别...</div>}
              </div>
            </div>
          </div>
        )}

        {/* 变量指标 */}
        {variables.length > 0 && (
          <div>
            <div className="text-xs text-gray-400 font-medium mb-2">📊 量化指标</div>
            <div className="space-y-2">
              {variables.map((v, i) => (
                <div key={i} className="flex items-center gap-3 bg-slate-700/50 rounded-lg p-2">
                  <BarChart3 className="w-4 h-4 text-cyan-400" />
                  <div className="flex-1">
                    <div className="text-sm text-white">{v.name}</div>
                    <div className="text-xs text-gray-400">
                      {v.current_value} → {v.target_value}
                    </div>
                  </div>
                  {v.measurable ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : (
                    <AlertCircle className="w-4 h-4 text-yellow-400" />
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* 形式化命题 */}
        {data.formal_proposition && (
          <div className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 border border-cyan-500/30 rounded-xl p-4">
            <div className="text-xs text-cyan-400 mb-2">🔬 形式化命题</div>
            <div className="text-white font-mono text-sm">{data.formal_proposition}</div>
          </div>
        )}

        {/* 缺失元素 */}
        {data.missing_elements?.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {data.missing_elements.map((e, i) => (
              <span key={i} className="px-2 py-1 bg-yellow-500/20 text-yellow-300 rounded-full text-xs">
                ⚠️ {e}
              </span>
            ))}
          </div>
        )}

        {/* 引导消息 */}
        {data.guidance_message && (
          <div className="text-sm text-gray-300 bg-slate-700/30 rounded-lg p-3 border-l-4 border-cyan-500">
            {data.guidance_message}
          </div>
        )}
      </div>
    </div>
  );
}

// ================== 五态节点 ==================
function StateNode({ state, isCurrent, isPassed }) {
  const colors = {
    resource: { bg: 'bg-red-500', border: 'border-red-500', text: 'text-red-400', glow: 'shadow-red-500/30' },
    asset:    { bg: 'bg-amber-500', border: 'border-amber-500', text: 'text-amber-400', glow: 'shadow-amber-500/30' },
    capital:  { bg: 'bg-gray-400', border: 'border-gray-400', text: 'text-gray-300', glow: 'shadow-gray-400/30' },
    cash:     { bg: 'bg-blue-500', border: 'border-blue-500', text: 'text-blue-400', glow: 'shadow-blue-500/30' },
    credit:   { bg: 'bg-green-500', border: 'border-green-500', text: 'text-green-400', glow: 'shadow-green-500/30' },
  };
  const c = colors[state.key] || colors.resource;
  const elements = { resource: '火', asset: '土', capital: '金', cash: '水', credit: '木' };

  return (
    <div className={`flex flex-col items-center gap-1 transition-all ${isCurrent ? 'scale-110' : ''}`}>
      <div className={`w-12 h-12 rounded-xl flex items-center justify-center text-sm font-bold border-2 transition-all
        ${isCurrent ? `${c.bg} text-white shadow-lg ${c.glow}` : isPassed ? `${c.border} ${c.text} bg-slate-800` : 'border-slate-600 text-slate-500 bg-slate-800/50'}`}>
        {elements[state.key]}
      </div>
      <span className={`text-xs font-medium ${isCurrent ? c.text : isPassed ? 'text-gray-300' : 'text-gray-500'}`}>
        {state.name}
      </span>
    </div>
  );
}

// ================== 操作箭头 ==================
function OpArrow({ op, status }) {
  const statusColors = {
    done: 'text-green-400',
    partial: 'text-yellow-400',
    not_done: 'text-red-400',
  };
  const statusIcons = { done: '✅', partial: '⚠️', not_done: '❌' };

  return (
    <div className="flex flex-col items-center gap-0.5">
      <span className="text-xs text-gray-500">{op.name}</span>
      <span className={`text-sm ${statusColors[status] || 'text-gray-600'}`}>
        {statusIcons[status] || '—'} →
      </span>
    </div>
  );
}

// ================== 链式思维面板 ==================
function ChainThinkingPanel({ currentIdea, currentAnalysis, tasks, isLoading: parentLoading, onResult, initialChainData, initialLlmDiagnosis }) {
  const [chainData, setChainData] = useState(initialChainData || null);
  const [llmDiagnosis, setLlmDiagnosis] = useState(initialLlmDiagnosis || null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [manualMode, setManualMode] = useState(false);
  const [manualState, setManualState] = useState('resource');
  const [manualTarget, setManualTarget] = useState('cash');
  const [manualPath, setManualPath] = useState({
    certify: 'not_done', price: 'not_done', monetize: 'not_done', pledge: 'not_done', identify: 'not_done'
  });

  const stateOrder = ['resource', 'asset', 'capital', 'cash', 'credit'];
  const stateNames = { resource: '资源', asset: '资产', capital: '资本', cash: '资金', credit: '资质' };
  const opList = [
    { id: 'certify', name: '确权', from: 'resource', to: 'asset' },
    { id: 'price', name: '定价', from: 'asset', to: 'capital' },
    { id: 'monetize', name: '变现', from: 'capital', to: 'cash' },
    { id: 'pledge', name: '质押', from: 'cash', to: 'credit' },
    { id: 'identify', name: '识别', from: 'credit', to: 'resource' },
  ];

  // 自动诊断
  const runAutoDiagnosis = async () => {
    if (!currentIdea) return;
    setIsLoading(true);
    setError(null);
    setChainData(null);
    setLlmDiagnosis(null);
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 150000); // 2.5分钟超时
      const resp = await fetch('/api/chain-thinking/auto-diagnose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea_text: currentIdea,
          analysis_data: currentAnalysis || {},
          tasks: tasks || []
        }),
        signal: controller.signal
      });
      clearTimeout(timeoutId);
      const data = await resp.json();
      if (data.success) {
        setChainData(data.chain_data);
        setLlmDiagnosis(data.llm_diagnosis);
        onResult?.(data.chain_data, data.llm_diagnosis);
      } else {
        throw new Error(data.detail || '诊断失败');
      }
    } catch (e) {
      if (e.name === 'AbortError') {
        setError('诊断超时（超过2.5分钟），请重试');
      } else {
        setError(e.message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  // 手动诊断
  const runManualDiagnosis = async () => {
    if (!currentIdea) return;
    setIsLoading(true);
    setError(null);
    setChainData(null);
    setLlmDiagnosis(null);
    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 150000);
      const resp = await fetch('/api/chain-thinking/manual-diagnose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          idea_text: currentIdea,
          current_state: manualState,
          target_state: manualTarget,
          path_status: manualPath
        }),
        signal: controller.signal
      });
      clearTimeout(timeoutId);
      const data = await resp.json();
      if (data.success) {
        setChainData(data.chain_data);
        setLlmDiagnosis(data.llm_diagnosis);
        onResult?.(data.chain_data, data.llm_diagnosis);
      } else {
        throw new Error(data.detail || '诊断失败');
      }
    } catch (e) {
      if (e.name === 'AbortError') {
        setError('诊断超时（超过2.5分钟），请重试');
      } else {
        setError(e.message);
      }
    } finally {
      setIsLoading(false);
    }
  };

  const pathStatus = chainData?.path_status || {};
  const currentState = chainData?.current_state || 'resource';
  const currentIdx = stateOrder.indexOf(currentState);

  return (
    <div id="chain-thinking-content" className="flex-1 overflow-y-auto space-y-6 pr-2">
      {/* 头部 */}
      <div className="text-center py-4">
        <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-gradient-to-br from-red-500/20 via-amber-500/20 to-green-500/20 flex items-center justify-center border border-white/5">
          <Link className="w-8 h-8 text-amber-400" />
        </div>
        <h2 className="text-xl font-bold mb-1 bg-gradient-to-r from-red-400 via-amber-400 to-green-400 bg-clip-text text-transparent">
          链式思维诊断
        </h2>
        <p className="text-sm text-gray-400">定位"卡在哪里"，揭示"为什么卡在那里"</p>
      </div>

      {/* 模式切换 */}
      <div className="flex bg-slate-800/50 rounded-xl p-1 max-w-xs mx-auto">
        <button onClick={() => setManualMode(false)}
          className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${!manualMode ? 'bg-white/10 text-white' : 'text-gray-400'}`}>
          自动映射
        </button>
        <button onClick={() => setManualMode(true)}
          className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all ${manualMode ? 'bg-white/10 text-white' : 'text-gray-400'}`}>
          手动诊断
        </button>
      </div>

      {!currentIdea && (
        <div className="text-center py-8 text-gray-500">
          <Activity className="w-10 h-10 mx-auto mb-3 opacity-30" />
          请先在「分析」Tab中输入你的想法
        </div>
      )}

      {currentIdea && !manualMode && (
        <div className="text-center">
          <button onClick={runAutoDiagnosis} disabled={isLoading || parentLoading}
            className="px-6 py-3 bg-gradient-to-r from-amber-500 to-red-500 rounded-xl font-medium disabled:opacity-50 transition-all hover:opacity-90 flex items-center gap-2 mx-auto">
            {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Activity className="w-5 h-5" />}
            {isLoading ? '诊断中...' : '运行价值诊断'}
          </button>
          <p className="text-xs text-gray-500 mt-2">基于命题分析数据自动映射五态</p>
        </div>
      )}

      {/* 手动模式 */}
      {currentIdea && manualMode && (
        <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5 space-y-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block">当前态</label>
            <div className="flex gap-2 flex-wrap">
              {stateOrder.map(s => (
                <button key={s} onClick={() => setManualState(s)}
                  className={`px-3 py-1.5 rounded-lg text-sm transition-all ${manualState === s ? 'bg-amber-500/20 border border-amber-500 text-amber-300' : 'bg-slate-700 text-gray-400'}`}>
                  {stateNames[s]}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-sm text-gray-400 mb-2 block">目标态</label>
            <div className="flex gap-2 flex-wrap">
              {stateOrder.map(s => (
                <button key={s} onClick={() => setManualTarget(s)}
                  className={`px-3 py-1.5 rounded-lg text-sm transition-all ${manualTarget === s ? 'bg-green-500/20 border border-green-500 text-green-300' : 'bg-slate-700 text-gray-400'}`}>
                  {stateNames[s]}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="text-sm text-gray-400 mb-2 block">路径检查</label>
            <div className="space-y-2">
              {opList.map(op => (
                <div key={op.id} className="flex items-center gap-3">
                  <span className="text-sm text-gray-300 w-12">{op.name}</span>
                  <div className="flex gap-1">
                    {[['done', '✅完成'], ['partial', '⚠️部分'], ['not_done', '❌未做']].map(([val, label]) => (
                      <button key={val} onClick={() => setManualPath(p => ({ ...p, [op.id]: val }))}
                        className={`px-2 py-1 rounded text-xs transition-all ${manualPath[op.id] === val ? 'bg-white/20 text-white' : 'bg-slate-700 text-gray-500'}`}>
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
          <button onClick={runManualDiagnosis} disabled={isLoading}
            className="w-full py-3 bg-gradient-to-r from-amber-500 to-red-500 rounded-xl font-medium disabled:opacity-50 transition-all flex items-center justify-center gap-2">
            {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Activity className="w-5 h-5" />}
            {isLoading ? '诊断中...' : '运行诊断'}
          </button>
        </div>
      )}

      {error && (
        <div className="bg-red-900/30 border border-red-500/30 rounded-xl p-4 text-red-200 text-sm">
          {error}
        </div>
      )}

      {/* 诊断结果 */}
      {chainData && (
        <>
          {/* 五态路径图 */}
          <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
            <div className="text-sm text-gray-400 mb-4 flex items-center gap-2">
              <Link className="w-4 h-4" /> 五态路径
            </div>
            <div className="flex items-center justify-between">
              {stateOrder.map((s, i) => (
                <React.Fragment key={s}>
                  <StateNode
                    state={{ key: s, name: stateNames[s] }}
                    isCurrent={currentState === s}
                    isPassed={i < currentIdx}
                  />
                  {i < 4 && <OpArrow op={opList[i]} status={pathStatus[opList[i].id]} />}
                </React.Fragment>
              ))}
            </div>
          </div>

          {/* 跳步警告 */}
          {chainData.skips?.length > 0 && (
            <div className="bg-yellow-900/20 border border-yellow-500/30 rounded-2xl p-5">
              <div className="flex items-center gap-2 mb-3">
                <AlertTriangle className="w-5 h-5 text-yellow-400" />
                <span className="font-medium text-yellow-300">检测到跳步</span>
              </div>
              <div className="space-y-2">
                {chainData.skips.map((skip, i) => (
                  <div key={i} className="text-sm text-yellow-200 bg-yellow-500/10 rounded-lg px-3 py-2">
                    {skip.message}
                  </div>
                ))}
              </div>
              <p className="text-xs text-yellow-300/60 mt-3">
                跳步不一定是你蠢。更可能是：被你跳过的那一步，你没有权力去做。
              </p>
            </div>
          )}

          {/* 卡点 */}
          {chainData.first_block && (
            <div className="bg-red-900/20 border border-red-500/30 rounded-2xl p-5">
              <div className="flex items-center gap-2 mb-2">
                <Shield className="w-5 h-5 text-red-400" />
                <span className="font-medium text-red-300">第一个卡点：{chainData.first_block_name}</span>
              </div>
            </div>
          )}
        </>
      )}

      {/* LLM错误 */}
      {llmDiagnosis?.error && (
        <div className="bg-red-900/30 border border-red-500/30 rounded-xl p-4 text-red-200 text-sm">
          LLM诊断错误：{llmDiagnosis.error}
        </div>
      )}

      {/* LLM原始响应（JSON解析失败时显示） */}
      {llmDiagnosis?.raw_response && (
        <div className="bg-slate-800/50 rounded-2xl p-5 border border-yellow-500/30">
          <div className="text-sm text-yellow-400 mb-2 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4" /> LLM返回了非标准格式
          </div>
          <pre className="text-xs text-gray-300 whitespace-pre-wrap overflow-auto max-h-60">
            {llmDiagnosis.raw_response}
          </pre>
        </div>
      )}

      {/* LLM 深度诊断结果 */}
      {llmDiagnosis && !llmDiagnosis.error && !llmDiagnosis.raw_response && (
        <div className="space-y-4">
          {/* 诊断结论 */}
          {llmDiagnosis.diagnosis && (
            <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
              <div className="text-sm text-gray-400 mb-3 flex items-center gap-2">
                <Eye className="w-4 h-4" /> 诊断结论
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex gap-2">
                  <span className="text-gray-500 shrink-0">当前态：</span>
                  <span className="text-white">{llmDiagnosis.diagnosis.current_state}</span>
                </div>
                <div className="flex gap-2">
                  <span className="text-gray-500 shrink-0">目标态：</span>
                  <span className="text-green-300">{llmDiagnosis.diagnosis.target_state}</span>
                </div>
                {llmDiagnosis.diagnosis.block_reason && (
                  <div className="bg-slate-700/50 rounded-lg p-3 mt-2 text-gray-300 border-l-4 border-red-500">
                    {llmDiagnosis.diagnosis.block_reason}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 权力地图 */}
          {llmDiagnosis.power_map?.length > 0 && (
            <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
              <div className="text-sm text-gray-400 mb-3 flex items-center gap-2">
                <Shield className="w-4 h-4" /> 权力地图
              </div>
              <div className="space-y-2">
                {llmDiagnosis.power_map.map((node, i) => (
                  <div key={i} className="bg-slate-700/50 rounded-lg p-3 text-sm">
                    <div className="font-medium text-white mb-1">{node.node}</div>
                    <div className="text-gray-400">控制：{node.controls}</div>
                    {node.benefits_from && (
                      <div className="text-yellow-300/80">获益于：{node.benefits_from}</div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 处方 */}
          {llmDiagnosis.prescription && (
            <div className="bg-gradient-to-br from-purple-900/30 to-blue-900/30 rounded-2xl p-5 border border-purple-500/20">
              <div className="text-sm text-gray-400 mb-3 flex items-center gap-2">
                <TrendingUp className="w-4 h-4" /> 处方
              </div>
              <div className="space-y-3">
                {llmDiagnosis.prescription.operation?.length > 0 && (
                  <div>
                    <div className="text-xs text-purple-400 mb-1 font-medium">操作层</div>
                    {llmDiagnosis.prescription.operation.map((item, i) => (
                      <div key={i} className="text-sm text-gray-300 flex gap-2 mb-1">
                        <span className="text-purple-400">•</span>{item}
                      </div>
                    ))}
                  </div>
                )}
                {llmDiagnosis.prescription.power?.length > 0 && (
                  <div>
                    <div className="text-xs text-blue-400 mb-1 font-medium">权力层</div>
                    {llmDiagnosis.prescription.power.map((item, i) => (
                      <div key={i} className="text-sm text-gray-300 flex gap-2 mb-1">
                        <span className="text-blue-400">•</span>{item}
                      </div>
                    ))}
                  </div>
                )}
                {llmDiagnosis.prescription.ai && (
                  <div>
                    <div className="text-xs text-cyan-400 mb-1 font-medium">AI层</div>
                    {llmDiagnosis.prescription.ai.execute && (
                      <div className="text-sm text-gray-300 flex gap-2 mb-1">
                        <span className="text-cyan-400">AI执行：</span>{llmDiagnosis.prescription.ai.execute}
                      </div>
                    )}
                    {llmDiagnosis.prescription.ai.human_judge && (
                      <div className="text-sm text-gray-300 flex gap-2 mb-1">
                        <span className="text-amber-400">人判断：</span>{llmDiagnosis.prescription.ai.human_judge}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* 风险 */}
          {llmDiagnosis.risks?.length > 0 && (
            <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
              <div className="text-sm text-gray-400 mb-3">风险</div>
              {llmDiagnosis.risks.map((risk, i) => (
                <div key={i} className="text-sm text-red-300/80 flex gap-2 mb-1">
                  <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />{risk}
                </div>
              ))}
            </div>
          )}

          {/* 验证条件 */}
          {llmDiagnosis.verification && (
            <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
              <div className="text-sm text-gray-400 mb-2">验证条件</div>
              <div className="text-sm text-green-300">{llmDiagnosis.verification.signal}</div>
              <div className="text-xs text-gray-500 mt-1">回检时间：{llmDiagnosis.verification.timeframe}</div>
            </div>
          )}
        </div>
      )}

      {/* LLM 原始响应（解析失败时） */}
      {llmDiagnosis?.raw_response && (
        <div className="bg-slate-800/50 rounded-2xl p-5 border border-white/5">
          <div className="text-sm text-gray-300 whitespace-pre-wrap">{llmDiagnosis.raw_response}</div>
        </div>
      )}
      {llmDiagnosis?.error && (
        <div className="bg-red-900/30 border border-red-500/30 rounded-xl p-4 text-red-200 text-sm">
          LLM诊断失败：{llmDiagnosis.error}
        </div>
      )}

      {/* PDF导出按钮 */}
      {(chainData || llmDiagnosis) && (
        <div className="text-center pt-2 pb-4">
          <button onClick={() => exportToPDF('chain-thinking-content', `链式思维诊断_${currentIdea?.slice(0, 10) || '报告'}`)}
            className="px-5 py-2.5 bg-slate-700 hover:bg-slate-600 rounded-xl text-sm font-medium transition-all flex items-center gap-2 mx-auto border border-white/10">
            <Download className="w-4 h-4" /> 导出PDF报告
          </button>
        </div>
      )}
    </div>
  );
}

// ================== PDF 导出 ==================
function exportToPDF(elementId, filename = '诊断报告') {
  const element = document.getElementById(elementId);
  if (!element) return;

  const opt = {
    margin: [10, 10, 10, 10],
    filename: `${filename}_${new Date().toLocaleDateString('zh-CN')}.pdf`,
    image: { type: 'jpeg', quality: 0.95 },
    html2canvas: { scale: 2, useCORS: true, backgroundColor: '#0a0f1a' },
    jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
  };

  html2pdf().set(opt).from(element).save();
}

// ================== 项目管理弹窗 ==================
function ProjectManagerModal({ isOpen, onClose, onLoad, currentState }) {
  const [projects, setProjects] = useState([]);
  const [saveName, setSaveName] = useState('');
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(false);
  const [activeMode, setActiveMode] = useState('save'); // save | load
  const [currentProjectId, setCurrentProjectId] = useState(null);

  useEffect(() => {
    if (isOpen) {
      fetch('/api/project/list').then(r => r.json()).then(d => {
        setProjects(d.projects || []);
      }).catch(() => {});

      if (currentState?.idea) {
        setSaveName(currentState.idea.slice(0, 20) || '未命名项目');
      }
    }
  }, [isOpen, currentState?.idea]);

  const handleSave = async () => {
    if (!saveName.trim()) return;
    setSaving(true);
    try {
      const resp = await fetch('/api/project/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: currentProjectId,
          name: saveName.trim(),
          idea: currentState.idea || '',
          messages: currentState.messages || [],
          analysis: currentState.analysis || null,
          analysis_history: currentState.analysisHistory || [],
          tasks: currentState.tasks || [],
          chain_data: currentState.chainData || null,
          llm_diagnosis: currentState.llmDiagnosis || null,
        })
      });
      const data = await resp.json();
      if (data.success) {
        setCurrentProjectId(data.project_id);
        // 刷新列表
        const listResp = await fetch('/api/project/list');
        const listData = await listResp.json();
        setProjects(listData.projects || []);
        setActiveMode('load');
      }
    } catch (e) {
      console.error('保存失败:', e);
    } finally {
      setSaving(false);
    }
  };

  const handleLoad = async (projectId) => {
    setLoading(true);
    try {
      const resp = await fetch(`/api/project/load/${projectId}`);
      const data = await resp.json();
      if (data.success && data.project) {
        setCurrentProjectId(projectId);
        onLoad(data.project);
        onClose();
      }
    } catch (e) {
      console.error('加载失败:', e);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (projectId) => {
    try {
      await fetch(`/api/project/delete/${projectId}`, { method: 'DELETE' });
      setProjects(prev => prev.filter(p => p.id !== projectId));
      if (currentProjectId === projectId) setCurrentProjectId(null);
    } catch (e) {
      console.error('删除失败:', e);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-slate-900 rounded-2xl border border-white/10 w-full max-w-lg max-h-[80vh] flex flex-col">
        {/* 头部 */}
        <div className="flex items-center justify-between p-5 border-b border-white/5">
          <h3 className="font-bold text-lg">项目管理</h3>
          <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-lg"><X className="w-5 h-5" /></button>
        </div>

        {/* 模式切换 */}
        <div className="px-5 pt-4">
          <div className="flex bg-slate-800/50 rounded-xl p-1">
            <button onClick={() => setActiveMode('save')}
              className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all flex items-center justify-center gap-2 ${activeMode === 'save' ? 'bg-white/10 text-white' : 'text-gray-400'}`}>
              <Save className="w-4 h-4" /> 保存
            </button>
            <button onClick={() => setActiveMode('load')}
              className={`flex-1 py-2 rounded-lg text-sm font-medium transition-all flex items-center justify-center gap-2 ${activeMode === 'load' ? 'bg-white/10 text-white' : 'text-gray-400'}`}>
              <FolderOpen className="w-4 h-4" /> 加载
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {activeMode === 'save' && (
            <div className="space-y-4">
              <div>
                <label className="text-sm text-gray-400 mb-2 block">项目名称</label>
                <input value={saveName} onChange={e => setSaveName(e.target.value)}
                  placeholder="给项目起个名字..."
                  className="w-full bg-slate-800 border border-white/10 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-cyan-500/50" />
              </div>
              {currentProjectId && (
                <div className="text-xs text-gray-500 flex items-center gap-1">
                  <RefreshCw className="w-3 h-3" /> 将更新已有项目（ID: {currentProjectId}）
                </div>
              )}
              <div className="bg-slate-800/50 rounded-xl p-4 space-y-2 text-sm">
                <div className="text-gray-400">将保存的内容：</div>
                <div className="flex items-center gap-2 text-gray-300">
                  <Check className="w-4 h-4 text-green-400" /> 想法与对话记录
                </div>
                <div className="flex items-center gap-2 text-gray-300">
                  <Check className="w-4 h-4 text-green-400" /> 命题分析结果
                </div>
                <div className="flex items-center gap-2 text-gray-300">
                  <Check className="w-4 h-4 text-green-400" /> 任务与进度
                </div>
                <div className="flex items-center gap-2 text-gray-300">
                  <Check className="w-4 h-4 text-green-400" /> 链式思维诊断
                </div>
              </div>
              <button onClick={handleSave} disabled={saving || !saveName.trim() || !currentState?.idea}
                className="w-full py-3 bg-gradient-to-r from-cyan-500 to-purple-500 rounded-xl font-medium disabled:opacity-50 transition-all flex items-center justify-center gap-2">
                {saving ? <Loader2 className="w-5 h-5 animate-spin" /> : <Save className="w-5 h-5" />}
                {saving ? '保存中...' : currentProjectId ? '更新项目' : '保存项目'}
              </button>
              {!currentState?.idea && (
                <p className="text-xs text-yellow-400 text-center">请先在分析Tab中输入想法</p>
              )}
            </div>
          )}

          {activeMode === 'load' && (
            <div className="space-y-3">
              {projects.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <FolderOpen className="w-10 h-10 mx-auto mb-3 opacity-30" />
                  还没有保存过项目
                </div>
              ) : (
                projects.map(p => (
                  <div key={p.id}
                    className={`bg-slate-800/50 rounded-xl p-4 border transition-all hover:border-cyan-500/30 ${currentProjectId === p.id ? 'border-cyan-500/50' : 'border-white/5'}`}>
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-white truncate">{p.name}</div>
                        <div className="text-xs text-gray-500 mt-1 truncate">{p.idea}</div>
                        <div className="flex items-center gap-3 mt-2 text-xs text-gray-500">
                          {p.task_count > 0 && <span>{p.task_count}个任务</span>}
                          {p.has_diagnosis && <span className="text-amber-400">已诊断</span>}
                          <span>{new Date(p.updated_at).toLocaleDateString('zh-CN')}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-1 ml-3 shrink-0">
                        <button onClick={() => handleLoad(p.id)} disabled={loading}
                          className="p-2 hover:bg-cyan-500/20 rounded-lg text-cyan-400 transition-all" title="加载">
                          {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <FolderOpen className="w-4 h-4" />}
                        </button>
                        <button onClick={() => handleDelete(p.id)}
                          className="p-2 hover:bg-red-500/20 rounded-lg text-gray-500 hover:text-red-400 transition-all" title="删除">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ================== 主应用 ==================
export default function IdeaNavigatorSystem() {
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [currentIdea, setCurrentIdea] = useState('');
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [activeTab, setActiveTab] = useState('chat');
  const [showSettings, setShowSettings] = useState(false);
  const [showProjectManager, setShowProjectManager] = useState(false);
  const [currentProjectId, setCurrentProjectId] = useState(null);
  const [apiStatus, setApiStatus] = useState(null);
  // 链式思维诊断结果（从 ChainThinkingPanel 提升到此层，用于保存/加载）
  const [savedChainData, setSavedChainData] = useState(null);
  const [savedLlmDiagnosis, setSavedLlmDiagnosis] = useState(null);

  const chatEndRef = useRef(null);
  const inputRef = useRef(null);

  // 加载项目回调
  const handleLoadProject = useCallback((project) => {
    setCurrentIdea(project.idea || '');
    setMessages(project.messages || []);
    setCurrentAnalysis(project.analysis || null);
    setAnalysisHistory(project.analysis_history || []);
    setTasks(project.tasks || []);
    setSavedChainData(project.chain_data || null);
    setSavedLlmDiagnosis(project.llm_diagnosis || null);
    setCurrentProjectId(project.id);
    if (project.tasks?.length > 0) setActiveTab('tasks');
    else if (project.messages?.length > 0) setActiveTab('chat');
  }, []);

  // 链式诊断结果回传（从ChainThinkingPanel到主组件）
  const handleChainResult = useCallback((chainData, llmDiagnosis) => {
    setSavedChainData(chainData);
    setSavedLlmDiagnosis(llmDiagnosis);
  }, []);

  const suggestions = [
    "🚀 我想创业",
    "📚 我想学编程",
    "💪 我想减肥",
    "💰 我想理财"
  ];

  const hasCheckedRef = useRef(false);
  useEffect(() => {
    fetch('/api/llm/status').then(r => r.json()).then(d => {
      setApiStatus(d);
      if (!hasCheckedRef.current && (d.status === 'not_configured' || d.status === 'error')) {
        setShowSettings(true);
      }
      hasCheckedRef.current = true;
    }).catch(() => {
      setApiStatus({ status: 'error' });
      if (!hasCheckedRef.current) setShowSettings(true);
      hasCheckedRef.current = true;
    });
  }, [showSettings]);

  useEffect(() => { chatEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);
  useEffect(() => { inputRef.current?.focus(); }, []);

  const addMessage = (role, content, extra = {}) => {
    setMessages(prev => [...prev, { id: Date.now(), role, content, ...extra }]);
  };

  // 深度分析 - 命题逻辑引导
  const handleDeepAnalyze = async (text) => {
    setIsLoading(true);
    if (!currentIdea) setCurrentIdea(text);
    addMessage('user', text);

    try {
      const response = await fetch('/api/llm/deep-analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ idea_text: currentIdea || text, analysis_history: analysisHistory })
      });
      const data = await response.json();

      if (data.success && data.data) {
        const r = data.data;
        setCurrentAnalysis(r);

        // 记录对话历史
        if (r.next_question) {
          setAnalysisHistory(prev => [...prev, { question: r.next_question.question }]);
        }

        addMessage('assistant', '', { type: 'proposition', data: r });
      } else {
        throw new Error(data.detail || '分析失败');
      }
    } catch (error) {
      addMessage('assistant', `❌ ${error.message}`, { type: 'error' });
    } finally {
      setIsLoading(false);
    }
  };

  // 回答问题
  const handleAnswer = async (answer) => {
    // 更新历史记录
    setAnalysisHistory(prev => {
      const updated = [...prev];
      if (updated.length > 0) {
        updated[updated.length - 1].answer = answer;
      }
      return updated;
    });

    await handleDeepAnalyze(answer);
  };

  // 生成任务
  const handleGenerateTasks = async () => {
    setIsLoading(true);
    addMessage('user', '开始执行规划 🚀');

    try {
      const prop = currentAnalysis?.current_understanding?.proposition;
      const goal = currentAnalysis?.formal_proposition ||
        `${prop?.P?.join('、')} → ${prop?.A?.join('、')} → ${prop?.Q?.join('、')}`;

      const response = await fetch('/api/llm/decompose', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          specification: { goal_state: goal, success_criteria: [], deadline_months: 3, assumptions: [] }
        })
      });
      const data = await response.json();

      if (data.success && data.data?.tasks) {
        const newTasks = data.data.tasks.map((t, idx) => ({
          id: `T${idx + 1}`, name: t.name, description: t.description,
          estimated: t.estimated_hours || 8, progress: 0, subtasks: null, status: 'pending'
        }));
        setTasks(newTasks);
        setActiveTab('tasks');
        addMessage('assistant', '', { type: 'tasks', data: newTasks });
      }
    } catch (error) {
      addMessage('assistant', '生成计划时出错。');
    } finally {
      setIsLoading(false);
    }
  };

  const handleSend = async () => {
    if (!inputText.trim() || isLoading) return;
    const text = inputText.trim();
    setInputText('');
    await handleDeepAnalyze(text);
  };

  const handleExpandTask = async (task) => {
    try {
      const response = await fetch('/api/llm/decompose-task', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task: { name: task.name, description: task.description } })
      });
      const data = await response.json();
      if (data.success && data.data?.subtasks) {
        setTasks(prev => prev.map(t => t.id === task.id ? { ...t, subtasks: data.data.subtasks, expanded: true } : t));
      }
    } catch (error) { console.error('分解任务失败:', error); }
  };

  const updateProgress = (taskId, progress) => {
    setTasks(prev => prev.map(t =>
      t.id === taskId ? { ...t, progress, status: progress >= 1 ? 'completed' : progress > 0 ? 'in_progress' : 'pending' } : t
    ));
  };

  const totalProgress = useMemo(() => {
    if (!tasks.length) return 0;
    return tasks.reduce((s, t) => s + t.progress, 0) / tasks.length;
  }, [tasks]);

  // 渲染消息
  const renderMessage = (msg) => {
    if (msg.role === 'user') {
      return (
        <div key={msg.id} className="flex justify-end animate-slideUp">
          <div className="max-w-[70%] bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl rounded-tr-md px-5 py-3 text-white shadow-lg">
            {msg.content}
          </div>
        </div>
      );
    }

    if (msg.type === 'error') {
      return (
        <div key={msg.id} className="animate-slideUp">
          <div className="bg-red-900/30 border border-red-500/30 rounded-2xl px-5 py-3 text-red-200">
            {msg.content}
            <button onClick={() => setShowSettings(true)} className="ml-2 underline text-red-300">配置 API</button>
          </div>
        </div>
      );
    }

    if (msg.type === 'proposition') {
      const d = msg.data;
      return (
        <div key={msg.id} className="animate-slideUp space-y-4">
          <PropositionCard data={d} />

          {/* 下一个问题 */}
          {d.next_question && d.stage !== 'complete' && (
            <div className="bg-gradient-to-r from-purple-900/30 to-pink-900/30 rounded-2xl p-5 border border-purple-500/20">
              <div className="text-xs text-purple-400 mb-2">💬 {d.next_question.purpose}</div>
              <div className="text-white font-medium mb-4">{d.next_question.question}</div>
              <QuestionInput onSubmit={handleAnswer} />
            </div>
          )}

          {/* 完成状态 */}
          {d.stage === 'complete' && d.is_verifiable && (
            <div className="text-center py-4">
              <button onClick={handleGenerateTasks}
                className="px-8 py-4 bg-gradient-to-r from-green-500 to-emerald-500 rounded-2xl font-semibold text-lg shadow-lg shadow-green-500/20 hover:scale-105 transition-all flex items-center gap-3 mx-auto">
                <Rocket className="w-6 h-6" /> 生成执行计划 <ArrowRight className="w-5 h-5" />
              </button>
            </div>
          )}
        </div>
      );
    }

    if (msg.type === 'tasks') {
      return (
        <div key={msg.id} className="animate-slideUp">
          <div className="bg-slate-800/80 rounded-2xl p-5 border border-purple-500/30">
            <div className="flex items-center gap-3 mb-4">
              <GitBranch className="w-6 h-6 text-purple-400" />
              <div className="text-lg font-bold text-white">执行计划已生成</div>
            </div>
            <div className="space-y-2">
              {msg.data.slice(0, 4).map((t, i) => (
                <div key={i} className="flex items-center gap-3 p-3 bg-slate-700/50 rounded-lg">
                  <div className="w-8 h-8 rounded-lg bg-purple-500/20 flex items-center justify-center text-purple-300 font-bold text-sm">{i + 1}</div>
                  <div className="flex-1">
                    <div className="text-white text-sm font-medium">{t.name}</div>
                    <div className="text-xs text-gray-400">{t.estimated}小时</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      );
    }

    return (
      <div key={msg.id} className="animate-slideUp">
        <div className="flex gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
            <Bot className="w-5 h-5 text-white" />
          </div>
          <div className="bg-slate-800/80 rounded-2xl rounded-tl-md px-5 py-3 text-gray-200 max-w-[80%]">
            {msg.content}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="h-screen bg-[#0a0f1a] text-white flex flex-col overflow-hidden">
      <div className="fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute top-0 left-1/4 w-[600px] h-[600px] bg-blue-500/10 rounded-full blur-[120px]" />
        <div className="absolute bottom-0 right-1/4 w-[500px] h-[500px] bg-purple-500/10 rounded-full blur-[120px]" />
      </div>

      <header className="relative z-10 px-6 py-4 border-b border-white/5">
        <div className="max-w-4xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-400 to-purple-500 flex items-center justify-center">
              <Brain className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-lg">IdeaNavigator</h1>
              <p className="text-xs text-gray-500">想法 → 命题 → 验证 → 执行</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex bg-slate-800/50 rounded-xl p-1">
              <button onClick={() => setActiveTab('chat')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${activeTab === 'chat' ? 'bg-white/10 text-white' : 'text-gray-400 hover:text-white'}`}>
                <MessageSquare className="w-4 h-4 inline mr-2" />分析
              </button>
              <button onClick={() => setActiveTab('tasks')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 ${activeTab === 'tasks' ? 'bg-white/10 text-white' : 'text-gray-400 hover:text-white'}`}>
                <GitBranch className="w-4 h-4" />任务
                {tasks.length > 0 && <span className="px-1.5 py-0.5 bg-purple-500 rounded text-[10px]">{tasks.length}</span>}
              </button>
              <button onClick={() => setActiveTab('chain')}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 ${activeTab === 'chain' ? 'bg-white/10 text-white' : 'text-gray-400 hover:text-white'}`}>
                <Link className="w-4 h-4" />诊断
              </button>
            </div>
            <div className="flex items-center gap-1">
              <button onClick={() => setShowProjectManager(true)}
                className="p-2 rounded-lg transition-all text-gray-400 hover:text-white hover:bg-white/10" title="项目管理">
                <FolderOpen className="w-5 h-5" />
              </button>
              <button onClick={() => setShowSettings(true)}
                className={`p-2 rounded-lg transition-all flex items-center gap-2 ${apiStatus?.status === 'connected' ? 'bg-green-500/10 text-green-400' : 'bg-yellow-500/10 text-yellow-400'}`}>
                <Settings className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="relative z-10 flex-1 overflow-hidden">
        <div className="max-w-4xl mx-auto h-full flex flex-col p-6">
          {activeTab === 'chat' && (
            <>
              <div className="flex-1 overflow-y-auto space-y-4 pr-2">
                {messages.length === 0 && (
                  <div className="text-center py-12">
                    <div className="w-20 h-20 mx-auto mb-6 rounded-3xl bg-gradient-to-br from-cyan-500/20 to-purple-500/20 flex items-center justify-center border border-white/5">
                      <Lightbulb className="w-10 h-10 text-cyan-400" />
                    </div>
                    <h2 className="text-2xl font-bold mb-3 bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
                      将想法变成可验证的命题
                    </h2>
                    <p className="text-gray-400 mb-6 max-w-md mx-auto text-sm">
                      我会引导你一步步把模糊的想法转化为精确的命题逻辑：<br />
                      <span className="text-cyan-400">前提条件(P)</span> +
                      <span className="text-purple-400"> 行动(A)</span> →
                      <span className="text-green-400"> 结果(Q)</span>
                    </p>

                    {apiStatus?.status !== 'connected' && (
                      <div className="mb-6 inline-flex items-center gap-2 px-4 py-2 bg-yellow-500/10 border border-yellow-500/30 rounded-full text-yellow-300 text-sm">
                        <AlertCircle className="w-4 h-4" /> 请先 <button onClick={() => setShowSettings(true)} className="underline">配置 API</button>
                      </div>
                    )}

                    <div className="flex flex-wrap justify-center gap-2">
                      {suggestions.map((s, i) => (
                        <button key={i} onClick={() => setInputText(s.replace(/^[^\s]+\s/, ''))}
                          className="px-4 py-2 bg-white/5 hover:bg-white/10 border border-white/10 rounded-full text-sm text-gray-300 transition-all hover:scale-105">
                          {s}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {messages.map(renderMessage)}

                {isLoading && (
                  <div className="flex gap-3 animate-slideUp">
                    <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 flex items-center justify-center">
                      <Loader2 className="w-5 h-5 text-white animate-spin" />
                    </div>
                    <div className="bg-slate-800/80 rounded-2xl px-5 py-3">
                      <div className="flex items-center gap-2 text-gray-400">
                        <span className="w-2 h-2 bg-cyan-400 rounded-full animate-pulse" />
                        <span className="w-2 h-2 bg-cyan-400 rounded-full animate-pulse" style={{ animationDelay: '0.2s' }} />
                        <span className="w-2 h-2 bg-cyan-400 rounded-full animate-pulse" style={{ animationDelay: '0.4s' }} />
                        <span className="ml-2">正在分析构建命题...</span>
                      </div>
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>

              <div className="mt-4">
                <div className="bg-slate-800/50 backdrop-blur border border-white/10 rounded-2xl p-2 flex gap-2">
                  <input ref={inputRef} value={inputText} onChange={(e) => setInputText(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSend()}
                    placeholder="告诉我你的想法..."
                    className="flex-1 bg-transparent px-4 py-3 text-white placeholder-gray-500 focus:outline-none" />
                  <button onClick={handleSend} disabled={!inputText.trim() || isLoading}
                    className="px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 rounded-xl font-medium disabled:opacity-50 transition-all hover:opacity-90 flex items-center gap-2">
                    {isLoading ? <Loader2 className="w-5 h-5 animate-spin" /> : <Send className="w-5 h-5" />}
                  </button>
                </div>
              </div>
            </>
          )}

          {activeTab === 'tasks' && (
            <div id="tasks-content" className="flex-1 overflow-y-auto">
              {tasks.length === 0 ? (
                <div className="text-center py-20">
                  <GitBranch className="w-16 h-16 mx-auto mb-4 text-gray-600" />
                  <p className="text-gray-400">完成命题构建后将在这里生成任务</p>
                  <button onClick={() => setActiveTab('chat')} className="mt-4 text-cyan-400 hover:underline">返回分析</button>
                </div>
              ) : (
                <>
                  <div className="bg-gradient-to-r from-purple-900/50 to-pink-900/50 rounded-2xl p-6 mb-6 border border-purple-500/20">
                    <div className="flex justify-between items-center mb-4">
                      <div>
                        <div className="text-lg font-bold">执行进度</div>
                        <div className="text-sm text-gray-400">{tasks.filter(t => t.status === 'completed').length} / {tasks.length} 任务完成</div>
                      </div>
                      <div className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
                        {Math.round(totalProgress * 100)}%
                      </div>
                    </div>
                    <div className="h-3 bg-slate-700 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-cyan-500 via-purple-500 to-pink-500 rounded-full transition-all duration-700"
                        style={{ width: `${totalProgress * 100}%` }} />
                    </div>
                  </div>
                  <div className="space-y-3">
                    {tasks.map((task) => (
                      <TaskCard key={task.id} task={task} onExpand={() => handleExpandTask(task)} onProgress={(p) => updateProgress(task.id, p)} />
                    ))}
                  </div>
                  <div className="text-center pt-4 pb-2">
                    <button onClick={() => exportToPDF('tasks-content', `执行计划_${currentIdea?.slice(0, 10) || '任务'}`)}
                      className="px-5 py-2.5 bg-slate-700 hover:bg-slate-600 rounded-xl text-sm font-medium transition-all flex items-center gap-2 mx-auto border border-white/10">
                      <Download className="w-4 h-4" /> 导出任务PDF
                    </button>
                  </div>
                </>
              )}
            </div>
          )}

          {activeTab === 'chain' && (
            <ChainThinkingPanel
              currentIdea={currentIdea}
              currentAnalysis={currentAnalysis}
              tasks={tasks}
              isLoading={isLoading}
              onResult={handleChainResult}
              initialChainData={savedChainData}
              initialLlmDiagnosis={savedLlmDiagnosis}
            />
          )}
        </div>
      </main>

      <footer className="relative z-10 text-center py-3 text-xs text-gray-600 border-t border-white/5">
        (P ∧ A) → Q · 命题逻辑 × 链式思维 · 想法导航 + 价值诊断
      </footer>

      <SettingsModal isOpen={showSettings} onClose={() => setShowSettings(false)} />
      <ProjectManagerModal
        isOpen={showProjectManager}
        onClose={() => setShowProjectManager(false)}
        onLoad={handleLoadProject}
        currentState={{
          idea: currentIdea,
          messages,
          analysis: currentAnalysis,
          analysisHistory: analysisHistory,
          tasks,
          chainData: savedChainData,
          llmDiagnosis: savedLlmDiagnosis,
        }}
      />

      <style>{`
        @keyframes slideUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
        .animate-slideUp { animation: slideUp 0.4s ease-out; }
      `}</style>
    </div>
  );
}

// ================== 问题输入 ==================
function QuestionInput({ onSubmit }) {
  const [answer, setAnswer] = useState('');
  return (
    <div className="flex gap-2">
      <input value={answer} onChange={(e) => setAnswer(e.target.value)}
        onKeyPress={(e) => e.key === 'Enter' && answer && (onSubmit(answer), setAnswer(''))}
        placeholder="输入你的回答..."
        className="flex-1 bg-slate-800/50 border border-slate-600 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-purple-500" />
      <button onClick={() => answer && (onSubmit(answer), setAnswer(''))} disabled={!answer}
        className="px-6 py-3 bg-purple-500 text-white rounded-xl font-medium disabled:opacity-50 hover:bg-purple-600 transition-all">
        回答
      </button>
    </div>
  );
}

// ================== 任务卡片 ==================
function TaskCard({ task, onExpand, onProgress }) {
  const [isExpanded, setIsExpanded] = useState(task.expanded || false);
  const [loading, setLoading] = useState(false);
  const progress = Math.round(task.progress * 100);

  const handleExpand = async () => {
    if (task.subtasks) { setIsExpanded(!isExpanded); }
    else { setLoading(true); await onExpand(); setLoading(false); setIsExpanded(true); }
  };

  return (
    <div className="bg-slate-800/50 backdrop-blur rounded-xl border border-white/5 overflow-hidden">
      <div className="p-4">
        <div className="flex items-center gap-3">
          <button onClick={handleExpand} className="w-8 h-8 rounded-lg bg-slate-700/50 flex items-center justify-center hover:bg-slate-700 transition-all">
            {loading ? <Loader2 className="w-4 h-4 animate-spin text-cyan-400" /> :
              isExpanded ? <ChevronDown className="w-4 h-4 text-gray-400" /> : <ChevronRight className="w-4 h-4 text-gray-400" />}
          </button>
          <div className="flex-1">
            <div className="font-medium text-white">{task.name}</div>
            <div className="text-xs text-gray-400 flex items-center gap-2">
              <Clock className="w-3 h-3" /> {task.estimated}h
              {task.subtasks && <span className="text-cyan-400">· {task.subtasks.length} 子任务</span>}
            </div>
          </div>
          <div className="text-lg font-bold text-white">{progress}%</div>
        </div>
        <div className="mt-3 flex items-center gap-2">
          <div className="flex-1 h-2 bg-slate-700 rounded-full overflow-hidden">
            <div className={`h-full rounded-full transition-all duration-500 ${progress >= 100 ? 'bg-green-500' : 'bg-gradient-to-r from-cyan-500 to-purple-500'}`}
              style={{ width: `${progress}%` }} />
          </div>
          <div className="flex gap-1">
            {[0, 25, 50, 75, 100].map(p => (
              <button key={p} onClick={() => onProgress(p / 100)}
                className={`w-7 h-6 rounded text-xs transition-all ${progress >= p ? 'bg-cyan-500/30 text-cyan-300' : 'bg-slate-700 text-gray-500 hover:bg-slate-600'}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
      </div>
      {isExpanded && task.subtasks && (
        <div className="border-t border-white/5 bg-slate-900/30 p-4 space-y-2">
          {task.subtasks.map((st, i) => (
            <div key={i} className="flex items-center gap-3 p-3 bg-slate-800/50 rounded-lg">
              <div className="w-6 h-6 rounded bg-purple-500/20 flex items-center justify-center text-purple-300 text-xs font-bold">{i + 1}</div>
              <div className="flex-1">
                <div className="text-sm text-white">{st.name}</div>
                <div className="text-xs text-gray-500">{st.estimated_minutes || 30}分钟</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
