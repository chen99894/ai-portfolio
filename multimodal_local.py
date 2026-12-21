# -*- coding: utf-8 -*-
"""W14 多模态实测：图像（本地 moondream + DeepSeek 出题）+ 语音（edge-tts → vosk/whisper → DeepSeek 点评）。"""
import io
import os
import sys

sys.path.insert(0, r"C:\Users\chenliqi\Documents\deepseek-harness\default-workspace")
sys.path.insert(0, r"D:\week06_双引擎")

import numpy as np
import wave

import asr_local
import vl_local
from llm import LLM

OUT = r"C:\Users\chenliqi\Documents\deepseek-harness\default-workspace\w14_run_log.txt"
buf = io.StringIO()


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s)
    buf.write(s + "\n")


log("=" * 70)
log("W14 多模态实测 2026-12-21")
log("=" * 70)

# 1) 图像：本地 moondream 描述
log("\n【一、图像链路】")
desc = vl_local.describe()
log("模型：本地 Ollama moondream:latest（1.8B，1.7GB）")
log("图片：D:\\data\\pic1.jpg（自绘：公园 + 两个小学生 + 书包）")
log("moondream 描述（英文）:\n" + desc)

# 2) 交给 DeepSeek 写成中文练习题
prompt = (
    "下面是一张图片的客观描述。请基于它出一道国际中文「看图写话」练习题，"
    "并附 3 条评分要点，全部用中文，格式：题目 / 提示词 / 评分要点 1-3。\n\n"
    "图片描述：\n" + desc)
ex = LLM().ask(prompt, prefer="api")
log("\nDeepSeek（deepseek-chat）据此生成：\n" + ex)

# 3) 语音：本地 vosk 转写 + faster-whisper 对照
log("\n【二、语音链路】")
n = asr_local.decode_to_wav(asr_local.SRC, asr_local.WAV)
log("音频：D:\\data\\student_speech.mp3（edge-tts 合成，zh-CN-XiaoxiaoNeural）")
log("原始文本：早上好，小明在找他的书包。他走得太早了，找不到教室。妈妈让我找书包。")

res = asr_local.transcribe(asr_local.WAV, asr_local.VOSK_MODEL)
log("\n① vosk-model-small-cn-0.22 转写：\n" + res.get("text", ""))
log("词数：%d；音频约 %.1f 秒" % (len(res.get("result", [])), n / 16000.0))

# faster-whisper tiny 对照
try:
    from faster_whisper import WhisperModel
    w = wave.open(asr_local.WAV, "rb")
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    m = WhisperModel(
        r"C:\Users\chenliqi\Documents\deepseek-harness\default-workspace\whisper_tiny",
        device="cpu", compute_type="int8")
    segs, info = m.transcribe(audio, language="zh")
    fw_text = "".join(s.text for s in segs).strip()
    log("\n② faster-whisper tiny（int8, CPU）转写：\n" + fw_text)
except Exception as e:
    log("\n② faster-whisper 对照失败：%s %s" % (type(e).__name__, str(e)[:150]))
    fw_text = ""

# 4) 点评：把 vosk 文本交给 DeepSeek
review = LLM().ask(
    "你是一名国际中文教学助教。请按口语流利度框架（语速、停顿、重复、准确度）点评这段口语转写文本，"
    "先指出转写里可能听错的字，再给 2 条可操作的改进建议。\n\n"
    "转写文本：\n" + res.get("text", ""), prefer="api")
log("\n③ DeepSeek 点评：\n" + review)

buf.write("\n")
with open(OUT, "w", encoding="utf-8") as f:
    f.write(buf.getvalue())
print("\n[saved]", OUT)
