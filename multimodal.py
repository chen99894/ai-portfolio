# W14 多模态接入（一把阿里云百炼 Key 覆盖图像 + 语音）
# 依赖：pip install openai python-dotenv requests
# 配置：D:\.env 第 3 行 DASHSCOPE_API_KEY=sk-xxxx（阿里云百炼；不要用 your_ 占位符）
# 可选环境变量：VISION_MODEL（默认 qwen-vl-plus）、ASR_MODEL（默认 qwen3-asr-flash）
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402  数据路径 + 加载 .env

weekpath.load_env()

import openai  # noqa: E402
import requests  # noqa: E402

# DashScope 的 OpenAI 兼容口（图像 + 兼容语音转写）与原生口（兜底）
COMPAT_BASE = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
NATIVE_BASE = os.getenv("DASHSCOPE_API_BASE", "https://dashscope.aliyuncs.com/api/v1")
VISION_MODEL = os.getenv("VISION_MODEL", "qwen-vl-plus")
ASR_MODEL = os.getenv("ASR_MODEL", "qwen3-asr-flash")          # 兼容口尝试用
ASR_NATIVE_MODEL = os.getenv("ASR_NATIVE_MODEL", "qwen-audio-asr")  # 原生口兜底用

_vl = None


def get_key():
    key = (os.getenv("DASHSCOPE_API_KEY") or "").strip()
    if not key or key.startswith("your_"):
        raise RuntimeError(
            "未配置 DASHSCOPE_API_KEY：请到阿里云百炼申请 API-KEY，填进 D:\\.env 第 3 行"
            "（形如 DASHSCOPE_API_KEY=sk-...），保存后重跑。图像与语音共用这一把 key。")
    return key


def vl_client():
    """按需创建：缺密钥时只在调用时报错，import 不崩。"""
    global _vl
    if _vl is None:
        _vl = openai.OpenAI(base_url=COMPAT_BASE, api_key=get_key())
    return _vl


# ── 1) 图像理解：看图出题（图文一步到位）───────────────────────
def image_to_exercise(image_path, model=None):
    """看图生成「看图写话」练习题 + 3 条评分要点。"""
    with open(image_path, "rb") as f:
        img = base64.b64encode(f.read()).decode()
    r = vl_client().chat.completions.create(
        model=model or VISION_MODEL,
        messages=[{"role": "user", "content": [
            {"type": "text",
             "text": "基于这张图出一道国际中文「看图写话」练习题，并附 3 条评分要点。"},
            {"type": "image_url",
             "image_url": {"url": "data:image/jpeg;base64,%s" % img}},
        ]}],
    )
    return r.choices[0].message.content


# ── 2) 语音转写：先走 OpenAI 兼容口，失败再走 DashScope 原生口 ──
def _extract_native_text(data):
    """原生口返回结构可能不同，这里尽量兼容几种写法。"""
    if isinstance(data.get("sentence"), dict) and data["sentence"].get("text"):
        return data["sentence"]["text"]
    out = data.get("output") or {}
    if isinstance(out, dict):
        if out.get("text"):
            return out["text"]
        choices = out.get("choices") or []
        if choices:
            msg = choices[0].get("message") or {}
            content = msg.get("content")
            if isinstance(content, str):
                return content
            if isinstance(content, list):
                return "".join(c.get("text", "") for c in content if isinstance(c, dict))
    return ""


def speech_to_text(audio_path):
    """音频 → 文本。先试 OpenAI 兼容转写（qwen3-asr-flash），不行用 DashScope 原生口。"""
    ext = (os.path.splitext(audio_path)[1].lower().lstrip(".")) or "mp3"
    first_err = None

    # 路线 1：OpenAI 兼容口（百炼对 qwen-asr 系提供兼容转写时可用）
    try:
        with open(audio_path, "rb") as f:
            r = vl_client().audio.transcriptions.create(model=ASR_MODEL, file=f)
        text = getattr(r, "text", None) or (r.get("text") if isinstance(r, dict) else None)
        if text:
            return text
    except Exception as e:
        first_err = e

    # 路线 2：DashScope 原生 multimodal-generation（input_audio 走 base64 data URI）
    with open(audio_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        "model": ASR_NATIVE_MODEL,
        "input": {"messages": [{"role": "user", "content": [
            {"type": "input_audio",
             "input_audio": {"data": "data:audio/%s;base64,%s" % (ext, b64)}}]}]},
        "parameters": {"format": ext, "sample_rate": 16000},
    }
    resp = requests.post(
        NATIVE_BASE + "/services/aigc/multimodal-generation/generation",
        headers={"Authorization": "Bearer " + get_key(), "Content-Type": "application/json"},
        json=body, timeout=180)
    if resp.status_code != 200:
        raise RuntimeError(
            "ASR 两条路线都失败：兼容口 %s；原生口 HTTP %s %s"
            % (first_err, resp.status_code, resp.text[:200]))
    text = _extract_native_text(resp.json())
    if not text:
        raise RuntimeError("原生口返回里没解析到文本：%s" % json.dumps(resp.json(), ensure_ascii=False)[:300])
    return text


if __name__ == "__main__":
    pic = weekpath.data_path("pic1.jpg")
    audio = weekpath.data_path("student_speech.mp3")

    if os.path.exists(pic):
        print("【看图写话】\n", image_to_exercise(pic))
    else:
        print("跳过图像：未找到 data/pic1.jpg（自行放入一张教学图片即可）")

    if os.path.exists(audio):
        text = speech_to_text(audio)
        print("【转写文本】\n", text)
        from llm import LLM
        print("【口语点评】\n", LLM().ask(
            "请按口语流利度框架点评这段转写文本：\n" + text, prefer="api"))
    else:
        print("跳过语音：未找到 data/student_speech.mp3")

# 隐私纪律：真实学生作文/录音/照片必须脱敏并取得授权；data/private/ 已在 .gitignore 中排除。
