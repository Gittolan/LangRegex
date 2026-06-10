"""
    用于初始理解的生成校验
    1、读取NL+Examples生成理解，存储与理解数据库
    2、校验是否理解正确。正确进入Re生成。错误继续迭代生成
"""
import json
from openai import OpenAI
import time

key_4o = 'sk-SVsy2nsKMhxj1f27oEEm56WKTAh7PvrDCUtJu8nG8JuszoGp'

client = OpenAI(
    base_url="http://api.nuwaapi.com/v1",  # 中转站
    api_key=key_4o
)
DEFAULT_Model = "gpt-4o"
DEFAULT_Temperature = 0.6

def save_chat_history(filename, chat_history, id, consumption):
    """
    将对话历史保存到 JSON 文件
    """
    data = {
        "id": id,
        'chat_history': chat_history,
        'consumption_understand': consumption
    }
    try:
        with open(filename, "a", encoding="utf-8") as fhistory:
            json.dump(data, fhistory, ensure_ascii=False, indent=4)
            fhistory.write(",\n")  # 添加换行符分隔多次输出
        print(f"对话历史已保存到文件：{filename}")
    except Exception as e:
        print(f"保存对话历史时出错：{e}")


def understand_Generate(d_num,understand_generate_history_filename):

    understand_generate_history = [{"role": "system",
                     "content": "You are a regular expression analysis assistant. "
                                "Your task is to analyze the given natural language description and associated test cases. "
                                "The goal is to output a structured analysis that identifies key patterns, structures, and constraints that should be reflected in the regular expression. "
                     }, ]

    user_input = {"role": "user", "content": f"""

        The following is a natural language description of the pattern: <{d_num['raw_prompt']}>.
        Positive test cases (expected to match the regular expression): <{d_num['matches']}>.
        Negative test cases (expected to not match the regular expression): <{d_num['non_matches']}>.

        Please provide an analysis that extracts the key constraints and patterns from the description.
        The analysis should identify edge cases, common patterns, and any conditions that the regular expression should account for.
        """}

    # 将用户输入添加到对话历史
    understand_generate_history.append(user_input)

    # 输出response
    start = time.time()
    response = client.chat.completions.create(
        model=DEFAULT_Model,  # 模型名称
        messages=understand_generate_history,
        temperature=DEFAULT_Temperature
    )
    elapsed = time.time() - start  # 总耗时（秒）
    print(f"请求耗时: {elapsed:.2f}s")

    if response.choices and len(response.choices) > 0:
        content = response.choices[0].message.content
        assistant_reply = {"role": "assistant", "content": content}
        understand_generate_history.append(assistant_reply)
        understanding = content
        print(f"输入: {response.usage.prompt_tokens}")
        print(f"输出: {response.usage.completion_tokens}")
        print(f"总计: {response.usage.total_tokens}")
    new_entry = {
        "elapsed": elapsed,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens
    }

    save_chat_history(understand_generate_history_filename, understanding, d_num['id'], new_entry)
    return understanding





if __name__ == "__main__":
    # 打开并读取JSON文件

    with open('../data/input/RegexEval_ID.json', 'r', encoding="utf-8") as file:

        data = json.load(file)
        for d_num in data:
            # if  d_num['id'] < 669:continue
            raw_prompt = d_num['raw_prompt']
            print(d_num['id'])
            understanding = understand_Generate(d_num, "../data/FinalUnderstanding.json")




