# W14 作业 1：多模态接入记录（图像 ×1 + 语音 ×1）

> 日期：2026-12-21 · 环境：Windows 11 / Python 3.14.3
> **平台选择说明**：先按"一把阿里云百炼 key 覆盖图像+语音"申请并填了 `DASHSCOPE_API_KEY`，但这把 key 能过认证、能列模型，
> 所有模型调用都返回 `403 AccessDenied.Unpurchased`（未购买/未开通），连普通文本模型也调不了。
> 所以本周改用**本地开源链路**完成两条接入——效果同样可验证，且不依赖配额。截图与输出见 `multimodal_run_log.txt`。

## 一、接入方式（实际跑的）

| 链路 | 组件 | 模型/工具 | 许可/来源 |
|---|---|---|---|
| 图像理解 | Ollama 本地推理 | `moondream:latest`（1.8B，1.7GB） | 本地开源模型，Ollama 拉取 |
| 中文出题 | DeepSeek API | `deepseek-chat` | 已有 key（文本） |
| 语音合成 | edge-tts（命令行） | `zh-CN-XiaoxiaoNeural` | 微软云端 TTS，**非开源**，记录中已披露 |
| 语音转写① | Vosk 离线 | `vosk-model-small-cn-0.22` | Apache-2.0 + 模型随包 |
| 语音转写②（对照） | faster-whisper（本地） | `tiny`（int8, CPU） | MIT |
| 流利度点评 | DeepSeek API | `deepseek-chat` | 已有 key |

脚本：`week14_多模态/multimodal_local.py`（图像 + 语音全链路）· `multimodal.py`（云端骨架，拿到可用 key 后直接换上）。
素材：图片 `data/pic1.jpg`（自绘：公园 + 两个小学生 + 书包）；音频 `data/student_speech.mp3`（**edge-tts 合成**，非真人）。

## 二、实测输出（原文，未改）

### 图像链路

**moondream 描述（英文）**

```
The image depicts a cartoon scene with two cartoon characters, a boy and a girl, standing in a park.
The boy is holding a blue bag, and the girl is holding a pink bag. They are positioned in front of a tree,
with the boy's bag on the left and the girl's bag on the right. The background features a blue sky with a sun,
and the entire scene is rendered in a cartoon style with a beige color palette.
```

**DeepSeek 据此生成的练习题**

```
题目：公园里的两个小朋友
提示词：仔细看图，图上有谁？他们在哪里？他们手里拿着什么？天空是什么样的？请用一段话写下来……
评分要点：
1. 能准确写出图中的人物（一个男孩和一个女孩）以及地点（公园），并提到树、太阳、蓝天等背景元素。
2. 能写出男孩拿着蓝色的包、女孩拿着粉色的包，人物与物品对应正确，方位（左、右）不混淆。
3. 语句通顺，连贯，标点使用基本正确，字数不少于 30 字。
```

> 我注意到一个**错误**：moondream 说"男孩/女孩**拿着**包"，实际图上书包是放在草地上的。VLM 会脑补动作——它把"人物与物品共存"读成了"拿着"。这句描述传给了 DeepSeek，错题也一起传了下去——**这就是"多模态幻觉会顺着链路放大"的实例**，出题前必须人工看图核对。

### 语音链路

- 原文本：「早上好，小明在找他的书包。他走得太早了，找不到教室。妈妈让我找书包。」
- 音频 9.5 秒，由 edge-tts 合成。
- **Vosk 转写**：`早上 好 小明 在 找 他 的 书包 他 走 得 太早 了 找不到 教室 慢慢 让 我 找 书包`（20 词）
- **faster-whisper tiny 转写**：`早上好 想您再找她的書包她走得太早了 找不到教室媽媽讓我找書包`
- **DeepSeek 点评（节选）**：先认出"慢慢"很可能是"妈妈"听错，再按语速/停顿/重复/准确度点评，给出两条可操作建议（按意群连读；先理逻辑再用连接词）。

**对比结论**：Vosk 对"小明/他/书包"更准，把"妈妈"听成"慢慢"；Whisper tiny 输出了繁体且"小明在找他的"→"想您再找她的"。这印证了讲义说的：**ASR 只负责"声音变文字"，学科判断要靠下一步 LLM + 人工**；z/zh 这种音素差异更不能只看转写。

## 三、学科用途（怎么用）

1. **图像**：老师拍/画一张课文插图 → 助手出「看图写话」题 + 评分要点 → 课上直接投屏；本题可练"时间、地点、人物、事件"四要素。
2. **语音**：学生自录一段 → 转写 → LLM 按流利度框架点评（语速/停顿/重复/准确度）→ 给两条可操作建议。这正是本单元 z/zh 听辨的下一步。

## 四、合规与边界

- **素材来源**：图片是我自己用 Pillow 画的（无真人、无版权问题）；音频是 edge-tts 合成的，**不是真人录音**，记录里已注明；没有使用任何真实学生的照片或录音。
- **第三方上传**：图像描述（英文文本）与转写文本传给了 DeepSeek 做中文生成/点评，**没有上传图片或音频本体**；edge-tts 合成时只发送了中文文本。
- **密钥**：`DASHSCOPE_API_KEY`、`DEEPSEEK_API_KEY` 只在 `D:\.env`，`.env` 不入仓；本文件不含任何 key。
- **方言/口音**：Vosk 中文小模型只覆盖普通话，方言口音要换模型或改云端。

## 五、这次遇到并修掉的问题

| 问题 | 处理 |
|---|---|
| 百炼 key 全部 403 Unpurchased | 换成"本地开源链路"完成；云端版 `multimodal.py` 保留，拿到可用 key 即可切回 |
| `edge-tts` 合成的声音很"平"，停顿均匀 | 只能用作占位素材；真实教学应使用学生自录 |
| 微软 SAPI 没有可用语音包 | 改用 `edge-tts`（需联网） |
| `faster-whisper` 直接读 mp3 报 `metadata_errors` | 先用 `av` 解码成 16k wav，再喂 numpy 数组 |
| Ollama 拉 `moondream` 中途断网 | 重试成功；1.7 GB 约 10 分钟 |

## 六、结论

- 多模态接入的核心不是"选哪个平台"，而是**三段结构**：素材 → 模态模型（图/音）→ 文本模型做学科加工；任何一段都可以换供应商。
- 本周完成：图像 1 次（moondream + DeepSeek 出题）、语音 1 次（edge-tts → Vosk/Whisper → DeepSeek 点评），输出全部留档。
- 待办：百炼 key 开通后，把 `multimodal.py` 跑一遍，把云端输出补进本文件第二节，作为"云端 vs 本地"对照。
