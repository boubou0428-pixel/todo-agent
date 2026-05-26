"""PM2 启动入口 - 前端开发服务器"""
import subprocess
import sys

if __name__ == "__main__":
    subprocess.run(["npm", "run", "dev"], cwd="D:/工作/宏道管理咨询/会议记录/todo-agent/frontend", shell=True)
