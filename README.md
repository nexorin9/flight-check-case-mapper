# 飞检案例逆向自查映射器

从国家医保局及各地医保局公开的飞行检查通报中，自动提取「违规手段→违规类型→处罚结果」的结构化映射，生成可直接用于医院自查的重点关注清单，帮助医院在飞检前精准识别高风险领域。

## 项目背景

飞行检查（飞检）是医保监管部门对定点医疗机构进行的重要监管手段。每年国家医保局及各地医保局都会发布大量飞检通报，披露各类违规行为。但医院往往：

- **信息分散**：通报分布在不同平台，难以汇总分析
- **口径不清**：同类违规在不同地区表述不一，难以归类
- **自查困难**：不清楚哪些违规手段在本地发生过，对应哪些风险点

本工具旨在解决以上痛点，通过自动化手段将公开的飞检通报转化为医院可直接使用的自查清单。

## 技术栈

- **Python**：NLP 数据处理、分类映射、清单生成
- **Node.js/TypeScript**：CLI 界面、HTML 报告可视化
- **Jinja2**：HTML 模板渲染

## 核心模块

| 模块 | 说明 |
|------|------|
| `classifier.py` | 违规分类体系定义，包含 8 大违规类型（过度检查、过度用药、虚构服务、串换项目、分解收费、超标准收费、挂床住院、冒名就医）的关键词定义和自查字段 |
| `extractor.py` | NLP 提取器，从通报文本自动提取违规金额、医院级别、违规手段描述、涉及科室等关键字段，支持批量处理 |
| `mapper.py` | 分类映射器，将提取结果与违规类型关键词进行匹配打分，返回匹配的分类及置信度，生成违规类型×医院级别矩阵 |
| `checklist_generator.py` | 自查清单生成器，将违规分类转化为优先级排序的自查清单，包含数据字段名称、比对方法、阈值等可操作要点 |
| `report_generator.py` | HTML 可视化报告生成器，生成包含饼图（违规类型分布）、条形图（Top10高频违规）、自查优先级列表的交互式报告 |
| `pipeline.py` | 完整分析管道，串联数据加载→NLP提取→分类映射→自查清单生成→HTML报告全流程 |

## 快速开始

### 环境要求

- Python 3.8+
- Node.js 16+

### 安装

```bash
# 克隆项目
git clone <repo-url>
cd flight-check-case-mapper

# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Node.js 依赖
npm install
```

### 使用方法

#### 导入通报数据

```bash
# 导入单条或批量通报数据（支持 JSON 数组或单条记录）
node bin/cli.js import --json data/sample_inspection_reports.json --overwrite

# 追加模式（不覆盖已有数据）
node bin/cli.js import --json data/sample_batch_reports.json

# 查看帮助
node bin/cli.js import --help
```

#### 分析数据

```bash
# 分析已导入的数据，生成 HTML 报告和自查清单
node bin/cli.js analyze --output ./output

# 指定数据源路径分析
node bin/cli.js analyze --data data/user_reports.json --output ./output

# 查看帮助
node bin/cli.js analyze --help
```

#### 生成报告

```bash
# 生成 HTML 可视化报告（默认）
node bin/cli.js report --format html

# 仅输出自查清单（JSON 格式，便于程序进一步处理）
node bin/cli.js report --checklist --format json

# 指定数据源生成报告
node bin/cli.js report --data data/user_reports.json --format html

# 查看帮助
node bin/cli.js report --help
```

#### Python CLI（独立使用）

```bash
# 查看帮助
python -m src.pipeline --help

# 导入数据
python -m src.pipeline import data/sample_inspection_reports.json --output ./output

# 分析数据
python -m src.pipeline analyze --data data/user_reports.json --output ./output
```

## 输出说明

### 输出目录结构

```
output/
├── report.html          # HTML 可视化报告
└── analysis_result.json # 结构化分析结果（含映射结果和自查清单）
```

### report.html 报告内容

| 区块 | 说明 |
|------|------|
| 摘要统计 | 违规案例总数、涉及总金额、覆盖医院级别分布 |
| 违规类型分布饼图 | 8 大违规类型的占比可视化（SVG 交互式图表） |
| 高频违规 Top10 | 出现频率最高的 10 种违规手段条形图 |
| 自查优先级清单 | 按高/中/低优先级排序的自查要点，含风险说明和推荐比对字段 |
| 页脚 | 报告生成时间、工具版本信息 |

### analysis_result.json 结构

```json
{
  "summary": { "total_cases": 10, "total_amount": "XXX万元", ... },
  "violation_matrix": { "过度检查": 3, "虚构服务": 2, ... },
  "checklist": [
    {
      "priority": "高",
      "violation_type": "过度检查",
      "risk_description": "...",
      "check_items": [
        { "field": "检验检查收入占比", "method": "与同类医院均值比对", "threshold": "超过均值20%" }
      ]
    }
  ]
}
```

### 数据文件

| 文件 | 说明 |
|------|------|
| `data/user_reports.json` | 已导入的通报数据（可通过 import 命令追加） |
| `data/sample_inspection_reports.json` | 示例数据（10 条典型飞检通报） |
| `data/sample_batch_reports.json` | 批量示例数据（15-20 条，覆盖更多场景） |

## 适用场景

- 医院医保办自查准备
- 信息科数据合规审计
- 等级评审/飞检演练材料准备

## 输入数据格式

导入的 JSON 数据支持以下格式（单条或数组）：

```json
{
  "id": "R001",
  "hospital_level": "三甲",
  "region": "华东",
  "violation_text": "某医院在患者无指征情况下，为患者开展了多项重复检查项目，涉及违规金额约 15 万元。",
  "amount": "15万元",
  "penalty": "追回医保基金15万元，处以2倍罚款",
  "date": "2024-03-15"
}
```

### 必填字段

| 字段 | 说明 |
|------|------|
| `violation_text` | 违规行为描述文本（核心字段，用于 NLP 提取） |

### 选填字段

| 字段 | 说明 |
|------|------|
| `id` | 通报唯一标识 |
| `hospital_level` | 医院级别（三甲/三乙/二甲等） |
| `region` | 地区 |
| `amount` | 违规金额 |
| `penalty` | 处罚结果 |
| `date` | 通报日期 |

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
