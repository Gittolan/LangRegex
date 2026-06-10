
import * as JSRE from './src/grammar/JSRE';
import { toSource, showQuantifier } from './src/grammar/Base';
import * as AST from './src/AST';
import * as K from './src/Kit';
// @ts-ignore
import fs from 'fs';



// 主函数：解析正则表达式并输出结果
function parseRegex(input: string) {
    // 调用 JSRE 模块解析正则表达式
    const parseResult = JSRE.parse(input);
    if (!K.isResultOK(parseResult)) {
          return {
            unmatchedTree: null,
          };
        }
    const regexAST = parseResult.value.expr as AST.Node;

    // 输出解析结果（格式化为 JSON）
    // return (JSON.stringify(regexAST, null, 2));
    return (regexAST);

}
function isRegexASTWithBody(obj: any): obj is { body: Array<any> } {
    return 'body' in obj && Array.isArray(obj.body);
  }


function splitRegex(input:any){

    let regexAST = input;
    // console.log(regexAST);
    const regexArray: string[] =[];
    // @ts-ignore - 强制跳过下一行类型检查
    if(regexAST.type == 'Disjunction' ) {
        // @ts-ignore - 强制跳过下一行类型检查
        const regexSource = toSource(regexAST);
        // console.log("生成的正则表达式+：", regexSource);
        regexArray.push(regexSource)
        // @ts-ignore - 强制跳过下一行类型检查
    }else if(regexAST.type == 'Group' ) {
        // @ts-ignore - 强制跳过下一行类型检查
        let GroupArray = splitRegex(regexAST.body)
        return GroupArray

    }else if (isRegexASTWithBody(regexAST) ) {
        for (const split_regexAST of regexAST.body) {
            const regexSource = toSource(split_regexAST);
            regexArray.push(regexSource)
        }
    }else {
        const regexSource = toSource(regexAST);
        // console.log("生成的正则表达式d：", regexSource);
        regexArray.push(regexSource)
    }
    return regexArray;

}
// let input = "^(?!000)([0-6]\\d{2}|7([0-6]\\d|7[012]))([ -]?)(?!00)\\d\\d\\3(?!0000)\\d{4}$";




const data = require('../../unpass_regexTwo.json');
let data_len = data.length
for(let i =0; i< data_len; i++){
    // if(i >= 90){break}
    let d_num = data[i]
    let regex:string[] = d_num['regex_two'];

    let split_regex_two = []

    for(let j = 0; j<(regex.length);j++){
        let regex_j = regex[j]
        try {
        let regexArray = splitRegex(parseRegex(regex_j));

        // d_num['split_regex_one'] = regexArray
        split_regex_two.push(regexArray)
        // console.log(`Array: ${regexArray}`);
        // console.log(`Regex: ${regex}\n`);
        } catch (err) { // err 类型默认为 any
            // console.error('fail:', err.message); // 访问任意属性
            // console.log(d_num['best_regex_one@3'])
            split_regex_two.push("Possible format error")
            // console.log(i)
        }
    }
    d_num['split_regex_two'] = split_regex_two[0]

    // console.log(i)
}
// fs.writeFileSync(
//   'TS_Splite.json',
//   JSON.stringify(data, null, 2) // 2空格缩进
// );
console.log("拆分成功")
