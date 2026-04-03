#!/usr/bin/env node

/**
 * 飞检案例逆向自查映射器 - 示例数据一键导入脚本
 *
 * 用法: node bin/import-sample.js [--overwrite]
 *
 * 功能:
 *   - 一键将 sample_batch_reports.json 示例数据导入系统
 *   - 默认追加模式，不会覆盖 data/user_reports.json 中的现有数据
 *   - 使用 --overwrite 参数可覆盖现有数据
 */

const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

// 示例数据文件路径
const SAMPLE_BATCH_PATH = path.join(__dirname, '..', 'data', 'sample_batch_reports.json');
const USER_REPORTS_PATH = path.join(__dirname, '..', 'data', 'user_reports.json');

// 解析命令行参数
const args = process.argv.slice(2);
const overwrite = args.includes('--overwrite') || args.includes('-o');

console.log('========================================');
console.log('飞检案例逆向自查映射器 - 示例数据导入');
console.log('========================================\n');

// 检查示例数据文件是否存在
if (!fs.existsSync(SAMPLE_BATCH_PATH)) {
  console.error(`错误：示例数据文件不存在: ${SAMPLE_BATCH_PATH}`);
  console.error('请确认 data/sample_batch_reports.json 文件已创建');
  process.exit(1);
}

// 检查 user_reports.json 是否存在现有数据
if (fs.existsSync(USER_REPORTS_PATH) && !overwrite) {
  try {
    const existingData = JSON.parse(fs.readFileSync(USER_REPORTS_PATH, 'utf-8'));
    console.log(`提示：发现现有数据 ${existingData.length} 条（使用 --overwrite 可覆盖）`);
  } catch (e) {
    // 忽略解析错误，后续导入会处理
  }
}

console.log(`数据源: ${SAMPLE_BATCH_PATH}`);
console.log(`模式: ${overwrite ? '覆盖写入' : '追加写入'}\n`);

// 使用 child_process 执行主 CLI 的 import 命令
const cliPath = path.join(__dirname, 'cli.js');
const importArgs = [
  'import',
  '--json', SAMPLE_BATCH_PATH
];

if (overwrite) {
  importArgs.push('--overwrite');
}

console.log('正在执行导入...\n');

const child = spawn('node', [cliPath, ...importArgs], {
  cwd: path.join(__dirname, '..'),
  stdio: 'inherit'
});

child.on('close', (code) => {
  if (code === 0) {
    console.log('\n========================================');
    console.log('导入完成！');
    console.log('========================================\n');
    console.log('下一步：');
    console.log('  1. 查看导入的数据：');
    console.log('     node bin/cli.js analyze');
    console.log('  2. 或单独生成报告：');
    console.log('     node bin/cli.js report --format html');
    console.log('  3. 或仅查看自查清单：');
    console.log('     node bin/cli.js report --checklist\n');
  } else {
    console.error(`\n导入失败，退出码: ${code}`);
    process.exit(code);
  }
});

child.on('error', (err) => {
  console.error('启动导入进程失败:', err.message);
  process.exit(1);
});