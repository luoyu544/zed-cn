#!/usr/bin/env python3
"""
Zed CN 构建工具 - 翻译应用脚本
Step 3: 将翻译应用到 Zed 源码
"""

import os
import re
import sys
import json
import argparse
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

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
class TranslationStats:
    """翻译统计"""
    total: int = 0
    translated: int = 0
    skipped: int = 0
    errors: int = 0
    files_modified: int = 0


def load_config():
    """加载配置文件"""
    config_path = PROJECT_ROOT / "config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_strings(strings_path: Path) -> Dict:
    """加载提取的字符串"""
    with open(strings_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_translations(translations_path: Path) -> Dict[str, str]:
    """加载翻译文件"""
    if not translations_path.exists():
        print(f"{Fore.YELLOW}翻译文件不存在，创建空文件: {translations_path}{Style.RESET_ALL}")
        return {}
    
    with open(translations_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # 支持两种格式：
    # 1. { "source": "translation", ... }
    # 2. { "strings": { "source": "translation", ... }, ... }
    if "strings" in data:
        return data["strings"]
    return data


def escape_regex(text: str) -> str:
    """转义正则表达式特殊字符"""
    special_chars = r'\.^$*+?{}[]|()'
    result = []
    for char in text:
        if char in special_chars:
            result.append('\\' + char)
        else:
            result.append(char)
    return ''.join(result)


def apply_translation_to_file(
    file_path: Path,
    translations: Dict[str, str],
    stats: TranslationStats
) -> bool:
    """
    将翻译应用到单个文件
    
    返回: 文件是否被修改
    """
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            original_content = f.read()
    except Exception as e:
        stats.errors += 1
        return False
    
    modified_content = original_content
    file_modified = False
    
    # 按字符串长度降序排序，避免短字符串替换影响长字符串
    sorted_translations = sorted(
        translations.items(),
        key=lambda x: len(x[0]),
        reverse=True
    )
    
    for source, target in sorted_translations:
        if not target or source == target:
            stats.skipped += 1
            continue
        
        stats.total += 1
        
        # 转义源文本中的正则特殊字符
        escaped_source = escape_regex(source)
        
        # 构建匹配模式 - 匹配引号中的文本
        # 需要处理多种引号格式
        patterns = [
            # 双引号字符串
            (f'"{escaped_source}"', f'"{target}"'),
            # 单引号字符串 (较少见)
            (f"'{escaped_source}'", f"'{target}'"),
            # 原始字符串 r#"..."#
            (f'r#"{escaped_source}"#', f'r#"{target}"#'),
        ]
        
        for pattern, replacement in patterns:
            try:
                # 使用字面替换而非正则替换
                old_text = pattern.replace('\\', '')
                if old_text in modified_content:
                    modified_content = modified_content.replace(old_text, replacement)
                    file_modified = True
                    stats.translated += 1
            except Exception as e:
                stats.errors += 1
    
    # 如果内容有变化，写回文件
    if file_modified:
        try:
            with open(file_path, "w", encoding="utf-8", newline="") as f:
                f.write(modified_content)
            stats.files_modified += 1
        except Exception as e:
            print(f"{Fore.RED}写入文件失败: {file_path}: {e}{Style.RESET_ALL}")
            stats.errors += 1
            return False
    
    return file_modified


def apply_translations(
    source_dir: Path,
    translations: Dict[str, str],
    config: dict
) -> TranslationStats:
    """将翻译应用到所有源文件"""
    stats = TranslationStats()
    
    # 收集所有需要处理的文件
    all_files = []
    for ext in config["extraction"]["file_extensions"]:
        all_files.extend(source_dir.rglob(f"*{ext}"))
    
    # 过滤文件
    def should_process(file_path: Path) -> bool:
        file_str = str(file_path)
        for exclude_dir in config["extraction"]["exclude_dirs"]:
            if exclude_dir in file_str:
                return False
        for exclude_pattern in config["extraction"]["exclude_files"]:
            if file_path.match(exclude_pattern):
                return False
        return True
    
    all_files = [f for f in all_files if should_process(f)]
    
    print(f"{Fore.CYAN}正在处理 {len(all_files)} 个文件...{Style.RESET_ALL}")
    
    for file_path in tqdm(all_files, desc="应用翻译"):
        apply_translation_to_file(file_path, translations, stats)
    
    return stats


def validate_translations(translations: Dict[str, str]) -> List[Tuple[str, str]]:
    """验证翻译，返回问题列表"""
    issues = []
    
    for source, target in translations.items():
        if not target:
            issues.append((source, "翻译为空"))
            continue
        
        if source == target:
            issues.append((source, "翻译与原文相同"))
            continue
        
        # 检查格式占位符
        source_placeholders = set(re.findall(r'\{[^}]+\}', source))
        target_placeholders = set(re.findall(r'\{[^}]+\}', target))
        
        if source_placeholders != target_placeholders:
            missing = source_placeholders - target_placeholders
            extra = target_placeholders - source_placeholders
            msg = f"占位符不匹配"
            if missing:
                msg += f" 缺少: {missing}"
            if extra:
                msg += f" 多余: {extra}"
            issues.append((source, msg))
    
    return issues


def generate_untranslated(
    strings_data: Dict,
    translations: Dict[str, str],
    output_path: Path
):
    """生成未翻译字符串列表"""
    untranslated = []
    
    for entry in strings_data.get("strings", []):
        source = entry["text"]
        if source not in translations or not translations[source]:
            untranslated.append({
                "text": source,
                "file": entry["file"],
                "line": entry["line"],
                "category": entry["category"]
            })
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(untranslated, f, ensure_ascii=False, indent=2)
    
    print(f"{Fore.CYAN}未翻译字符串已保存到: {output_path}{Style.RESET_ALL}")
    print(f"{Fore.YELLOW}未翻译: {len(untranslated)} 条{Style.RESET_ALL}")


def main():
    parser = argparse.ArgumentParser(
        description="Zed CN 构建工具 - 翻译应用"
    )
    parser.add_argument(
        "--source", "-s",
        help="Zed 源码目录",
        default=None
    )
    parser.add_argument(
        "--translations", "-t",
        help="翻译文件路径",
        default=None
    )
    parser.add_argument(
        "--strings",
        help="字符串文件路径",
        default=None
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="仅验证翻译，不应用"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="模拟运行，不修改文件"
    )
    
    args = parser.parse_args()
    
    print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}  Zed CN 构建工具 - 翻译应用{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}\n")
    
    # 加载配置
    config = load_config()
    
    # 确定路径
    if args.source:
        source_dir = Path(args.source)
    else:
        source_dir = PROJECT_ROOT / config["zed"]["source_dir"]
    
    translations_dir = PROJECT_ROOT / config["translation"]["translations_dir"]
    
    if args.translations:
        translations_path = Path(args.translations)
    else:
        translations_path = translations_dir / config["translation"]["main_file"]
    
    if args.strings:
        strings_path = Path(args.strings)
    else:
        strings_path = translations_dir / config["translation"]["strings_file"]
    
    # 检查路径
    if not source_dir.exists():
        print(f"{Fore.RED}错误: 源码目录不存在: {source_dir}{Style.RESET_ALL}")
        sys.exit(1)
    
    if not strings_path.exists():
        print(f"{Fore.RED}错误: 字符串文件不存在: {strings_path}{Style.RESET_ALL}")
        sys.exit(1)
    
    # 加载文件
    print(f"{Fore.CYAN}加载字符串文件...{Style.RESET_ALL}")
    strings_data = load_strings(strings_path)
    print(f"  唯一字符串数: {strings_data['metadata']['unique_strings']}")
    
    print(f"{Fore.CYAN}加载翻译文件...{Style.RESET_ALL}")
    translations = load_translations(translations_path)
    print(f"  翻译条目数: {len(translations)}")
    
    # 验证翻译
    if args.validate or args.dry_run:
        print(f"\n{Fore.CYAN}验证翻译...{Style.RESET_ALL}")
        issues = validate_translations(translations)
        if issues:
            print(f"{Fore.YELLOW}发现 {len(issues)} 个问题:{Style.RESET_ALL}")
            for source, issue in issues[:10]:
                print(f"  - {source[:50]}...: {issue}")
            if len(issues) > 10:
                print(f"  ... 还有 {len(issues) - 10} 个问题")
        else:
            print(f"{Fore.GREEN}翻译验证通过！{Style.RESET_ALL}")
    
    # 生成未翻译列表
    untranslated_path = translations_dir / "untranslated.json"
    generate_untranslated(strings_data, translations, untranslated_path)
    
    # 应用翻译
    if not args.validate and not args.dry_run:
        print(f"\n{Fore.CYAN}应用翻译到源码...{Style.RESET_ALL}")
        stats = apply_translations(source_dir, translations, config)
        
        print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}翻译应用完成！{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
        print(f"\n统计信息:")
        print(f"  - 处理字符串数: {stats.total}")
        print(f"  - 已翻译: {stats.translated}")
        print(f"  - 跳过: {stats.skipped}")
        print(f"  - 错误: {stats.errors}")
        print(f"  - 修改文件数: {stats.files_modified}")
    else:
        print(f"\n{Fore.CYAN}{'='*50}{Style.RESET_ALL}")
        if args.dry_run:
            print(f"{Fore.YELLOW}模拟运行完成，未修改任何文件{Style.RESET_ALL}")
        else:
            print(f"{Fore.GREEN}验证完成{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*50}{Style.RESET_ALL}")


if __name__ == "__main__":
    main()
