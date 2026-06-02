# 判断正则表达式在测试用例上的正确情况

import json
from itertools import count

if __name__ == "__main__":

    total_elapsed = 0           # 耗时
    total_prompt_tokens = 0     # 输入token
    total_completion_tokens = 0 # 输出token
    total_tokens = 0       # 总共token
    # 打开并读取JSON文件
    with open('../data/FinalIntrospection.json', 'r', encoding='utf-8') as file:
        data1 = json.load(file)

        for d_num in data1:
            total_elapsed += d_num['consumption_introspection']['elapsed']
            total_prompt_tokens += d_num['consumption_introspection']['prompt_tokens']
            total_completion_tokens += d_num['consumption_introspection']['completion_tokens']
            total_tokens += d_num['consumption_introspection']['total_tokens']

    with open('../data/output/outRegex4o_introspection_2.json', 'r', encoding='utf-8') as file:
        data2 = json.load(file)

        for d_num in data2:
            total_elapsed += d_num['consumption_three']['elapsed']
            total_prompt_tokens += d_num['consumption_three']['prompt_tokens']
            total_completion_tokens += d_num['consumption_three']['completion_tokens']
            total_tokens += d_num['consumption_three']['total_tokens']

        # 计算平均值（避免除零）
        count = 762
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




