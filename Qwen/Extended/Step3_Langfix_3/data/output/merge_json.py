import json

def merge_json_files(files, output_file):
    all_data = []

    # 遍历指定的文件列表
    for file_path in files:
        with open(file_path, 'r', encoding='utf-8') as file:
            data = json.load(file)
            all_data.extend(data)  # 合并到all_data中

    # 将合并后的数据保存为新的JSON文件
    with open(output_file, 'w', encoding='utf-8') as output:
        json.dump(all_data, output, ensure_ascii=False, indent=4)

# 使用示例
files = [
    'opt.json',  # 第一个文件的路径
    'refactor_desc_pass.json',  # 第二个文件的路径
    'localfix4_2.json'   # 第三个文件的路径
]
output_file = 'merged_fix.json'  # 合并后的输出文件
merge_json_files(files, output_file)
