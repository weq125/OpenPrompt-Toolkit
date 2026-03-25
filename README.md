# OpenPrompt Toolkit

中文名称：开放提示词实验助手

## 项目简介

OpenPrompt Toolkit 是一个纯 Python 实现的提示词实验工具箱，适合课程设计、研究生原创开源软件申报、竞赛项目展示和二次开发学习。项目覆盖提示词实验的完整流程，包括数据集导入与清洗、提示词模板管理、批量实验运行、结果评测与对比。

项目默认使用本地示例数据和本地模拟响应器，不依赖任何付费 API，也不要求联网，复制后即可在本地运行。

## 功能说明

### 1. 数据集导入与清洗

- 支持读取 CSV 和 JSON 数据
- 自动统一字段格式：`id`、`input_text`、`expected_output`、`category`
- 支持去除空值、去除重复项、文本去首尾空格
- 自动生成长度统计字段：`input_length`、`expected_length`
- 清洗结果保存为新的 CSV 文件

### 2. 提示词模板管理

- 支持创建、保存、加载提示词模板
- 模板支持占位符，例如 `{input_text}`、`{category}`
- 支持列出模板、查看模板详情、删除模板
- 默认内置 3 个示例模板

### 3. 批量实验运行

- 使用清洗后的数据集和指定模板批量生成提示词
- 内置本地模拟响应器 `LocalPromptSimulator`
- 不调用真实大模型 API
- 自动保存实验记录，包括样本编号、模板名、提示词文本、模型输出、期望输出、时间戳等信息

### 4. 结果评测与对比

- 支持完全匹配率评测
- 支持基于 `difflib.SequenceMatcher` 的文本相似度评测
- 支持平均输出长度统计
- 支持导出 JSON 评测报告
- 支持对两个实验结果文件进行对比，并在终端输出可读性总结

## 技术特点

- Python 3.10+
- 基于 `argparse` 构建命令行工具
- 使用 `pandas` 进行表格数据处理
- 使用 `pytest` 编写基础测试
- 使用本地文件系统保存模板、实验结果和报告
- 代码结构清晰，适合课程学习与二次开发

## 安装方式

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd OpenPrompt-Toolkit
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

## 使用示例

### 1. 清洗示例数据

```bash
python main.py clean --input data/raw/sample_dataset.csv --output data/processed/cleaned_dataset.csv
```

### 2. 查看默认模板

```bash
python main.py template list
```

### 3. 新增模板

```bash
python main.py template add --name qa_custom --template-text "请根据下面内容直接回答：{input_text}" --description "自定义问答模板"
```

### 4. 查看模板详情

```bash
python main.py template show --name qa_basic
```

### 5. 删除模板

```bash
python main.py template delete --name qa_custom --yes
```

### 6. 批量运行实验

```bash
python main.py run --data data/processed/cleaned_dataset.csv --template qa_basic --output results/run_basic.csv
```

### 7. 评测实验结果

```bash
python main.py evaluate --input results/run_basic.csv --report reports/report_basic.json
```

### 8. 对比两个实验结果

```bash
python main.py run --data data/processed/cleaned_dataset.csv --template qa_step_by_step --output results/run_steps.csv
python main.py compare --a results/run_basic.csv --b results/run_steps.csv
```

### 9. 运行测试

```bash
python -m pytest tests -q
```

如果本地 Python 环境加载了很多第三方 pytest 插件，也可以使用下面的更稳定写法：

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests -q
```

## 项目结构

```text
OpenPrompt-Toolkit/
├─ README.md
├─ LICENSE
├─ requirements.txt
├─ .gitignore
├─ main.py
├─ config/
│  ├─ __init__.py
│  └─ settings.py
├─ data/
│  ├─ raw/
│  │  └─ sample_dataset.csv
│  └─ processed/
│     └─ .gitkeep
├─ templates/
│  └─ default_templates.json
├─ results/
│  └─ .gitkeep
├─ reports/
│  └─ .gitkeep
├─ src/
│  ├─ __init__.py
│  ├─ cleaner.py
│  ├─ template_manager.py
│  ├─ runner.py
│  ├─ evaluator.py
│  ├─ comparator.py
│  ├─ simulator.py
│  ├─ utils.py
│  └─ schemas.py
└─ tests/
   ├─ test_cleaner.py
   ├─ test_template_manager.py
   └─ test_evaluator.py
```

## 数据格式说明

输入数据支持 CSV 或 JSON，字段格式如下：

| 字段名 | 是否必需 | 说明 |
| --- | --- | --- |
| `id` | 是 | 样本唯一标识 |
| `input_text` | 是 | 输入文本 |
| `expected_output` | 是 | 期望输出 |
| `category` | 否 | 样本类别 |

清洗后的 CSV 会新增两个统计字段：

- `input_length`
- `expected_length`

## 测试情况

当前项目已包含 3 组 `pytest` 测试，覆盖：

- 数据清洗
- 模板管理
- 评测与对比

## 适合 GitHub 展示的原因

- 项目结构完整
- 核心功能可直接运行
- 提供样例数据和默认模板
- 提供命令行入口
- 提供测试代码
- 提供开源许可证
- 便于后续继续扩展

## 后续可扩展方向

- 接入真实大模型 API 作为可选执行器
- 支持更多评测指标，如 BLEU、ROUGE、关键词覆盖率
- 支持实验配置文件批量调度
- 支持模板版本控制和模板标签管理
- 支持按类别生成分组评测报告
- 支持导出 Markdown 或 HTML 实验报告

## 开源许可证

本项目使用 MIT License。
