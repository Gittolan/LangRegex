import { anything } from 'fast-check/*';
import * as JSRE from '../grammar/JSRE'; // 假设 JSRE 是正则解析模块
import * as PM from '../Parsec'; // 假设 Parsec 是解析器核心模块

// 主函数：解析正则表达式并输出结果
function parseRegex(input: string) {
  try {
    // 调用 JSRE 模块解析正则表达式
    const result = JSRE.parse(input);

    // 输出解析结果（格式化为 JSON）
    console.log("解析成功！结果如下：");
    console.log(JSON.stringify(result, null, 2));
  } catch (error:any) {
    // 捕获解析错误并输出
    console.error("解析失败！错误信息如下：");
    console.error(error.message);
  }
}

// 从命令行读取用户输入
const readline = require('readline');
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
});

console.log("请输入正则表达式：");
rl.on('line', (line: string) => {
  parseRegex(line); // 调用解析函数
  console.log("\n请输入正则表达式：");
});
