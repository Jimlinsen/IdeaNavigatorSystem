#!/bin/bash

# IdeaNavigator 启动脚本
# macOS / Linux

set -e

echo "🧭 IdeaNavigator 启动中..."
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装 Python 3.8+"
    exit 1
fi

# 检查 Node.js
if ! command -v npm &> /dev/null; then
    echo "❌ Node.js 未安装，请先安装 Node.js 18+"
    exit 1
fi

echo -e "${BLUE}📦 安装后端依赖...${NC}"
cd "$PROJECT_DIR/backend"
pip3 install -r requirements.txt -q

echo -e "${BLUE}📦 安装前端依赖...${NC}"
cd "$PROJECT_DIR/frontend"
npm install --silent

echo ""
echo -e "${GREEN}✅ 依赖安装完成！${NC}"
echo ""
echo -e "${YELLOW}启动服务...${NC}"
echo ""

# 启动后端 (后台)
echo -e "${BLUE}🚀 启动后端 API (端口 8000)...${NC}"
cd "$PROJECT_DIR/backend"
python3 -m uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!

# 等待后端启动
sleep 2

# 启动前端
echo -e "${BLUE}🚀 启动前端 (端口 5173)...${NC}"
cd "$PROJECT_DIR/frontend"
npm run dev &
FRONTEND_PID=$!

echo ""
echo -e "${GREEN}════════════════════════════════════════════${NC}"
echo -e "${GREEN}  🧭 IdeaNavigator 已启动!                   ${NC}"
echo -e "${GREEN}════════════════════════════════════════════${NC}"
echo ""
echo -e "  前端界面: ${BLUE}http://localhost:5173${NC}"
echo -e "  后端 API: ${BLUE}http://localhost:8000${NC}"
echo -e "  API 文档: ${BLUE}http://localhost:8000/docs${NC}"
echo ""
echo -e "  按 ${YELLOW}Ctrl+C${NC} 停止所有服务"
echo ""

# 捕获 Ctrl+C
trap "echo ''; echo '👋 正在停止服务...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# 保持脚本运行
wait
