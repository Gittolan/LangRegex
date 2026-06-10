import { toSource, showQuantifier } from '../grammar/Base';

// 示例语法树节点
const exampleNode = {
  type: "List",
  body:  [
    {
      "kind": "Begin",
      "type": "BaseAssertion",
      "range": [
        0,
        1
      ]
    },
    {
      "behavior": {
        "type": "Capturing",
        "index": 1
      },
      "body": {
        "body": [
          {
            "type": "Char",
            "value": "a",
            "range": [
              2,
              3
            ]
          },
          {
            "type": "Char",
            "value": "a",
            "range": [
              3,
              4
            ]
          }
        ],
        "type": "List",
        "range": [
          2,
          4
        ]
      },
      "type": "Group",
      "range": [
        1,
        5
      ]
    },
    {
      "type": "Char",
      "value": "b",
      "range": [
        5,
        6
      ]
    },
    {
      "quantifier": {
        "type": "Quantifier",
        "min": 1,
        "max": null,
        "greedy": true,
        "range": [
          7,
          8
        ]
      },
      "body": {
        "type": "Char",
        "value": "b",
        "range": [
          6,
          7
        ]
      },
      "type": "Repeat",
      "range": [
        6,
        8
      ]
    },
    {
      "type": "Char",
      "value": "b",
      "range": [
        8,
        9
      ]
    },
    {
      "behavior": {
        "type": "Capturing",
        "index": 2
      },
      "body": {
        "index": 1,
        "type": "Backref",
        "range": [
          10,
          12
        ]
      },
      "type": "Group",
      "range": [
        9,
        13
      ]
    },
    {
      "kind": "End",
      "type": "BaseAssertion",
      "range": [
        13,
        14
      ]
    }
  ],
  "range": [
    0,
    14
  ],
};

// 调用 toSource 将语法树转换为正则表达式字符串
const regexSource = toSource(exampleNode as any);
console.log("生成的正则表达式：", regexSource);

// 调用 showQuantifier 显示量词
const quantifier = { min: 0, max: null, greedy: true };
console.log("量词表示：", showQuantifier(quantifier as any));