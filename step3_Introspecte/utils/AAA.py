import json
from collections import Counter

if __name__ == "__main__":
    part_list = []
    with open('../data/output/outRegex4o_introspection_1.json', 'r', encoding='utf-8') as file:
        data1 = json.load(file)
        for d_num in data1:
            part_list.append(d_num['id'])

    # 统计每个 id 出现的次数
    id_counts = Counter(part_list)

    # 找出重复的 id
    duplicates = {id_: count for id_, count in id_counts.items() if count > 1}

    if duplicates:
        print("重复的 id 及其出现次数：")
        for id_, count in duplicates.items():
            print(f"{id_}: {count}")
    else:
        print("没有重复的 id。")