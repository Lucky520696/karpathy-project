import os
import json
import requests
import sys
import re

# ===================== 配置区（已修正）=====================
LLM_API_URL = "https://api.deepseek.com/chat/completions"  # 修正：加上了/completions后缀
LLM_API_KEY = "sk-10b0a3651c0f443587a0000ca71fbfdf"
LLM_MODEL = "deepseek-chat"  # 修正：使用正确的模型名称
LLM_MAX_TOKENS = 8192

INPUT_DIR = "./input"
WIKI_DIR = "./wiki"
EXPORT_DIR = "./output"
# ====================================================

# 创建目录
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(WIKI_DIR, exist_ok=True)
os.makedirs(EXPORT_DIR, exist_ok=True)

def llm(prompt):
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json; charset=utf-8"
    }
    data = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
        "max_tokens": LLM_MAX_TOKENS
    }
    try:
        resp = requests.post(LLM_API_URL, headers=headers, json=data)
        resp.encoding = 'utf-8'
        # 增加调试信息，方便排查
        print("API 响应状态码：", resp.status_code)
        if resp.status_code != 200:
            print("API 响应内容：", resp.text)
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        return f"LLM调用失败：{str(e)}"

def compile_content(raw_text):
    prompt = f"""
你是Karpathy风格知识库编译器。
将以下内容编译为高质量、高密度、结构化的Markdown Wiki：

规则：
1. 只输出Markdown，不要多余文字
2. 自动识别实体，添加[[双向链接]]
3. 标题层级清晰
4. 信息无丢失、无废话
5. 适合长上下文LLM全局阅读

原始内容：
{raw_text}
"""
    return llm(prompt)

def build_wiki():
    print("\n=== 开始编译知识库 ===")
    files = [f for f in os.listdir(INPUT_DIR) if f.endswith((".txt", ".md"))]
    
    if not files:
        print("input 文件夹为空，已自动创建示例文档")
        with open(os.path.join(INPUT_DIR, "示例知识库.txt"), "w", encoding="utf-8") as f:
            f.write("Karpathy方案是一种不需要向量库、不需要RAG的长上下文个人知识库方案。")
    
    for fname in files:
        path = os.path.join(INPUT_DIR, fname)
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        
        print(f"正在编译：{fname}")
        wiki_md = compile_content(raw)
        
        out_name = os.path.splitext(fname)[0] + ".md"
        out_path = os.path.join(WIKI_DIR, out_name)
        
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(wiki_md)
    print("知识库编译完成")

def query():
    print("\n=== 长上下文问答 ===")
    question = input("请输入你的问题：")
    
    all_wiki = ""
    for fname in os.listdir(WIKI_DIR):
        if fname.endswith(".md"):
            with open(os.path.join(WIKI_DIR, fname), "r", encoding="utf-8") as f:
                all_wiki += f.read() + "\n\n"
    
    prompt = f"以下是完整知识库：\n{all_wiki}\n请根据以上内容回答：{question}"
    answer = llm(prompt)
    print("\n回答：\n", answer)
    return question, answer

def lint_wiki():
    print("\n=== 开始健康检查 ===")
    links = set()
    files_content = {}
    
    for fname in os.listdir(WIKI_DIR):
        if fname.endswith(".md"):
            with open(os.path.join(WIKI_DIR, fname), "r", encoding="utf-8") as f:
                content = f.read()
                files_content[fname] = content
                found = re.findall(r'\[\[(.*?)\]\]', content)
                for item in found:
                    links.add(item.strip())
    
    dead_links = []
    for link in links:
        target = link + ".md"
        if target not in files_content:
            dead_links.append(link)
    
    if dead_links:
        print(f"发现死链：{dead_links}")
    else:
        print("无死链，知识库健康")

def export_result(question, answer):
    with open(os.path.join(EXPORT_DIR, "回答结果.md"), "w", encoding="utf-8") as f:
        f.write(f"# 问答结果\n\n问题：{question}\n\n回答：\n{answer}")
    print(f"\n结果已导出到 {EXPORT_DIR}/ 文件夹")

# ===================== 主程序入口 =====================
if __name__ == "__main__":
    print("===== Karpathy 长上下文知识库 =====")
    build_wiki()
    lint_wiki()
    question, answer = query()
    export_result(question, answer)
    print("\n全部流程执行完成")
