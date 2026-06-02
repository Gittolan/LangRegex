"""
    自然语言与测试用例，生成正则表达式
    而后判断正则表达式是否符合所给的测试用例


    实现思路：
    1、选定数据集
    2、NL+examples-->re
    3、验证 examples 与 re 的符合情况
"""


import json
import re
from openai import OpenAI
import time

key_4o = 'sk-SVsy2nsKMhxj1f27oEEm56WKTAh7PvrDCUtJu8nG8JuszoGp'


def clean_content(content):
    # 将 JSON 字符串解析为 Python 字典（如果需要）
    lines = content.splitlines()

    if len(lines) > 6:
        for line in lines:
            if "r'" in line:
                content = line
                break


    start_index = content.find('```')
    end_index = content.rfind('```')
    # 判断 {} 前是否有其他信息
    if start_index != -1 and end_index != -1:
        del_content = content[start_index + 3:end_index + 0]
    else: del_content = content


    r_begin = del_content.find("= r'")
    r_end = del_content.rfind("'")
    if r_begin != -1 and r_end != -1:
        print("regex = r''，已去除。")
        del_content = del_content[r_begin + 4:r_end + 0]


    del_content = re.sub(r'regex', '', del_content).strip()
    del_content = re.sub(r'python', '', del_content).strip()
    # print(del_content)
    return del_content


def save_chat_history(filename,chat_history,id):
    """
    将对话历史保存到 JSON 文件
    """
    data = {
        "id": id,
        'chat_history':chat_history
    }
    try:
        with open(filename, "a", encoding="utf-8") as fhistory:
            json.dump(data, fhistory, ensure_ascii=True, indent=4)
            fhistory.write(",")  # 添加换行符分隔多次输出
        print(f"对话历史已保存到文件：{filename}")
    except Exception as e:
        print(f"保存对话历史时出错：{e}")

def generate_re(d_num):
    client = OpenAI(
        base_url="https://api.nuwaapi.com/v1",  # 中转站
        api_key=key_4o
    )
    chat_history = [{
        "role": "system",
        "content": "You are a regular expression assistant. "
                   "Your task is to fix the given `refactor_pattern` based on the description and examples. "
                   "Requirements for the fixed regex: "
                   "1. It must match ALL Positive Examples and exclude ALL Negative Examples. "
                   "2. Replace the `(?P<gap_xx>.*)` wildcards with precise constraints that fit the Description. "
                   "Return ONLY the fixed regular expression within 3 back-ticks (no extra explanation)."
    }, ]
    # 用户输入
    user_input = {"role": "user", "content": f"""
                Please fix the following regular expression based on the information below::
                    - Description: `{d_num['raw_prompt']}`
                    - Current refactor_pattern (with gap wildcards): `{d_num['refactor_pattern']}`
                    - Positive Examples: `{d_num['matches']}`
                    - Negative Examples: `{d_num['non_matches']}`

                Requirements: The generated regular expression should accurately match all provided positive examples, 
                while excluding all negative examples.

                """}
    # 将用户输入添加到对话历史
    chat_history.append(user_input)

    start = time.time()
    response = client.chat.completions.create(
        model="gpt-4o",  # 模型名称
        messages= chat_history,
        temperature=0.6,

        stream=False,
    )
    elapsed = time.time() - start  # 总耗时（秒）
    print(f"请求耗时: {elapsed:.2f}s")
    # 输出response

    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content
        assistant_reply = {"role": "assistant", "content": content}
        chat_history.append(assistant_reply)

        content = clean_content(content)
        print(content)
        print(f"输入: {response.usage.prompt_tokens}")
        print(f"输出: {response.usage.completion_tokens}")
        print(f"总计: {response.usage.total_tokens}")
        new_entry = {
            "elapsed": elapsed,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens
        }




        try:
            d_num['regex_refactor']=content
            d_num['consumption_refactor']=new_entry
            # 将字典保存为 JSON 文件
            with open("refactor_desc.json", "a", encoding="utf-8") as f:
                json.dump(d_num, f, ensure_ascii=True, indent=4)
                f.write(",")  # 添加换行符分隔多次输出

        except Exception as e:
            print(f"保存文件时出错：{e}")

    # save_chat_history('../history/history_gen996_direct_1.json', chat_history, d_num['id'])


if __name__ == "__main__":

    # 打开并读取JSON文件
    with open('pattern_results.json', 'r', encoding="utf-8") as file:


        data = json.load(file)

        for d_num in data:
            # if d_num['id'] not in [50, 63, 146, 150, 170, 207, 220, 253, 298, 317, 394, 686]:continue
            if d_num['id'] > 89:continue

            description = d_num['raw_prompt']
            try:
                generate_re(d_num)
            except Exception as e:
                continue
            # 输出属性值
            print(f" {d_num['id']}： {description}  \n")

