import json
def extract_ids(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return {item['id'] for item in data if 'id' in item}
if __name__ == '__main__':
    # with open('refactor_desc_pass.json', 'r', encoding="utf-8") as file:
    #     data = json.load(file)
    #     re_num = 0
    #     for d_num in data:
    #         re_num += 1
    #         # print(d_num['id'],"\n")
    #     print(re_num)
    #
    # with open('localfix.json', 'r', encoding="utf-8") as file:
    #     data = json.load(file)
    #     re_num = 0
    #     for d_num in data:
    #         re_num += 1
    #         # print(d_num['id'],"\n")
    #     print(re_num)
    #
    #
    #
    # # 提取两个文件的 ID 集合
    ids1 = extract_ids('refactor_desc_pass.json')
    ids3 = extract_ids('localfix4_2.json')
    ids2= extract_ids('opt.json')
    # ids4 = extract_ids('langfix.json')

    # 找出差异
    # only_in_1 = ids1 - ids2
    # only_in_2 = ids2 - ids1

    all_unique_ids = ids1.union(ids2)
    all_unique_ids = all_unique_ids.union(ids3)
    # all_unique_ids = all_unique_ids.union(ids4)
    #
    # # 打印结果
    # print("只在 localfix.json 中的 ID：", only_in_1)
    # print("只在 refactor_desc_pass.json 中的 ID：", only_in_2)
    print("去重后的 ID 总数：", len(all_unique_ids))
