# LangREGEX: A Real-World Regular Expression Synthesis Framework Based on Large Language Models.

LangREGEX 是一个基于大语言模型（LLM）智能体工作流的正则表达式自动合成与局部修复框架。通过理解机制、反思机制与局部修复机制协同工作的正则表达式合成框架 LangREGEX.该框架首先通过理解机制解析用户需求语义并映射为结构化约束,以降低模型在自然语言理解层面的偏差.随后引入反思机制,基于示例字符串的验证反馈对候选结果进行迭代修正,缓解生成过程中的实现偏差.最后,针对难以通过全局生成消除的局部错误,提出基于语义的子模式拆分与局部修复方法,通过粗粒度结构预修复与细粒度局部修复相结合的策略,在不破坏整体语义结构的前提下实现对量词冲突、边界缺失等局部错误的精细化修正。

---

## 🚀 核心架构 (Core Mechanisms)

LangREGEX 的核心优势在于其互补的 **S1-S2-S3 三阶段工作流**：

1. **S1: 理解机制 **
   - 利用大模型（如 GPT-4o）主动出去用户意图进行对齐澄清，从源头确保自然语言描述的精准转换。
2. **S2: 反思机制 **
   - 在合成过程中，结合测试用例的运行结果进行动态反思，评估当前正则的正确性，并捕捉漏报（False Negatives）与误报（False Positives）的根本原因。
3. **S3: 修复机制**
   - 拒绝低效的“全局重写”，采用局部精细化修复策略。结合验证器的反馈，针对性地调整出错的子表达式或边界条件，极大提升了长正则和复杂正则的修复成功率。



---

## 📦 安装与配置 (Installation & Setup)

### 前提条件 (Prerequisites)

- Python 3.9+
- Java Runtime Environment (JRE) 8+ (用于支持 Brics 自动机组件)

### 安装步骤 (Steps)

1. 克隆仓库：

   ```bash
   git clone [https://github.com/Gittolan/LangREGEX.git](https://github.com/Gittolan/LangREGEX.git)
   cd LangREGEX
   ```
## 代码解释 
- src/DFA_EQ为DFA等价校验
- src/step1 为理解机制相关代码
- src/step2 为反思机制相关代码
- src/step3 为修复机制有关代码
- data为实验过程数据
