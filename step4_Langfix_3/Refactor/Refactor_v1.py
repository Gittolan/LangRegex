import re
import json
from typing import List, Tuple, Dict, Set, Any


class PatternProcessor:
    def __init__(self, json_data: List[Dict[str, Any]]):
        self.json_data = json_data
        self.results = []

    def filter_useless_subpatterns(self, subpatterns: List[str], positives: List[str]) -> List[str]:
        """
        过滤无用子模式：仅保留能在至少一个正例中匹配到的子模式
        """
        useful = []
        for sp in subpatterns:
            try:
                comp = re.compile(sp)
                # 检查是否能匹配至少一个正例
                has_match = any(comp.search(pos) is not None for pos in positives)
                if has_match:
                    useful.append(sp)
            except re.error:
                continue  # 跳过无效正则
        return useful

    def get_subpattern_positions(self, subpattern: str, positive: str) -> List[Tuple[int, int]]:
        """获取子模式在单个正例中的所有匹配位置（开始和结束索引）"""
        try:
            comp = re.compile(subpattern)
            return [(m.start(), m.end()) for m in comp.finditer(positive)]
        except re.error:
            return []

    def sort_subpatterns_by_position(self, subpatterns: List[str], positive: str) -> List[str]:
        """
        根据子模式在正例中的匹配位置排序（按开始索引升序）
        优先使用在正例中出现的子模式，无匹配的放最后（理论上已过滤）
        """
        # 计算每个子模式的平均开始位置
        pos_dict = {}
        for sp in subpatterns:
            positions = self.get_subpattern_positions(sp, positive)
            if positions:
                # 取所有匹配位置的平均开始索引
                avg_start = sum(p[0] for p in positions) / len(positions)
                pos_dict[sp] = avg_start
            else:
                pos_dict[sp] = float('inf')  # 无匹配的放最后

        # 按平均开始位置排序
        return sorted(subpatterns, key=lambda x: pos_dict[x])

    def detect_gaps_in_combination(self, combined: List[str], positive: str) -> List[Tuple[int, int, str]]:
        """检测组合子模式在正例中的缺口"""
        current_pos = 0
        seq_len = len(positive)
        gaps = []

        for sp in combined:
            try:
                comp = re.compile(sp)
                match = comp.search(positive, pos=current_pos)
                if not match:
                    # 子模式未匹配，记录缺口
                    if current_pos < seq_len:
                        gaps.append((current_pos, seq_len, positive[current_pos:]))
                    current_pos = seq_len
                    break

                match_start, match_end = match.span()
                # 子模式匹配位置之前的间隙为缺口
                if match_start > current_pos:
                    gaps.append((current_pos, match_start, positive[current_pos:match_start]))
                current_pos = match_end
            except re.error:
                continue  # 跳过无效子模式

        # 最后一个子模式匹配结束到正例末尾的缺口
        if current_pos < seq_len:
            gaps.append((current_pos, seq_len, positive[current_pos:]))

        return gaps

    def fill_gaps_with_wildcard(self, combined: List[str], positive: str) -> Tuple[List[str], List[str]]:
        """在组合子模式的缺口中填充 (.*)"""
        gaps = self.detect_gaps_in_combination(combined, positive)
        if not gaps:
            return combined, []

        # 生成带索引的通配符
        wildcards = [f"(?P<gap_{i}>.*)" for i in range(len(gaps))]
        filled = combined.copy()

        # 倒序插入通配符，避免索引偏移
        for i in reversed(range(len(gaps))):
            gap_start, _, _ = gaps[i]
            # 找到插入位置：缺口前的子模式索引
            insert_pos = 0
            current = 0
            for j, sp in enumerate(combined):
                positions = self.get_subpattern_positions(sp, positive)
                if positions:
                    sp_end = min(p[1] for p in positions)  # 取最早结束位置
                    if sp_end <= gap_start:
                        insert_pos = j + 1
                    else:
                        break
            filled.insert(insert_pos, wildcards[i])

        return filled, wildcards

    def process_single_case(self, case: Dict[str, Any]) -> Dict[str, Any]:
        """处理单个案例：过滤→排序→组合→找缺口→填充"""
        print(f"处理案例 ID: {case['id']}")
        split_regex = case["splitRegex"]
        positives = case["matches"]
        negative = case["non_matches"]
        if not positives:
            return {"case_id": case["id"], "error": "无正例数据"}

        # 步骤1：过滤无用子模式
        useful_subpatterns = self.filter_useless_subpatterns(split_regex, positives)
        print(f"原始子模式 {len(split_regex)} 个，过滤后保留 {len(useful_subpatterns)} 个")

        # 步骤2：用第一个正例作为基准，对有效子模式排序（按出现位置）
        base_positive = positives[0]

        sorted_subpatterns = self.sort_subpatterns_by_position(useful_subpatterns, base_positive)
        # sorted_subpatterns = useful_subpatterns

        # 步骤3：组合排序后的子模式，检测缺口
        gaps = self.detect_gaps_in_combination(sorted_subpatterns, base_positive)
        print(f"组合后检测到 {len(gaps)} 个缺口")

        # 步骤4：在缺口中填充 (.*)
        filled_combined, wildcards = self.fill_gaps_with_wildcard(sorted_subpatterns, base_positive)
        final_pattern = ''.join(filled_combined)

        # 验证匹配效果
        try:
            comp = re.compile(final_pattern)
            matched_count = sum(1 for pos in positives if comp.fullmatch(pos) is not None)
            non_matched_count = sum(1 for neg in negative if comp.fullmatch(neg) is None)
            match_rate = matched_count / len(positives)
            non_matched_rate = non_matched_count / len(negative)
        except re.error:
            matched_count = 0
            match_rate = 0
        case['refactor_pattern']= final_pattern

        # return {
        #     "case_id": case["id"],
        #     "original_subpatterns": split_regex,
        #     "useful_subpatterns": useful_subpatterns,
        #     "sorted_subpatterns": sorted_subpatterns,
        #     "filled_combined": filled_combined,
        #     "wildcards": wildcards,
        #     "final_pattern": final_pattern,
        #     "match_rate": match_rate,
        #     "non_matched_rate": non_matched_rate,
        #     "matched_count": matched_count,
        #     "total_positives": len(positives),
        # }
        return case

    def process_all_cases(self) -> List[Dict[str, Any]]:
        """批量处理所有案例"""
        self.results = []
        for case in self.json_data:
            result = self.process_single_case(case)
            self.results.append(result)
            # self.print_result(result)
        return self.results

    def print_result(self, result: Dict[str, Any]) -> None:
        """打印案例处理结果"""
        print(f"\n案例 ID: {result['case_id']}")
        print(f"有效子模式: {result['useful_subpatterns']}")
        print(f"排序后子模式: {result['sorted_subpatterns']}")
        print(f"填充后组合: {result['filled_combined']}")
        print(f"最终正则: {result['final_pattern']}")
        print(f"匹配率: {result['match_rate']:.2f} ({result['matched_count']}/{result['total_positives']})")
        print(f"拒绝率: {result['non_matched_rate']:.2f}")
        print("-" * 80)

    def save_results(self, filename: str) -> None:
        """保存结果到JSON文件"""
        with open(filename, 'w', encoding='utf-8') as f:

            json.dump(self.results, f, indent=2, ensure_ascii=True)
        print(f"结果已保存至 {filename}")


if __name__ == "__main__":
    # 读取JSON数据并处理
    try:
        with open('../data/output/split_data4.json', 'r', encoding='utf-8') as f:
            json_data = json.load(f)

        processor = PatternProcessor(json_data)
        processor.process_all_cases()
        processor.save_results("pattern_results.json")
    except FileNotFoundError:
        print("错误：未找到JSON文件，请检查路径")
    except Exception as e:
        print(f"处理出错：{str(e)}")
