
import json
import re



if __name__ == "__main__":

    # 打开并读取JSON文件
    with open('../data/input/outRegex4o_introspection_3.json', 'r', encoding='utf-8') as file:
        data = json.load(file)
        i_num = 0
        unpass_num = 0


        for d_num in data:
            # if d_num['id']<476:continue

            i_num += 1
            positive_flag=True
            negative_flag=True
            re_id = d_num['id']
            # if  re_id==1:break
            regex = d_num['regex_four']
            prompt = d_num['raw_prompt']
            positive_examples = d_num['matches']
            negative_examples = d_num['non_matches']


            err_num = 0
            unpass_positive_examples_four = []
            unpass_negative_examples_four = []


            try:
                # # 测试正例
                for example in positive_examples:
                    if re.fullmatch(regex, example):
                        pass
                    else:
                        unpass_positive_examples_four.append(example)
                        positive_flag=False



                # 测试负例
                for example in negative_examples:
                    if not re.fullmatch(regex, example):
                        pass
                    else:
                        unpass_negative_examples_four.append(example)
                        negative_flag = False

                if not positive_flag or not negative_flag:
                    unpass_num+=1
                    # print(i_num)

                    d_num["unpass_positive_examples_four"] = unpass_positive_examples_four
                    d_num["unpass_negative_examples_four"] = unpass_negative_examples_four
                    # 将字典保存为 JSON 文件
                    with open("../data/input/unpass_introspection_four.json", "a", encoding="utf-8") as f:
                        json.dump(d_num, f, ensure_ascii=False, indent=4)
                        f.write(",")  # 添加换行符分隔多次输出

                print(unpass_num)

            except Exception as e:

                err_num +=1
                unpass_num += 1
                d_num["unpass_positive_examples_four"] = unpass_positive_examples_four
                d_num["unpass_negative_examples_four"] = unpass_negative_examples_four
                # 将字典保存为 JSON 文件
                with open("../data/input/unpass_introspection_four.json", "a", encoding="utf-8") as f:
                    json.dump(d_num, f, ensure_ascii=False, indent=4)
                    f.write(",")  # 添加换行符分隔多次输出

                print(f" err_num:{err_num},regex:{regex}\n error_info:{e}")


