import json
def extract_ids(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return {item['id'] for item in data if 'id' in item}
if __name__ == '__main__':
    # with open('localfix.json', 'r', encoding="utf-8") as file:
    #     data = json.load(file)
    #     re_num = 0
    #     for d_num in data:
    #         re_num += 1
    #         # print(d_num['id'],"\n")
    #     print(re_num)
    #
    # with open('localfix_new.json', 'r', encoding="utf-8") as file:
    #     data = json.load(file)
    #     re_num = 0
    #     for d_num in data:
    #         re_num += 1
    #         # print(d_num['id'],"\n")
    #     print(re_num)



    # 提取两个文件的 ID 集合
    ids0 = extract_ids('opt.json')
    ids2 = extract_ids('localfix4.json')

    ids1 = extract_ids('refactor_desc_pass.json')
    # ids3= extract_ids('localfix_new.json')
    # ids4 = extract_ids('localfix_new_1.json')
    #
    # ids5 = extract_ids('refactor_desc_pass.json')
    # ids6 = extract_ids('refactor_nodesc_pass.json')
    # ids7 = extract_ids('langfix2.json')





    only_in_1 = ids1 - ids2
    only_in_2 = ids2 - ids1

    # all_unique_ids = ids1.union(ids2)
    # all_unique_ids = ids1.union(ids2)
    all_unique_ids = ids0.union(ids1)
    all_unique_ids = all_unique_ids.union(ids2)



    print("只在 localfix.json 中的 ID：", len(only_in_1), only_in_1)
    print("只在 localfix_new.json 中的 ID：", len(only_in_2), only_in_2)
    print("去重后的 ID 总数：", len(all_unique_ids))

    # with open('split_data2.json', 'r', encoding='utf-8') as f:
    #     data = json.load(f)
    #     filtered = [item for item in data if item.get('id') not in all_unique_ids]
    #     with open('Last_unpass.json', 'w', encoding='utf-8') as f:
    #         json.dump(filtered, f, ensure_ascii=False, indent=2)
    #
    #     print(f'Done! 共保留 {len(filtered)} 条记录。')



