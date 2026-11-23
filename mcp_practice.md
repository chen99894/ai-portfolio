# W10 实验 3：MCP 实践记录（mcp_practice.md）

> 环境：Windows 11 · Python 3.14.3 · **mcp 2.3.0** · 服务端 `week10_MCP/hsk_mcp_server.py` · 客户端 `week10_MCP/demo_client.py`
> 实测时间：2026-11-23 13:1x
> 原始输出留档：`week10_MCP/mcp_run_20261123.txt`

## 一、配置记录

### 1. 装库

```powershell
python -m pip install "mcp[cli]"
python -c "import mcp, importlib.metadata as m; print(m.version('mcp'))"   # → 2.3.0
```

**踩到的坑**：装 mcp 2.x 后，讲义里 `from mcp.server.fastmcp import FastMCP` 直接报
`No module named 'mcp.server.fastmcp'` —— 2.x 已把 FastMCP 改名为 `MCPServer`（`from mcp.server import MCPServer`）。
骨架里的两级 `try` 版本自适应正好接住了这件事：**代码一行没改，服务端照常启动**。

### 2. 客户端配置

我没有用桌面客户端，而是用讲义第五节的**最小 stdio 客户端**（约 20 行），因为它把"发现 → 调用"两步摊开给人看：

```json
{"mcpServers": {"hsk-tools": {"command": "python", "args": ["hsk_mcp_server.py"]}}}
```

（若用支持 MCP 的桌面客户端，把上面这段 JSON 粘进配置即可；`command` 用绝对路径更稳。）

启动顺序：客户端用 `StdioServerParameters` 把服务端当**子进程**拉起（所以不需要手动先开一个终端），
`stdio_client(params)` 建立管道 → `ClientSession` 握手 → `initialize()`。

## 二、调用证据

### 工具列表（第一步：发现）

```text
工具列表： ['hsk_level', 'list_by_level', 'count_by_level']
  - hsk_level：查询某个词属于 HSK 几级。
  - list_by_level：列出某一 HSK 等级的全部词汇。
  - count_by_level：统计某一 HSK 等级共有多少个词。输入等级（如 "4"），返回词数与该级词汇。
```

三个工具的描述全部来自函数的 **docstring**——这就是"装饰器 + 类型注解 + docstring 三件缺一不可"的直接证据：
少写 docstring，客户端列出来的就会是空描述。

### 调用（第二步：执行）

```text
调用 hsk_level{'word': '把'} → 把 -> 3 级
调用 list_by_level{'level': '3'} → 把、决定
调用 count_by_level{'level': '4'} → 4 级：4 个词（把字句、商量、感动、坚持）
```

`hsk_level("把")` 返回「把 -> 3 级」，与 `data/生词表.csv` 一致；`count_by_level("4")` 是本周新加的第 3 个工具（作业 2）。

### 边界（服务端决定能力，不是模型"懂不懂"）

```text
hsk_level('愚公')   → 未找到 愚公
list_by_level('1')  → 该等级暂无词汇
```

问工具能力之外的东西，服务端只能回"未找到"。**工具的能力边界由服务端定义**，模型再强也变不出数据。

## 三、三者辨析（照讲义第三节口径）

**Function Calling（模型侧）**：模型在生成时"点名"要调哪个工具、参数是什么，它**不执行**，执行在程序里。
→ 本课程对应 W9 `tool_agent.py` 的 `TOOLS` 字典与 `run()`。

**MCP（工具侧）**：工具怎么被**统一发现和调用**的协议——名字、参数表、说明、调用结果的格式都由协议规定，谁来写工具、谁来用工具都不用互相适配。
→ 本课程对应 W10 `hsk_mcp_server.py` 与客户端配置。

**普通 API 调用（程序侧）**：代码里写死 `requests.get(...)`，**人**决定调什么、什么时候调，没有模型决策参与。
→ 本课程对应 W4 `week4_api_bot.py` 调 DeepSeek。

| | Function Calling | MCP | 普通 API 调用 |
|---|---|---|---|
| 在哪一侧 | 模型侧 | 工具侧 | 程序侧 |
| 解决什么 | 模型怎么点名要调哪个工具 | 工具怎么被统一发现和调用 | 代码怎么直接请求一个服务 |
| 谁定接口 | 模型与应用之间的调用格式 | 工具提供方与使用方之间的协议 | 服务提供方的 API 文档 |
| 一句话 | 模型说"我要查等级" | 查等级的工具长什么样、在哪 | 代码直接问服务要答案 |

> 别混：**MCP 是 Model Context Protocol**，和第 5 讲的 **Quantization（量化）**撞脸但毫无关系——一个管"工具怎么被调用"，一个管"模型怎么塞进内存"。
