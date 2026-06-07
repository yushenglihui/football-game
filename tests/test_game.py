"""
烟雾测试：启动游戏进程，验证可以正常初始化和退出。
"""
import subprocess
import time
import os
import sys

# 项目根目录（tests/ 的上级）
game_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

print(f"启动游戏测试 (工作目录: {game_dir})")

try:
    process = subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=game_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    # 等待游戏启动
    time.sleep(3)

    # 检查进程是否仍在运行
    if process.poll() is not None:
        stdout, stderr = process.communicate(timeout=5)
        print("❌ 游戏进程异常退出!")
        print("=== STDOUT ===")
        print(stdout)
        print("=== STDERR ===")
        print(stderr)
        sys.exit(1)

    # 正常终止
    process.terminate()
    stdout, stderr = process.communicate(timeout=5)
    print("✅ 游戏正常启动并退出")

    if stderr and "Traceback" in stderr:
        print("⚠️  检测到 stderr 中的异常:")
        print(stderr)
        sys.exit(1)

except FileNotFoundError:
    print(f"❌ 找不到 football_fixed.py (工作目录: {game_dir})")
    sys.exit(1)
except subprocess.TimeoutExpired:
    process.kill()
    print("❌ 游戏进程挂起，已强制结束")
    sys.exit(1)
