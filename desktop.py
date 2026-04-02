"""
IdeaNavigator Desktop Application
桌面应用入口 - 启动后端服务 + 原生窗口
"""

import sys
import os
import subprocess
import time
import atexit
import signal

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(APP_DIR, "backend")
PYTHON = sys.executable
PORT = 18900
URL = f"http://127.0.0.1:{PORT}"

server_process = None


def start_server():
    """用子进程启动 FastAPI 服务"""
    global server_process
    env = os.environ.copy()
    # 清除代理，避免本地连接走代理
    for k in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
        env.pop(k, None)

    server_process = subprocess.Popen(
        [PYTHON, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", str(PORT),
         "--log-level", "warning"],
        cwd=BACKEND_DIR,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    atexit.register(stop_server)


def stop_server():
    """关闭服务进程"""
    global server_process
    if server_process and server_process.poll() is None:
        server_process.terminate()
        try:
            server_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            server_process.kill()


def wait_for_server(timeout=15):
    """等待服务器就绪"""
    import urllib.request
    # 绕过代理直连本地
    proxy_handler = urllib.request.ProxyHandler({})
    opener = urllib.request.build_opener(proxy_handler)
    start = time.time()
    while time.time() - start < timeout:
        if server_process.poll() is not None:
            return False
        try:
            opener.open(f"{URL}/health", timeout=1)
            return True
        except Exception:
            time.sleep(0.3)
    return False


def main():
    import webview

    start_server()

    if not wait_for_server():
        print("Server failed to start")
        stop_server()
        sys.exit(1)

    window = webview.create_window(
        title="IdeaNavigator",
        url=URL,
        width=1280,
        height=860,
        min_size=(900, 600),
    )

    webview.start()
    stop_server()


if __name__ == "__main__":
    main()
