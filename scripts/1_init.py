#!/usr/bin/env python3
"""
Zed CN 构建工具 - 源码同步脚本
Step 1: 初始化/更新 Zed 源码
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
import requests
from colorama import Fore, Style, init
from tqdm import tqdm
from packaging import version

# 初始化 colorama
init(autoreset=True)

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent


def load_config():
    """加载配置文件"""
    config_path = PROJECT_ROOT / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_latest_zed_version():
    """获取 Zed 最新版本号"""
    print(f"{Fore.CYAN}正在获取 Zed 最新版本...{Style.RESET_ALL}")
    
    # 方法1: GitHub API
    try:
        response = requests.get(
            "https://api.github.com/repos/zed-industries/zed/releases/latest",
            timeout=30
        )
        if response.status_code == 200:
            data = response.json()
            latest_version = data["tag_name"]
            print(f"{Fore.GREEN}最新版本: {latest_version}{Style.RESET_ALL}")
            return latest_version
    except Exception as e:
        print(f"{Fore.YELLOW}GitHub API 获取失败: {e}{Style.RESET_ALL}")
    
    # 方法2: GitHub 页面解析
    try:
        response = requests.get(
            "https://github.com/zed-industries/zed/releases/latest",
            timeout=30,
            allow_redirects=True
        )
        if response.status_code == 200:
            # 从 URL 中提取版本号
            url = response.url
            if "/tag/" in url:
                latest_version = url.split("/tag/")[-1]
                print(f"{Fore.GREEN}最新版本: {latest_version}{Style.RESET_ALL}")
                return latest_version
    except Exception as e:
        print(f"{Fore.YELLOW}GitHub 页面获取失败: {e}{Style.RESET_ALL}")
    
    print(f"{Fore.RED}无法获取最新版本，将使用 main 分支{Style.RESET_ALL}")
    return None


def check_git_installed():
    """检查 Git 是否安装"""
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False


def clone_or_update_repo(config, target_version=None):
    """克隆或更新 Zed 仓库"""
    source_dir = PROJECT_ROOT / config["zed"]["source_dir"]
    repo_url = config["zed"]["repository"]
    branch = config["zed"]["branch"]
    
    if source_dir.exists():
        print(f"{Fore.CYAN}检测到已有源码目录，正在更新...{Style.RESET_ALL}")
        
        # 更新现有仓库
        os.chdir(source_dir)
        
        # 获取最新代码
        print(f"{Fore.CYAN}正在 fetch 最新代码...{Style.RESET_ALL}")
        subprocess.run(["git", "fetch", "--all"], check=True)
        
        # 切换到目标版本
        if target_version:
            print(f"{Fore.CYAN}正在切换到版本 {target_version}...{Style.RESET_ALL}")
            subprocess.run(["git", "checkout", target_version], check=True)
        else:
            print(f"{Fore.CYAN}正在切换到 {branch} 分支...{Style.RESET_ALL}")
            subprocess.run(["git", "checkout", branch], check=True)
            subprocess.run(["git", "pull", "origin", branch], check=True)
        
        print(f"{Fore.GREEN}源码更新完成！{Style.RESET_ALL}")
    else:
        print(f"{Fore.CYAN}正在克隆 Zed 仓库...{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}仓库较大，请耐心等待...{Style.RESET_ALL}")
        
        # 克隆仓库
        subprocess.run(
            ["git", "clone", "--depth=1", repo_url, str(source_dir)],
            check=True
        )
        
        if target_version:
            os.chdir(source_dir)
            # 获取完整历史以便切换版本
            print(f"{Fore.CYAN}正在获取完整历史...{Style.RESET_ALL}")
            subprocess.run(["git", "fetch", "--unshallow"], check=True)
            subprocess.run(["git", "fetch", "--all"], check=True)
            subprocess.run(["git", "checkout", target_version], check=True)
        
        print(f"{Fore.GREEN}源码克隆完成！{Style.RESET_ALL}")
    
    return source_dir


def check_build_dependencies():
    """检查构建依赖"""
    print(f"\n{Fore.CYAN}检查构建依赖...{Style.RESET_ALL}")
    
    dependencies = {
        "Rust": ["rustc", "--version"],
        "Cargo": ["cargo", "--version"],
    }
    
    missing = []
    for name, cmd in dependencies.items():
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                version_info = result.stdout.strip().split("\n")[0]
                print(f"  {Fore.GREEN}✓{Style.RESET_ALL} {name}: {version_info}")
            else:
                missing.append(name)
                print(f"  {Fore.RED}✗{Style.RESET_ALL} {name}: 未安装")
        except Exception:
            missing.append(name)
            print(f"  {Fore.RED}✗{Style.RESET_ALL} {name}: 未安装")
    
    if missing:
        print(f"\n{Fore.YELLOW}缺少依赖: {', '.join(missing)}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}请先安装缺少的依赖后再继续{Style.RESET_ALL}")
        return False
    
    return True


def get_current_version(source_dir):
    """获取当前源码版本"""
    try:
        os.chdir(source_dir)
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return result.stdout.strip()
        
        # 尝试获取当前分支
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return f"branch:{result.stdout.strip()}"
    except Exception:
        pass
    
    return "unknown"


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 源码同步"
    )
    parser.add_argument(
        "--version", "-v",
        help="指定 Zed 版本 (如 v0.165.2)",
        default=None
    )
    parser.add_argument(
        "--skip-deps-check",
        action="store_true",
        help="跳过依赖检查"
    )
    parser.add_argument(
        "--force",
        "-f",
        action="store_true",
        help="强制重新克隆"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具 - 源码同步{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    # 检查 Git
    if not check_git_installed():
        print(f"{Fore.RED}错误: Git 未安装，请先安装 Git{Style.RESET_ALL}")
        sys.exit(1)
    
    # 加载配置
    config = load_config()
    
    # 检查依赖
    if not args.skip_deps_check:
        if not check_build_dependencies():
            sys.exit(1)
    
    # 确定目标版本
    target_version = args.version
    if not target_version and config["zed"]["version"] != "latest":
        target_version = config["zed"]["version"]
    
    # 如果需要获取最新版本
    if not target_version:
        target_version = get_latest_zed_version()
    
    # 强制重新克隆
    if args.force:
        source_dir = PROJECT_ROOT / config["zed"]["source_dir"]
        if source_dir.exists():
            print(f"{Fore.YELLOW}正在删除现有源码目录...{Style.RESET_ALL}")
            import shutil
            shutil.rmtree(source_dir)
    
    # 克隆或更新仓库
    source_dir = clone_or_update_repo(config, target_version)
    
    # 显示当前版本
    current_version = get_current_version(source_dir)
    print(f"\n{Fore.GREEN}当前源码版本: {current_version}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}源码目录: {source_dir}{Style.RESET_ALL}")
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}✓ 源码同步完成！{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")


if __name__ == "__main__":
    main()
