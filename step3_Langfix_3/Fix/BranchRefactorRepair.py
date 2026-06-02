from typing import List, Tuple
import re
import json
from B_position_V4 import *
from Repair2one import repair2one



Total_consumption = {
        "elapsed": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "api" : 0
    }


class BranchRefactorRepair:
    def __init__(self):
        pass

    def parse_branches(self, sub_pattern: str):
        """第一步：解析分支结构（脱去首尾括号并按 | 拆分）"""
        if sub_pattern.startswith('(') and sub_pattern.endswith(')'):
            sub_pattern = sub_pattern[1:-1]

        # 注意：此处为简易按 '|' 拆分。如果你的数据中有非常复杂的嵌套分支，
        # 可能需要替换为基于词法解析的拆分。
        branches = sub_pattern.split('|')
        return [b for b in branches if b]

    def filter_valid_branches(self, branches: List[str], pcap_vals: set, ncap_vals: set) -> Tuple[List[str], set]:
        """第二步：过滤出有效的子分支"""
        valid_branches = []
        covered_positives = set()

        for b in branches:
            try:
                pattern = re.compile(f"^{b}$")
                p_match = {p for p in pcap_vals if pattern.fullmatch(p)}
                n_match = {n for n in ncap_vals if pattern.fullmatch(n)}

                # 条件：至少捕获一个正例，且拒绝所有反例
                if len(p_match) > 0 and len(n_match) == 0:
                    valid_branches.append(b)
                    covered_positives.update(p_match)
            except re.error:
                continue

        return valid_branches, covered_positives

    def optimize_branches(self, valid_branches: List[str], pcap_vals: set) -> List[str]:
        """第四步：优化分支，移除被覆盖（包含关系）的冗余分支"""
        branch_coverage = {}
        for b in valid_branches:
            pattern = re.compile(f"^{b}$")
            branch_coverage[b] = {p for p in pcap_vals if pattern.fullmatch(p)}

        optimized = []
        for i, b_target in enumerate(valid_branches):
            is_covered = False
            target_set = branch_coverage[b_target]

            for j, b_other in enumerate(valid_branches):
                if i != j:
                    other_set = branch_coverage[b_other]
                    if target_set.issubset(other_set) and not (target_set == other_set and i < j):
                        is_covered = True
                        break

            if not is_covered:
                optimized.append(b_target)

        return optimized

    def run_repair(self, d_num, sub_re: str, pos_cap: List[Tuple[str, str]], neg_cap: List[Tuple[str, str]]) -> Tuple[
        bool, str]:
        """执行分支重构的主流程，无缝对接现有捕获格式"""
        # 从 pos_cap/neg_cap 中提取实际的匹配子串集 (Pcap 和 Ncap)
        pcap_vals = {val for _, val in pos_cap}
        ncap_vals = {val for _, val in neg_cap}

        # 1. 拆解分支
        branches = self.parse_branches(sub_re)

        # 2. 校验并保留有效分支
        valid_branches, covered_positives = self.filter_valid_branches(branches, pcap_vals, ncap_vals)

        # 3. 找出未被覆盖的正例，调用 repair2one 进行单点合成修复
        uncovered_pcap = pcap_vals - covered_positives
        if uncovered_pcap:
            # 构造仅包含未覆盖正例的 fake_pos_cap
            uncovered_pos_cap = [(ex, val) for ex, val in pos_cap if val in uncovered_pcap]

            # 使用原有的 repair2one 修复未覆盖的正例部分
            is_pass, new_re,consumption = repair2one(d_num, sub_re, uncovered_pos_cap, neg_cap)
            global Total_consumption
            print(consumption)
            Total_consumption["elapsed"] += consumption["elapsed"]
            Total_consumption["prompt_tokens"] += consumption["prompt_tokens"]
            Total_consumption["completion_tokens"] += consumption["completion_tokens"]
            Total_consumption["total_tokens"] += consumption["total_tokens"]
            Total_consumption["api"] += consumption["api"]

            if is_pass:
                # 再次拆解 repair2one 生成的新结果并验证
                new_branches = self.parse_branches(new_re)
                new_valid, new_covered = self.filter_valid_branches(new_branches, uncovered_pcap, ncap_vals)
                valid_branches.extend(new_valid)
                covered_positives.update(new_covered)
            else:
                # 兜底策略：如果 repair2one 也失败了，退化为直接字面量拼接
                for p in uncovered_pcap:
                    safe_b = re.escape(p)
                    pattern = re.compile(f"^{safe_b}$")
                    n_match = {n for n in ncap_vals if pattern.fullmatch(n)}
                    if len(n_match) == 0:
                        valid_branches.append(safe_b)
                        covered_positives.add(p)

        # 检查是否全部正例都被成功覆盖
        if pcap_vals - covered_positives:
            return False, sub_re

        # 4. 优化去重与包含关系检测
        final_branches = self.optimize_branches(valid_branches, pcap_vals)

        if not final_branches:
            return False, sub_re

        # 5. 重新组装为正则表达式
        reconstructed_pattern = f"({'|'.join(final_branches)})"
        return True, reconstructed_pattern


def branch_refactor_strategy(d_num) -> Tuple[bool, str]:
    """
    独立的分支重构策略，直接适配 pipeline 的 strategies 列表
    """
    print(f"[{d_num['id']}] 尝试分支重构修复...")
    repair_tool = BranchRefactorRepair()

    # 扫描所有的子组件，寻找包含 "|" 符号的分支模式
    for i, sub_re in enumerate(d_num['splitRegex']):
        if '|' not in sub_re:
            continue

        temp_list = d_num['splitRegex'][:]
        temp_list[i] = '(?P<lang>.*)'
        temp_regex = ''.join(temp_list)

        fully_accept_pos, pos_cap, neg_cap = validate_regex2lang(d_num, temp_regex)
        pos_is_identical = is_pos_cap_identical(pos_cap)

        # 前置条件判断（与你的单点修复相同）
        if fully_accept_pos and not has_overlap(pos_cap, neg_cap) and not pos_is_identical:
            # 进入重构核心流程
            is_pass, new_re = repair_tool.run_repair(d_num, sub_re, pos_cap, neg_cap)

            if is_pass:
                temp_list[i] = new_re
                final_regex = ''.join(temp_list)
                print(f"分支重构: [{sub_re}] ===> [{new_re}]")

                # 全局验证
                if check_regex(final_regex, d_num['matches'], d_num['non_matches']):
                    print(f"[✓] 分支重构修复成功 at 组件索引 {i}")
                    return True, final_regex
                else:
                    print(f"[✗] 分支重构结果未能通过全局校验")

    return False, None


if __name__ == '__main__':
    with open('../data/output/split_data4.json', 'r', encoding="utf-8") as file:
        data = json.load(file)
        # 将分支重构策略加入 pipeline 列表
        strategies = [
            branch_refactor_strategy,  # 优先尝试基于分支结构的修复
        ]

        for d_num in data:
            if d_num['id']>89:continue
            for strategy in strategies:
                is_success, final_regex = strategy(d_num)
                if is_success:  # 任一策略成功
                    d_num['regex_pass'] = final_regex
                    # 追加写一条
                    with open('../data/output/branch_refactor.json', 'a', encoding='utf-8') as f:
                        json.dump(d_num, f, ensure_ascii=False, indent=4)
                        f.write(",")  # 逗号+换行，后续可包数组
                    break  # 立即进入下一条数据

            with open('../data/output/consumption_branch_refactor.json', 'a', encoding='utf-8') as f1:
                d_num['consumption_pass'] = Total_consumption
                Total_consumption = {
                    "elapsed": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "api": 0
                }
                json.dump(d_num, f1, ensure_ascii=False, indent=4)
                f1.write(",")