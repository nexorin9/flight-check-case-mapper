#!/usr/bin/env node

/**
 * 飞检案例逆向自查映射器 - CLI 入口
 *
 * 使用示例:
 *   # 导入通报数据
 *   node bin/cli.js import --json data/sample_inspection_reports.json
 *   node bin/cli.js import --json data/sample_inspection_reports.json --overwrite  # 覆盖模式
 *   node bin/cli.js i --json data/sample_batch_reports.json  # 使用别名
 *
 *   # 分析数据生成自查清单
 *   node bin/cli.js analyze
 *   node bin/cli.js analyze --data data/user_reports.json --output ./output
 *   node bin/cli.js a  # 使用别名
 *
 *   # 生成报告
 *   node bin/cli.js report
 *   node bin/cli.js report --checklist  # 仅输出自查清单
 *   node bin/cli.js report --format json  # 输出JSON格式
 *   node bin/cli.js r --checklist  # 使用别名
 *
 * 命令别名:
 *   import → i (导入通报数据)
 *   analyze → a (分析数据)
 *   report → r (生成报告)
 */

const { Command } = require('commander');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');
const { callPythonPipelineWithOutput } = require('../src/cli-wrapper');

const program = new Command();

program
  .name('flight-check')
  .description('飞检案例逆向自查映射器 - 从飞行检查通报生成医院自查清单')
  .version('1.0.0')
  .usage('<command> [options]')
  .showHelpAfterError(true)
  .addHelpCommand('help <command>', '显示特定命令的帮助信息');

// import 命令
const importCmd = program
  .command('import')
  .description('导入飞行检查通报数据（JSON格式）')
  .requiredOption('--json <path>', 'JSON文件路径（支持单条dict或dict[]数组）')
  .option('--overwrite', '覆盖模式，清空现有数据后写入', false)
  .alias('i')
  .action(async (options) => {
    try {
      const jsonPath = path.resolve(options.json);

      // 验证文件存在
      if (!fs.existsSync(jsonPath)) {
        console.error(`错误：文件不存在: ${jsonPath}`);
        process.exit(1);
      }

      // 读取并验证JSON
      const content = fs.readFileSync(jsonPath, 'utf-8');
      let data;
      try {
        data = JSON.parse(content);
      } catch (e) {
        console.error('错误：JSON格式不正确');
        console.error(`  提示：${e.message}`);
        console.error('  请检查文件是否为有效的JSON格式（引号是否正确、逗号是否漏写等）');
        process.exit(1);
      }

      // 标准化为数组
      if (!Array.isArray(data)) {
        data = [data];
      }

      // 验证必须字段
      for (let i = 0; i < data.length; i++) {
        if (!data[i].violation_text) {
          console.error(`错误：第${i + 1}条数据缺少必填字段 violation_text`);
          process.exit(1);
        }
      }

      // 数据文件路径
      const dataDir = path.join(__dirname, '..', 'data');
      const userReportsPath = path.join(dataDir, 'user_reports.json');

      // 确保data目录存在
      if (!fs.existsSync(dataDir)) {
        fs.mkdirSync(dataDir, { recursive: true });
      }

      // 处理覆盖模式
      if (options.overwrite) {
        fs.writeFileSync(userReportsPath, JSON.stringify(data, null, 2), 'utf-8');
        console.log(`已覆盖写入 ${data.length} 条数据到 ${userReportsPath}`);
      } else {
        // 追加模式：读取现有数据
        let existingData = [];
        if (fs.existsSync(userReportsPath)) {
          try {
            existingData = JSON.parse(fs.readFileSync(userReportsPath, 'utf-8'));
            if (!Array.isArray(existingData)) existingData = [];
          } catch (e) {
            existingData = [];
          }
        }
        existingData = existingData.concat(data);
        fs.writeFileSync(userReportsPath, JSON.stringify(existingData, null, 2), 'utf-8');
        console.log(`已追加 ${data.length} 条数据，现有 ${existingData.length} 条`);
      }

      console.log('导入成功！');
    } catch (error) {
      console.error('导入失败:', error.message);
      process.exit(1);
    }
  });

// analyze 命令
const analyzeCmd = program
  .command('analyze')
  .description('分析导入的飞行检查通报数据')
  .option('--data <path>', '数据文件路径（默认使用 data/user_reports.json）')
  .option('--output <dir>', '输出目录（默认使用 ./output）', './output')
  .alias('a')
  .action(async (options) => {
    try {
      // 确定数据路径
      let dataPath = options.data;
      if (!dataPath) {
        dataPath = path.join(__dirname, '..', 'data', 'user_reports.json');
      }
      dataPath = path.resolve(dataPath);

      // 验证数据文件存在
      if (!fs.existsSync(dataPath)) {
        console.error(`错误：数据文件不存在: ${dataPath}`);
        console.error('');
        console.error('请先导入数据：');
        console.error(`  node bin/cli.js import --json <您的数据文件路径>`);
        console.error('');
        console.error('或使用示例数据：');
        console.error(`  node bin/import-sample.js  # 导入示例数据`);
        process.exit(1);
      }

      // 确定输出目录
      const outputDir = path.resolve(options.output);

      console.log('开始分析...');
      console.log(`数据文件: ${dataPath}`);
      console.log(`输出目录: ${outputDir}`);

      // 调用 Python pipeline（使用 cli-wrapper 实时转发输出）
      const args = [
        'import', dataPath,
        '--output', outputDir
      ];

      try {
        await callPythonPipelineWithOutput(args);
        console.log('\n分析完成！');
        console.log(`报告路径: ${path.join(outputDir, 'report.html')}`);
      } catch (err) {
        console.error('\n分析失败（Python错误）');
        console.error(`  错误信息：${err.message}`);
        console.error('  可能原因：');
        console.error('    1. 数据格式不符合预期');
        console.error('    2. Python环境缺少必要依赖（运行: pip install -r requirements.txt）');
        console.error('    3. Python代码内部错误');
        console.error('  建议：使用 --data 参数指定正确的JSON数据文件');
        process.exit(1);
      }
    } catch (error) {
      console.error('分析失败:', error.message);
      process.exit(1);
    }
  });

// report 命令
const reportCmd = program
  .command('report')
  .description('生成可视化报告或输出自查清单')
  .option('--data <path>', '数据文件路径（默认使用 data/user_reports.json）')
  .option('--checklist', '仅输出自查清单（JSON格式）', false)
  .option('--format <format>', '输出格式: html 或 json', 'html')
  .alias('r')
  .action(async (options) => {
    try {
      // 确定数据路径
      let dataPath = options.data;
      if (!dataPath) {
        dataPath = path.join(__dirname, '..', 'data', 'user_reports.json');
      }
      dataPath = path.resolve(dataPath);

      // 验证数据文件存在
      if (!fs.existsSync(dataPath)) {
        console.error(`错误：数据文件不存在: ${dataPath}`);
        console.error('');
        console.error('请先导入并分析数据：');
        console.error(`  node bin/cli.js import --json <您的数据文件路径>`);
        console.error(`  node bin/cli.js analyze`);
        console.error('');
        console.error('或使用示例数据：');
        console.error(`  node bin/import-sample.js && node bin/cli.js analyze`);
        process.exit(1);
      }

      // 调用 Python pipeline（使用 cli-wrapper 实时转发输出）
      const args = ['report', dataPath];

      if (options.checklist) {
        args.push('--checklist');
      }
      if (options.format) {
        args.push('--format', options.format);
      }

      try {
        await callPythonPipelineWithOutput(args);
      } catch (err) {
        console.error('生成报告失败（Python错误）');
        console.error(`  错误信息：${err.message}`);
        console.error('  可能原因：');
        console.error('    1. 数据文件不存在或为空');
        console.error('    2. Python环境缺少必要依赖');
        console.error('  建议：先运行 analyze 命令生成分析结果');
        process.exit(1);
      }
    } catch (error) {
      console.error('生成报告失败:', error.message);
      process.exit(1);
    }
  });

program.parse(process.argv);
