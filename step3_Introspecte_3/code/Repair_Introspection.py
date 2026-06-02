"""
    根据反思修复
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
    del_content = re.sub(r'perl', '', del_content).strip()
    # print(del_content)
    return del_content

def get_chatHistory(filename,id):
    with open(filename, 'r', encoding="utf-8") as file:
        data = json.load(file)
        for item in data:
            if item.get("id") == id:
                return item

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
            json.dump(data, fhistory, ensure_ascii=False, indent=4)
            fhistory.write(",")  # 添加换行符分隔多次输出
        print(f"对话历史已保存到文件：{filename}")
    except Exception as e:
        print(f"保存对话历史时出错：{e}")

def Introspection_repair(d_num,introspection_history):
    client = OpenAI(
        base_url="https://api.nuwaapi.com/v1",  # 中转站
        api_key=key_4o
    )
    ana_history = get_chatHistory(introspection_history, d_num['id'])
    chat_history = [{"role": "system",
                     "content": "You are a regular expression repair assistant. Your task is to repair the given regular expressions."
                     "You need return the answer within 3 back-ticks."},

                    {"role": "assistant",
                     "content": f"""Error explanation:{ana_history['chat_history']}"""}

                    ]

    # 构造基础内容
    content = f"""
    Description: {d_num['raw_prompt']}
    Current Regex: {d_num['regex_three']}
    Positive Examples: {d_num['matches']}
    Negative Examples: {d_num['non_matches']}
    However, the regular expression was tested and found to have the following issues:
    """
    # 添加未通过的正例
    if d_num['unpass_positive_examples_three']:
        content += f"\nFails to match (should match): {d_num['unpass_positive_examples_three']}"
    # 添加未通过的负例
    if d_num['unpass_negative_examples_three']:
        content += f"\nFails to reject (should not match): {d_num['unpass_negative_examples_three']}"
    # 添加请求
    content += ("\nPlease repair current regular expression based on the error explanation provided by the analysis assistant."
                "\n\nPlease provide a corrected regular expression.")

    # 用户输入
    user_input = {"role": "user", "content": content}


    # 将用户输入添加到对话历史
    chat_history.append(user_input)
    print(chat_history)


    # 输出response
    start = time.time()
    response = client.chat.completions.create(
        model="gpt-4o",  # 模型名称
        messages= chat_history,
        temperature=0.6
    )
    elapsed = time.time() - start  # 总耗时（秒）
    print(f"请求耗时: {elapsed:.2f}s")

    # 将模型回复添加到对话历史

    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content
        assistant_reply = {"role": "assistant", "content": content}
        chat_history.append(assistant_reply)

        content = clean_content(content)
        print(content)
        print(f"输入: {response.usage.prompt_tokens}")
        print(f"输出: {response.usage.completion_tokens}")

        # 将模型回复添加到对话历史
        new_entry = {
            "elapsed": elapsed,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens
        }

        # 将模型回复添加到对话历史

        try:
            d_num['regex_four'] = content
            d_num['consumption_four'] = new_entry
            # 将字典保存为 JSON 文件
            with open("../data/output/outRegex4o_introspection_3.json", "a", encoding="utf-8") as f:
                json.dump(d_num, f, ensure_ascii=False, indent=4)
                f.write(",")  # 添加换行符分隔多次输出

        except Exception as e:
            print(f"保存文件时出错：{e}")

    save_chat_history('../history/introspection3_chat.json', chat_history, d_num['id'])


if __name__ == "__main__":

    # 打开并读取JSON文件
    with open('../data/input/unpass_introspection_Three.json', 'r', encoding="utf-8") as file:

        data = json.load(file)

        for d_num in data:

            if d_num['id'] >89: continue
            # if not d_num['id'] in [689,]: continue

            raw_prompt = d_num['raw_prompt']
            Introspection_repair(d_num,"../data/FinalIntrospection.json")
            # 输出属性值
            print(f" {d_num['id']}： {raw_prompt}  \n")

