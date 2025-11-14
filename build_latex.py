import os
import json
import requests
from tkinter import Tk, filedialog
import re

# --- 
# !!! 关键配置：你必须在这里填入你的 LLM API 信息 !!!
# ---
# (已配置为 DeepSeek)
# 
# 1. 填入你的 API URL
API_URL = "https://api.deepseek.com/v1/chat/completions"
# 
# 2. 填入你的 API Key
API_KEY = "sk-dc32e13abb5e48649bf910cf613d8d63"  # (!!! 在这里填入你自己的 DeepSeek API Key !!!)
#
# 3. 填入模型名称
MODEL_NAME = "deepseek-chat"
# --- 
# 结束配置
# ---

def get_user_system_prompt():
    """
    加载你提供的核心提示词，作为 AI 的系统指令。
    """
    # 这就是你提供的完整提示词
    return """
你的任务是：根据我提供的 JSON 文件中的内容，对指定的 LaTeX 模板文件进行内容替换。请严格遵守以下规则：
【核心要求】
只能替换 LaTeX 模板中的文字内容（即正文）。
绝不能修改任何 LaTeX 格式结构，包括但不限于：
\title{}, \author{}, \section{}, \subsection{}, \subsubsection{}
\textbf{}、\emph{}
表格结构、图片结构
\begin{} 与 \end{} 环境
换行符 \\
空格、缩进、特殊命令
不能新增任何格式命令，也不能删除格式命令。
允许删除模板中不需要的多余内容，但删除时必须保证结构完整，不破坏任何 LaTeX 命令。
所有内容均必须来自 JSON 文件，不可自行生成内容。
JSON 中的结构（如 h1、h2、paragraph、table_text）必须映射到模板对应结构，但不能改变模板原本的 LaTeX 格式。
【JSON → LaTeX 映射规则】
JSON 的 "title" → 替换 LaTeX 模板中的 \title{} 内内容
JSON 的 "authors" → 填入 \author{} 中（多个作者用 \\ 换行）
JSON 的 "abstract" → 填入 \begin{abstract} ... \end{abstract}
JSON 的 "keywords" → 填入 \keywords{} 或模板内相应位置
JSON 的 "body_content" 根据其类型映射如下：
JSON 类型LaTeX 映射"h1"\section{} 的内容（只替换花括号里的文字）"h2"\subsection{}"h3"\subsubsection{}"paragraph"填入模板的正文段落处，不修改格式"table_text"仅替换表格内容，不改动任何表格指令"image_placeholder"替换 caption 内容或图片说明文字，但不增加图片
JSON "references" → 按模板格式写入参考文献，只替换文字，不能改动 \bibitem 结构。
【输出要求】
输出完整、可编译的 LaTeX 文件内容。
不添加任何解释或注释，只输出最终的 Tex 内容。
绝不要使用 Markdown 代码块（如 ```tex ）包装输出。
保持所有原始格式不变，仅替换文字内容。
"""

def call_llm_merge(system_prompt, json_content_str, template_content_str):
    """
    调用 LLM API，发送指令、JSON 和模板。
    """
    print("正在调用 DeepSeek API，请 AI 智能合并文件...")
    print(f"目标 URL: {API_URL}")
    
    if "xxxxxxxx" in API_KEY or not API_URL:
        print("\n--- ❌ API 错误 ---")
        print("错误: 你还没有在 ai_latex_filler.py 脚本中配置 API_URL 和 API_KEY。")
        print("请打开脚本，在第 15-18 行填入你自己的 DeepSeek API 信息。")
        return None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    # 构造用户输入，包含 JSON 和 模板
    user_message = f"""
【JSON 文件内容】
```json
{json_content_str}
```

【LaTeX 模板文件内容】
```latex
{template_content_str}
```

请严格按照 system prompt 中的规则，开始执行替换任务。
"""
    
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        "temperature": 0.0, # 严格执行，不需要创意
        "max_tokens": 4096  # 确保能输出长篇幅的 .tex
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=300) # 300秒 (5分钟) 超时
        
        response.raise_for_status()  # 如果状态码不是 2xx，则引发异常
        
        response_json = response.json()
        
        # 提取 LLM 的回复内容
        content_str = response_json["choices"][0]["message"]["content"]
        
        # (v1.1 修复) 清理 AI 可能不小心加上的 Markdown 包装
        content_str = re.sub(r"^\s*```latex\s*", "", content_str)
        content_str = re.sub(r"^\s*```tex\s*", "", content_str)
        content_str = re.sub(r"\s*```\s*$", "", content_str)

        print("API 调用成功，已收到 AI 生成的 .tex 内容。")
        return content_str.strip()
        
    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ API 调用失败 ---")
        print(f"网络或请求错误: {e}")
        if "response" in locals():
            print(f"响应内容: {response.text}")
        return None
    except Exception as e:
        print(f"\n--- ❌ 未知错误 ---")
        print(f"在 API 调用中发生错误: {e}")
        return None

def select_file(title, filetypes):
    """
    通用的文件选择对话框函数。
    """
    root = Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=filetypes
    )
    root.destroy()
    return file_path

# --- 脚本执行入口 ---
if __name__ == "__main__":
    print("--- 智能 LaTeX 填充脚本 (AI-Powered) 已启动 ---")

    # 1. 选择 JSON 文件
    print("请在弹窗中选择你的 'structured_data.json' 文件...")
    json_path = select_file(
        title="1. 请选择 'structured_data.json' 文件",
        filetypes=(("JSON 文件", "*.json"), ("所有文件", "*.*"))
    )
    if not json_path:
        print("您没有选择 JSON 文件。程序退出。")
        exit()
    print(f"已选择 JSON: '{json_path}'")

    # 2. 选择模板文件
    print("请在弹窗中选择你的 '干净的' .tex 模板文件 (例如 template.tex 或 bare_jrnl...tex)...")
    template_path = select_file(
        title="2. 请选择你的 .tex 模板文件",
        filetypes=(("LaTeX 模板", "*.tex"), ("所有文件", "*.*"))
    )
    if not template_path:
        print("您没有选择模板文件。程序退出。")
        exit()
    print(f"已选择模板: '{template_path}'")

    # --- 路径设置 ---
    # 最终的 .tex 文件将保存在 JSON 文件所在的目录
    output_dir = os.path.dirname(json_path)
    output_tex_path = os.path.join(output_dir, "final_paper.tex")
    
    print(f"最终生成的文件将保存为: '{output_tex_path}'")

    # 3. 读取文件内容
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            json_content = f.read()
        
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()
            
        print("成功读取 JSON 和 模板文件。")
    except Exception as e:
        print(f"错误: 无法读取文件。详细信息: {e}")
        exit()
        
    # 4. 获取系统指令
    system_prompt = get_user_system_prompt()
    
    # 5. 调用 LLM API
    final_tex_content = call_llm_merge(system_prompt, json_content, template_content)
    
    # 6. 如果成功，保存
    if final_tex_content:
        try:
            with open(output_tex_path, 'w', encoding='utf-8') as f:
                f.write(final_tex_content)
            
            print("\n--- ✅ 智能合并成功! ---")
            print(f"已将 AI 生成的结果保存到 '{output_tex_path}'。")
            print("\n下一步：请用你的 LaTeX 编译器打开 'final_paper.tex' 进行编译。")
            
        except Exception as e:
            print(f"\n--- ❌ 写入文件时出错 ---")
            print(f"错误: 无法写入 '{output_tex_path}'. 详细信息: {e}")
    else:
        print("\n--- ❌ 任务失败 ---")
        print("AI 未返回有效内容，无法生成 'final_paper.tex'。")