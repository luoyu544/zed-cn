#!/usr/bin/env python3
"""
Zed CN 构建工具 - 打包脚本
Step 5: 创建 Windows 安装包
"""

import os
import sys
import subprocess
import argparse
import shutil
import json
from pathlib import Path
from datetime import datetime
from typing import Optional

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


def get_build_info(build_dir: Path) -> dict:
    """获取构建信息"""
    build_info_path = build_dir / "build_info.json"
    if build_info_path.exists():
        with open(build_info_path, "r", encoding="utf-8") as f:
            return json.load(f)
    
    return {
        "zed_version": "unknown",
        "build_date": datetime.now().strftime("%Y-%m-%d"),
        "target_platform": "x86_64-pc-windows-msvc"
    }


def check_nsis_installed() -> bool:
    """检查 NSIS 是否安装"""
    # 检查常见安装路径
    common_paths = [
        r"C:\Program Files (x86)\NSIS\makensis.exe",
        r"C:\Program Files\NSIS\makensis.exe",
        os.path.expandvars(r"%PROGRAMFILES%\NSIS\makensis.exe"),
        os.path.expandvars(r"%PROGRAMFILES(X86)%\NSIS\makensis.exe"),
    ]
    
    for path in common_paths:
        if Path(path).exists():
            return True
    
    # 尝试从 PATH 查找
    try:
        result = subprocess.run(
            ["makensis", "/version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False


def create_nsis_script(
    build_dir: Path,
    output_dir: Path,
    config: dict,
    build_info: dict
) -> Path:
    """创建 NSIS 安装脚本"""
    
    installer_dir = PROJECT_ROOT / "installer"
    installer_dir.mkdir(parents=True, exist_ok=True)
    
    zed_version = build_info.get("zed_version", "unknown").lstrip("v")
    app_name = config["installer"]["app_name"]
    publisher = config["installer"]["publisher"]
    install_dir = config["installer"]["install_dir"]
    
    # 版本号
    version_parts = zed_version.split(".")
    while len(version_parts) < 3:
        version_parts.append("0")
    version_major, version_minor, version_patch = version_parts[:3]
    
    # 查找可执行文件
    exe_path = build_dir / "zed.exe"
    if not exe_path.exists():
        raise FileNotFoundError(f"找不到可执行文件: {exe_path}")
    
    nsis_script = f"""; Zed CN 安装脚本
; 自动生成于 {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

!include "MUI2.nsh"
!include "FileFunc.nsh"

; 应用程序信息
Name "{app_name}"
OutFile "{output_dir}\\{app_name.replace(' ', '_')}-{zed_version}-setup.exe"
InstallDir "$PROGRAMFILES64\\{install_dir}"
InstallDirRegKey HKLM "Software\\{app_name}" "Install_Dir"
RequestExecutionLevel admin

; 版本信息
VIProductVersion "{version_major}.{version_minor}.{version_patch}.0"
VIAddVersionKey /LANG=2052 "ProductName" "{app_name}"
VIAddVersionKey /LANG=2052 "ProductVersion" "{zed_version}"
VIAddVersionKey /LANG=2052 "CompanyName" "{publisher}"
VIAddVersionKey /LANG=2052 "FileDescription" "{app_name} 安装程序"
VIAddVersionKey /LANG=2052 "FileVersion" "1.0.0.0"
VIAddVersionKey /LANG=2052 "LegalCopyright" "Copyright (c) {publisher}"

; 界面设置
!define MUI_ABORTWARNING
!define MUI_ICON "{installer_dir}\\zed.ico"
!define MUI_UNICON "{installer_dir}\\zed.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "{installer_dir}\\wizard.bmp"

; 页面
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "{build_dir}\\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

; 卸载页面
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

; 语言
!insertmacro MUI_LANGUAGE "SimpChinese"

; 安装
Section "安装" SecInstall
    SetOutPath "$INSTDIR"
    
    ; 复制主程序
    File "{exe_path}"
    
    ; 复制许可证
    File "{build_dir}\\LICENSE"
    
    ; 复制 README
    File "{build_dir}\\README_ZED.md"
    
    ; 创建卸载程序
    WriteUninstaller "$INSTDIR\\Uninstall.exe"
    
    ; 注册表项
    WriteRegStr HKLM "Software\\{app_name}" "Install_Dir" "$INSTDIR"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}" "DisplayName" "{app_name}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}" "UninstallString" '"$INSTDIR\\Uninstall.exe"'
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}" "DisplayVersion" "{zed_version}"
    WriteRegStr HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}" "Publisher" "{publisher}"
    
    ; 开始菜单快捷方式
    CreateDirectory "$SMPROGRAMS\\{app_name}"
    CreateShortcut "$SMPROGRAMS\\{app_name}\\{app_name}.lnk" "$INSTDIR\\zed.exe"
    CreateShortcut "$SMPROGRAMS\\{app_name}\\卸载 {app_name}.lnk" "$INSTDIR\\Uninstall.exe"
    
    ; 桌面快捷方式
    CreateShortcut "$DESKTOP\\{app_name}.lnk" "$INSTDIR\\zed.exe"
    
    ; 右键菜单
    WriteRegStr HKCR "*\\shell\\{app_name}" "" "使用 {app_name} 打开"
    WriteRegStr HKCR "*\\shell\\{app_name}\\command" "" '"$INSTDIR\\zed.exe" "%%1"'
    
    ; 文件关联 (.zed 扩展名)
    WriteRegStr HKCR ".zed" "" "{app_name}File"
    WriteRegStr HKCR "{app_name}File" "" "{app_name} File"
    WriteRegStr HKCR "{app_name}File\\DefaultIcon" "" "$INSTDIR\\zed.exe,0"
    WriteRegStr HKCR "{app_name}File\\shell\\open\\command" "" '"$INSTDIR\\zed.exe" "%%1"'
    
    ; 计算安装大小
    ${{GetSize}} "$INSTDIR" "/S=0K" $0 $1 $2
    IntFmt $0 "0x%08X" $0
    WriteRegDWORD HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}" "EstimatedSize" "$0"
SectionEnd

; 卸载
Section "Uninstall"
    ; 删除文件
    Delete "$INSTDIR\\zed.exe"
    Delete "$INSTDIR\\LICENSE"
    Delete "$INSTDIR\\README_ZED.md"
    Delete "$INSTDIR\\Uninstall.exe"
    
    ; 删除目录
    RMDir "$INSTDIR"
    
    ; 删除快捷方式
    Delete "$SMPROGRAMS\\{app_name}\\{app_name}.lnk"
    Delete "$SMPROGRAMS\\{app_name}\\卸载 {app_name}.lnk"
    RMDir "$SMPROGRAMS\\{app_name}"
    Delete "$DESKTOP\\{app_name}.lnk"
    
    ; 删除注册表项
    DeleteRegKey HKLM "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app_name}"
    DeleteRegKey HKLM "Software\\{app_name}"
    DeleteRegKey HKCR "*\\shell\\{app_name}"
    DeleteRegKey HKCR ".zed"
    DeleteRegKey HKCR "{app_name}File"
SectionEnd
"""
    
    script_path = installer_dir / "setup_generated.nsi"
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(nsis_script)
    
    return script_path


def create_portable_package(
    build_dir: Path,
    output_dir: Path,
    config: dict,
    build_info: dict
) -> Path:
    """创建便携版压缩包"""
    import zipfile
    
    zed_version = build_info.get("zed_version", "unknown").lstrip("v")
    app_name = config["installer"]["app_name"].replace(" ", "_")
    
    # 创建临时目录
    portable_dir = output_dir / "portable_temp"
    portable_dir.mkdir(parents=True, exist_ok=True)
    
    # 复制文件
    exe_src = build_dir / "zed.exe"
    if exe_src.exists():
        shutil.copy2(exe_src, portable_dir / "zed.exe")
    
    license_src = build_dir / "LICENSE"
    if license_src.exists():
        shutil.copy2(license_src, portable_dir / "LICENSE")
    
    readme_src = build_dir / "README_ZED.md"
    if readme_src.exists():
        shutil.copy2(readme_src, portable_dir / "README.md")
    
    # 创建启动脚本
    launch_script = portable_dir / "启动 Zed CN.bat"
    with open(launch_script, "w", encoding="utf-8") as f:
        f.write("@echo off\n")
        f.write("cd /d %~dp0\n")
        f.write("start \"\" zed.exe\n")
    
    # 创建版本信息文件
    version_info = portable_dir / "version.txt"
    with open(version_info, "w", encoding="utf-8") as f:
        f.write(f"Zed CN 版本: {zed_version}\n")
        f.write(f"构建日期: {build_info.get('build_date', 'unknown')}\n")
        f.write(f"平台: {build_info.get('target_platform', 'unknown')}\n")
    
    # 压缩
    zip_path = output_dir / f"{app_name}-{zed_version}-portable.zip"
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in portable_dir.rglob("*"):
            if file_path.is_file():
                arcname = f"{app_name}-{zed_version}/{file_path.name}"
                zipf.write(file_path, arcname)
    
    # 清理临时目录
    shutil.rmtree(portable_dir)
    
    return zip_path


def build_installer(
    nsis_script: Path,
    output_dir: Path
) -> Optional[Path]:
    """使用 NSIS 构建安装程序"""
    
    # 查找 makensis
    makensis_paths = [
        r"C:\Program Files (x86)\NSIS\makensis.exe",
        r"C:\Program Files\NSIS\makensis.exe",
        "makensis"
    ]
    
    makensis = None
    for path in makensis_paths:
        try:
            test_result = subprocess.run(
                [path, "/version"],
                capture_output=True,
                timeout=10
            )
            if test_result.returncode == 0:
                makensis = path
                break
        except Exception:
            continue
    
    if not makensis:
        print(f"{Fore.RED}错误: 未找到 NSIS (makensis.exe){Style.RESET_ALL}")
        print(f"{Fore.YELLOW}请从 https://nsis.sourceforge.io/ 下载安装 NSIS{Style.RESET_ALL}")
        return None
    
    print(f"{Fore.CYAN}使用 NSIS 构建安装程序...{Style.RESET_ALL}")
    
    try:
        result = subprocess.run(
            [makensis, str(nsis_script)],
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode != 0:
            print(f"{Fore.RED}NSIS 构建失败:{Style.RESET_ALL}")
            print(result.stderr)
            return None
        
        # 查找生成的安装程序
        for exe in output_dir.glob("*.exe"):
            return exe
        
        return None
        
    except Exception as e:
        print(f"{Fore.RED}构建出错: {e}{Style.RESET_ALL}")
        return None


def create_default_icon(installer_dir: Path):
    """创建默认图标 (如果不存在)"""
    icon_path = installer_dir / "zed.ico"
    
    if icon_path.exists():
        return
    
    # 创建一个简单的说明文件
    readme_path = installer_dir / "README_ICONS.txt"
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write("""Zed CN 安装程序图标说明
========================

请将以下图标文件放在此目录：

1. zed.ico - 应用程序图标 (256x256 推荐)
2. wizard.bmp - 安装向导侧边栏图片 (164x314 像素)

如果没有这些文件，安装程序将使用默认图标。

可以从 Zed 官方仓库获取图标资源：
https://github.com/zed-industries/zed
""")


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 打包"
    )
    parser.add_argument(
        "--build-dir", "-b",
        help="构建输出目录",
        default=None
    )
    parser.add_argument(
        "--output", "-o",
        help="安装包输出目录",
        default=None
    )
    parser.add_argument(
        "--portable",
        action="store_true",
        help="仅创建便携版"
    )
    parser.add_argument(
        "--installer",
        action="store_true",
        help="仅创建安装程序"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具 - 打包{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    # 加载配置
    config = load_config()
    
    # 确定路径
    if args.build_dir:
        build_dir = Path(args.build_dir)
    else:
        build_dir = PROJECT_ROOT / config["build"]["output_dir"]
    
    if args.output:
        output_dir = Path(args.output)
    else:
        output_dir = PROJECT_ROOT / config["build"]["release_dir"]
    
    # 检查构建目录
    if not build_dir.exists():
        print(f"{Fore.RED}错误: 构建目录不存在: {build_dir}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}请先运行 4_build.py 编译 Zed{Style.RESET_ALL}")
        sys.exit(1)
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取构建信息
    build_info = get_build_info(build_dir)
    
    # 创建默认图标
    installer_dir = PROJECT_ROOT / "installer"
    create_default_icon(installer_dir)
    
    # 确定打包类型
    create_portable = not args.installer
    create_installer = not args.portable
    
    results = []
    
    # 创建便携版
    if create_portable:
        print(f"\n{Fore.CYAN}创建便携版压缩包...{Style.RESET_ALL}")
        try:
            portable_path = create_portable_package(build_dir, output_dir, config, build_info)
            print(f"{Fore.GREEN}便携版创建成功: {portable_path}{Style.RESET_ALL}")
            results.append(("便携版", portable_path))
        except Exception as e:
            print(f"{Fore.RED}创建便携版失败: {e}{Style.RESET_ALL}")
    
    # 创建安装程序
    if create_installer:
        print(f"\n{Fore.CYAN}创建安装程序...{Style.RESET_ALL}")
        
        if not check_nsis_installed():
            print(f"{Fore.YELLOW}NSIS 未安装，跳过安装程序创建{Style.RESET_ALL}")
            print(f"{Fore.YELLOW}请从 https://nsis.sourceforge.io/ 下载安装 NSIS{Style.RESET_ALL}")
        else:
            try:
                nsis_script = create_nsis_script(build_dir, output_dir, config, build_info)
                installer_path = build_installer(nsis_script, output_dir)
                
                if installer_path:
                    print(f"{Fore.GREEN}安装程序创建成功: {installer_path}{Style.RESET_ALL}")
                    results.append(("安装程序", installer_path))
                else:
                    print(f"{Fore.RED}安装程序创建失败{Style.RESET_ALL}")
            except Exception as e:
                print(f"{Fore.RED}创建安装程序失败: {e}{Style.RESET_ALL}")
    
    # 输出结果
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}打包完成！{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    
    if results:
        print(f"\n输出文件:")
        for name, path in results:
            size = path.stat().st_size / (1024 * 1024)
            print(f"  - {name}: {path} ({size:.2f} MB)")
    
    print(f"\n输出目录: {output_dir}")


if __name__ == "__main__":
    main()
