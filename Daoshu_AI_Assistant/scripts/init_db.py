#!/usr/bin/env python
"""
数据库迁移辅助脚本
==================

用于执行数据库迁移相关操作的快捷脚本
"""
import subprocess
import sys
from pathlib import Path


def run_command(cmd: list[str], description: str) -> bool:
    print(f"\n[*] {description}...")
    print(f"    命令: {' '.join(cmd)}\n")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"\n[!] {description} 失败!")
        return False
    print(f"[+] {description} 完成!")
    return True


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else "help"

    if action == "upgrade":
        run_command([sys.executable, "-m", "alembic", "upgrade", "head"], "数据库升级")

    elif action == "downgrade":
        target = sys.argv[2] if len(sys.argv) > 2 else "-1"
        run_command([sys.executable, "-m", "alembic", "downgrade", target], "数据库回滚")

    elif action == "migrate":
        message = sys.argv[2] if len(sys.argv) > 2 else "auto"
        if message == "auto":
            run_command(
                [sys.executable, "-m", "alembic", "revision", "--autogenerate", "-m", "auto migration"],
                "生成自动迁移脚本"
            )
        else:
            run_command(
                [sys.executable, "-m", "alembic", "revision", "--autogenerate", "-m", message],
                f"生成迁移脚本: {message}"
            )

    elif action == "status":
        run_command([sys.executable, "-m", "alembic", "current"], "查看当前迁移状态")

    elif action == "history":
        run_command([sys.executable, "-m", "alembic", "history", "--verbose"], "查看迁移历史")

    elif action == "stamp":
        revision = sys.argv[2] if len(sys.argv) > 2 else "head"
        run_command(
            [sys.executable, "-m", "alembic", "stamp", revision],
            f"标记当前版本为 {revision}"
        )

    else:
        print("用法: python init_db.py [命令]")
        print()
        print("命令:")
        print("  upgrade      - 升级到最新版本")
        print("  downgrade    - 回滚 (-1 或指定版本)")
        print("  migrate      - 生成迁移脚本 (需要描述)")
        print("  status       - 查看当前版本")
        print("  history      - 查看迁移历史")
        print("  stamp        - 标记版本")
        print("  help         - 显示此帮助")
        sys.exit(0)


if __name__ == "__main__":
    main()
