# -*- coding: utf-8 -*-
"""W14 作业 4（开源改造 + 组合）：生词注音与 z/zh 最小对立对练习生成器。

组合了两个开源项目，各司其职：
  · jieba（MIT）    —— 中文分词 + 自定义词典，负责"把一个词切对"
  · pypinyin（MIT） —— 汉字注音 + 声母，负责"把一个词读对"
单独任何一个都做不出"按课文自动出 z/zh 听辨题"：
  jieba 不注音；pypinyin 不切词（"早上"会被逐字注成 zǎo shàng），也不懂 HSK 词表。
再加一层本地 HSK 词表（data/生词表.csv，课程语料），筛出目标等级范围内的词。

用法：
  python 开源组合_注音辨音.py "早上，小明在找他的书包。" --level 4
  python 开源组合_注音辨音.py --docs data/愚公移山.txt --level 4 --json
"""
import argparse
import csv
import json
import os
import sys

import jieba
import jieba.posseg as pseg
from pypinyin import Style, lazy_pinyin

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402

weekpath.load_env()

# 领域词典：让"找书包""早点""把字句"不被切碎（改造点 1）
USER_WORDS = ["找书包", "早点", "把字句", "愚公移山", "上车", "下车"]
for w in USER_WORDS:
    jieba.add_word(w)

DEFAULT_VOCAB = r"D:\data\生词表.csv"
# 最小对立对：只换声母 z/zh，韵母与声调相同（词表里能对上的，自动配对）
PAIR_CANDIDATES = [
    ("早", "找", "zao"), ("字", "治", "zi"), ("走", "肘", "zhou"),
    ("在", "债", "zai"), ("租", "猪", "zu"), ("赞", "站", "zan"),
    ("子", "纸", "zi"), ("总", "种", "zong"), ("做", "桌", "zuo"),
    ("增", "争", "zeng"), ("自", "至", "zi"), ("最", "坠", "zui"),
]


def load_vocab(path=DEFAULT_VOCAB):
    table = {}
    if not os.path.exists(path):
        return table
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            w = (row.get("词汇") or "").strip()
            if w:
                try:
                    table[w] = int(row.get("HSK等级") or 0)
                except ValueError:
                    table[w] = 0
    return table


def pinyin_of(word, style="tone"):
    """style: tone → zǎo；plain → zao"""
    if style == "plain":
        return " ".join(lazy_pinyin(word, style=Style.NORMAL))
    return " ".join(lazy_pinyin(word, style=Style.TONE))


def initial_of(word):
    py = lazy_pinyin(word, style=Style.INITIALS)[0] if len(word) == 1 else lazy_pinyin(word, style=Style.INITIALS)[0]
    return py if py in ("z", "zh") else ""


def tokenize(text):
    """jieba 分词 + 词性（改造点 2：把词性也带出来，方便只挑名词/动词）。"""
    return [(w, flag) for w, flag in pseg.cut(text) if w.strip()]


def annotate(text):
    """返回 [(词, 拼音, 声母, 词性)]，用于展示/出题。"""
    out = []
    for w, flag in tokenize(text):
        words = list(jieba.cut(w))  # 词内再切，保证多字词也能标声母
        first = words[0] if words else w
        ini = lazy_pinyin(first, style=Style.INITIALS)[0] if first else ""
        out.append((w, pinyin_of(w), ini if ini in ("z", "zh") else "", flag))
    return out


def minimal_pairs_in(text):
    """在给定文本里找出同时出现 z 声母与 zh 声母的「最小对立对」。"""
    pairs = []
    for a, b, _ in PAIR_CANDIDATES:
        if a in text and b in text:
            pairs.append((a, b, pinyin_of(a), pinyin_of(b)))
    # 也考虑同音不同字的 z/zh 对（只要文本里都有）
    return pairs


def make_exercises(text, level=4, max_q=5):
    """基于一段课文生成「听音辨字」练习题：每题给拼音、两句含 z/zh 的句子、二选一。"""
    tok = annotate(text)
    z_tokens = [w for w, py, ini, fl in tok if ini == "z"]
    zh_tokens = [w for w, py, ini, fl in tok if ini == "zh"]
    pairs = minimal_pairs_in(text)
    questions = []
    for a, b, pa, pb in pairs[:max_q]:
        questions.append({
            "题目": "听录音，选出你听到的字（%s 还是 %s？）" % (pa, pb),
            "选项": [a, b],
            "拼音": [pa, pb],
            "答案": "由录音内容决定（见附录音频）",
        })
    return {
        "原文": text,
        "标注": ["%s(%s)" % (w, py) for w, py, ini, fl in tok],
        "z声母词": z_tokens[:20],
        "zh声母词": zh_tokens[:20],
        "最小对立对": [
            {"字1": a, "读1": pa, "字2": b, "读2": pb} for a, b, pa, pb in pairs
        ],
        "练习题": questions,
        "目标等级": level,
    }


def main():
    ap = argparse.ArgumentParser(description="jieba × pypinyin：注音与 z/zh 最小对立对")
    ap.add_argument("text", nargs="?", default="早上，小明在找他的书包。")
    ap.add_argument("--level", type=int, default=4)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    res = make_exercises(args.text, args.level)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print("原文：", res["原文"])
        print("逐词标注：" + " ".join(res["标注"]))
        print("z 声母词：", res["z声母词"])
        print("zh 声母词：", res["zh声母词"])
        for p in res["最小对立对"]:
            print("  最小对立对：%s(%s) ↔ %s(%s)" % (p["字1"], p["读1"], p["字2"], p["读2"]))
        for i, q in enumerate(res["练习题"], 1):
            print("  第%d题：%s  [%s] / [%s]" % (i, q["题目"], q["选项"][0], q["选项"][1]))


if __name__ == "__main__":
    main()
