# 判断正则表达式在测试用例上的正确情况

import json
import re

if __name__ == "__main__":
    # 打开并读取JSON文件
    with open('refactor_desc.json', 'r', encoding='utf-8') as file:
        data = json.load(file)
        total_error = 0
        total_regex = 0  # 总正则表达式个数
        total_pass = 0      #正例负例都通过
        correct_regex_pos = 0  # 正例完全正确的正则表达式个数
        correct_regex_neg = 0  # 负例完全正确的正则表达式个数
        total_examples_pos = 0  # 总正例个数
        total_examples_neg = 0  # 总负例个数
        passed_examples_pos = 0  # 通过的正例个数
        passed_examples_neg = 0  # 拒绝的负例个数

        for d_num in data:
            # prompt = d_num['raw_prompt']
            # if d_num['id'] ==570:continue
            # if  d_num.get('regex_two') : regex = d_num['regex_two'][3]
            # else:regex = d_num['regex_one'][0]
            # regex = d_num.get('best_regex_two@1', d_num.get('best_regex_one@1'))
            # regex = d_num.get('best_regex_three@1', regex)

            regex = d_num['regex_refactor']

            positive_examples = d_num['matches']
            negative_examples = d_num['non_matches']

            # print(f"{d_num["id"]}")
            try:
                # 测试正例
                pos_passed = True
                for example in positive_examples:
                    if not re.fullmatch(regex, example):
                        pos_passed = False
                        break
                if pos_passed:
                    correct_regex_pos += 1

                # 测试负例
                neg_passed = True
                for example in negative_examples:
                    if re.fullmatch(regex, example):
                        neg_passed = False
                        break
                if neg_passed:
                    correct_regex_neg += 1
                if pos_passed and neg_passed:
                    with open("../data/output/refactor_desc_pass.json", "a", encoding="utf-8") as f:
                        d_num['regex_pass']=d_num['regex_refactor']
                        json.dump(d_num, f, ensure_ascii=False, indent=4)
                        f.write(",")  # 添加换行符分隔多次输出
                    total_pass+=1


                # 统计正例通过情况
                for example in positive_examples:
                    if re.fullmatch(regex, example):
                        passed_examples_pos += 1
                total_examples_pos += len(positive_examples)

                # 统计负例拒绝情况
                for example in negative_examples:
                    if not re.fullmatch(regex, example):
                        passed_examples_neg += 1
                total_examples_neg += len(negative_examples)

                total_regex += 1

            except Exception as e:
                # print(f"Error with regex {d_num['id']}:{e}")
                print(f"{d_num['id']}",end=',')
                total_error+=1
                total_examples_pos += len(positive_examples)
                total_examples_neg += len(negative_examples)
                total_regex += 1
                continue


        # 计算并输出结果
        regex_pos_rate = correct_regex_pos / total_regex * 100 if total_regex > 0 else 0
        regex_neg_rate = correct_regex_neg / total_regex * 100 if total_regex > 0 else 0
        examples_pos_rate = passed_examples_pos / total_examples_pos * 100 if total_examples_pos > 0 else 0
        examples_neg_rate = passed_examples_neg / total_examples_neg * 100 if total_examples_neg > 0 else 0

        print(f"总正确数：{total_pass}/{total_regex}\n一致率为：{total_pass/762*100:.2f}%")
        print(f"regex正例正确率: {regex_pos_rate:.2f}%")
        print(f"regex负例正确率: {regex_neg_rate:.2f}%")
        print(f"examples正例的通过率: {examples_pos_rate:.2f}%")
        print(f"examples负例的拒绝率: {examples_neg_rate:.2f}%")