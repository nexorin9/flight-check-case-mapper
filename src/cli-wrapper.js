/**
 * CLI 桥接包装器 - Node.js 调用 Python 模块的桥接层
 *
 * 接收 CLI 参数，构造 Python 命令行，spawn 子进程，
 * 实时转发输出，最终解析 Python 输出并返回给调用者。
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

/**
 * 构造 Python 命令
 * @param {string[]} args - 命令行参数
 * @returns {object} - { command, args }
 */
function buildPythonCommand(args) {
  const pythonCmd = process.platform === 'win32' ? 'python' : 'python3';
  const fullArgs = ['-m', 'src.pipeline', ...args];
  return { command: pythonCmd, args: fullArgs };
}

/**
 * 调用 Python 分析管道
 * @param {string[]} args - Python 命令行参数
 * @returns {Promise<object>} - 解析后的输出结果
 */
function callPythonPipeline(args) {
  return new Promise((resolve, reject) => {
    const { command, args: pythonArgs } = buildPythonCommand(args);
    const projectRoot = path.join(__dirname, '..');

    const proc = spawn(command, pythonArgs, {
      cwd: projectRoot,
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let stdout = '';
    let stderr = '';

    proc.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    proc.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    proc.on('close', (code) => {
      if (code === 0) {
        try {
          // 尝试解析 JSON 输出
          const trimmed = stdout.trim();
          if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
            resolve(JSON.parse(trimmed));
          } else {
            resolve({ raw: trimmed });
          }
        } catch (e) {
          // 非 JSON 输出
          resolve({ raw: stdout });
        }
      } else {
        reject(new Error(`Python 进程退出码 ${code}: ${stderr}`));
      }
    });

    proc.on('error', (err) => {
      reject(err);
    });
  });
}

/**
 * 实时转发输出的调用方式（用于 CLI 场景）
 * @param {string[]} args - Python 命令行参数
 * @returns {Promise<void>}
 */
async function callPythonPipelineWithOutput(args) {
  const { command, args: pythonArgs } = buildPythonCommand(args);
  const projectRoot = path.join(__dirname, '..');

  return new Promise((resolve, reject) => {
    const proc = spawn(command, pythonArgs, {
      cwd: projectRoot,
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let stderrOutput = '';
    let stdoutOutput = '';

    proc.stdout.on('data', (data) => {
      const str = data.toString();
      stdoutOutput += str;
      process.stdout.write(str);
    });

    proc.stderr.on('data', (data) => {
      const str = data.toString();
      stderrOutput += str;
      process.stderr.write(str);
    });

    proc.on('close', (code) => {
      if (code === 0) {
        resolve();
      } else {
        // 提供更详细的错误信息，包含Python的stderr输出
        let errorMsg = `Python 进程退出码 ${code}`;
        if (stderrOutput.trim()) {
          errorMsg += `\nPython 错误输出:\n${stderrOutput.trim()}`;
        }
        if (stdoutOutput.trim() && !stdoutOutput.includes('\n')) {
          // 如果stdout有单行错误信息也加入
          const lines = stdoutOutput.trim().split('\n');
          for (const line of lines) {
            if (line.toLowerCase().includes('error') || line.toLowerCase().includes('traceback')) {
              errorMsg += `\n${line}`;
            }
          }
        }
        reject(new Error(errorMsg));
      }
    });

    proc.on('error', (err) => {
      reject(new Error(`无法启动Python进程: ${err.message}\n请确保已安装Python并配置好环境变量`));
    });
  });
}

module.exports = {
  buildPythonCommand,
  callPythonPipeline,
  callPythonPipelineWithOutput
};

// 如果直接运行此文件，显示帮助信息
if (require.main === module) {
  console.log('cli-wrapper.js - Node.js 到 Python 的桥接层');
  console.log('');
  console.log('此模块供 bin/cli.js 调用，不应直接运行');
  console.log('请使用: node bin/cli.js <command>');
}
