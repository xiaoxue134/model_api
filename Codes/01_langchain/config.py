"""
=============================================================
公共配置模块 —— DeepSeek 连接管理
=============================================================
所有课程文件都从这里导入 LLM 实例，
修改模型只需改这一个文件。
=============================================================
"""

import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()


def get_llm(temperature: float = 0, model: str = "deepseek-chat") -> ChatOpenAI:
    """
    获取 DeepSeek LLM 实例

    DeepSeek 兼容 OpenAI API 格式，所以直接用 ChatOpenAI 类，
    只需要把 base_url 指向 DeepSeek 的服务器即可。

    ┌────────────────────────────────────────────┐
    │  OpenAI API 格式（行业标准）                  │
    │                                             │
    │  ChatOpenAI ──→ api.openai.com   (OpenAI)   │
    │  ChatOpenAI ──→ api.deepseek.com (DeepSeek) │  ← 我们用这个
    │  ChatOpenAI ──→ 其他兼容服务器               │
    └────────────────────────────────────────────┘
    """
    return ChatOpenAI(
        model=model,
        api_key="sk-776631abd1574b3281b127388cce6e72",
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        temperature=temperature,
    )


def print_header(title: str, emoji: str = "📘"):
    """打印统一格式的课程标题"""
    print(f"\n{'=' * 60}")
    print(f"{emoji} {title}")
    print(f"{'=' * 60}\n")


def print_step(step_num: int, desc: str):
    """打印步骤标题"""
    print(f"\n{'─' * 50}")
    print(f"📌 Step {step_num}：{desc}")
    print(f"{'─' * 50}")
