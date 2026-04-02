"""
IdeaNavigator Backend - FastAPI Application
想法导航系统后端 API 服务
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import sys
import os

# 添加核心模块路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from app.api.routes import router

# 前端构建产物路径
FRONTEND_DIST = os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist')

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    print("IdeaNavigator Backend Starting...")
    yield
    print("IdeaNavigator Backend Shutting down...")

app = FastAPI(
    title="IdeaNavigator API",
    description="想法到现实导航系统 - AI 驱动的想法验证与执行平台",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(router, prefix="/api")

@app.get("/health")
async def health():
    return {"status": "healthy"}

# 提供前端静态文件（仅当构建产物存在时）
if os.path.isdir(FRONTEND_DIST):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIST, "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_frontend(request: Request, full_path: str):
        """所有非 API 路由返回前端 index.html（支持 SPA 路由）"""
        file_path = os.path.join(FRONTEND_DIST, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(FRONTEND_DIST, "index.html"))
else:
    @app.get("/")
    async def root():
        return {
            "name": "IdeaNavigator API",
            "version": "1.0.0",
            "status": "running",
            "docs": "/docs",
            "note": "Frontend not built. Run 'npm run build' in frontend/"
        }
