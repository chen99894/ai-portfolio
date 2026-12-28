# f25210102_陈丽琪_CapstoneV2.0 · 华文小助手（国际中文教学智能助手）

> 407P1122《人工智能在学习环境中的应用与实践》期末考核 · Capstone v2.0
> 主线：**备课 / 出题**（HSK 教学场景）· 整合技术：RAG、工具调用、多步规划、低代码/情绪标签、多模态、开源组合

把一学期每周做的"能跑的东西"组装成一个能演示、能上线、能写进作品集的产品：一个 Streamlit 单页，六个 tab。

## 提交物清单（6 件）

| # | 交付物 | 位置 | 状态 |
|---|---|---|---|
| ① | Capstone v2.0 源码（tag v2.0） | `capstone_v2/` | ✅ 可运行（AppTest 已验证 6 个 tab） |
| ② | README（安装 / 启动 / 已知限制） | 本文件 + `capstone_v2/README.md` | ✅ |
| ③ | 2 分钟演示视频 | 链接：**【待填：录好后贴 B 站/网盘链接】** | ⏳ 录制中 |
| ④ | 项目报告（约 1000 字，五段含 AI 披露） | `项目报告.md` | ✅ |
| ⑤ | 路演材料（3 分钟现场展示） | `路演材料.md`（2 分钟视频分镜 + 3 分钟现场脚本 + 提问预设）+ `路演材料_3分钟.pptx`（6 页） | ✅ |
| ⑥ | 开源贡献记录（C1–C4） | `开源贡献记录.md` | ✅ |

## 安装

```powershell
python -m pip install -r capstone_v2/requirements.txt
python -m pip install vosk av            # 仅 tab 6 的听音需要
ollama pull qwen2.5:0.5b
ollama pull nomic-embed-text
ollama pull moondream
# Vosk 中文小模型：https://alphacephei.com/vosk/models -> vosk-model-small-cn-0.22，解压到 data/
copy .env.example .env                   # 填入 DEEPSEEK_API_KEY（绝不入仓）
```

## 启动

```powershell
streamlit run capstone_v2/app.py         # 打开 http://localhost:8501
# 端口占用：streamlit run capstone_v2/app.py --server.port 8502
```

六个 tab：💬 学科问答（RAG，可关按钮做幻觉对照）· 🧭 备课方案（4 步规划）· ✍️ 作文反馈（三段式+情绪标签）· 🔊 注音辨音（jieba×pypinyin，纯本地）· 🛠️ 工具调用（轨迹可见）· 📷 多模态（moondream 看图 + Vosk 听音，本地）。

## 已知限制

- 没有 Ollama / `.env` 时，问答、备课、反馈、工具四个 tab 报错；注音辨音和多模态仍可用（需本地模型）。
- 本地 `qwen2.5:0.5b` 数字/表格题容易串行；演示建议侧边栏「云端优先」。
- `moondream` 会脑补（把草地上的书包说成"拿着"）；Vosk 把"妈妈"听成"慢慢"。多模态输出必须人工核对。
- 注音辨音只认常见词 + `data/生词表.csv` 的样例词；多音字按 pypinyin 默认读音。
- 实时打断（barge-in）未实测，只写了 M3 取消语义的设计。
- 模型文件大（moondream 1.7GB、Vosk 40MB）不在仓库内；跨机器需重新下载。

## 目录结构

| 目录 | 内容 |
|---|---|
| `capstone_v2/` | **核心入口**：`app.py`（6 tab）、`zizh_chain.py`（注音辨音）、`modalities.py`（本地看图/听音）、`README.md`、`requirements.txt` |
| `week05–week14/` | 学期每周产出（部署、双引擎、RAG、助手 v1.0、工具、MCP、多步规划、低代码、小游戏、多模态） |
| `data/` | 课程公开语料：HSK 等级标准、愚公移山、生词表（不含真实学生数据） |
| `weekpath.py` | 跨周导入与 `.env` 加载 |

## 整合的技术（≥3 项，均有可验证痕迹）

| 技术 | 在哪 | 证据 |
|---|---|---|
| RAG | tab1 / tab2 | 检索 `data/`，答案带 `[文件名 第N段]`；关闭 RAG 可对照幻觉 |
| 多步规划 | tab2 `planner_agent` | 4 步计划（要点/目标/教案/练习） |
| 工具调用 | tab5 `tool_agent` | 4 个工具 + 调用轨迹展开 |
| 低代码 / 情绪标签 | tab3 作文反馈 | 三段式 + 情绪标签 + 【需教师复核】 |
| 多模态 | tab6 `modalities` | moondream 看图 + Vosk 听音（W14） |
| 开源组合 | tab4 `zizh_chain` | jieba 分词 × pypinyin 注音 → z/zh 最小对立对 → 听辨题（MIT × MIT） |

## 伦理与合规

- **密钥**：只在本机 `.env` / 环境变量，`.env` 已 `.gitignore`；仓库不含真实 key。提交前需自己跑 `git status` 与 `git log --all -- .env`。
- **隐私**：未使用真实学生的作文、录音或照片；语料为课程公开材料；图片自绘，音频为 edge-tts 合成（已标注 AI 生成）。
- **注入**：W11 已做「资料边界标记 + 执行提示 + 输出特征过滤」三道防护，实验见 `week11_智能体/注入实验记录.md`。
- **幻觉**：数字/等级类问题必须带出处；W14 记录过 moondream 把书包说成"拿着"并沿链路放大。

## AI 使用披露

课程允许使用 AI 辅助写作代码与文档。本项目由本人描述需求，AI 起草代码与文案草稿，本人逐段读懂、运行验证并修改后定稿；需求范围、技术选型、实测判断与伦理取舍由本人完成，并对结果负责。详见 `项目报告.md` 第五段。
