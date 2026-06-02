
import json
import re

if __name__ == "__main__":
    # 打开并读取JSON文件
    part_list = []
    with open('../data/input/RegexEval_part.json', 'r', encoding='utf-8') as file:
        data1 = json.load(file)
        for d_num in data1:
            part_list.append(d_num['id'])
        print(part_list)

