# -*- coding: utf-8 -*-
"""华文小助手 Capstone v2.0（Streamlit 单页）：
  1) 学科问答（W6 双引擎 + W7 知识库）
  2) 作文反馈（三段式 + 情绪标签，W12）
  3) 注音辨音（W14 开源组合：jieba + pypinyin）
运行：streamlit run app.py
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))
import weekpath  # noqa: E402

weekpath.load_env()

import streamlit as st  # noqa: E402

st.set_page_config(page_title="华文小助手 v2.0", page_icon="🦜", layout="centered")

from llm import LLM  # noqa: E402
from rag_qa import retrieve, build_prompt  # noqa: E402
import zizh_chain  # noqa: E402

st.title("华文小助手 v2.0")
st.caption("国际中文教学助手 · 问答 / 反馈 / 注音辨音")

with st.sidebar:
    prefer = st.radio("引擎", ["云端优先（api）", "本地优先（local）"],
                      index=0)
    prefer_key = "api" if prefer.startswith("云端") else "local"
    st.write("---")
    st.caption("注音辨音走本机开源组合（jieba + pypinyin），不联网、不调用模型。")

tab1, tab2, tab3 = st.tabs(["💬 学科问答", "✍️ 作文反馈", "🔊 注音辨音"])

# ── 1) 学科问答 ──────────────────────────────────────
with tab1:
    q = st.text_input("问一个学科问题", "HSK4 要求掌握多少个语法点？")
    if st.button("回答", key="ask"):
        try:
            with st.spinner("检索知识库并生成..."):
                ctx = retrieve(q)
                prompt = ("你是国际中文教学助手，面向 HSK3–4 学习者与授课教师。"
                          "回答用中文，先给结论再给要点；涉及数字、等级、规则时必须以资料为依据。\n\n"
                          + build_prompt(q, ctx))
                ans = LLM().ask(prompt, prefer=prefer_key)
            st.markdown(ans)
            with st.expander("查看检索到的资料片段"):
                st.text(ctx[:1500])
        except Exception as e:
            st.error("运行失败：%s" % e)
            st.info("常见原因：Ollama 未启动 / 未 pull nomic-embed-text / .env 无密钥。")

# ── 2) 作文反馈 ──────────────────────────────────────
with tab2:
    essay = st.text_area("贴一段学生作文（自编或已脱敏）",
                         "我昨天去公园玩，天气很好，我和朋友一起玩得很开心，我们吃了很多好吃的东西，下午回家。",
                         height=120)
    if st.button("生成三段式反馈", key="fb"):
        try:
            with st.spinner("分析中..."):
                prompt = (
                    "你是一名国际中文教学助教，面向 HSK3–4 学习者。\n"
                    "请按「优点 / 问题 / 修改建议」三段输出反馈，每段至少引用一个课文例句；"
                    "涉及评分或等级判定的结论必须标注「需教师复核」；"
                    "第一行输出情绪标签：鼓励 / 讲解 / 纠错（按错误数量判断：≤1 鼓励，2–3 讲解，≥4 纠错）。\n\n"
                    "学生作文：\n" + essay)
                ans = LLM().ask(prompt, prefer=prefer_key)
            st.markdown(ans)
        except Exception as e:
            st.error("运行失败：%s" % e)

# ── 3) 注音辨音（jieba × pypinyin）───────────────────
with tab3:
    st.caption("开源组合链路：jieba 分词（含自定义词典）+ pypinyin 注音 → 找 z/zh 最小对立对 → 出听辨题")
    text = st.text_area("输入课文或句子",
                        "早上，小明在找他的书包。他走得太早了，找不到教室。妈妈让我找书包。",
                        height=100)
    level = st.number_input("目标 HSK 等级", 1, 6, 4)
    if st.button("生成注音与练习", key="py"):
        res = zizh_chain.make_exercises(text, level=int(level))
        st.subheader("逐词注音")
        st.write(" ".join(res["标注"]))
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("z 声母词")
            st.write("、".join(res["z声母词"]) or "（无）")
        with c2:
            st.subheader("zh 声母词")
            st.write("、".join(res["zh声母词"]) or "（无）")
        st.subheader("最小对立对")
        if res["最小对立对"]:
            for p in res["最小对立对"]:
                st.markdown("- **%s**（%s） ↔ **%s**（%s）" % (p["字1"], p["读1"], p["字2"], p["读2"]))
        else:
            st.write("这段文本里没有同时出现 z / zh 的同韵母对，换一段试试。")
        st.subheader("听辨练习")
        if res["练习题"]:
            for i, q in enumerate(res["练习题"], 1):
                st.markdown("%d. %s　选项：%s / %s" % (i, q["题目"], q["选项"][0], q["选项"][1]))
        else:
            st.write("（无练习题）")

st.write("---")
st.caption("Capstone v2.0 · 组装现有模块，不重写轮子；详见 README.md「已知限制」。")
