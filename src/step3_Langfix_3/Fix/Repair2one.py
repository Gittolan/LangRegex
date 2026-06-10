import json
import re
from openai import OpenAI
import time

key_4o = 'sk-SVsy2nsKMhxj1f27oEEm56WKTAh7PvrDCUtJu8nG8JuszoGp'

def clean_content(content):
    # 将 JSON 字符串解析为 Python 字典（如果需要）
    lines = content.splitlines()

    start_index = content.find('```')
    end_index = content.rfind('```')
    # 判断 {} 前是否有其他信息
    if start_index != -1 and end_index != -1:
        del_content = content[start_index + 3:end_index + 0]
    else:
        del_content = content

    r_begin = del_content.find("= r'")
    r_end = del_content.rfind("'")
    if r_begin != -1 and r_end != -1:
        print("regex = r''，已去除。")
        del_content = del_content[r_begin + 4:r_end + 0]

    del_content = re.sub(r'regex', '', del_content).strip()
    del_content = re.sub(r'python', '', del_content).strip()

    return del_content

import re

def strip_anchors(pattern: str) -> str:
    # 把字面量的 ^ $ \b \A \Z \B 先转义，避免误杀
    # 用占位符，最后再还原
    esc_map = {
        r'\^': 'ESC_CARET',
        r'\$': 'ESC_DOLLAR',
        r'\\b': 'ESC_BOUND',
        r'\\B': 'ESC_NBOUND',
        r'\\A': 'ESC_A',
        r'\\Z': 'ESC_Z',
    }

    tmp = pattern
    for esc, tag in esc_map.items():
        tmp = tmp.replace(esc, tag)

    # 删除未转义的锚点
    tmp = re.sub(r'(?<!\\)(?:\^|\$|\\b|\\B|\\A|\\Z)', '', tmp)

    # 还原占位符
    for esc, tag in esc_map.items():
        tmp = tmp.replace(tag, esc)

    return tmp
def LLM_RepairRegex(d_num,sub_re,positive_captured,negative_captured, pos_failures, neg_failures):
    client = OpenAI(
        base_url="https://api.nuwaapi.com/v1",  # 中转站
        api_key=key_4o
    )
    # context = LLM_semantic(d_num,sub_re, positive_captured, negative_captured, pos_failures, neg_failures)
    # print(context)

    chat_history = [{
        "role": "system",
        "content":
            "You are a regex sub-pattern repair assistant. Your task is to fix a given regex sub-pattern based on provided positive and negative examples. "
            "Output only the repaired regex sub-pattern, enclosed in triple backticks (```), with no explanations or additional text."
    }, ]
    # 用户输入
    user_input = {"role": "user", "content": f"""
    Please repair the following regular expression sub-pattern (sub-pattern) according to the information below:
    - Substrings that must be matched (positive examples): {positive_captured}
    - Substrings that must not be matched (negative examples): {negative_captured}

    Current sub-pattern (incorrect): {sub_re}

    Currently failing positive examples:
    {pos_failures}

    Currently failing negative examples:
    {neg_failures}

    Your goal: modify only the sub-pattern above so that it **matches all positive examples** and **excludes all negative examples**.

    Output requirement: return only the repaired regex sub-pattern, enclosed in triple backticks (```), without any explanations or comments.
    """}
    # 将用户输入添加到对话历史
    chat_history.append(user_input)

    start = time.time()
    response = client.chat.completions.create(
        model="gpt-4o",  # 模型名称
        messages=chat_history,
        temperature=0.6,
        stream=False,
    )
    elapsed = time.time() - start  # 总耗时（秒）
    print(f"请求耗时: {elapsed:.2f}s")
    # 输出response

    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content


        chat_history.append(content)
        content =strip_anchors(clean_content(content))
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

def failures_lang_capture(pattern,positives, negatives):
    # 编译正则表达式
    try:
        regex = re.compile(pattern)
    except re.error:
        return False, None, None

    failed_pos = [p for p in positives if regex.fullmatch(p) is None]
    failed_neg = [n for n in negatives if regex.fullmatch(n) is not None]

    all_pass = not failed_pos and not failed_neg

    return all_pass, failed_pos,failed_neg

def repair2one(d_num,sub_re,positive_captured,negative_captured,max_attempts = 3):
    consumption ={
        "elapsed": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "total_tokens": 0,
        "api" : 0
    }

    # 这是全部需通过的正负例。
    pos_vals = [item[1] for item in positive_captured ]
    neg_vals = [item[1] for item in negative_captured ]
    print("ALL: ",pos_vals,"\n", neg_vals)
    is_pass,pos_failures, neg_failures = failures_lang_capture(sub_re,pos_vals,neg_vals)
    print("un: ",pos_failures,"\n", neg_failures)


    print("修复前子表达式：",sub_re)
    retry_count = 0
    while retry_count < max_attempts:
        if is_pass:
            return True, sub_re,consumption
        try:
            sub_re,new_entry = LLM_RepairRegex(d_num,sub_re, positive_captured, negative_captured, pos_failures, neg_failures)
            print(new_entry)
            consumption["elapsed"] += new_entry["elapsed"]
            consumption["prompt_tokens"] += new_entry["prompt_tokens"]
            consumption["completion_tokens"] += new_entry["completion_tokens"]
            consumption["total_tokens"] += new_entry["total_tokens"]
            consumption["api"] += 1

        except Exception as e:
            print("大模型调用失败，重试....... 当前成功次数：", retry_count)
            retry_count -= 1  # 回退一次
            print(e)
        else:
            is_pass, pos_failures, neg_failures = failures_lang_capture(sub_re, pos_vals, neg_vals)
            print("修复后子表达式：", sub_re)
        retry_count += 1


    return False,sub_re,consumption




if __name__ == '__main__':
    # print(strip_anchors("^(0[1-9]|[12][0-9]|3[01])-(0[13578]|1[02])-(20[0-9]{2})$|^(0[1-9]|[12][0-9]|30)-(0[13456789]|1[012])-(20[0-9]{2})$|^(0[1-9]|1[0-9]|2[0-8])-02-(20[0-9]{2})$|^(29-02-(20(?:0[48]|[2468][048]|[13579][26])|20[48]00))$"))
    pos = ['AA11', 'AA1A', 'A11', 'RL9Z', 'YDV', 'VLL', 'XVZ', 'QIC', 'E9L', 'HQB', 'AH3T', 'TVB', 'FQ0D']
    neg = ['1AAA', 'A1AA']
    paa= r"([A-Z]{2,4}\d{0,2}[A-Z]?|[A-Z]{3}\d)"

    is_pass, pos_failures, neg_failures  = failures_lang_capture(paa,pos,neg)
    print(is_pass)
    print(pos_failures)
    print(neg_failures)
    pass