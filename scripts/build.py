#!/usr/bin/env python3
"""
Zed CN 构建工具 - 主入口
一键执行完整构建流程
"""

import os
import sys
import argparse
import subprocess
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from colorama import Fore, Style, init

init(autoreset=True)


def run_script(script_name: str, args: list = None) -> bool:
    """运行指定脚本"""
    script_path = PROJECT_ROOT / "scripts" / script_name
    
    cmd = [sys.executable, str(script_path)]
    if args:
        cmd.extend(args)
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  运行: {script_name}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    result = subprocess.run(cmd, cwd=PROJECT_ROOT)
    return result.returncode == 0


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 一键构建",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python build.py                    # 完整构建流程
  python build.py --steps init,extract,translate,build,package
  python build.py --version v0.165.2
  python build.py --clean            # 清理后重新构建
        """
    )
    
    parser.add_argument(
        "--steps",
        help="指定执行的步骤，逗号分隔",
        default="init,extract,translate,build,package"
    )
    parser.add_argument(
        "--version", "-v",
        help="指定 Zed 版本",
        default=None
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="清理后重新构建"
    )
    parser.add_argument(
        "--skip-deps-check",
        action="store_true",
        help="跳过依赖检查"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="模拟运行，不执行实际操作"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    
    # 解析步骤
    steps = [s.strip().lower() for s in args.steps.split(",")]
    
    step_scripts = {
        "init": "1_init.py",
        "extract": "2_extract.py",
        "translate": "3_translate.py",
        "build": "4_build.py",
        "package": "5_package.py"
    }
    
    # 构建参数
    step_args = {}
    
    if args.version:
        step_args["init"] = ["--version", args.version]
    
    if args.skip_deps_check:
        step_args.setdefault("init", []).append("--skip-deps-check")
    
    if args.clean:
        step_args.setdefault("init", []).append("--force")
        step_args.setdefault("build", []).append("--clean")
    
    if args.dry_run:
        print(f"{Fore.YELLOW}模拟运行模式，不执行实际操作{Style.RESET_ALL}")
        return
    
    # 执行步骤
    success = True
    for step in steps:
        if step not in step_scripts:
            print(f"{Fore.YELLOW}跳过未知步骤: {step}{Style.RESET_ALL}")
            continue
        
        script = step_scripts[step]
        script_args = step_args.get(step, [])
        
        if not run_script(script, script_args):
            print(f"\n{Fore.RED}步骤 '{step}' 失败！{Style.RESET_ALL}")
            success = False
            break
    
    # 结果
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    if success:
        print(f"{Fore.GREEN}✓ 构建完成！{Style.RESET_ALL}")
    else:
        print(f"{Fore.RED}✗ 构建失败{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
