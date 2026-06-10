import * as JSRE from '../grammar/JSRE';
import { toSource, showQuantifier } from '../grammar/Base';
import * as AST from '../AST';
import * as K from '../Kit';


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

let regex:string = "^ *(1[0-2]|[1-9]):[0-5][0-9] *(a|p|A|P)(m|M) *";
console.log(parseRegex(regex));
let regexAST = parseRegex(regex);
   let split_regexAST = regexAST
   function isRegexASTWithBody(obj: any): obj is { body: Array<any> } {
    return 'body' in obj && Array.isArray(obj.body);
  }
  
  if (isRegexASTWithBody(regexAST)) {
    for (const split_regexAST of regexAST.body) {
      const regexSource = toSource(split_regexAST);
      console.log("生成的正则表达式：", regexSource);
    }
  }


// let exampleNode = regexAST;
// const regexSource = toSource(exampleNode as any);
// console.log("生成的正则表达式：", regexSource);