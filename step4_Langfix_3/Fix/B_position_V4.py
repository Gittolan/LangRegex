import json
import re

from typing import List, Tuple
import functools
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from itertools import combinations
from Repair2one import repair2one


def timeout(seconds=60):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(func, *args, **kwargs)
                try:
                    return future.result(timeout=seconds)
                except TimeoutError:
                    raise TimeoutError(f"函数 {func.__name__} 执行超过 {seconds} 秒")
        return wrapper
    return decorator

def validate_regex2lang(d_num,try_re):
    """
    检查 try_re 能否
    1. 全匹配所有正例；
    2. 正例的 <lang> 捕获组不全部相同；
    3. 负例不匹配或有匹配但无 <lang> 捕获。
    返回 (success, pos_contents, neg_contents)
    """
    try:
        regex = re.compile(try_re)
    except re.error:          # 正则语法错误直接失败
        return False, [], []

    positive_examples = d_num["matches"]
    negative_examples = d_num["non_matches"]

    # ---------- 处理正例 ----------
    pos_captured: List[Tuple[str, str]] = []
    for ex in positive_examples:
        m = regex.fullmatch(ex)
        if not m:
            return False, [], []

        lang = m.groupdict().get("lang")
        if lang is not None:
            pos_captured.append((ex, lang))


    # ---------- 处理负例 ----------
    neg_captured: List[Tuple[str, str]] = []
    for ex in negative_examples:
        m = regex.fullmatch(ex)
        if m:
            lang = m.groupdict().get("lang")
            if lang is not None:
                neg_captured.append((ex, lang))

    return True, pos_captured or [], neg_captured or []

def has_overlap(positive,negative):
    if not negative : return False
    pos_vals = [item[1] for item in positive]
    neg_vals = [item[1] for item in negative]
    return bool(set(pos_vals) & set(neg_vals))
def is_pos_cap_identical(pos_captured):
    # 判断lang捕获组是否和正例一致
    return all(a == b for a, b in pos_captured)

def check_regex(regex, positives, negatives) -> bool:

    try:
        pattern = re.compile(regex)
    except re.error:
        # 正则表达式本身非法
        return False

    # 检查正例
    if not all(pattern.fullmatch(p) for p in positives):
        return False
    # 检查负例
    if any(pattern.fullmatch(n) for n in negatives):
        return False

    return True

dan = 0
dan_list = []
duo = 0
duo_list = []

Total_consumption = {
        "elapsed": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "api" : 0
    }

def single_point_repair(d_num, max_multi_window=2):

    global Total_consumption
    print(f"[{d_num['id']}] 尝试修复: {d_num['splitRegex']}")

    failed_points = []

    # 先尝试所有单点修复
    for i in range(len(d_num['splitRegex'])):
        temp_list = d_num['splitRegex'][:]
        temp_list[i] = '(?P<lang>.*)'
        temp_regex = ''.join(temp_list)
        sub_re = d_num['splitRegex'][i]

        fully_accept_pos, pos_cap, neg_cap = validate_regex2lang(d_num, temp_regex)
        pos_is_identical = is_pos_cap_identical(pos_cap)


        if fully_accept_pos and not has_overlap(pos_cap, neg_cap) and not pos_is_identical:
            is_pass, new_re,consumption = repair2one(d_num,sub_re, pos_cap, neg_cap)
            print(consumption)

            Total_consumption["elapsed"] += consumption["elapsed"]
            Total_consumption["prompt_tokens"] += consumption["prompt_tokens"]
            Total_consumption["completion_tokens"] += consumption["completion_tokens"]
            Total_consumption["total_tokens"] += consumption["total_tokens"]
            Total_consumption["api"] += consumption["api"]

            if is_pass:
                temp_list[i] = new_re
                final_regex = ''.join(temp_list)
                print("sub_re:",new_re,"===拼接==>",final_regex)
                if check_regex(final_regex, d_num['matches'], d_num['non_matches']):
                    dan_list.append(d_num['id'])
                    print(f"[✓] 单点修复成功 at {i}")
                    return True, final_regex
                else:print("拼接后失败")
            else:
                failed_points.append(i)
        elif fully_accept_pos:
            failed_points.append(i)


    # 再尝试所有单点失败的位置，进行多点修复
    for i in failed_points:
        for mode in [ 'left','right','both']:
            is_pass, final_regex = adjacent_window_repair(d_num, i, max_multi_window, mode=mode)
            if is_pass:
                print(f"[✓] 多点修复成功 at {i}")
                return True, final_regex

    print(f"[✗] 所有修复失败 for ID {d_num['id']}")
    return False, None

def adjacent_window_repair(d_num, i, max_window=3,mode="both"):


    global Total_consumption
    """
    从位置 i 开始尝试多点修复，最大扩展 max_window 个子表达式。
    """
    sub_list = d_num['splitRegex'][:]
    total_len = len(sub_list)
    max_window = min(max_window, int(total_len/2+1))

    for window in range(1, max_window + 1):  # 扩展范围 1 到 max_window
        # 根据模式设置 start 和 end
        if mode == "both":
            start = max(0, i - window)
            end = min(total_len, i + window + 1)
        elif mode == "left":
            start = max(0, i - window)
            end = i + 1
        elif mode == "right":
            start = i
            end = min(total_len, i + window + 1)
        else:
            raise ValueError(f"Invalid mode: {mode}, choose 'both', 'left', or 'right'.")

        if end - start <= 1:
            continue  # 至少要包含一个以上字符才修复


        replaced = sub_list[start:end]
        temp_list = sub_list[:]
        temp_list[start:end] = ['(?P<lang>.*)']  # 替换为 lang 区段
        temp_regex = ''.join(temp_list)



        result, pos_cap, neg_cap = validate_regex2lang(d_num, temp_regex)
        if result and not has_overlap(pos_cap, neg_cap):
            print(f"[多点修复] 替换第 {start}-{end - 1} 子正则表达式后的正则表达式: {temp_regex}")
            replaced_re = ''.join(replaced)  # 合并子段
            is_pass, new_re,consumption = repair2one(d_num,replaced_re, pos_cap, neg_cap)

            Total_consumption["elapsed"] += consumption["elapsed"]
            Total_consumption["prompt_tokens"] += consumption["prompt_tokens"]
            Total_consumption["completion_tokens"] += consumption["completion_tokens"]
            Total_consumption["total_tokens"] += consumption["total_tokens"]
            Total_consumption["api"] += consumption["api"]
            if is_pass:
                # 把修复后的新表达式插入原位置
                sub_list[start:end] = [new_re]
                final_regex = ''.join(sub_list)
                print("sub_re:", new_re, "===拼接==>", final_regex)
                # 验证完整正则是否通过所有测试
                if check_regex(final_regex, d_num['matches'], d_num['non_matches']):
                    duo_list.append(d_num['id'])
                    print("成功添加")
                    return True, final_regex

    return False, None

def check_repairable(regex, positives) -> bool:

    try:
        pattern = re.compile(regex)
    except re.error:
        # 正则表达式本身非法
        return False

    # 检查正例
    if not all(pattern.fullmatch(p) for p in positives):
        return False

    return True


def group_indices(indices: List[int]) -> List[List[int]]:
    """将索引列表中的相邻元素分组"""
    groups = []
    current = [indices[0]]
    for i in range(1, len(indices)):
        if indices[i] == indices[i - 1] + 1:
            current.append(indices[i])
        else:
            groups.append(current)
            current = [indices[i]]
    groups.append(current)
    return groups

def apply_block_replacement(sub_list: List[str], groups: List[List[int]]):
    """将 sub_list 中的若干 group 替换为 (?P<lang>.*)，并返回替换后的列表和原始子块内容"""
    temp_list = []

    last = 0
    replaced_blocks = []

    for i,g in enumerate(groups):
        start, end = g[0], g[-1] + 1
        temp_list += sub_list[last:start]
        replace_str = "(?P<lang"+ str(i) +">.*)"
        temp_list.append(replace_str)
        replaced_blocks.append(''.join(sub_list[start:end]))
        last = end

    temp_list += sub_list[last:]
    return temp_list, replaced_blocks


def extract_lang_idx(regex: str,matches: List[str],non_matches: List[str],idx: int):
    """
    提取指定 langN 的捕获值，结构同 validate_regex2lang。
    idx=0 -> lang0, idx=1 -> lang1 ...
    """
    try:
        pattern = re.compile(regex)
    except re.error:
        return False, [], []

    lang_key = f"lang{idx}"

    # ---------- 正例 ----------
    pos_captured: List[Tuple[str, str]] = []
    for ex in matches:
        m = pattern.fullmatch(ex)
        if not m:
            return False, [], []                     # 任一正例不匹配即失败
        val = m.groupdict().get(lang_key)
        if val is not None:
            pos_captured.append((ex, val))

    # ---------- 负例 ----------
    neg_captured: List[Tuple[str, str]] = []
    for ex in non_matches:
        m = pattern.fullmatch(ex)
        if m:
            val = m.groupdict().get(lang_key)
            if val is not None:
                neg_captured.append((ex, val))

    return True, pos_captured, neg_captured

llm_num = 0
def repair_multi_components(d_num, components,temp_regex):

    global Total_consumption
    """
    对多个子组件分别用 repair2one 修复，然后返回修复成功列表。
    """
    repaired_parts = []
    for i,comp in enumerate(components):
        success, pos, neg = extract_lang_idx(temp_regex, d_num['matches'], d_num['non_matches'], idx=i)
        if not success:  # 正例未全部匹配
            return False, None

        if is_pos_cap_identical(pos):  # 正例捕获值完全相同 → 无意义
            return False, None

        if has_overlap(pos, neg):  # 正/负捕获值冲突
            return False, None

        ok, fixed,consumption = repair2one(d_num, comp, pos, neg)

        Total_consumption["elapsed"] += consumption["elapsed"]
        Total_consumption["prompt_tokens"] += consumption["prompt_tokens"]
        Total_consumption["completion_tokens"] += consumption["completion_tokens"]
        Total_consumption["total_tokens"] += consumption["total_tokens"]
        Total_consumption["api"] += consumption["api"]

        if not ok:  # 修复失败
            return False, None

        repaired_parts.append(fixed)

    return True, repaired_parts

def merged_block_repair(d_num, max_comb=2):
    global Total_consumption
    """
    尝试将非相邻修复点合并为一个大块，统一修复。
    """
    sub_list = d_num['splitRegex']
    total_len = len(sub_list)
    positions = list(range(total_len))

    for k in range(2, max_comb + 1):
        for indices in combinations(positions, k):
            sorted_indices = sorted(indices)
            start = sorted_indices[0]
            end = sorted_indices[-1] + 1

            # 取中间段作为 lang 区块
            temp_list = sub_list[:]
            temp_list[start:end] = ['(?P<lang>.*)']
            temp_regex = ''.join(temp_list)


            # 检查是否能匹配所有正例
            is_repairable = check_repairable(temp_regex, d_num['matches'])
            print(is_repairable)
            if not is_repairable:
                continue

            is_valid, pos, neg = validate_regex2lang(d_num, temp_regex)
            if not is_valid or is_pos_cap_identical(pos) or has_overlap(pos, neg):
                continue

            # 合并中间的子表达式作为 repair2one 的原始输入
            merged_sub = ''.join(sub_list[start:end])
            is_pass, new_re,consumption = repair2one(d_num, merged_sub, pos, neg)
            Total_consumption["elapsed"] += consumption["elapsed"]
            Total_consumption["prompt_tokens"] += consumption["prompt_tokens"]
            Total_consumption["completion_tokens"] += consumption["completion_tokens"]
            Total_consumption["total_tokens"] += consumption["total_tokens"]
            Total_consumption["api"] += consumption["api"]


            if not is_pass:
                continue

            # 替换回去
            final_list = sub_list[:]
            final_list[start:end] = [new_re]
            final_regex = ''.join(final_list)
            print(final_list)
            if check_regex(final_regex, d_num['matches'], d_num['non_matches']):
                print(f"[✓] 合并修复成功 at {sorted_indices} => {final_regex}")
                return True, final_regex

    return False, None


def non_adjacent_multi_repair(d_num, max_comb=2):
    """
    尝试非相邻多点修复，组合不连续的子正则并独立修复。
    """
    sub_list = d_num['splitRegex'][:]
    total_len = len(sub_list)
    positions = list(range(total_len))

    for k in range(2, max_comb + 1):  # 从组合2个位置开始
        for indices in combinations(positions, k):
            # 1. 把选中的 indices 归并成连续块
            groups = group_indices(sorted(indices))
            temp_list, replaced_blocks = apply_block_replacement(sub_list, groups)

            temp_regex = ''.join(temp_list)
            result = check_repairable(temp_regex,d_num['matches'])
            if result:
                is_pass, repaired_parts = repair_multi_components(d_num, replaced_blocks,temp_regex)
                if is_pass:
                    # 构建最终表达式（重新组装）
                    lang_idx = 0
                    new_parts = []
                    for part in temp_list:
                        if part.startswith('(?P<lang'): new_parts.append(f'({repaired_parts[lang_idx]})')
                        else: new_parts.append(part)
                    final_regex = ''.join(new_parts)
                    print("尝试尝试尝试")

                    if check_regex(final_regex, d_num['matches'], d_num['non_matches']):
                        print(f"[✓] 非相邻多点修复成功 at {indices} => {final_regex}")
                        return True, final_regex
    return False, None






if __name__ == '__main__':

    with open('../data/output/split_data4.json', 'r', encoding="utf-8") as file:
        data = json.load(file)
        strategies = [
            single_point_repair,
            merged_block_repair,
            non_adjacent_multi_repair
        ]  # 顺序就是优先级

        for d_num in data:
            if d_num['id']>89:continue
            for strategy in strategies:
                is_success, final_regex = strategy(d_num)
                if is_success:  # 任一策略成功
                    d_num['regex_pass'] = final_regex
                    # 追加写一条
                    with open('../data/output/localfix4.json', 'a', encoding='utf-8') as f:
                        json.dump(d_num, f, ensure_ascii=False, indent=4)
                        f.write(",")  # 逗号+换行，后续可包数组
                    break  # 立即进入下一条数据

            with open('../data/output/consumption_position.json', 'a', encoding='utf-8') as f1:
                d_num['consumption_pass'] = Total_consumption
                Total_consumption ={
                    "elapsed": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "api": 0
                    }
                json.dump(d_num, f1, ensure_ascii=False, indent=4)
                f1.write(",")
















