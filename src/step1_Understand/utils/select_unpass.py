
import json
import re



if __name__ == "__main__":

    # 打开并读取JSON文件
    with open('../../step1_OptimizeInput/data/output/outRegex4o_0.json', 'r', encoding='utf-8') as file:
        data = json.load(file)
        i_num = 0
        unpass_num = 0


        for d_num in data:

            i_num += 1
            positive_flag=True
            negative_flag=True
            re_id = d_num['id']
            # if  re_id==1:break
            regex = d_num['regex_one']
            prompt = d_num['raw_prompt']
            positive_examples = d_num['matches']
            negative_examples = d_num['non_matches']


            err_num = 0
            unpass_positive_examples_two = []
            unpass_negative_examples_two = []


            try:
                # # 测试正例
                for example in positive_examples:
                    if re.fullmatch(regex, example):
                        pass
                    else:
                        unpass_positive_examples_two.append(example)
                        positive_flag=False



                # 测试负例
                for example in negative_examples:
                    if not re.fullmatch(regex, example):
                        pass
                    else:
                        unpass_negative_examples_two.append(example)
                        negative_flag = False

                if not positive_flag or not negative_flag:
                    unpass_num+=1
                    # print(i_num)


                    # 将字典保存为 JSON 文件
                    with open("../../step1_OptimizeInput/data/output/unpassRegex4o_0.json", "a", encoding="utf-8") as f:
                        json.dump(d_num, f, ensure_ascii=False, indent=4)
                        f.write(",")  # 添加换行符分隔多次输出

                print(unpass_num)

            except Exception as e:
                unpass_num+=1
                print(unpass_num)
                err_num +=1
                print(f" err_num:{err_num},regex:{regex}\n error_info:{e}")
                with open("../../step1_OptimizeInput/data/output/unpassRegex4o_0.json", "a", encoding="utf-8") as f:
                    json.dump(d_num, f, ensure_ascii=False, indent=4)
                    f.write(",")  # 添加换行符分隔多次输出


