# Zed CN - Zed 编辑器中文本地化构建工具

将 Zed 编辑器本地化为中文版本的一站式构建工具。

## 功能特性

- 自动同步 Zed 最新源码
- 智能提取需要翻译的 UI 字符串
- JSON 格式管理翻译，便于协作
- 自动应用翻译并编译
- 生成 Windows 安装包和便携版
- GitHub Actions 自动构建

## 环境要求

### 必需
- **Python 3.10+**
- **Git**
- **Rust** (编译 Zed 所需)
  - 安装: https://rustup.rs

### 可选
- **NSIS** (创建 Windows 安装程序)
  - 下载: https://nsis.sourceforge.io/

## 快速开始

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 一键构建

**Windows:**
```cmd
build.bat
```

**或使用 Python:**
```bash
python scripts/build.py
```

### 3. 分步构建

```bash
# 步骤 1: 同步源码
python scripts/1_init.py

# 步骤 2: 提取字符串
python scripts/2_extract.py

# 步骤 3: 应用翻译
python scripts/3_translate.py

# 步骤 4: 编译
python scripts/4_build.py

# 步骤 5: 打包
python scripts/5_package.py
```

## 目录结构

```
zed-cn/
├── scripts/
│   ├── 1_init.py        # 源码同步
│   ├── 2_extract.py     # 字符串提取
│   ├── 3_translate.py   # 翻译应用
│   ├── 4_build.py       # 编译构建
│   ├── 5_package.py     # 打包发布
│   └── build.py         # 一键构建入口
├── translations/
│   ├── strings.json     # 提取的源字符串
│   └── zh-CN.json       # 中文翻译
├── installer/
│   ├── setup.nsi        # NSIS 安装脚本模板
│   └── README_ICONS.txt # 图标说明
├── .github/workflows/
│   └── build.yml        # GitHub Actions 配置
├── config.yaml          # 项目配置
├── requirements.txt     # Python 依赖
└── build.bat            # Windows 一键构建
```

## 翻译贡献

### 编辑翻译

1. 打开 `translations/zh-CN.json`
2. 在 `"strings"` 对象中添加或修改翻译:

```json
{
  "strings": {
    "File": "文件",
    "Edit": "编辑",
    "Save": "保存"
  }
}
```

### 查看未翻译项

```bash
python scripts/3_translate.py --validate
```

未翻译的字符串会保存在 `translations/untranslated.json`。

## 配置说明

编辑 `config.yaml` 自定义构建行为:

```yaml
# Zed 版本
zed:
  version: "latest"  # 或指定版本如 "v0.165.2"

# 构建目标
build:
  targets:
    windows:
      enabled: true
      arch: "x86_64-pc-windows-msvc"

# 安装包信息
installer:
  app_name: "Zed CN"
  publisher: "Zed CN Community"
```

## GitHub Actions 自动构建

项目配置了 GitHub Actions 自动构建:

- **定时构建**: 每天 UTC 0:00 (北京时间 8:00)
- **推送触发**: 推送到 main/master 分支时
- **手动触发**: 在 Actions 页面手动运行

### 使用自动构建

1. Fork 本仓库
2. 在仓库设置中启用 Actions
3. 等待自动构建完成
4. 在 Releases 页面下载

## 常见问题

### Q: 编译失败怎么办?

1. 确保已安装 Rust 和 Visual Studio Build Tools
2. 尝试清理后重新构建: `python scripts/build.py --clean`
3. 检查网络连接 (需要下载依赖)

### Q: 如何更新翻译?

1. 运行 `python scripts/2_extract.py` 提取最新字符串
2. 编辑 `translations/zh-CN.json` 添加翻译
3. 运行 `python scripts/3_translate.py --validate` 验证

### Q: 支持其他平台吗?

目前主要支持 Windows。Linux 和 macOS 构建需要:
- 在相应平台上运行
- 或修改 GitHub Actions 配置

## 致谢

- [Zed Industries](https://zed.dev/) - 创建了出色的 Zed 编辑器
- [Nriver/zed-translation](https://github.com/Nriver/zed-translation) - 提供翻译思路
- [TC999/zed-loc](https://github.com/TC999/zed-loc) - 提取工具参考

## 许可证

本项目采用 MIT 许可证。

Zed 编辑器版权归 Zed Industries 所有。
