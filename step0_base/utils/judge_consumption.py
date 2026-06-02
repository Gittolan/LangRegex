# 判断正则表达式在测试用例上的正确情况

import json
from itertools import count

if __name__ == "__main__":
    # 打开并读取JSON文件
    with open('../data/output/outRegex4o762_dir.json', 'r', encoding='utf-8') as file:
        data = json.load(file)

        total_elapsed = 0           # 耗时
        total_prompt_tokens = 0     # 输入token
        total_completion_tokens = 0 # 输出token
        total_tokens = 0       # 总共token

        for d_num in data:
            total_elapsed += d_num['consumption_one']['elapsed']
            total_prompt_tokens += d_num['consumption_one']['prompt_tokens']
            total_completion_tokens += d_num['consumption_one']['completion_tokens']
            total_tokens += d_num['consumption_one']['total_tokens']

        # 计算平均值（避免除零）
        count = len(data)
        if count > 0:
            avg_elapsed = total_elapsed / count
            avg_prompt_tokens = total_prompt_tokens / count
            avg_completion_tokens = total_completion_tokens / count
            avg_total_tokens = total_tokens / count

            print(f"记录条数: {count}")
            print(f"平均耗时: {avg_elapsed:.2f} 秒")
            print(f"平均输入 token: {avg_prompt_tokens:.2f}")
            print(f"平均输出 token: {avg_completion_tokens:.2f}")
            print(f"平均总 token: {avg_total_tokens:.2f}")
        else:
            print("数据为空，无法计算平均值")




