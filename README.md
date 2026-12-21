# 华文小助手 v2.0（Capstone）

《人工智能在学习环境中的应用与实践》期末项目。把一学期的积木装进一个 Streamlit 页面：学科问答（RAG）、作文反馈（三段式 + 情绪标签）、注音辨音（开源组合 jieba × pypinyin）。

## 安装

```powershell
python -m pip install -r requirements.txt
ollama pull qwen2.5:0.5b
ollama pull nomic-embed-text
# 在仓库根目录 .env 里填 DEEPSEEK_API_KEY（问答/反馈用；注音辨音不需要）
```

## 启动

```powershell
streamlit run capstone_v2/app.py
# 浏览器打开 http://localhost:8501
```

三个 tab：

| tab | 能力 | 依赖 |
|---|---|---|
| 学科问答 | 检索知识库（等级标准 + 愚公移山）后作答，带段号出处 | 本地 Ollama 或云端 key |
| 作文反馈 | 三段式（优点/问题/修改建议）+ 情绪标签 + 【需教师复核】 | 同上 |
| 注音辨音 | jieba 分词 + pypinyin 注音 → z/zh 词 → 最小对立对 → 听辨题 | **纯本地，不联网** |

## 已知限制

- 未启动 Ollama 且没有 `.env` 密钥时，问答与反馈两个 tab 会报错；注音辨音 tab 仍可用。
- 本地 `qwen2.5:0.5b` 读数字/表格容易串行（把 76/286 答成 210），演示建议在侧边栏选「云端优先」。
- 注音辨音只认常见词；多音字按 pypinyin 默认读音，特殊词需在 `zizh_chain.py` 的 `USER_WORDS` 里加词。
- `zizh_chain.py` 的 `DEFAULT_VOCAB` 指向 `data/生词表.csv`（课程样例表，仅 13 词），覆盖率类判断请换成完整词表。

## 开源改造补的短板（+5 说明）

上一版的助手 v1.0 只能「文字问答 + 文字反馈」——**缺一个把课文自动变成听辨练习的备课能力**。
`week14_多模态/注音辨音.py`（jieba × pypinyin 组合）补上了这一块：
jieba 负责切词（不切错），pypinyin 负责注音（带声调），本地词表筛出目标等级的 z/zh 词，再自动找最小对立对「早↔找」并出听辨题。
没有它，v2.0 只是一个问答框；有了它，v2.0 才像备课助手。

许可证：jieba MIT、pypinyin MIT；详见 `week14_多模态/开源定稿与加分说明.md`。
