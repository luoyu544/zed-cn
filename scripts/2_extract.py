#!/usr/bin/env python3
"""
Zed CN 构建工具 - 字符串提取脚本
Step 2: 从 Zed 源码中提取需要翻译的字符串
"""

import os
import re
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Set, Tuple
from dataclasses import dataclass, field, asdict
from collections import defaultdict

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import yaml
from colorama import Fore, Style, init
from tqdm import tqdm

# 初始化 colorama
init(autoreset=True)

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent


@dataclass
class StringEntry:
    """字符串条目"""
    text: str
    file: str
    line: int
    context: str = ""  # 上下文信息
    category: str = "general"  # 分类
    
    def to_dict(self):
        return asdict(self)


@dataclass
class ExtractionResult:
    """提取结果"""
    total_files: int = 0
    total_strings: int = 0
    unique_strings: int = 0
    by_category: Dict[str, int] = field(default_factory=dict)
    entries: List[Dict] = field(default_factory=list)


def load_config():
    """加载配置文件"""
    config_path = PROJECT_ROOT / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compile_exclude_patterns(patterns: List[str]) -> List[re.Pattern]:
    """编译排除模式"""
    return [re.compile(p) for p in patterns]


def should_exclude(text: str, patterns: List[re.Pattern]) -> bool:
    """检查字符串是否应该被排除"""
    # 空字符串
    if not text or not text.strip():
        return True
    
    # 纯空白
    if text.isspace():
        return True
    
    # 检查排除模式
    for pattern in patterns:
        if pattern.match(text):
            return True
    
    return False


def categorize_string(text: str, file_path: str) -> str:
    """对字符串进行分类"""
    # 根据文件路径分类
    if "action" in file_path.lower():
        return "action"
    elif "menu" in file_path.lower():
        return "menu"
    elif "panel" in file_path.lower():
        return "panel"
    elif "status" in file_path.lower():
        return "status_bar"
    elif "settings" in file_path.lower():
        return "settings"
    elif "editor" in file_path.lower():
        return "editor"
    elif "theme" in file_path.lower():
        return "theme"
    elif "search" in file_path.lower():
        return "search"
    elif "git" in file_path.lower():
        return "git"
    elif "project" in file_path.lower():
        return "project"
    elif "language" in file_path.lower():
        return "language"
    elif "buffer" in file_path.lower():
        return "buffer"
    elif "workspace" in file_path.lower():
        return "workspace"
    
    # 根据内容分类
    text_lower = text.lower()
    if any(word in text_lower for word in ["error", "错误", "failed", "失败"]):
        return "error"
    elif any(word in text_lower for word in ["warning", "警告", "warn"]):
        return "warning"
    elif any(word in text_lower for word in ["save", "保存", "open", "打开", "close", "关闭"]):
        return "file_operations"
    elif any(word in text_lower for word in ["copy", "复制", "paste", "粘贴", "cut", "剪切"]):
        return "edit"
    elif any(word in text_lower for word in ["settings", "设置", "preferences", "首选项"]):
        return "settings"
    elif any(word in text_lower for word in ["search", "搜索", "find", "查找", "replace", "替换"]):
        return "search"
    
    return "general"


def extract_from_rust_file(file_path: Path, exclude_patterns: List[re.Pattern]) -> List[StringEntry]:
    """从 Rust 文件提取字符串"""
    entries = []
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            lines = content.split("\n")
    except Exception as e:
        return entries
    
    # Rust 字符串模式
    # 1. 普通字符串 "..."
    # 2. 原始字符串 r#"..."# 或 r##"..."##
    # 3. Label 文本通常在 .label("...") 中
    
    patterns = [
        # label 方法调用
        (r'\.label\s*\(\s*"([^"]+)"\s*\)', "label"),
        # title 方法调用
        (r'\.title\s*\(\s*"([^"]+)"\s*\)', "title"),
        # description 方法调用
        (r'\.description\s*\(\s*"([^"]+)"\s*\)', "description"),
        # tooltip 方法调用
        (r'\.tooltip\s*\(\s*"([^"]+)"\s*\)', "tooltip"),
        # placeholder 方法调用
        (r'\.placeholder\s*\(\s*"([^"]+)"\s*\)', "placeholder"),
        # text 方法调用
        (r'\.text\s*\(\s*"([^"]+)"\s*\)', "text"),
        # 普通字符串字面量 (上下文中包含特定关键词)
        (r'"([A-Z][^"]*[a-zA-Z][^"]*)"', "string"),
        # 包含空格的字符串 (更可能是 UI 文本)
        (r'"([^"]+\s+[^"]*)"', "string"),
    ]
    
    file_str = str(file_path)
    
    for pattern, context in patterns:
        regex = re.compile(pattern)
        for match in regex.finditer(content):
            text = match.group(1)
            
            # 跳过不需要翻译的
            if should_exclude(text, exclude_patterns):
                continue
            
            # 计算行号
            line_num = content[:match.start()].count("\n") + 1
            
            # 获取上下文
            context_line = lines[line_num - 1].strip() if line_num <= len(lines) else ""
            
            # 分类
            category = categorize_string(text, file_str)
            
            entries.append(StringEntry(
                text=text,
                file=file_str,
                line=line_num,
                context=context_line[:100],  # 限制长度
                category=category
            ))
    
    return entries


def extract_from_tsx_file(file_path: Path, exclude_patterns: List[re.Pattern]) -> List[StringEntry]:
    """从 TSX/TypeScript 文件提取字符串"""
    entries = []
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
            lines = content.split("\n")
    except Exception as e:
        return entries
    
    # TSX 字符串模式
    patterns = [
        # JSX 文本内容
        (r'>\s*([A-Z][^<>{]*[a-zA-Z][^<>{]*)\s*<', "jsx_text"),
        # 字符串属性
        (r'(?:title|label|placeholder|alt|aria-label|tooltip)\s*[=:]\s*["\']([^"\']+)["\']', "attribute"),
        # 字符串模板中的文本
        (r'`([^`]*[a-zA-Z][^`]*)`', "template"),
    ]
    
    file_str = str(file_path)
    
    for pattern, context in patterns:
        regex = re.compile(pattern)
        for match in regex.finditer(content):
            text = match.group(1).strip()
            
            if should_exclude(text, exclude_patterns):
                continue
            
            line_num = content[:match.start()].count("\n") + 1
            context_line = lines[line_num - 1].strip() if line_num <= len(lines) else ""
            category = categorize_string(text, file_str)
            
            entries.append(StringEntry(
                text=text,
                file=file_str,
                line=line_num,
                context=context_line[:100],
                category=category
            ))
    
    return entries


def extract_from_json_file(file_path: Path, exclude_patterns: List[re.Pattern]) -> List[StringEntry]:
    """从 JSON 文件提取字符串"""
    entries = []
    
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            data = json.load(f)
    except Exception:
        return entries
    
    file_str = str(file_path)
    
    def extract_from_value(value, path=""):
        if isinstance(value, str):
            if not should_exclude(value, exclude_patterns):
                category = categorize_string(value, file_str)
                entries.append(StringEntry(
                    text=value,
                    file=file_str,
                    line=0,
                    context=path,
                    category=category
                ))
        elif isinstance(value, dict):
            for k, v in value.items():
                extract_from_value(v, f"{path}.{k}" if path else k)
        elif isinstance(value, list):
            for i, item in enumerate(value):
                extract_from_value(item, f"{path}[{i}]")
    
    extract_from_value(data)
    return entries


def should_scan_file(file_path: Path, config: dict) -> bool:
    """检查是否应该扫描该文件"""
    file_str = str(file_path)
    
    # 检查扩展名
    if file_path.suffix not in config["extraction"]["file_extensions"]:
        return False
    
    # 检查排除目录
    for exclude_dir in config["extraction"]["exclude_dirs"]:
        if exclude_dir in file_str:
            return False
    
    # 检查排除文件
    for exclude_pattern in config["extraction"]["exclude_files"]:
        if file_path.match(exclude_pattern):
            return False
    
    return True


def extract_strings(config: dict, source_dir: Path) -> ExtractionResult:
    """从源码中提取所有字符串"""
    result = ExtractionResult()
    exclude_patterns = compile_exclude_patterns(config["extraction"]["exclude_patterns"])
    
    # 收集所有需要扫描的文件
    print(f"{Fore.CYAN}正在扫描源码目录...{Style.RESET_ALL}")
    
    all_files = []
    for ext in config["extraction"]["file_extensions"]:
        all_files.extend(source_dir.rglob(f"*{ext}"))
    
    # 过滤文件
    all_files = [f for f in all_files if should_scan_file(f, config)]
    
    print(f"{Fore.CYAN}找到 {len(all_files)} 个文件需要处理{Style.RESET_ALL}")
    
    # 提取字符串
    all_entries = []
    category_counts = defaultdict(int)
    
    for file_path in tqdm(all_files, desc="提取字符串"):
        ext = file_path.suffix
        
        if ext == ".rs":
            entries = extract_from_rust_file(file_path, exclude_patterns)
        elif ext in [".tsx", ".ts", ".js"]:
            entries = extract_from_tsx_file(file_path, exclude_patterns)
        elif ext == ".json":
            entries = extract_from_json_file(file_path, exclude_patterns)
        else:
            continue
        
        all_entries.extend(entries)
        result.total_files += 1
    
    # 去重并统计
    unique_texts: Dict[str, StringEntry] = {}
    for entry in all_entries:
        if entry.text not in unique_texts:
            unique_texts[entry.text] = entry
            category_counts[entry.category] += 1
        result.total_strings += 1
    
    result.unique_strings = len(unique_texts)
    result.by_category = dict(category_counts)
    result.entries = [e.to_dict() for e in unique_texts.values()]
    
    return result


def save_results(result: ExtractionResult, output_path: Path):
    """保存提取结果"""
    output_data = {
        "metadata": {
            "total_files": result.total_files,
            "total_strings": result.total_strings,
            "unique_strings": result.unique_strings,
            "by_category": result.by_category
        },
        "strings": result.entries
    }
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 字符串提取"
    )
    parser.add_argument(
        "--source", "-s",
        help="Zed 源码目录",
        default=None
    )
    parser.add_argument(
        "--output", "-o",
        help="输出文件路径",
        default=None
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="显示详细信息"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具 - 字符串提取{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    # 加载配置
    config = load_config()
    
    # 确定源码目录
    if args.source:
        source_dir = Path(args.source)
    else:
        source_dir = PROJECT_ROOT / config["zed"]["source_dir"]
    
    if not source_dir.exists():
        print(f"{Fore.RED}错误: 源码目录不存在: {source_dir}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}请先运行 1_init.py 同步源码{Style.RESET_ALL}")
        sys.exit(1)
    
    # 确定输出路径
    if args.output:
        output_path = Path(args.output)
    else:
        output_dir = PROJECT_ROOT / config["translation"]["translations_dir"]
        output_path = output_dir / config["translation"]["strings_file"]
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # 提取字符串
    result = extract_strings(config, source_dir)
    
    # 保存结果
    save_results(result, output_path)
    
    # 打印统计
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}提取完成！{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"\n统计信息:")
    print(f"  - 扫描文件数: {result.total_files}")
    print(f"  - 提取字符串总数: {result.total_strings}")
    print(f"  - 唯一字符串数: {result.unique_strings}")
    print(f"\n按类别统计:")
    for category, count in sorted(result.by_category.items(), key=lambda x: -x[1]):
        print(f"  - {category}: {count}")
    print(f"\n输出文件: {output_path}")


if __name__ == "__main__":
    main()
