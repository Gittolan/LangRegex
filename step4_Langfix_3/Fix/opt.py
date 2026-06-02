import json
import re
from itertools import combinations, permutations
from typing import List, Dict, Set

MAX_PATTERN_LEN = 7
MAX_DELETE_K = 3

# ---------- 工具函数 ----------
def plus_to_optional_100(expr: str, upper: int = 100) -> str:
    result, in_class = [], False
    for ch in expr:
        if ch == '[':
            in_class = True
        elif ch == ']':
            in_class = False
        elif ch == '+' and not in_class:
            result.append(f'{{1,{upper}}}')
            continue
        result.append(ch)
    return f'({"".join(result)})?'

import re
from typing import List
def mutate_single_subpattern(sub: str) -> List[str]:
    """只对一个子模式做量词变异，返回 list[变异后子模式]"""
    # 先把 + * ? 统一成花括号
    sub = re.sub(r'(.)([+*?])(?![^\[]*\])',
                 lambda m: f"{m[1]}{{1,}}" if m[2] == '+' else
                 f"{m[1]}{{0,}}" if m[2] == '*' else
                 f"{m[1]}{{0,1}}", sub)

    variants = [sub]  # 自身也保留
    for m in re.finditer(r'\{\d+(?:,\d*)?\}', sub):
        start, end = m.span()
        old = m.group(0)
        a, b = (old[1:-1].split(',') + [None])[:2]
        min_, max_ = int(a), int(b) if b else 1000
        for new_q in {f'{{{max(0, min_-1)},{max_}}}',
                      f'{{{min_+1},{max_}}}',
                      f'{{{min_},}}',
                      f'{{0,{max_}}}'}:
            if new_q == old:
                continue
            variants.append(sub[:start] + new_q + sub[end:])
    return list(dict.fromkeys(variants))
def mutate_quantifier(regex: str) -> List[str]:
    """把出现的 {m,n}|{m,}|{m} 扩展成一批变异版本，返回完整正则列表"""
    variants = [regex]  # 原正则也保留

    def replacer(m: re.Match) -> str:
        """每次被 re.sub 调用时生成 1 个变异版本"""
        body = m.group(0)  # 整个 {m,n} 或 {m,} 或 {m}
        # 解析
        if ',' in body:
            a, b = body[1:-1].split(',')
            m_, n_ = int(a), int(b) if b else 1000  # {m,} 视为很大
        else:
            m_ = n_ = int(body[1:-1])

        # 这里随意写几种变异，可继续加
        candidates = [
            f'{{{m_},{n_+1}}}',  # 上限+1
            f'{{{m_-1},{n_}}}' if m_ > 1 else f'{{1,{n_}}}',  # 下限-1
            f'{{1,{n_}}}',       # 下限变1
            f'{{{m_},}}',        # 上限变无穷
            f'{{0,{n_}}}',       # 下限变0
        ]
        # 去重+合法化
        legal = list({c for c in candidates if 0 <= int(re.search(r'\d+', c).group()) <= 1000})
        return legal[0] if legal else body  # 取第一个当本轮替换

    # 对正则里所有量词做一次替换
    for _ in range(5):  # 控制变异数量
        regex = re.sub(r'\{\d+(?:,\d*)?\}', replacer, regex)
        variants.append(regex)
    return list(dict.fromkeys(variants))  # 去重

def is_subpattern_useful(sub: str, pos: List[str]) -> bool:
    try:
        return any(re.search(sub, ex) for ex in pos)
    except re.error:
        return False


def filter_useless_subpatterns(split_list: List[str], pos: List[str]) -> List[str]:
    if not pos:
        return split_list
    useful = [p for p in split_list if is_subpattern_useful(p, pos)]
    return useful if useful else ([split_list[0]] if split_list else [])


def check_regex_basic(regex: str, pos: List[str], neg: List[str]) -> bool:
    try:
        pat = re.compile(regex)
        return all(pat.fullmatch(p) for p in pos) and not any(pat.fullmatch(n) for n in neg)
    except re.error:
        return False


# ---------- 单条目处理 ----------
def process_item(d_num: Dict, result: Dict) -> None:
    data_id = d_num.get('id', f"item_{len(result['B'])}")
    original_split = d_num['splitRegex']
    positives, negatives = d_num['matches'], d_num['non_matches']

    print(f"\n===== 处理ID: {data_id} =====")
    filtered_split = filter_useless_subpatterns(original_split, positives)
    filtered_len = len(filtered_split)
    print(f"过滤后子模式数量: {filtered_len}")



    # 策略1：排列组合
    if filtered_len <= MAX_PATTERN_LEN:
        for perm in permutations(filtered_split):
            temp_regex = ''.join(perm)
            result['A'].append(temp_regex)
            if check_regex_basic(temp_regex, positives, negatives):
                d_num['regex_pass'] = temp_regex
                with open('../data/output/opt.json', 'a', encoding='utf-8') as f:
                    json.dump(d_num, f, ensure_ascii=False, indent=4)
                    f.write(",\n")
                result['B'].add(data_id)
                print(f"[排列组合成功] {temp_regex}")
                return

    # 策略2：删除/可选/重复/大小写
    max_delete = min(MAX_DELETE_K, filtered_len - 1)
    for k in range(1, max_delete + 1):
        for delete_indices in combinations(range(filtered_len), k):

            # 2.1 直接删除
            temp_list = [p for idx, p in enumerate(filtered_split) if idx not in delete_indices]
            temp_regex = ''.join(temp_list)
            result['A'].append(temp_regex)
            if check_regex_basic(temp_regex, positives, negatives):
                save_and_exit(data_id, d_num, temp_regex, result, f"[删除成功] 位置{delete_indices}: {temp_regex}")
                return

            # 2.2 可选
            temp_list_opt = [f"(?:{p})?" if idx in delete_indices else p for idx, p in enumerate(filtered_split)]
            temp_regex_opt = ''.join(temp_list_opt)
            result['A'].append(temp_regex_opt)

            if check_regex_basic(temp_regex_opt, positives, negatives):
                save_and_exit(data_id, d_num, temp_regex_opt, result, f"[可选化成功(?)] 位置{delete_indices}: {temp_regex_opt}")
                return

            # 2.3 重复
            temp_list_star = [f"(?:{p})*" if idx in delete_indices else p for idx, p in enumerate(filtered_split)]
            temp_regex_star = ''.join(temp_list_star)
            result['A'].append(temp_regex_star)
            if check_regex_basic(temp_regex_star, positives, negatives):
                save_and_exit(data_id, d_num, temp_regex_star, result, f"[可重复成功(*)] 位置{delete_indices}: {temp_regex_star}")
                return

            # 2.4 大小写双试
            for case_name, case_func in (('小写', str.lower), ('大写', str.upper)):
                temp_list_case = [f"(?:{case_func(p)})" if idx in delete_indices else case_func(p)
                                  for idx, p in enumerate(original_split)]
                temp_regex_case = ''.join(temp_list_case)
                result['A'].append(temp_regex_case)
                if check_regex_basic(temp_regex_case, [case_func(ex) for ex in positives],
                                     [case_func(ex) for ex in negatives]):
                    save_and_exit(data_id, d_num, temp_regex_case, result,
                                  f"[大小写不敏感({case_name})] 位置{delete_indices}: {temp_regex_case}")
                    return
            # 子策略2.5 量词变异

            for temp_regex_mq in mutate_quantifier(temp_regex_star):  # 用任意中间版本当底都可以
                result['A'].append(temp_regex_mq)

                if check_regex_basic(temp_regex_mq, positives, negatives):
                    save_and_exit(data_id, d_num, temp_regex_mq, result,
                                  f"[量词变异成功] 位置{delete_indices}: {temp_regex_mq}")
                    return
            # 子策略2.6 逐个模式单独量词变异
            for idx, single_pat in enumerate(filtered_split):
                for mutated_pat in mutate_single_subpattern(single_pat):
                    # 只替换当前这一个，其余保持原样
                    temp_list_each = [
                        mutated_pat if i == idx else p
                        for i, p in enumerate(filtered_split)
                    ]
                    temp_regex_each = ''.join(temp_list_each)
                    result['A'].append(temp_regex_each)

                    if check_regex_basic(temp_regex_each, positives, negatives):
                        save_and_exit(data_id, d_num, temp_regex_each, result,
                                      f"[单模式变异成功] 位置{idx}: {mutated_pat} -> {temp_regex_each}")
                        return


# ---------- 辅助 ----------
def save_and_exit(data_id: str, d_num: Dict, regex: str, result: Dict, msg: str):
    d_num['regex_pass'] = regex
    with open('../data/output/opt.json', 'a', encoding='utf-8') as f:
        json.dump(d_num, f, ensure_ascii=False, indent=4)
        f.write(",\n")
    result['B'].add(data_id)
    print(msg)


# ---------- 主入口 ----------
def main():
    with open('../data/output/split_data4.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    result: Dict = {'A': [], 'B': set()}
    for d_num in data:
        if d_num['id']>89:continue
        process_item(d_num, result)

    print("\n===== 最终结果汇总 =====")
    print(f"总处理数据项: {len(data)}")
    print(f"通过验证的ID数量: {len(result['B'])}")
    print(f"通过验证的ID列表: {sorted(result['B'])}")


if __name__ == '__main__':
    main()