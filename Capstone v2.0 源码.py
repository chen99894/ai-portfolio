# -*- coding: utf-8 -*-
"""华文小助手 Capstone v2.0 —— 国际中文教学助手（Streamlit 单页，六个 tab）

  1) 学科问答（RAG，可对照关闭）
  2) 备课方案（多步规划：planner_agent）
  3) 作文反馈（三段式 + 情绪标签）
  4) 注音辨音（W14 开源组合：jieba × pypinyin，纯本地）
  5) 工具调用（W9：查时间 / 计算 / HSK 等级 / 文本难度）
  6) 多模态（本地「眼睛 / 耳朵」：moondream 看图 + Vosk 听音）

运行：streamlit run capstone_v2/app.py
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.dirname(_HERE))
import weekpath  # noqa: E402

weekpath.load_env()

import streamlit as st  # noqa: E402

st.set_page_config(page_title="华文小助手 v2.0", page_icon="🦜", layout="wide")

from llm import LLM  # noqa: E402
from rag_qa import retrieve, build_prompt  # noqa: E402
import zizh_chain  # noqa: E402

st.title("华文小助手 v2.0")
st.caption("国际中文教学助手 · 问答 / 备课 / 反馈 / 注音 / 工具 / 多模态")


def resolve_path(p):
    """把 `data/xxx` 这类相对路径解析到项目根，避免受启动目录影响。"""
    p = (p or "").strip().strip('"')
    if not p or os.path.isabs(p):
        return p
    norm = p.replace("\\", "/")
    if norm.startswith("data/"):
        return weekpath.data_path(norm[5:])
    return os.path.join(weekpath.ROOT, norm)

with st.sidebar:
    prefer_label = st.radio("引擎", ["云端优先（api）", "本地优先（local）"], index=0)
    prefer_key = "api" if prefer_label.startswith("云端") else "local"
    st.write("---")
    st.caption("注音辨音（tab 4）与多模态（tab 6）走本机，不联网、不花 token。")
    st.caption("模型缺失时请先 `ollama pull moondream`；Vosk 模型见 README。")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["💬 学科问答", "🧭 备课方案", "✍️ 作文反馈", "🔊 注音辨音", "🛠️ 工具调用", "📷 多模态"])

# ── 1) 学科问答 ──────────────────────────────────────
with tab1:
    q = st.text_input("问一个学科问题", "HSK4 要求掌握多少个语法点？", key="q")
    use_rag = st.checkbox("启用知识库（RAG）", value=True, key="use_rag")
    if st.button("回答", key="ask"):
        try:
            with st.spinner("检索 / 生成中..."):
                if use_rag:
                    ctx = retrieve(q)
                    prompt = ("你是国际中文教学助手，面向 HSK3–4 学习者与授课教师。"
                              "回答用中文，先给结论再给要点；涉及数字、等级、规则时必须以资料为依据。\n\n"
                              + build_prompt(q, ctx))
                    ans = LLM().ask(prompt, prefer=prefer_key)
                else:
                    ctx = ""
                    ans = LLM().ask(q, prefer=prefer_key)
            st.markdown(ans)
            if use_rag:
                with st.expander("查看检索到的资料片段"):
                    st.text(ctx[:1500])
            else:
                st.info("对照模式：未检索知识库，答案没有出处——课堂演示可对比是否出现幻觉。")
        except Exception as e:
            st.error("运行失败：%s" % e)
            st.info("常见原因：Ollama 未启动 / 未 pull nomic-embed-text / .env 未配置密钥。")

# ── 2) 备课方案（多步规划）────────────────────────────
with tab2:
    lesson = st.text_input("输入课文名称", "愚公移山", key="lesson")
    auto_confirm = st.checkbox("自动执行（关闭则逐步确认）", value=True, key="auto")
    if st.button("生成备课方案", key="plan"):
        try:
            with st.spinner("规划 4 步并执行..."):
                from planner_agent import planner_agent
                out = planner_agent(lesson, auto_confirm=auto_confirm, prefer=prefer_key)
            st.markdown(out)
        except Exception as e:
            st.error("运行失败：%s" % e)
            st.info("planner_agent 需要 week11 目录；请从仓库根目录运行 streamlit run capstone_v2/app.py")

# ── 3) 作文反馈 ──────────────────────────────────────
with tab3:
    essay = st.text_area(
        "贴一段学生作文（自编或已脱敏）",
        "我昨天去公园玩，天气很好，我和朋友一起玩得很开心，我们吃了很多好吃的东西，下午回家。",
        height=120, key="essay")
    if st.button("生成三段式反馈", key="fb"):
        try:
            with st.spinner("分析中..."):
                prompt = (
                    "你是一名国际中文教学助教，面向 HSK3–4 学习者。\n"
                    "请按「优点 / 问题 / 修改建议」三段输出反馈，每段至少引用一个课文例句；"
                    "涉及评分或等级判定的结论必须标注「需教师复核」；"
                    "第一行输出情绪标签：鼓励 / 讲解 / 纠错（错误 ≤1 用鼓励，2–3 用讲解，≥4 用纠错）。\n\n"
                    "学生作文：\n" + essay)
                ans = LLM().ask(prompt, prefer=prefer_key)
            st.markdown(ans)
        except Exception as e:
            st.error("运行失败：%s" % e)

# ── 4) 注音辨音（jieba × pypinyin）───────────────────
with tab4:
    st.caption("开源组合链路：jieba 分词（含自定义词典）+ pypinyin 注音 → 找 z/zh 最小对立对 → 出听辨题")
    text = st.text_area("输入课文或句子",
                        "早上，小明在找他的书包。他走得太早了，找不到教室。妈妈让我找书包。",
                        height=100, key="pytext")
    level = st.number_input("目标 HSK 等级", 1, 6, 4, key="pylevel")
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
            for i, qq in enumerate(res["练习题"], 1):
                st.markdown("%d. %s　选项：%s / %s" % (i, qq["题目"], qq["选项"][0], qq["选项"][1]))
        else:
            st.write("（无练习题）")

# ── 5) 工具调用 ──────────────────────────────────────
with tab5:
    st.caption("工具调用：模型自行决定调用 get_time / calc / hsk_level / text_difficulty，并显示调用轨迹")
    tq = st.text_input("问一句需要工具的话",
                       "《愚公移山》这段文本大概是什么难度？另外 12 乘 34 是多少？", key="tq")
    if st.button("运行工具调用", key="tool"):
        try:
            with st.spinner("模型思考并调用工具中..."):
                import tool_agent
                tool_agent.TRACE.clear()
                ans = tool_agent.run(tq, max_calls=2)
            st.markdown(ans)
            with st.expander("查看调用轨迹"):
                for step in tool_agent.TRACE:
                    st.write("**轮次 %s**" % step["轮次"])
                    st.code((step.get("模型原始输出") or "").strip())
                    for r in step.get("工具返回", []):
                        st.write("工具 → %s" % r)
        except Exception as e:
            st.error("运行失败：%s" % e)
            st.info("需要 DEEPSEEK_API_KEY（.env）与 week09 目录。")

# ── 6) 多模态（本地）──────────────────────────────────
with tab6:
    import modalities

    st.subheader("👁️ 看图（Ollama moondream，本地）")
    img_path = st.text_input("图片路径", "data/pic1.jpg", key="imgpath")
    img_real = resolve_path(img_path)
    c1, c2 = st.columns([1, 2])
    with c1:
        if os.path.exists(img_real):
            st.image(img_real, caption=os.path.basename(img_real), width=260)
        else:
            st.warning("找不到图片：%s" % img_real)
    with c2:
        if st.button("让助手看图", key="see"):
            try:
                with st.spinner("本地视觉模型描述中..."):
                    desc = modalities.describe_image(img_real)
                st.session_state["img_desc"] = desc
                st.text_area("模型看到的内容（英文）", desc, height=140, key="desc_show")
                if st.button("据此生成「看图写话」练习", key="mkex"):
                    try:
                        ex = LLM().ask(
                            "下面是一张图片的客观描述。请基于它出一道国际中文「看图写话」练习题，"
                            "并附 3 条评分要点，全部用中文。\n\n图片描述：\n" + desc, prefer=prefer_key)
                        st.markdown(ex)
                    except Exception as e:
                        st.error("生成练习失败：%s" % e)
            except Exception as e:
                st.error("看图失败：%s" % e)
                st.info("请确认 Ollama 在运行且已 `ollama pull moondream`。")

    st.divider()
    st.subheader("👂 听音（Vosk 离线中文，本地）")
    audio_path = st.text_input("音频路径", "data/student_speech.mp3", key="audiopath")
    audio_real = resolve_path(audio_path)
    if st.button("转写这段音频", key="hear"):
        try:
            with st.spinner("Vosk 转写中..."):
                txt, nwords, secs = modalities.transcribe_audio(audio_real)
            st.session_state["asr_text"] = txt
            st.text_area("转写文本", txt, height=90, key="asr_show")
            st.caption("词数 %d · 音频约 %.1f 秒" % (nwords, secs))
            if st.button("交给助手点评口语", key="review"):
                try:
                    rv = LLM().ask(
                        "你是一名国际中文教学助教。请按口语流利度框架（语速、停顿、重复、准确度）点评这段转写文本，"
                        "先指出可能听错的字，再给 2 条可操作建议。\n\n转写文本：\n" + txt, prefer=prefer_key)
                    st.markdown(rv)
                except Exception as e:
                    st.error("点评失败：%s" % e)
        except Exception as e:
            st.error("转写失败：%s" % e)
            st.info("需要 `pip install vosk av`，并准备 data/vosk-model-small-cn-0.22（见 README）。")

st.write("---")
st.caption("Capstone v2.0 · 组装现有模块，不是重写；已知限制见 README.md。")
