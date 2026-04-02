"""
IdeaNavigator API Routes
想法导航系统 API 路由
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from datetime import datetime
import sys
import os
import json
import uuid

# 导入核心引擎
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))
from navigator import IdeaNavigator, Specification

router = APIRouter()

# 全局导航器实例
navigator = IdeaNavigator()

# ============================================================================
# Pydantic Models
# ============================================================================

class IdeaCreate(BaseModel):
    raw_text: str

class IdeaResponse(BaseModel):
    id: str
    raw_text: str
    status: str
    created_at: str

class SpecificationInput(BaseModel):
    goal_state: str
    success_criteria: List[Dict[str, Any]]
    hard_constraints: List[str] = []
    soft_constraints: List[str] = []
    assumptions: List[Dict[str, Any]] = []
    scope_in: List[str] = []
    scope_out: List[str] = []
    deadline_months: Optional[int] = None

class TaskProgressUpdate(BaseModel):
    progress: float  # 0-1
    actual_hours: Optional[float] = None
    notes: Optional[str] = None

# ============================================================================
# API Endpoints
# ============================================================================

@router.post("/ideas", response_model=IdeaResponse)
async def create_idea(data: IdeaCreate):
    """创建新想法"""
    idea = navigator.create_idea(data.raw_text)
    return {
        "id": idea.id,
        "raw_text": idea.raw_text,
        "status": idea.status.value,
        "created_at": idea.created_at.isoformat()
    }

@router.get("/ideas/{idea_id}")
async def get_idea(idea_id: str):
    """获取想法详情"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    idea = navigator.ideas[idea_id]
    result = {
        "id": idea.id,
        "raw_text": idea.raw_text,
        "status": idea.status.value,
        "feasibility_score": idea.feasibility_score,
        "confidence": idea.confidence,
        "created_at": idea.created_at.isoformat()
    }
    
    if idea.validation_report:
        result["validation"] = idea.validation_report.to_dict()
    
    if idea.execution_path:
        result["tasks"] = [t.to_dict() for t in idea.execution_path.tasks]
        result["critical_path"] = idea.execution_path.critical_path
        result["total_duration"] = idea.execution_path.total_duration
    
    return result

@router.post("/ideas/{idea_id}/validate")
async def validate_idea(idea_id: str):
    """验证想法"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    report = navigator.validate(idea_id)
    return report.to_dict()

@router.post("/ideas/{idea_id}/clarify")
async def clarify_idea(idea_id: str, spec: SpecificationInput):
    """澄清想法规格"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    from datetime import timedelta
    
    deadline = None
    if spec.deadline_months:
        deadline = datetime.now() + timedelta(days=spec.deadline_months * 30)
    
    specification = Specification(
        goal_state=spec.goal_state,
        success_criteria=spec.success_criteria,
        hard_constraints=spec.hard_constraints,
        soft_constraints=spec.soft_constraints,
        assumptions=spec.assumptions,
        scope_in=spec.scope_in,
        scope_out=spec.scope_out,
        deadline=deadline
    )
    
    score = navigator.clarify(idea_id, specification)
    return {
        "completeness_score": score,
        "status": navigator.ideas[idea_id].status.value
    }

@router.post("/ideas/{idea_id}/decompose")
async def decompose_idea(idea_id: str):
    """分解想法为任务并生成执行路径"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    idea = navigator.ideas[idea_id]
    if not idea.specification:
        raise HTTPException(status_code=400, detail="Idea must be clarified first")
    
    path = navigator.decompose_and_plan(idea_id)
    
    # 运行蒙特卡洛模拟
    from ml_engine import MonteCarloProgressSimulator
    simulator = MonteCarloProgressSimulator()
    task_dicts = [t.to_dict() for t in path.tasks]
    for t, td in zip(path.tasks, task_dicts):
        td["risk_level"] = t.risk_level
        td["estimated_hours"] = t.estimated_hours
    simulation = simulator.simulate(task_dicts, n_simulations=500)
    
    return {
        "tasks": [t.to_dict() for t in path.tasks],
        "critical_path": path.critical_path,
        "total_duration": path.total_duration,
        "risks": path.risks,
        "simulation": simulation,
        "feasibility": {
            "score": idea.feasibility_score,
            "confidence": idea.confidence
        }
    }

@router.get("/ideas/{idea_id}/status")
async def get_idea_status(idea_id: str):
    """获取想法执行状态"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    try:
        tracker = navigator.get_tracker(idea_id)
        return tracker.get_status()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/ideas/{idea_id}/tasks/{task_id}/progress")
async def update_task_progress(idea_id: str, task_id: str, update: TaskProgressUpdate):
    """更新任务进度"""
    if idea_id not in navigator.ideas:
        raise HTTPException(status_code=404, detail="Idea not found")
    
    try:
        tracker = navigator.get_tracker(idea_id)
        
        if update.progress > 0 and update.progress < 1:
            # 进行中
            if tracker.idea.execution_path:
                task = tracker.idea.execution_path.get_task(task_id)
                if task and task.status == "pending":
                    tracker.start_task(task_id)
            tracker.update_progress(task_id, update.progress)
        elif update.progress >= 1:
            # 完成
            actual_hours = update.actual_hours or 0
            tracker.complete_task(task_id, actual_hours)
        
        return tracker.get_status()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/ideas")
async def list_ideas():
    """列出所有想法"""
    return [
        {
            "id": idea.id,
            "raw_text": idea.raw_text[:100] + "..." if len(idea.raw_text) > 100 else idea.raw_text,
            "status": idea.status.value,
            "created_at": idea.created_at.isoformat()
        }
        for idea in navigator.ideas.values()
    ]


# ============================================================================
# LLM Enhanced Endpoints (Moonshot/Kimi)
# ============================================================================

class LLMValidateRequest(BaseModel):
    idea_text: str

class LLMClarifyRequest(BaseModel):
    idea_text: str
    context: Optional[str] = None

class LLMDecomposeRequest(BaseModel):
    specification: Dict[str, Any]

class LLMAdviceRequest(BaseModel):
    task: Dict[str, Any]
    blocker: Optional[str] = None

@router.post("/llm/validate")
async def llm_validate_idea(data: LLMValidateRequest):
    """使用 LLM 智能验证想法"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.validate_idea(data.idea_text)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM validation failed: {str(e)}")

@router.post("/llm/clarify")
async def llm_clarify_idea(data: LLMClarifyRequest):
    """使用 LLM 澄清想法"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.clarify_idea(data.idea_text, data.context)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM clarification failed: {str(e)}")

@router.post("/llm/decompose")
async def llm_decompose_idea(data: LLMDecomposeRequest):
    """使用 LLM 分解任务"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.decompose_idea(data.specification)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM decomposition failed: {str(e)}")

@router.post("/llm/advice")
async def llm_get_advice(data: LLMAdviceRequest):
    """使用 LLM 获取执行建议"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.get_execution_advice(data.task, data.blocker)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"LLM advice failed: {str(e)}")

@router.get("/llm/status")
async def llm_status():
    """检查 LLM 服务状态"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        if not service.is_configured:
            return {
                "status": "not_configured",
                "message": "请先配置 API Key"
            }
        return {
            "status": "connected",
            "model": service.model,
            "base_url": service.base_url
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


# ============================================================================
# 递归分析 API
# ============================================================================

class DeepAnalyzeRequest(BaseModel):
    idea_text: str
    analysis_history: Optional[List[Dict[str, Any]]] = None

class DecomposeTaskRequest(BaseModel):
    task: Dict[str, Any]
    context: Optional[str] = None

class AnswerFollowupRequest(BaseModel):
    idea_text: str
    question: str
    answer: str
    history: Optional[List[Dict[str, Any]]] = None

@router.post("/llm/deep-analyze")
async def llm_deep_analyze(data: DeepAnalyzeRequest):
    """
    递归深度分析 - 苏格拉底式追问
    返回清晰度评分和追问问题
    """
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.deep_analyze(data.idea_text, data.analysis_history)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Deep analysis failed: {str(e)}")

@router.post("/llm/decompose-task")
async def llm_decompose_task(data: DecomposeTaskRequest):
    """
    将单个任务分解为更小的子任务
    支持无限层级的递归分解
    """
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.decompose_task(data.task, data.context)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Task decomposition failed: {str(e)}")

@router.post("/llm/answer-followup")
async def llm_answer_followup(data: AnswerFollowupRequest):
    """
    处理用户对追问的回答
    判断是否需要继续追问或可以开始规划
    """
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        result = service.answer_followup(
            data.idea_text, 
            data.question, 
            data.answer, 
            data.history
        )
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Followup processing failed: {str(e)}")


# ============================================================================
# API 配置管理
# ============================================================================

class APIConfigRequest(BaseModel):
    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"

# 预设的 API 服务商
API_PROVIDERS = {
    "moonshot": {
        "name": "Moonshot (Kimi)",
        "base_url": "https://api.moonshot.cn/v1",
        "models": ["moonshot-v1-auto", "moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k"],
        "docs": "https://platform.moonshot.cn"
    },
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "docs": "https://platform.openai.com"
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "docs": "https://platform.deepseek.com"
    },
    "zhipu": {
        "name": "智谱 (GLM)",
        "base_url": "https://open.bigmodel.cn/api/coding/paas/v4",
        "models": ["GLM-5.1", "glm-4-flash", "glm-4-plus", "glm-4"],
        "docs": "https://open.bigmodel.cn",
        "recommended": True
    },
    "qwen": {
        "name": "通义千问",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": ["qwen-turbo", "qwen-plus", "qwen-max"],
        "docs": "https://help.aliyun.com/zh/dashscope"
    },
    "custom": {
        "name": "自定义 (OpenAI 兼容)",
        "base_url": "",
        "models": [],
        "docs": ""
    }
}

@router.get("/llm/providers")
async def get_providers():
    """获取支持的 API 服务商列表"""
    return {"providers": API_PROVIDERS}

@router.post("/llm/config")
async def update_llm_config(config: APIConfigRequest):
    """更新 LLM API 配置"""
    try:
        from app.core.llm_service import LLMService, ChatMessage

        # 创建新的服务实例
        new_service = LLMService(
            api_key=config.api_key,
            base_url=config.base_url,
            model=config.model
        )

        # 测试连接
        test_response = new_service.chat([
            ChatMessage(role="user", content="Hi")
        ], max_tokens=10)

        # 更新全局服务
        import app.core.llm_service as llm_module
        llm_module._llm_service = new_service
        
        return {
            "success": True,
            "message": "API 配置已更新",
            "config": {
                "base_url": config.base_url,
                "model": config.model
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"配置失败: {str(e)}")

@router.get("/llm/config")
async def get_llm_config():
    """获取当前 LLM 配置（不包含 API Key）"""
    try:
        from app.core.llm_service import get_llm_service
        service = get_llm_service()
        return {
            "base_url": service.base_url,
            "model": service.model,
            "has_key": bool(service.api_key)
        }
    except Exception as e:
        return {
            "base_url": "",
            "model": "",
            "has_key": False,
            "error": str(e)
        }


# ============================================================================
# 链式思维诊断 API (Chain Thinking Diagnosis)
# ============================================================================

class ChainDiagnoseRequest(BaseModel):
    idea_text: str
    analysis_data: Optional[Dict[str, Any]] = None
    tasks: Optional[List[Dict[str, Any]]] = None

class ChainManualRequest(BaseModel):
    idea_text: str
    current_state: str  # resource/asset/capital/cash/credit
    target_state: str
    path_status: Dict[str, str]  # {certify: done/partial/not_done, ...}

@router.post("/chain-thinking/auto-diagnose")
async def chain_auto_diagnose(data: ChainDiagnoseRequest):
    """
    自动链式思维诊断 — 从IdeaNavigator分析数据自动映射五态
    """
    from app.core.chain_thinking import map_navigator_to_chain, diagnose_with_llm, FIVE_STATES, FIVE_OPERATIONS

    # 自动映射
    analysis_data = data.analysis_data or {}
    chain_data = map_navigator_to_chain(analysis_data)

    # LLM深度诊断
    try:
        llm_result = diagnose_with_llm(data.idea_text, chain_data, data.tasks)
    except Exception as e:
        llm_result = {"error": str(e)}

    return {
        "success": True,
        "chain_data": chain_data,
        "llm_diagnosis": llm_result,
        "states": FIVE_STATES,
        "operations": FIVE_OPERATIONS,
    }

@router.post("/chain-thinking/manual-diagnose")
async def chain_manual_diagnose(data: ChainManualRequest):
    """
    手动链式思维诊断 — 用户自己选择五态和路径状态
    """
    from app.core.chain_thinking import detect_skips, find_first_block, diagnose_with_llm, FIVE_STATES

    skips = detect_skips(data.path_status)
    first_block = find_first_block(data.path_status)

    chain_data = {
        "current_state": data.current_state,
        "current_state_info": FIVE_STATES.get(data.current_state, FIVE_STATES["resource"]),
        "path_status": data.path_status,
        "skips": skips,
        "first_block": first_block,
        "first_block_name": {
            "certify": "确权", "price": "定价", "monetize": "变现",
            "pledge": "质押", "identify": "识别"
        }.get(first_block),
    }

    try:
        llm_result = diagnose_with_llm(data.idea_text, chain_data)
    except Exception as e:
        llm_result = {"error": str(e)}

    return {
        "success": True,
        "chain_data": chain_data,
        "llm_diagnosis": llm_result,
    }

@router.get("/chain-thinking/framework")
async def get_chain_framework():
    """获取链式思维框架定义（五态+五操作）"""
    from app.core.chain_thinking import FIVE_STATES, FIVE_OPERATIONS
    return {
        "states": FIVE_STATES,
        "operations": FIVE_OPERATIONS,
    }


# ============================================================================
# 项目保存/加载 API (Project Persistence)
# ============================================================================

PROJECTS_DIR = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'projects')

def ensure_projects_dir():
    os.makedirs(PROJECTS_DIR, exist_ok=True)


class ProjectSaveRequest(BaseModel):
    project_id: Optional[str] = None  # None=新建, 有值=更新
    name: str
    idea: str
    messages: List[Dict[str, Any]] = []
    analysis: Optional[Dict[str, Any]] = None
    analysis_history: List[Dict[str, Any]] = []
    tasks: List[Dict[str, Any]] = []
    chain_data: Optional[Dict[str, Any]] = None
    llm_diagnosis: Optional[Dict[str, Any]] = None


@router.post("/project/save")
async def save_project(data: ProjectSaveRequest):
    """保存项目（新建或更新）"""
    ensure_projects_dir()

    project_id = data.project_id or str(uuid.uuid4())[:8]
    filepath = os.path.join(PROJECTS_DIR, f"{project_id}.json")

    # 如果是更新，保留创建时间
    created_at = datetime.now().isoformat()
    if os.path.exists(filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                old = json.load(f)
                created_at = old.get('created_at', created_at)
        except Exception:
            pass

    project = {
        "id": project_id,
        "name": data.name,
        "idea": data.idea,
        "messages": data.messages,
        "analysis": data.analysis,
        "analysis_history": data.analysis_history,
        "tasks": data.tasks,
        "chain_data": data.chain_data,
        "llm_diagnosis": data.llm_diagnosis,
        "created_at": created_at,
        "updated_at": datetime.now().isoformat(),
    }

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(project, f, ensure_ascii=False, indent=2)

    return {"success": True, "project_id": project_id, "message": "项目已保存"}


@router.get("/project/list")
async def list_projects():
    """列出所有已保存的项目"""
    ensure_projects_dir()
    projects = []
    for fname in os.listdir(PROJECTS_DIR):
        if not fname.endswith('.json'):
            continue
        try:
            with open(os.path.join(PROJECTS_DIR, fname), 'r', encoding='utf-8') as f:
                p = json.load(f)
                projects.append({
                    "id": p["id"],
                    "name": p["name"],
                    "idea": p.get("idea", "")[:60],
                    "task_count": len(p.get("tasks", [])),
                    "has_diagnosis": p.get("chain_data") is not None,
                    "created_at": p.get("created_at"),
                    "updated_at": p.get("updated_at"),
                })
        except Exception:
            continue

    projects.sort(key=lambda x: x.get("updated_at", ""), reverse=True)
    return {"success": True, "projects": projects}


@router.get("/project/load/{project_id}")
async def load_project(project_id: str):
    """加载指定项目"""
    filepath = os.path.join(PROJECTS_DIR, f"{project_id}.json")
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="项目不存在")
    with open(filepath, 'r', encoding='utf-8') as f:
        project = json.load(f)
    return {"success": True, "project": project}


@router.delete("/project/delete/{project_id}")
async def delete_project(project_id: str):
    """删除指定项目"""
    filepath = os.path.join(PROJECTS_DIR, f"{project_id}.json")
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="项目不存在")
    os.remove(filepath)
    return {"success": True, "message": "项目已删除"}
