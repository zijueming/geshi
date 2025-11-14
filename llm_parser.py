import os
import json
import requests  # 用于调用 LLM API
from tkinter import Tk, filedialog
import re
# --- 
# !!! 关键配置：你必须在这里填入你的 LLM API 信息 !!!
# ---
# (已更新为 DeepSeek)
# 
# 1. 填入你的 API URL
API_URL = "https://api.deepseek.com/v1/chat/completions"  # 
# 2. 填入你的 API Key
API_KEY = "sk-dc32e13abb5e48649bf910cf613d8d63"  # (!!! 在这里填入你自己的 DeepSeek API Key !!!)
# --- 
# 结束配置
# ---

def get_llm_system_prompt():
    """
    定义了我们给 LLM 的“系统指令”或“角色”。
    """
    # 这是我们整个项目的核心指令。
    return """
你是“学术文档结构化引擎”（Academic Document Structuring Engine）。
你的任务是接收非结构化的纯文本（其中可能包含 [图X] 这样的占位符），并严格按照用户提供的 JSON 格式输出。

你的 JSON 结构必须包含以下字段：
1.  "title": (string) 文章的完整标题。
2.  "authors": (list[string]) 作者列表。
3.  "abstract": (string) 摘要内容。
4.  "keywords": (list[string]) 关键词列表。
5.  "body_content": (list[object]) 正文内容。
    - 这是一个对象列表，每个对象代表一个“块”。
    - 每个对象必须有 "type" 和 "content" 两个键。
    - "type" 必须是以下之一: 
      - "h1" (一级标题)
      - "h2" (二级标题)
      - "h3" (三级标题)
      - "paragraph" (普通段落)
      - "image_placeholder" (图片占位符，例如 [图1])
      - "table_text" (表格的纯文本)
6.  "references": (list[string]) 参考文献列表，每个条目是一个字符串。

**规则：**
- 严格按照 JSON 格式输出，不要有任何多余的解释或前导/后导文本。
- 如果某一项（如摘要、关键词）在原文中找不到，请返回空字符串 "" 或空列表 []。
- "body_content" 必须按原文顺序，完整地包含所有内容。
- 当你看到 [图X] 这样的占位符时，将它识别为 {"type": "image_placeholder", "content": "[图X]"}。
- 当你看到表格的 pure text 时（通常是多行、有规律的文本），将它识别为 {"type": "table_text", "content": "..."}。
- 参考文献部分 (References/参考文献) 必须解析到 "references" 列表中。
"""

def call_llm_api(system_prompt, user_text):
    """
    调用外部 LLM API。
    """
    print("正在调用 DeepSeek API，请稍候...")
    print(f"目标 URL: {API_URL}")
    
    if "xxxxxxxx" in API_KEY or not API_URL:
        print("\n--- ❌ API 错误 ---")
        print("错误: 你还没有在 llm_parser.py 脚本中配置 API_URL 和 API_KEY。")
        print("请打开脚本，在第 15-18 行填入你自己的 DeepSeek API 信息。")
        return None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": "deepseek-chat",  # (已更新为 DeepSeek 的模型)
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": f"请解析以下文章文本：\n\n---START OF DOCUMENT---\n{user_text}\n---END OF DOCUMENT---"
            }
        ],
        "response_format": {"type": "json_object"}, # 请求 JSON 输出
        "temperature": 0.0 # 我们需要确定性的结果，不要“创意”
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=180) # 180秒超时
        
        response.raise_for_status()  # 如果状态码不是 2xx，则引发异常
        
        response_json = response.json()
        
        # 提取 LLM 的回复内容
        content_str = response_json["choices"][0]["message"]["content"]
        
        # 移除 LLM 可能添加的 markdown 标记 (```json ... ```)
        content_str = re.sub(r"^\s*```json\s*", "", content_str)
        content_str = re.sub(r"\s*```\s*$", "", content_str)

        print("API 调用成功，已收到 JSON 响应。")
        
        # 将 JSON 字符串解析为 Python 字典
        parsed_json = json.loads(content_str)
        return parsed_json
        
    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ API 调用失败 ---")
        print(f"网络或请求错误: {e}")
        if "response" in locals():
            print(f"响应内容: {response.text}")
        return None
    except json.JSONDecodeError as e:
        print(f"\n--- ❌ JSON 解析失败 ---")
        print(f"LLM 返回的不是一个有效的 JSON。错误: {e}")
        print(f"收到的原始文本: {content_str}")
        return None
    except Exception as e:
        print(f"\n--- ❌ 未知错误 ---")
        print(f"在 API 调用中发生错误: {e}")
        return None

# --- 脚本执行入口 ---
if __name__ == "__main__":
    print("正在初始化文件选择器...")
    
    # 初始化 Tkinter
    root = Tk()
    root.withdraw()  # 隐藏主窗口
    
    print("请选择一个我们上一步生成的 _text.txt 文件...")
    
    # 打开文件选择对话框
    txt_file_path = filedialog.askopenfilename(
        title="请选择一个 .txt 文件",
        filetypes=(("Text 文件", "*.txt"), ("所有文件", "*.*"))
    )
    
    root.destroy()  # 关闭 tkinter 实例

    if not txt_file_path:
        print("您没有选择任何文件。程序退出。")
    else:
        print(f"已选择文件: '{txt_file_path}'")
        
        # 定义最终 JSON 的输出路径
        # (存在 .txt 文件旁边)
        base_dir = os.path.dirname(txt_file_path)
        output_json_path = os.path.join(base_dir, "structured_data.json")
        
        print(f"JSON 结果将保存到: {output_json_path}")

        # 1. 读取文本文件
        try:
            with open(txt_file_path, 'r', encoding='utf-8') as f:
                article_text = f.read()
            print(f"成功读取 {len(article_text)} 字符的文本。")
        except Exception as e:
            print(f"错误: 无法读取 '{txt_file_path}'. 详细信息: {e}")
            exit()
            
        # 2. 获取系统指令
        system_prompt = get_llm_system_prompt()
        
        # 3. 调用 LLM API
        structured_data = call_llm_api(system_prompt, article_text)
        
        # 4. 如果成功，保存 JSON
        if structured_data:
            try:
                with open(output_json_path, 'w', encoding='utf-8') as f:
                    # 使用 indent=4 格式化 JSON，使其易于阅读
                    json.dump(structured_data, f, ensure_ascii=False, indent=4)
                
                print("\n--- ✅ 结构化 JSON 生成成功! ---")
                print(f"已将结果保存到 '{output_json_path}'。")
                
            except Exception as e:
                print(f"\n--- ❌ 写入 JSON 文件时出错 ---")
                print(f"错误: 无法写入 '{output_json_path}'. 详细信息: {e}")