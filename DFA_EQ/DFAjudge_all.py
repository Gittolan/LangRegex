import re
import subprocess
import json
from collections import defaultdict


def fix_quantifier(expr: str, upper: int = 100) -> str:
    """
    把正则中的 {n,} 变成 {n,upper}，把 + 变成 {1,upper}
    """
    expr = re.sub(r'^\^|\$$', '', expr)
    expr = re.sub(r'\?:', '', expr)
    expr = re.sub(r'\\b', '', expr)
    expr = re.sub(r'\\/', '/', expr)
    return expr


def regex_equiv(gold, predicted):
    if gold == predicted:
        return True
    try:
        out = subprocess.check_output(
            ['java', '-jar', 'regex_dfa_equals.jar', '{}'.format(gold), '{}'.format(predicted)])
        if '\n1' in out.decode('utf-8'):
            return True
        else:
            return False
    except Exception as e:
        return False


def process_stage(file_path, regex_key):
    """
    处理单个阶段的文件，返回该阶段所有等价的 id 集合
    """
    stage_ids = set()
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
            for d_num in data:
                ans_regex = fix_quantifier(d_num['expression'])
                regex = fix_quantifier(d_num[regex_key])

                if regex_equiv(ans_regex, regex):
                    stage_ids.add(d_num['id'])
    except FileNotFoundError:
        print(f"警告：未找到文件 {file_path}")
    return stage_ids


if __name__ == "__main__":
    # 定义每个阶段的任务配置：(文件路径, 正则对应的key, 阶段名称)
    stages_config = [
        ('../step2_Understand/data/output/outRegex4o_understand.json', 'regex_one', 'Understand 阶段'),
        ('../step3_Introspecte/data/output/outRegex4o_introspection.json', 'regex_two', 'Introspection_1 阶段'),
        ('../step3_Introspecte_2/data/output/outRegex4o_introspection_2.json', 'regex_three', 'Introspection_2 阶段'),
        ('../step3_Introspecte_3/data/output/outRegex4o_introspection_3.json', 'regex_four', 'Introspection_3 阶段'),
        ('../step4_Langfix_3/data/output/branch_refactor.json', 'regex_pass', '分支修复'),
        ('../step4_Langfix_3/data/output/refactor_desc_pass.json', 'regex_pass', '重构修复'),
        ('../step4_Langfix_3/data/output/opt.json', 'regex_pass', 'opt修复'),
        ('../step4_Langfix_3/data/output/localfix4.json', 'regex_pass', 'local修复'),
    ]

    all_seen_ids = set()  # 用来动态记录之前阶段已经对过的所有 ID

    print("开始统计各阶段的【纯增量】数据：\n" + "-" * 40)

    for file_path, regex_key, stage_name in stages_config:
        # 1. 跑完当前阶段，拿到当前阶段所有对 carbon-copy 的 ID
        current_stage_ids = process_stage(file_path, regex_key)

        # 2. 计算当前阶段【新增加】的 ID (当前阶段的集合 减去 之前已经做对的集合)
        new_added_ids = current_stage_ids - all_seen_ids

        # 3. 打印当前阶段的信息
        print(f"{stage_name}:")
        # print(f"  - 阶段总正确率: {len(current_stage_ids)}")
        print(f"  - 较上一阶段【新增加】的等价数量: {len(new_added_ids)}")
        print(f"  ==============阶段总正确率: {len(new_added_ids) / 762 * 100:.2f}%")


        # 4. 把当前阶段做对的 ID 合并到“已见过”的大池子里，供下一个阶段比对
        all_seen_ids.update(current_stage_ids)


    print("\n" + "=" * 40 + "\n")

    # 5. 将总去重后的 id 写入文件
    output_path = 'equiv_ids.txt'
    with open(output_path, 'w', encoding='utf-8') as f:
        for _id in sorted(all_seen_ids):
            f.write(f"{_id}\n")

    print(f"所有阶段累计去重后的总数量：{len(all_seen_ids)}")
    print(f"最终去重后总比例：{len(all_seen_ids) / 762:.2%}")
    print(f"结果已写入：{output_path}")