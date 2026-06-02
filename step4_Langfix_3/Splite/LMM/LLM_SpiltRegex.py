# 将已经生成的正则表达式拆分为组件
#   已经有的方法无法契合正则表达式的语义拆分，将这个任务让大模型来完成

import json
import re
import ast
from openai import OpenAI
import time

key_4o = 'sk-SVsy2nsKMhxj1f27oEEm56WKTAh7PvrDCUtJu8nG8JuszoGp'
DEFAULT_Model = "gpt-4o"
DEFAULT_Temperature = 0


def clean_content(content):
    # 将 JSON 字符串解析为 Python 字典（如果需要）
    lines = content.splitlines()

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
def clean_regex(regex):
    """
    清理正则表达式：
    1. 去除 ^
    2. 去除 $
    3. 删除中间的非捕获组 (?:...)
    """
    # 去除开头的 ^
    regex = re.sub(r'\^', '', regex)

    # 去除结尾的 $
    regex = re.sub(r'\$', '', regex)

    # 删除中间的非捕获组 (?: )
    regex = re.sub(r'\(\?:', '(', regex)

    return regex

def LLM_SplitRegex(d_num):
    # print(d_num)
    client = OpenAI(
        base_url="https://api.nuwaapi.com/v1",  # 中转站
        api_key=key_4o
    )

    chat_history = [{
        "role": "system",
        "content":
            "You are a regex decomposition expert. Your task:\n"
            "1. Split the input regular expression into logical sub-patterns.\n"
            "2. Every sub-pattern must be a complete functional unit.\n"
            "3. Branch structures (containing '|') must be kept intact.\n"
            "4. After concatenation the list must equal the original regex.\n"
            "5. Output only a Python list, no extra text.\n\n"
            "Splitting rules:\n"
            "- Group constructs ((...) or (?:...)) stay intact.\n"
            "- Character classes ([...]) stay intact.\n"
            "- Quantified units (e.g. a*, \\d+) stay intact.\n"
            "- Branch structures (A|B|C) stay intact.\n\n"
            "Output format: ['pattern1', 'pattern2', ...]"
    }, ]

    user_input = {"role": "user", "content": f"""
            Semantic description: {d_num['raw_prompt']}
            Split the regular expression according to these rules:
            1. Preserve all branch structures (containing '|') completely.
            2. Every element must be an independent functional unit.
            3. Concatenation of the result must equal the original expression.
            4. Return only a Python list.
            ---
            Regular expression: `{clean_regex(d_num['regex_four'])}`
            """}
    # 将用户输入添加到对话历史
    chat_history.append(user_input)

    start = time.time()
    response = client.chat.completions.create(
        model=DEFAULT_Model,  # 模型名称
        messages=chat_history,
        temperature=DEFAULT_Temperature,
    )
    elapsed = time.time() - start  # 总耗时（秒）
    print(f"请求耗时: {elapsed:.2f}s")
    # 输出response

    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content
        assistant_reply = {"role": "assistant", "content": content}
        chat_history.append(assistant_reply)
        # print(content)
        print(f"输入: {response.usage.prompt_tokens}")
        print(f"输出: {response.usage.completion_tokens}")
        print(f"总计: {response.usage.total_tokens}")
        new_entry = {
            "elapsed": elapsed,
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens
        }
        return content,new_entry


def List_check(component_list,original_regex):
    print(component_list)
    # 1. 检查是否为空
    if not component_list or not isinstance(component_list, list):
        print("错误:为空")
        return False
    # 2. 检查是否包含非法元素
    for i, comp in enumerate(component_list):
        if not isinstance(comp, str) or not comp.strip():
            print("错误:包含非法元素")
            return False

    # 3. 拼接后是否等于原始表达式（忽略转义空格）
    joined = ''.join(component_list).replace(' ', '')
    expected = original_regex.replace(' ', '')
    if joined != expected:
        print("错误:与原正则不符")
        return False

    return True

def convert_to_list(max_attempts=10):
    attempts = 0
    component_str,completion_split = LLM_SplitRegex(d_num)
    while attempts < max_attempts:
        try:
            component_str = clean_content(component_str)
            component_list = ast.literal_eval(component_str)  # 尝试将字符串转换为列表
            return component_list,completion_split  # 转换成功，返回列表
        except Exception as e:
            print(f"Attempt {attempts + 1} failed with error: {e}")
            component_str,completion_split = LLM_SplitRegex(d_num)  # 重新生成字符串
            attempts += 1
    raise ValueError(f"Failed to convert string to list after {max_attempts} attempts")

if __name__ == '__main__':
    with open('../../data/input/unpass_introspection_four.json', 'r', encoding="utf-8") as file:
        data = json.load(file)

        for d_num in data:
            if d_num['id'] > 89: continue

            print(d_num['id']," : ",d_num['regex_four'])
            print(clean_regex(d_num['regex_four']))
            converted_list,completion_split = convert_to_list(10)
            d_num['splitRegex'] = converted_list
            d_num['completion_split']=completion_split
            print(converted_list, "\n")
            with open("../../data/output/split_data4.json", "a", encoding="utf-8") as f:
                json.dump(d_num, f, ensure_ascii=True, indent=4)
                f.write(",")  # 添加换行符分隔多次输出


