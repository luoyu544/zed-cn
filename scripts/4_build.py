#!/usr/bin/env python3
"""
Zed CN 构建工具 - 编译脚本
Step 4: 编译 Zed 中文版
"""

import os
import sys
import subprocess
import argparse
import shutil
from pathlib import Path
from typing import Optional, List
from datetime import datetime

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from colorama import Fore, Style, init

# 初始化 colorama
init(autoreset=True)

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent


def load_config():
    """加载配置文件"""
    config_path = PROJECT_ROOT / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_zed_version(source_dir: Path) -> str:
    """获取 Zed 版本号"""
    try:
        # 从 git tag 获取
        result = subprocess.run(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=source_dir,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception:
        pass
    
    # 从 Cargo.toml 获取
    cargo_toml = source_dir / "Cargo.toml"
    if cargo_toml.exists():
        try:
            with open(cargo_toml, "r", encoding="utf-8") as f:
                content = f.read()
                # 简单查找版本
                import re
                match = re.search(r'version\s*=\s*"([^"]+)"', content)
                if match:
                    return match.group(1)
        except Exception:
            pass
    
    return "unknown"


def check_rust_toolchain(target: str) -> bool:
    """检查 Rust 工具链"""
    try:
        result = subprocess.run(
            ["rustup", "target", "list", "--installed"],
            capture_output=True,
            text=True,
            timeout=30
        )
        return target in result.stdout
    except Exception:
        return False


def install_rust_target(target: str) -> bool:
    """安装 Rust 目标平台"""
    print(f"{Fore.CYAN}正在安装 Rust 目标: {target}{Style.RESET_ALL}")
    try:
        result = subprocess.run(
            ["rustup", "target", "add", target],
            capture_output=True,
            text=True,
            timeout=120
        )
        return result.returncode == 0
    except Exception as e:
        print(f"{Fore.RED}安装失败: {e}{Style.RESET_ALL}")
        return False


def build_zed(
    source_dir: Path,
    output_dir: Path,
    target: str,
    release: bool = True,
    features: Optional[List[str]] = None
) -> bool:
    """
    编译 Zed
    
    Args:
        source_dir: Zed 源码目录
        output_dir: 输出目录
        target: 编译目标
        release: 是否为 release 构建
        features: 启用的特性
    
    Returns:
        是否成功
    """
    print(f"\n{Fore.CYAN}开始编译 Zed...{Style.RESET_ALL}")
    print(f"  目标平台: {target}")
    print(f"  构建类型: {'Release' if release else 'Debug'}")
    
    # 检查并安装目标
    if not check_rust_toolchain(target):
        if not install_rust_target(target):
            print(f"{Fore.RED}无法安装目标平台: {target}{Style.RESET_ALL}")
            return False
    
    # 构建命令
    cmd = ["cargo", "build"]
    
    if release:
        cmd.append("--release")
    
    cmd.extend(["--target", target])
    
    if features:
        cmd.extend(["--features", ",".join(features)])
    
    # 设置环境变量
    env = os.environ.copy()
    env["CARGO_BUILD_TARGET_DIR"] = str(output_dir / "target")
    
    # Windows 特定设置
    if "windows" in target:
        env["RUSTFLAGS"] = "-C target-feature=+crt-static"
    
    print(f"\n{Fore.CYAN}执行: {' '.join(cmd)}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}编译可能需要较长时间，请耐心等待...{Style.RESET_ALL}\n")
    
    try:
        # 在源码目录执行编译
        process = subprocess.Popen(
            cmd,
            cwd=source_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )
        
        # 实时输出
        for line in process.stdout:
            # 简化输出，只显示关键信息
            line = line.rstrip()
            if any(keyword in line for keyword in ["Compiling", "Finished", "error", "warning: unused"]):
                if "Compiling" in line:
                    print(f"  {Fore.CYAN}{line}{Style.RESET_ALL}")
                elif "Finished" in line:
                    print(f"  {Fore.GREEN}{line}{Style.RESET_ALL}")
                elif "error" in line.lower():
                    print(f"  {Fore.RED}{line}{Style.RESET_ALL}")
        
        process.wait()
        
        if process.returncode != 0:
            print(f"\n{Fore.RED}编译失败！{Style.RESET_ALL}")
            return False
        
        print(f"\n{Fore.GREEN}编译成功！{Style.RESET_ALL}")
        return True
        
    except Exception as e:
        print(f"{Fore.RED}编译出错: {e}{Style.RESET_ALL}")
        return False


def find_executable(build_dir: Path, target: str) -> Optional[Path]:
    """查找编译生成的可执行文件"""
    exe_name = "zed.exe" if "windows" in target else "zed"
    
    # 可能的路径
    possible_paths = [
        build_dir / "target" / target / "release" / exe_name,
        build_dir / "target" / target / "debug" / exe_name,
        build_dir / "target" / "release" / exe_name,
        build_dir / "target" / "debug" / exe_name,
    ]
    
    for path in possible_paths:
        if path.exists():
            return path
    
    return None


def copy_additional_files(source_dir: Path, output_dir: Path):
    """复制附加文件"""
    # 复制 LICENSE
    license_files = ["LICENSE", "LICENSE.txt", "LICENSE.md"]
    for license_file in license_files:
        license_path = source_dir / license_file
        if license_path.exists():
            shutil.copy2(license_path, output_dir / "LICENSE")
            break
    
    # 复制 README
    readme_files = ["README.md", "README.txt"]
    for readme_file in readme_files:
        readme_path = source_dir / readme_file
        if readme_path.exists():
            shutil.copy2(readme_path, output_dir / "README_ZED.md")
            break


def get_build_info(source_dir: Path, config: dict) -> dict:
    """获取构建信息"""
    zed_version = get_zed_version(source_dir)
    
    build_info = {
        "zed_version": zed_version,
        "build_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "tool_version": f"v{config['version']['major']}.{config['version']['minor']}.{config['version']['patch']}",
        "target_platform": "",
        "build_type": "release"
    }
    
    return build_info


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 编译"
    )
    parser.add_argument(
        "--source", "-s",
        help="Zed 源码目录",
        default=None
    )
    parser.add_argument(
        "--output", "-o",
        help="输出目录",
        default=None
    )
    parser.add_argument(
        "--target", "-t",
        help="编译目标 (如 x86_64-pc-windows-msvc)",
        default=None
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Debug 构建"
    )
    parser.add_argument(
        "--features",
        help="启用的特性 (逗号分隔)",
        default=None
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="清理后重新编译"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具 - 编译{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    # 加载配置
    config = load_config()
    
    # 确定路径
    if args.source:
        source_dir = Path(args.source)
    else:
        source_dir = PROJECT_ROOT / config["zed"]["source_dir"]
    
    if args.output:
        output_dir = Path(args.output)
    else:
        output_dir = PROJECT_ROOT / config["build"]["output_dir"]
    
    # 确定目标平台
    if args.target:
        target = args.target
    else:
        # 从配置获取 Windows 目标
        if config["build"]["targets"]["windows"]["enabled"]:
            target = config["build"]["targets"]["windows"]["arch"]
        else:
            print(f"{Fore.RED}错误: 未配置有效的编译目标{Style.RESET_ALL}")
            sys.exit(1)
    
    # 检查源码目录
    if not source_dir.exists():
        print(f"{Fore.RED}错误: 源码目录不存在: {source_dir}{Style.RESET_ALL}")
        sys.exit(1)
    
    # 清理
    if args.clean:
        print(f"{Fore.YELLOW}清理构建目录...{Style.RESET_ALL}")
        if output_dir.exists():
            shutil.rmtree(output_dir)
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取特性
    features = args.features.split(",") if args.features else None
    
    # 编译
    success = build_zed(
        source_dir=source_dir,
        output_dir=output_dir,
        target=target,
        release=not args.debug,
        features=features
    )
    
    if not success:
        sys.exit(1)
    
    # 查找可执行文件
    exe_path = find_executable(output_dir, target)
    if exe_path:
        print(f"\n{Fore.GREEN}可执行文件: {exe_path}{Style.RESET_ALL}")
        
        # 复制到输出目录根
        final_exe = output_dir / exe_path.name
        if exe_path != final_exe:
            shutil.copy2(exe_path, final_exe)
            print(f"{Fore.GREEN}复制到: {final_exe}{Style.RESET_ALL}")
        
        # 复制附加文件
        copy_additional_files(source_dir, output_dir)
        
        # 保存构建信息
        build_info = get_build_info(source_dir, config)
        build_info["target_platform"] = target
        
        import json
        build_info_path = output_dir / "build_info.json"
        with open(build_info_path, "w", encoding="utf-8") as f:
            json.dump(build_info, f, ensure_ascii=False, indent=2)
        
        print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}✓ 编译完成！{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
        print(f"\n输出目录: {output_dir}")
        print(f"可执行文件: {final_exe}")
        print(f"Zed 版本: {build_info['zed_version']}")
        print(f"构建时间: {build_info['build_date']}")
    else:
        print(f"{Fore.RED}错误: 未找到编译生成的可执行文件{Style.RESET_ALL}")
        sys.exit(1)


if __name__ == "__main__":
    main()
