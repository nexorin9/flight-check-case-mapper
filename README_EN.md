# Flight Inspection Case Reverse Self-Audit Mapper

Automatically extracts structured mappings of "violation method → violation type → penalty result" from publicly available flight inspection bulletins issued by the National Healthcare Security Administration and local branches, generating actionable self-audit checklists directly usable by hospitals to precisely identify high-risk areas before inspections.

## Project Background

Flight inspection (飞检) is a major regulatory tool used by healthcare security regulators on designated medical institutions. Each year, the National Healthcare Security Administration and local bureaus publish numerous inspection bulletins disclosing various violations. However, hospitals often face:

- **Scattered Information**: Bulletins are distributed across different platforms, making aggregation and analysis difficult
- **Inconsistent Terminology**: Similar violations are described differently across regions, complicating classification
- **Difficult Self-Audit**: Unclear which violation methods have occurred locally and what corresponding risk points exist

This tool addresses these pain points by automatically converting public inspection bulletins into self-audit checklists directly usable by hospitals.

## Tech Stack

- **Python**: NLP data processing, classification mapping, checklist generation
- **Node.js/TypeScript**: CLI interface, HTML report visualization
- **Jinja2**: HTML template rendering

## Core Modules

| Module | Description |
|--------|-------------|
| `classifier.py` | Violation classification system definition, containing keyword definitions and self-audit fields for 8 major violation types (over-examination, over-medication, fictitious services, item substitution, decomposed billing, over-standard billing, bed-riding hospitalization, impersonation for medical services) |
| `extractor.py` | NLP extractor, automatically extracts key fields such as violation amounts, hospital levels, violation method descriptions, and involved departments from bulletin text, supporting batch processing |
| `mapper.py` | Classification mapper, matches extraction results with violation type keywords and returns matched classifications with confidence scores, generating a violation type × hospital level matrix |
| `checklist_generator.py` | Self-audit checklist generator, converts violation classifications into priority-ranked self-audit checklists with actionable points including data field names, comparison methods, and thresholds |
| `report_generator.py` | HTML visualization report generator, produces interactive reports containing pie charts (violation type distribution), bar charts (Top 10 high-frequency violations), and self-audit priority lists |
| `pipeline.py` | Complete analysis pipeline, connecting data loading → NLP extraction → classification mapping → self-audit checklist generation → HTML report full workflow |

## Quick Start

### Environment Requirements

- Python 3.8+
- Node.js 16+

### Installation

```bash
# Clone the project
git clone <repo-url>
cd flight-check-case-mapper

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
npm install
```

### Usage

#### Import Bulletin Data

```bash
# Import single or batch bulletin data (supports JSON array or single record)
node bin/cli.js import --json data/sample_inspection_reports.json --overwrite

# Append mode (does not overwrite existing data)
node bin/cli.js import --json data/sample_batch_reports.json

# View help
node bin/cli.js import --help
```

#### Analyze Data

```bash
# Analyze imported data, generate HTML report and self-audit checklist
node bin/cli.js analyze --output ./output

# Specify data source path for analysis
node bin/cli.js analyze --data data/user_reports.json --output ./output

# View help
node bin/cli.js analyze --help
```

#### Generate Reports

```bash
# Generate HTML visualization report (default)
node bin/cli.js report --format html

# Output self-audit checklist only (JSON format, for further program processing)
node bin/cli.js report --checklist --format json

# Specify data source to generate report
node bin/cli.js report --data data/user_reports.json --format html

# View help
node bin/cli.js report --help
```

#### Python CLI (Standalone Use)

```bash
# View help
python -m src.pipeline --help

# Import data
python -m src.pipeline import data/sample_inspection_reports.json --output ./output

# Analyze data
python -m src.pipeline analyze --data data/user_reports.json --output ./output
```

## Output Description

### Output Directory Structure

```
output/
├── report.html          # HTML visualization report
└── analysis_result.json # Structured analysis results (containing mapping results and self-audit checklist)
```

### report.html Report Content

| Section | Description |
|---------|-------------|
| Summary Statistics | Total violation cases, total amount involved, hospital level distribution |
| Violation Type Distribution Pie Chart | Proportion visualization of 8 major violation types (SVG interactive charts) |
| Top 10 High-Frequency Violations | Bar chart of the 10 most frequent violation methods |
| Self-Audit Priority Checklist | Self-audit points sorted by high/medium/low priority, with risk descriptions and recommended comparison fields |
| Footer | Report generation time, tool version information |

### analysis_result.json Structure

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

### Data Files

| File | Description |
|------|-------------|
| `data/user_reports.json` | Imported bulletin data (can be appended via import command) |
| `data/sample_inspection_reports.json` | Sample data (10 typical flight inspection bulletins) |
| `data/sample_batch_reports.json` | Batch sample data (15-20 items, covering more scenarios) |

## Applicable Scenarios

- Hospital Medical Insurance Office self-audit preparation
- Information科 data compliance audit
- Grade evaluation / flight inspection drill material preparation

## Input Data Format

Imported JSON data supports the following format (single or array):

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

### Required Fields

| Field | Description |
|-------|-------------|
| `violation_text` | Violation behavior description text (core field, used for NLP extraction) |

### Optional Fields

| Field | Description |
|-------|-------------|
| `id` | Bulletin unique identifier |
| `hospital_level` | Hospital level (三甲/三乙/二甲 etc.) |
| `region` | Region |
| `amount` | Violation amount |
| `penalty` | Penalty result |
| `date` | Bulletin date |

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
