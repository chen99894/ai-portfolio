# W10 自定义 MCP 服务器：查 HSK 词汇等级
# 依赖：pip install "mcp[cli]"      （mcp 1.x 与 2.x 都能跑，下面做了版本自适应）
# 运行：python hsk_mcp_server.py
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402  数据路径 + 加载 .env

weekpath.load_env()

# mcp 2.x 起 FastMCP 改名为 MCPServer，1.x 的导入路径已移除。
try:
    from mcp.server.fastmcp import FastMCP      # mcp 1.x
except ImportError:
    try:
        from mcp.server import MCPServer as FastMCP   # mcp 2.x
    except ImportError:
        raise SystemExit(
            "未找到 MCP 服务端库。请先安装：pip install \"mcp[cli]\"\n"
            "（若使用 mcp 2.x，本文件会自动改用 MCPServer，无需改代码。）")

VOCAB = weekpath.data_path("生词表.csv")

mcp = FastMCP("hsk-tools")


def _rows():
    with open(VOCAB, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ── 工具 1：查某个词的等级 ───────────────────────────────────
@mcp.tool()
def hsk_level(word: str) -> str:
    """查询某个词属于 HSK 几级。"""
    for row in _rows():
        if row["词汇"].strip() == str(word).strip():
            return "%s -> %s 级" % (word, row["HSK等级"])
    return "未找到 %s" % word


# ── 工具 2：列出某一等级的全部词 ─────────────────────────────
@mcp.tool()
def list_by_level(level: str) -> str:
    """列出某一 HSK 等级的全部词汇。"""
    out = [row["词汇"] for row in _rows() if row["HSK等级"] == str(level).strip()]
    return "、".join(out) if out else "该等级暂无词汇"


# ── 工具 3（作业 2 新增）：统计某一等级的词数 ────────────────
@mcp.tool()
def count_by_level(level: str) -> str:
    """统计某一 HSK 等级共有多少个词。输入等级（如 "4"），返回词数与该级词汇。"""
    words = [row["词汇"] for row in _rows() if row["HSK等级"] == str(level).strip()]
    if not words:
        return "%s 级：0 个词" % str(level).strip()
    return "%s 级：%d 个词（%s）" % (str(level).strip(), len(words), "、".join(words))


if __name__ == "__main__":
    mcp.run()

# 客户端配置示例（以各客户端官方文档为准）：
# {"mcpServers": {"hsk-tools": {"command": "python", "args": ["hsk_mcp_server.py"]}}}
# 教学提醒：MCP = Model Context Protocol（模型上下文协议），
# 与第 5 讲的"量化(Quantization)"不是一回事，不要混用缩写。
