@echo off
chcp 65001
setlocal enabledelayedexpansion

echo ============================================================
echo   Zed CN 构建工具 - Windows 一键构建
echo ============================================================
echo.

:: 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Python 未安装，请先安装 Python 3.10+
    pause
    exit /b 1
)

:: 检查 Rust
rustc --version >nul 2>&1
if errorlevel 1 (
    echo [警告] Rust 未安装，构建步骤可能会失败
    echo 请从 https://rustup.rs 安装 Rust
    echo.
)

:: 安装依赖
echo [1/3] 检查 Python 依赖...
pip show pyyaml >nul 2>&1
if errorlevel 1 (
    echo 正在安装 Python 依赖...
    pip install -r requirements.txt
)
echo.

:: 解析参数
set "VERSION="
set "CLEAN="

:parse_args
if "%~1"=="" goto :run_build
if /i "%~1"=="--version" (
    set "VERSION=--version %~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="-v" (
    set "VERSION=--version %~2"
    shift
    shift
    goto :parse_args
)
if /i "%~1"=="--clean" (
    set "CLEAN=--clean"
    shift
    goto :parse_args
)
shift
goto :parse_args

:run_build
echo [2/3] 开始构建...
echo.

python scripts/build.py %VERSION% %CLEAN%

if errorlevel 1 (
    echo.
    echo [错误] 构建失败！
    pause
    exit /b 1
)

echo.
echo [3/3] 构建完成！
echo.
echo 输出目录: %~dp0release
echo.

:: 列出生成的文件
if exist "release" (
    echo 生成的文件:
    for %%f in (release\*) do echo   - %%~nxf
)

echo.
pause
