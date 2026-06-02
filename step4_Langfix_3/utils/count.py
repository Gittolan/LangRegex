import json
def extract_ids(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return {item['id'] for item in data if 'id' in item}
if __name__ == '__main__':

    # # 提取两个文件的 ID 集合
    ids1 = extract_ids('../data/output/refactor_desc_pass.json')
    ids3 = extract_ids('../data/output/localfix4.json')
    ids2= extract_ids('../data/output/opt.json')
    ids4= extract_ids('../data/output/branch_refactor.json')

    all_unique_ids = ids1.union(ids2)
    all_unique_ids = all_unique_ids.union(ids3)
    all_unique_ids = all_unique_ids.union(ids4)


    print("去重后的 ID 总数：", len(all_unique_ids))
