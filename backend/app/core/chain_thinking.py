"""
链式思维诊断引擎 - Chain Thinking Diagnosis Engine
五态循环 × 权力归因 × AI沉淀
"""

import json
from typing import Dict, List, Optional
from .llm_service import get_llm_service, ChatMessage

# 五态定义
FIVE_STATES = {
    "resource": {"name": "资源", "element": "火", "color": "#ef4444", "question": "它有清晰的边界吗？"},
    "asset":    {"name": "资产", "element": "土", "color": "#f59e0b", "question": "别人能给它一个价格吗？"},
    "capital":  {"name": "资本", "element": "金", "color": "#a3a3a3", "question": "它能马上变成钱/行动吗？"},
    "cash":     {"name": "资金", "element": "水", "color": "#3b82f6", "question": "收益沉淀为信用/经验了吗？"},
    "credit":   {"name": "资质", "element": "木", "color": "#22c55e", "question": "你能凭积累发现新资源吗？"},
}

# 五操作定义
FIVE_OPERATIONS = [
    {"id": "certify",  "name": "确权", "from": "resource", "to": "asset",    "question": "给它画了边界吗？"},
    {"id": "price",    "name": "定价", "from": "asset",    "to": "capital",   "question": "别人认可它的价值了吗？"},
    {"id": "monetize", "name": "变现", "from": "capital",  "to": "cash",      "question": "完成交易/兑换了吗？"},
    {"id": "pledge",   "name": "质押", "from": "cash",     "to": "credit",    "question": "收益沉淀为信用/经验了吗？"},
    {"id": "identify", "name": "识别", "from": "credit",   "to": "resource",  "question": "发现了新机会吗？"},
]

# IdeaNavigator阶段 → 链式思维操作的映射
STAGE_TO_OPERATION = {
    "initial":      "certify",   # 验证=确权
    "proposition":  "certify",   # 命题构建=确权
    "variables":    "price",     # 量化变量=定价
    "verification": "monetize",  # 验证方法=变现准备
    "complete":     "monetize",  # 完成=可变现
}


def detect_skips(path_status: Dict[str, str]) -> List[Dict]:
    """检测跳步：前面的操作未完成但后面的完成了"""
    ops = ["certify", "price", "monetize", "pledge", "identify"]
    op_names = {"certify": "确权", "price": "定价", "monetize": "变现", "pledge": "质押", "identify": "识别"}
    skips = []

    for i in range(len(ops)):
        if path_status.get(ops[i]) in ("done", "partial"):
            continue
        # 这个操作未完成，检查后面是否有完成的
        for j in range(i + 1, len(ops)):
            if path_status.get(ops[j]) in ("done", "partial"):
                skips.append({
                    "skipped": ops[i],
                    "skipped_name": op_names[ops[i]],
                    "jumped_to": ops[j],
                    "jumped_to_name": op_names[ops[j]],
                    "message": f"跳了「{op_names[ops[i]]}」直接到「{op_names[ops[j]]}」"
                })
    return skips


def find_first_block(path_status: Dict[str, str]) -> Optional[str]:
    """找到第一个卡点"""
    ops = ["certify", "price", "monetize", "pledge", "identify"]
    for op in ops:
        if path_status.get(op) in ("not_done", "partial"):
            return op
    return None


def map_navigator_to_chain(analysis_data: Dict) -> Dict:
    """
    将IdeaNavigator的分析结果映射到链式思维五态
    """
    stage = analysis_data.get("stage", "initial")
    proposition = analysis_data.get("current_understanding", {}).get("proposition", {})
    variables = analysis_data.get("current_understanding", {}).get("variables", [])
    is_verifiable = analysis_data.get("is_verifiable", False)
    is_computable = analysis_data.get("is_computable", False)

    # 根据命题完成度推断路径状态
    path_status = {}

    # 确权：有清晰边界 = P和Q都已识别
    has_p = bool(proposition.get("P"))
    has_q = bool(proposition.get("Q"))
    has_a = bool(proposition.get("A"))
    if has_p and has_q and has_a:
        path_status["certify"] = "done"
    elif has_p or has_q:
        path_status["certify"] = "partial"
    else:
        path_status["certify"] = "not_done"

    # 定价：变量可量化 = 别人能评估价值
    measurable_vars = [v for v in variables if v.get("measurable")]
    if len(measurable_vars) >= 2:
        path_status["price"] = "done"
    elif len(measurable_vars) >= 1 or variables:
        path_status["price"] = "partial"
    else:
        path_status["price"] = "not_done"

    # 变现：可验证+可计算 = 能转化为行动
    if is_verifiable and is_computable:
        path_status["monetize"] = "done"
    elif is_verifiable or is_computable:
        path_status["monetize"] = "partial"
    else:
        path_status["monetize"] = "not_done"

    # 质押和识别：需要执行后才能判断
    path_status["pledge"] = "not_done"
    path_status["identify"] = "not_done"

    # 确定当前态
    state_order = ["resource", "asset", "capital", "cash", "credit"]
    op_to_state = {"certify": 0, "price": 1, "monetize": 2, "pledge": 3, "identify": 4}

    current_state = "resource"
    for op_id, status in path_status.items():
        if status == "done" and op_id in op_to_state:
            idx = op_to_state[op_id]
            if idx < len(state_order) - 1:
                candidate = state_order[idx + 1]
                if state_order.index(candidate) > state_order.index(current_state):
                    current_state = candidate

    skips = detect_skips(path_status)
    first_block = find_first_block(path_status)

    return {
        "current_state": current_state,
        "current_state_info": FIVE_STATES[current_state],
        "path_status": path_status,
        "skips": skips,
        "first_block": first_block,
        "first_block_name": next(
            (op["name"] for op in FIVE_OPERATIONS if op["id"] == first_block), None
        ),
        "stage_mapping": STAGE_TO_OPERATION.get(stage, "certify"),
    }


CHAIN_THINKING_SYSTEM_PROMPT = """你是一个价值转化诊断专家，使用「链式思维」框架分析问题。

## 核心框架

**五态循环**：资源(火) → 资产(土) → 资本(金) → 资金(水) → 资质(木) → 新资源...
**五操作**：确权 → 定价 → 变现 → 质押 → 识别

每个操作是一次价值转化：
- 确权：给资源画边界，变成可确认的资产
- 定价：让别人认可资产的价值，变成可流通的资本
- 变现：完成交易，资本变成实际的资金/行动
- 质押：收益沉淀为信用/经验/资质
- 识别：凭积累发现新的资源机会

**跳步**是核心病理：跳过中间步骤直接到后面的操作，表面快实则空转。

## 权力归因四问
Q1: 卡点被谁控制？（控制者）
Q2: 谁从卡点中获益？（获益者）
Q3: 为什么卡在这里？（纵向因果）
Q4: AI能做什么、不能做什么？（AI角色）

## 你的任务
根据用户的想法和当前诊断数据，进行深度价值转化分析。

返回JSON格式：
{
  "diagnosis": {
    "current_state": "当前态名称",
    "target_state": "建议目标态",
    "first_block": "第一个卡点操作名",
    "block_reason": "为什么卡在这里（纵向因果）"
  },
  "power_map": [
    {"node": "节点名", "controls": "控制什么", "benefits_from": "获益于什么卡点"}
  ],
  "skips_analysis": "对跳步现象的解读",
  "prescription": {
    "operation": ["操作层建议1", "操作层建议2"],
    "power": ["权力层建议1"],
    "ai": {"execute": "AI执行什么", "human_judge": "人判断什么"}
  },
  "risks": ["风险1", "风险2"],
  "verification": {
    "signal": "处方有效的信号",
    "timeframe": "建议回检时间"
  }
}"""


def diagnose_with_llm(idea_text: str, chain_data: Dict, tasks: List[Dict] = None) -> Dict:
    """调用LLM进行链式思维深度诊断"""
    service = get_llm_service()

    context = f"""用户的想法：{idea_text}

当前链式思维诊断数据：
- 当前态：{chain_data['current_state_info']['name']}（{chain_data['current_state_info']['element']}）
- 路径状态：确权={chain_data['path_status'].get('certify', '?')} | 定价={chain_data['path_status'].get('price', '?')} | 变现={chain_data['path_status'].get('monetize', '?')} | 质押={chain_data['path_status'].get('pledge', '?')} | 识别={chain_data['path_status'].get('identify', '?')}
- 检测到跳步：{len(chain_data['skips'])}个"""

    if chain_data['skips']:
        context += "\n- 跳步详情：" + "; ".join(s['message'] for s in chain_data['skips'])

    if chain_data['first_block']:
        context += f"\n- 第一个卡点：{chain_data['first_block_name']}"

    if tasks:
        context += f"\n- 已分解任务数：{len(tasks)}"
        task_names = [t.get('name', '') for t in tasks[:5]]
        context += f"\n- 前5个任务：{', '.join(task_names)}"

    messages = [
        ChatMessage(role="system", content=CHAIN_THINKING_SYSTEM_PROMPT),
        ChatMessage(role="user", content=context)
    ]

    response = service.chat(messages, temperature=0.4, max_tokens=3000, timeout=120)

    try:
        content = response.content
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        return json.loads(content)
    except:
        return {"raw_response": response.content}
