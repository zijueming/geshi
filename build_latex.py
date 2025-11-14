import os
import json
import requests
import re
# 移除了 shutil 和 docx2python，因为步骤 1 已被跳过
from tkinter import Tk, filedialog
from jinja2 import Environment, FileSystemLoader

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


def select_file(title, filetypes):
    """
    弹出一个标准的文件选择对话框。
    """
    print(f"等待用户选择: {title}...")
    root = Tk()
    root.withdraw()  # 隐藏主窗口
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=filetypes
    )
    root.destroy()
    return file_path

def call_deepseek(system_prompt, user_prompt):
    """
    通用的 DeepSeek API 调用函数。 (步骤 3 转换表格时需要)
    """
    if "xxxxxxxx" in API_KEY or not API_URL:
        print("\n--- ❌ API 错误 ---")
        print("错误: 你还没有在脚本中配置 API_URL 和 API_KEY。")
        print("请打开脚本，在第 15-18 行填入你自己的 DeepSeek API 信息。")
        return None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.0, # 确保结果的确定性
        "max_tokens": 4096,
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=300)
        response.raise_for_status()
        response_json = response.json()
        
        content = response_json["choices"][0]["message"]["content"]
        
        # 清理 AI 可能返回的 Markdown 标记
        content = re.sub(r"^\s*```json\s*", "", content, flags=re.MULTILINE)
        content = re.sub(r"^\s*```latex\s*", "", content, flags=re.MULTILINE)
        content = re.sub(r"^\s*```\s*", "", content, flags=re.MULTILINE)
        content = re.sub(r"\s*```\s*$", "", content, flags=re.MULTILINE)
        
        return content.strip()
        
    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ API 调用失败 ---")
        print(f"网络或请求错误: {e}")
        if "response" in locals():
            print(f"响应内容: {response.text}")
        return None
    except Exception as e:
        print(f"\n--- ❌ API 解析错误 ---")
        print(f"错误: {e}")
        print(f"收到的原始数据: {response.text}")
        return None

# ---
# 步骤 1 和 步骤 2 的函数定义被保留，但 main 函数不再调用它们
# ---
def step_1_parse_docx(docx_path):
    # (此函数在 v1.1 修改版中不再被调用)
    print("--- 步骤 1 (已跳过) ---")
    pass

def step_2_get_structured_json(raw_text, text_dir, doc_name):
    # (此函数在 v1.1 修改版中不再被调用)
    print("--- 步骤 2 (已跳过) ---")
    pass


# ---
# 步骤 3：填充 LaTeX 模板 (保持不变)
# ---

def get_table_conversion_prompt():
    return """
你是一个 LaTeX 表格转换专家。你的任务是接收一段用 `\t` (制表符) 分隔列、用 `\n` (换行符) 分隔行的纯文本，并将其转换为一个**完整、可编译**的 LaTeX `tabular` 代码块。

【规则】:
1.  **分析列数：** 自动分析文本以确定表格有多少列 (例如 3 列)。
2.  **`tabular` 定义：** 基于列数生成 `\begin{tabular}{...}`。默认对所有列使用 `l` (左对齐)。例如，3 列应为 `\begin{tabular}{|l|l|l|}`。
3.  **内容转换：** * 将每一行的 `\t` 替换为 `&` (LaTeX 列分隔符)。
    * 在每一行的末尾添加 `\\\\ \n` (LaTeX 换行符)。
4.  **水平线：** 在 `\begin{tabular}` 之后和 `\end{tabular}` 之前添加 `\hline`。同时，在表头行之后也添加 `\hline`。
5.  **输出：** 只输出从 `\begin{tabular}` 到 `\end{tabular}` 的完整 LaTeX 代码块，不要包含任何解释或 ```latex 标记。
"""

# Jinja2 自定义过滤器
def filter_get_image_filename(placeholder_text, image_map):
    """
    根据 '[图X]' 占位符，从 image_map 中查找原始文件名。
    """
    try:
        # placeholder_text is "[图1]"
        img_num = int(re.search(r"(\d+)", placeholder_text).group(1)) # img_num = 1
        
        # 我们需要找到 image_map.values() 中 "number" == img_num 的那一项
        for data in image_map.values():
            if data["number"] == img_num:
                return data["filename"] # 返回 "image1.png"
    except:
        pass
    return "IMAGE_NOT_FOUND.png" # 后备

def filter_get_image_number(placeholder_text):
    """
    从 '[图X]' 中提取数字 X。
    """
    try:
        return int(re.search(r"(\d+)", placeholder_text).group(1))
    except:
        return "?"

def step_3_build_latex(data, image_map, template_path, doc_name_dir):
    print(f"\n--- 步骤 3: 正在智能填充 LaTeX 模板 ---")
    
    template_dir = os.path.dirname(template_path)
    template_filename = os.path.basename(template_path)
    
    # 1. 设置 Jinja2 环境
    env = Environment(loader=FileSystemLoader(template_dir))
    
    # 2. 注册自定义过滤器
    env.filters['get_image_filename'] = lambda text: filter_get_image_filename(text, image_map)
    env.filters['get_image_number'] = filter_get_image_number
    
    # 3. (核心) 遍历 body_content，调用 AI 转换表格
    body_content = data.get("body_content", [])
    
    for i, item in enumerate(body_content):
        if item.get("type") == "table_text":
            table_plain_text = item.get("content", "")
            print(f"正在转换第 {i+1} 项 (表格)...")
            
            # 调用 AI 进行转换
            system_prompt = get_table_conversion_prompt()
            table_latex_code = call_deepseek(system_prompt, table_plain_text)
            
import os
import json
import requests
import re
from tkinter import Tk, filedialog
# 注意：这个版本不再需要 Jinja2

# ---
# !!! 关键配置：请确保 LLM API 信息正确 !!!
# ---
API_URL = "https://api.deepseek.com/v1/chat/completions"
API_KEY = "sk-dc32e13abb5e48649bf910cf613d8d63"  # (!!! 在这里填入你自己的 DeepSeek API Key !!!)
MODEL_NAME = "deepseek-chat"
# --- 
# 结束配置
# ---


def select_file(title, filetypes):
    """
    弹出一个标准的文件选择对话框。
    """
    print(f"等待用户选择: {title}...")
    root = Tk()
    root.withdraw()
    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=filetypes
    )
    root.destroy()
    return file_path

def call_deepseek(system_prompt, user_prompt):
    """
    通用的 DeepSeek API 调用函数 (用于转换表格)。
    """
    if "xxxxxxxx" in API_KEY or not API_URL:
        print("\n--- ❌ API 错误 ---")
        print("错误: 你还没有在脚本中配置 API_URL 和 API_KEY。")
        return None

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.0,
        "max_tokens": 4096,
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=300)
        response.raise_for_status()
        response_json = response.json()
        
        content = response_json["choices"][0]["message"]["content"]
        
        # 清理 AI 可能返回的 Markdown 标记
        content = re.sub(r"^\s*```latex\s*", "", content, flags=re.MULTILINE)
        content = re.sub(r"\s*```\s*$", "", content, flags=re.MULTILINE)
        
        return content.strip()
        
    except requests.exceptions.RequestException as e:
        print(f"\n--- ❌ API 调用失败 ---")
        print(f"网络或请求错误: {e}")
        if "response" in locals():
            print(f"响应内容: {response.text}")
        return None
    except Exception as e:
        print(f"\n--- ❌ API 解析错误 ---")
        print(f"错误: {e}")
        return None

def get_table_conversion_prompt():
    """
    获取用于转换表格的 AI 指令 (与原版一致)。
    """
    return """
你是一个 LaTeX 表格转换专家。你的任务是接收一段用 `\t` (制表符) 分隔列、用 `\n` (换行符) 分隔行的纯文本，并将其转换为一个**完整、可编译**的 LaTeX `tabular` 代码块。

【规则】:
1.  **分析列数：** 自动分析文本以确定表格有多少列。
2.  **`tabular` 定义：** 基于列数生成 `\begin{tabular}{...}`。默认对所有列使用 `l` (左对齐)。例如，3 列应为 `\begin{tabular}{|l|l|l|}`。
3.  **内容转换：** * 将每一行的 `\t` 替换为 `&` (LaTeX 列分隔符)。
    * 在每一行的末尾添加 `\\\\ \n` (LaTeX 换行符)。
4.  **水平线：** 在 `\begin{tabular}` 之后和 `\end{tabular}` 之前添加 `\hline`。同时，在表头行之后也添加 `\hline`。
5.  **输出：** 只输出从 `\begin{tabular}` 到 `\end{tabular}` 的完整 LaTeX 代码块，不要包含任何解释或 ```latex 标记。
"""

def rebuild_image_map(image_dir):
    """
    扫描 image 目录，重建 image_map 以便查找文件名。
    """
    image_map = {}
    if not os.path.exists(image_dir):
        print(f"警告：找不到图片目录: {image_dir}")
        return image_map
        
    try:
        image_files = sorted(
            [f for f in os.listdir(image_dir) if re.match(r"image\d+\..+", f)],
            key=lambda f: int(re.search(r"(\d+)", f).group(1))
        )
        
        for i, img_file in enumerate(image_files, 1):
            map_key = img_file 
            image_map[map_key] = {
                "filename": img_file, # e.g., "image1.png"
                "number": i          # e.g., 1
            }
        print(f"成功从 'image' 目录加载 {len(image_map)} 张图片。")
        
    except Exception as e:
        print(f"扫描图片目录 '{image_dir}' 失败: {e}")
        
    return image_map

def get_image_filename_from_map(placeholder_text, image_map):
    """
    根据 '[图X]' 占位符，从 image_map 中查找原始文件名。
    """
    try:
        img_num = int(re.search(r"(\d+)", placeholder_text).group(1))
        for data in image_map.values():
            if data["number"] == img_num:
                return data["filename"] # 返回 "image1.png"
    except:
        pass
    return "IMAGE_NOT_FOUND.png"

def safe_replace(pattern, replacement_string, text_content):
    """
    使用 Regex (re.DOTALL) 安全地替换多行内容。
    只替换第一个匹配项。
    """
    # re.DOTALL 使 '.' 能够匹配换行符
    result = re.sub(
        pattern, 
        replacement_string, 
        text_content, 
        count=1, 
        flags=re.DOTALL
    )
    if result == text_content:
        print(f"--- ⚠️ 警告: 未能匹配到模式 (Pattern): {pattern[:50]}...")
    else:
        print(f"--- ✅ 成功替换: {pattern[:50]}...")
    return result

def main():
    print("--- 自动化论文排版 (精确匹配替换版) ---")
    
    # 1. 检查 API Key
    if "xxxxxxxx" in API_KEY or not API_KEY:
        print("\n--- ❌ 警告：未配置 API Key (转换表格时需要) ---")
        return

    # 2. 选择 JSON 文件
    json_file = select_file(
        title="步骤 1: 请选择 .json 数据文件 (structured_data.json)",
        filetypes=(("JSON data", "*.json"), ("所有文件", "*.*"))
    )
    if not json_file:
        print("操作取消。"); return
        
    # 3. 选择你的 .tex 模板文件
    template_file = select_file(
        title="步骤 2: 请选择你的 .tex 模板 (例如 bare_jrnl_new_sample4.tex)",
        filetypes=(("LaTeX 模板", "*.tex"), ("所有文件", "*.*"))
    )
    if not template_file:
        print("操作取消。"); return

    # 4. 推导路径
    text_dir = os.path.dirname(json_file)
    doc_name_dir = os.path.dirname(text_dir)
    image_dir = os.path.join(doc_name_dir, "image")
    
    print(f"项目目录: {doc_name_dir}")
    print(f"图片目录: {image_dir}")

    # 5. 加载数据
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print("JSON 数据加载成功。")
        
        with open(template_file, 'r', encoding='utf-8') as f:
            tex_content = f.read()
        print(f".tex 模板 '{os.path.basename(template_file)}' 加载成功。")

    except Exception as e:
        print(f"--- ❌ 错误：读取文件失败 ---")
        print(f"详细信息: {e}")
        return

    # 6. 重建 Image Map
    image_map = rebuild_image_map(image_dir)
    if not image_map:
        print("警告：未找到图片，图片占位符可能无法正确替换。")

    # --- 7. 核心替换逻辑 ---
    print("\n--- 正在开始精确替换 ---")

    # 7.1 替换 Title
    title_replace = r"\\title{" + data.get('title', 'NO TITLE') + r"}"
    tex_content = safe_replace(r"\\title\{.*?}", title_replace, tex_content)

    # 7.2 替换 Author
    # 注意：这会替换掉 IEEE 模板中复杂的 \author 结构
    # 简单的做法是把作者名用 ' \and ' 连接起来
    authors = data.get('authors', ['No Author'])
    author_string = r" \and ".join(authors)
    author_replace = r"\\author{" + author_string + r"}"
    tex_content = safe_replace(r"\\author\{.*?}", author_replace, tex_content)

    # 7.3 替换 Abstract
    abstract_replace = (r"\\begin{abstract}\n" + 
                        data.get('abstract', 'NO ABSTRACT') + 
                        r"\n\\end{abstract}")
    tex_content = safe_replace(r"\\begin\{abstract\}.*?\\end\{abstract\}", abstract_replace, tex_content)
    
    # 7.4 替换 Keywords
    keywords = data.get('keywords', [])
    keyword_string = ", ".join(keywords)
    keyword_replace = (r"\\begin{IEEEkeywords}\n" + 
                       keyword_string + 
                       r"\n\\end{IEEEkeywords}")
    tex_content = safe_replace(r"\\begin\{IEEEkeywords\}.*?\\end\{IEEEkeywords\}", keyword_replace, tex_content)

    # 7.5 替换正文 (Body Content)
    print("正在构建正文内容 (包括调用 AI 转换表格)...")
    body_string_builder = []
    
    for i, item in enumerate(data.get("body_content", [])):
        item_type = item.get("type")
        item_content = item.get("content", "")
        
        if item_type == "h1":
            body_string_builder.append(r"\section{" + item_content + r"}")
            
        elif item_type == "h2":
            body_string_builder.append(r"\subsection{" + item_content + r"}")
            
        elif item_type == "h3":
            body_string_builder.append(r"\subsubsection{" + item_content + r"}")
            
        elif item_type == "paragraph":
            body_string_builder.append(item_content)
            
        elif item_type == "image_placeholder":
            filename = get_image_filename_from_map(item_content, image_map)
            img_num = re.search(r"(\d+)", item_content).group(1) or str(i)
            # 使用一个标准的浮动 figure 环境
            img_latex = rf"""
\begin{{figure}}[htbp]
    \centering
    \includegraphics[width=0.8\columnwidth]{{{image_dir.replace(os.sep, '/')}/{filename}}}
    \caption{{[请在这里输入图片标题]}}
    \label{{fig:{img_num}}}
\end{{figure}}
"""
            body_string_builder.append(img_latex)
            
        elif item_type == "table_text":
            print(f"  > 正在调用 AI 转换表格 (第 {i+1} 项)...")
            table_latex_code = call_deepseek(get_table_conversion_prompt(), item_content)
            if not table_latex_code:
                table_latex_code = r"\begin{tabular}{l} \hline 转换失败 \\ \hline \end{tabular}"
                
            table_latex = rf"""
\begin{{table}}[htbp]
    \centering
    \caption{{[请在这里输入表格标题]}}
    \label{{tab:{i}}}
    {table_latex_code}
\end{{table}}
"""
            body_string_builder.append(table_latex)

    # 将所有正文部分连接成一个大字符串
    final_body = "\n\n".join(body_string_builder)
    
    # 替换从 \section{Introduction} 到 \section{Conclusion} 之间的所有内容
    # 我们使用一个 "非贪婪" 匹配 (.*?)，并寻找第一个 \section{Conclusion}
    tex_content = safe_replace(
        r"\\section\{Introduction\}.*?(?=\\section\{Conclusion\})", 
        final_body, 
        tex_content
    )

    # 7.6 替换参考文献
    print("正在构建参考文献...")
    ref_builder = [r"\begin{thebibliography}{99}"] # 假设不超过 99 篇
    
    for i, ref_text in enumerate(data.get("references", [])):
        # \bibitem 里的标签是可选的，这里我们暂时省略
        ref_builder.append(r"\bibitem{ref" + str(i+1) + r"} " + ref_text)
        
    ref_builder.append(r"\end{thebibliography}")
    final_refs = "\n".join(ref_builder)
    
    # 替换模板中的 \begin{thebibliography} ... \end{thebibliography}
    tex_content = safe_replace(r"\\begin\{thebibliography\}.*?\\end\{thebibliography\}", final_refs, tex_content)

    # 8. 保存最终文件
    final_tex_path = os.path.join(doc_name_dir, "final_paper_precise.tex")
    try:
        with open(final_tex_path, 'w', encoding='utf-8') as f:
            f.write(tex_content)
        
        print("\n--- ✅ 精确替换完成! ---")
        print(f"已将结果保存到: {final_tex_path}")
        
    except Exception as e:
        print(f"\n--- ❌ 写入最终 .tex 文件时出错 ---")
        print(f"详细信息: {e}")


if __name__ == "__main__":
    main()