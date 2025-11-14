import os
from docx2python import docx2python  # <-- 导入新的库
from tkinter import Tk, filedialog
import re # 导入正则表达式用于排序

def extract_content_with_images(doc_path, img_dir):
    """
    使用 docx2python 提取文本和图片（支持浮动图片）。
    图片会自动保存到 img_dir。
    文本会包含图片的占位符。
    """
    try:
        # docx2python 会一次性完成所有工作
        # 1. 提取文本
        # 2. 提取图片并保存到 img_dir
        # 3. 返回一个包含文本和元数据的结果对象
        result = docx2python(doc_path, img_dir)
        
        # result.text 包含了所有文本，并用 '----media/imageX.png----' 这样的占位符标记了图片位置
        final_text = result.text
        
        # 我们可以稍微清理一下占位符，让它更像我们之前的 [图X]
        img_counter = 1
        cleaned_text = final_text
        
        # (v3 修复)
        # 改进：创建一个函数来从 "image1.png", "image10.png" 中提取数字，确保正确排序
        def sort_key(img_name):
            try:
                # 使用正则表达式提取文件名中的第一个数字
                match = re.search(r'(\d+)', img_name)
                if match:
                    return int(match.group(1))
            except ValueError:
                pass
            return 0 # 如果提取失败，返回0

        # 按数字顺序对图片文件进行排序
        image_files = sorted(os.listdir(img_dir), key=sort_key)

        for img_name in image_files:
            placeholder = f"----media/{img_name}----"
            
            # 获取扩展名，准备重命名
            ext = os.path.splitext(img_name)[1]
            new_img_name = f"image{img_counter}{ext}"
            
            try:
                # 将 docx2python 默认的 (如 image1.png) 重命名为我们统一的 (image1.png)
                # 这一步确保了 image10.png 会被正确重命名为 image2.png (如果它是第二张图)
                os.rename(os.path.join(img_dir, img_name), os.path.join(img_dir, new_img_name))
            except FileExistsError:
                # 如果文件已存在（例如 image1.png -> image1.png），跳过
                pass 
            
            # *在*重命名后，我们用 *原始* 占位符进行替换
            cleaned_text = cleaned_text.replace(placeholder, f" [图{img_counter}] ", 1)

            img_counter += 1
            
        return cleaned_text, (img_counter - 1)

    except Exception as e:
        print(f"错误: 解析文件 '{doc_path}' 时出错。")
        print(f"详细信息: {e}")
        return None

# --- 脚本执行入口 ---
if __name__ == "__main__":
    print("正在初始化文件选择器...")
    
    # 初始化 Tkinter
    root = Tk()
    root.withdraw()  # 隐藏主窗口
    
    print("请在弹出的窗口中选择一个 .docx 文件...")
    
    # 打开文件选择对话框
    file_path = filedialog.askopenfilename(
        title="请选择一个 Word 文档",
        filetypes=(("Word 文档", "*.docx"), ("所有文件", "*.*"))
    )
    
    root.destroy()  # 关闭 tkinter 实例

    if not file_path:
        print("您没有选择任何文件。程序退出。")
    else:
        print(f"已选择文件: '{file_path}'")
        
        # --- 
        # (v3 更改)
        # 更改了输出逻辑：
        # 现在将创建一个以文档名命名的主文件夹，
        # 并在其中包含 'image' 和 'text' 子文件夹。
        # ---
        base_dir = os.path.dirname(file_path)
        file_name_without_ext = os.path.splitext(os.path.basename(file_path))[0]
        
        # 1. 创建主输出文件夹 (例如 E:/geshi/test_mmj)
        main_output_folder = os.path.join(base_dir, file_name_without_ext)
        
        # 2. 定义 'image' 和 'text' 文件夹的路径
        output_img_dir = os.path.join(main_output_folder, "image")
        output_txt_dir = os.path.join(main_output_folder, "text")
        
        # 3. 定义最终 .txt 文件的完整路径 (例如 E:/geshi/test_mmj/text/test_mmj_text.txt)
        output_txt_file = os.path.join(output_txt_dir, f"{file_name_without_ext}_text.txt")
        
        print(f"正在开始解析 (使用 docx2python)...")
        print(f"主输出文件夹: {main_output_folder}")
        print(f"图片将保存到: {output_img_dir}")
        print(f"文本将保存到: {output_txt_file}")
        
        # 确保 *所有* 目录都存在
        os.makedirs(output_img_dir, exist_ok=True) # docx2python 需要这个
        os.makedirs(output_txt_dir, exist_ok=True) # 我们需要这个来保存 .txt

        # 调用主函数
        extracted_data = extract_content_with_images(file_path, output_img_dir)
        
        if extracted_data:
            final_text, img_count = extracted_data
            
            # --- 将结果写入文件 ---
            try:
                with open(output_txt_file, "w", encoding="utf-8") as f:
                    f.write(final_text)
                
                print("\n--- ✅ 提取完成! ---")
                print(f"总共提取 {img_count} 张图片到 '{output_img_dir}' 目录。")
                print(f"提取的文本（带占位符）已保存到 '{output_txt_file}'。")
                
            except Exception as e:
                print(f"\n--- ❌ 写入文件时出错 ---")
                print(f"错误: 无法写入 '{output_txt_file}'. 详细信息: {e}")
                print("\n提取的文本内容如下：")
                print("="*20)
                print(final_text)