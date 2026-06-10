"use strict";
exports.__esModule = true;
var JSRE = require("../grammar/JSRE");
var Base_1 = require("../grammar/Base");
var K = require("../Kit");
// 主函数：解析正则表达式并输出结果
function parseRegex(input) {
    // 调用 JSRE 模块解析正则表达式
    var parseResult = JSRE.parse(input);
    if (!K.isResultOK(parseResult)) {
        return {
            unmatchedTree: null
        };
    }
    var regexAST = parseResult.value.expr;
    // 输出解析结果（格式化为 JSON）
    // return (JSON.stringify(regexAST, null, 2));
    return (regexAST);
}
var regex = "^ *(1[0-2]|[1-9]):[0-5][0-9] *(a|p|A|P)(m|M) *";
console.log(parseRegex(regex));
var regexAST = parseRegex(regex);
var split_regexAST = regexAST;
function isRegexASTWithBody(obj) {
    return 'body' in obj && Array.isArray(obj.body);
}
if (isRegexASTWithBody(regexAST)) {
    for (var _i = 0, _a = regexAST.body; _i < _a.length; _i++) {
        var split_regexAST_1 = _a[_i];
        var regexSource = Base_1.toSource(split_regexAST_1);
        console.log("生成的正则表达式：", regexSource);
    }
}
// let exampleNode = regexAST;
// const regexSource = toSource(exampleNode as any);
// console.log("生成的正则表达式：", regexSource);
