# taffy_agent.py

基于阿里云百炼（兼容 OpenAI 接口）实现的「永雏塔菲」Agent，可让两个塔菲人设 Agent 围绕共享对话历史进行 V 圈对骂。

## 功能概览

- **`SimpleQAAgent` 类**：封装 OpenAI 兼容客户端的问答 Agent，支持：
  - 自定义系统提示词、模型名称、Agent 别名
  - 本地对话历史管理（自动按上限截断）
  - 传入共享历史，实现多 Agent 共享上下文
  - 交互式终端对话（`interactive_chat`）
- **`run_debate` 函数**：创建「大菲」「小菲」两个 Agent，围绕一条开场触发语交替发言，模拟 V 圈对骂联动直播。
- **内置两套系统提示词**：
  - `TAFFY_SYSTEM_PROMPT`：塔菲基础人设（第三人称 RP、厂妹土味气质、粉丝关系等）
  - `TAFFY_ROASTER_PROMPT`：基础人设 + V 圈对骂任务规则（嘲讽攻击、简短有力、全程第三人称）

## 环境要求

- Python 3.8+
- 依赖：`openai`（`pip install openai`）

## 配置

API Key 与端点均已作为常量写在文件顶部，开箱即用：

```python
API_BASE_URL = "https://ws-gwh89bcxtb2yxarp.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "qwen3.6-flash"
API_KEY = "sk-ws-..."  # 已内置
```

> 如需更换 Key 或端点，直接修改文件顶部的 `API_KEY` / `API_BASE_URL` 常量即可，无需设置环境变量。

## 使用方法

### 1. 运行默认对骂演练

```bash
python taffy_agent.py
```

输出示例（节选）：

```
(fight)对面那个只会rsq的唐氏厂妹，敢不敢跟塔菲对骂？

大菲: 塔菲倒要看看，对面那个只会卖rsq的唐氏厂妹有几斤几两...

小菲: 哎哟塔菲笑了，一个连切片都剪不明白的摆烂王也敢来碰瓷塔菲？
...
```

### 2. 在自己的代码中调用

```python
from taffy_agent import SimpleQAAgent, TAFFY_ROASTER_PROMPT, run_debate

# 单个 Agent 对话
agent = SimpleQAAgent(system_prompt=TAFFY_ROASTER_PROMPT, name="塔菲")
print(agent.ask("塔菲今天直播打什么游戏？"))

# 运行双 Agent 对骂演练（可自定义轮数与间隔）
run_debate(rounds=8, interval=1.5)
```

### 3. 交互式终端对话

```python
from taffy_agent import SimpleQAAgent

agent = SimpleQAAgent()
agent.interactive_chat()
```

在 `you:` 提示后输入内容，输入 `quit` 或 `exit` 退出。

## 可调常量

文件顶部的配置常量：

| 常量 | 默认值 | 说明 |
| --- | --- | --- |
| `API_BASE_URL` | 阿里云百炼端点 | OpenAI 兼容 API 地址 |
| `DEFAULT_MODEL` | `qwen3.6-flash` | 默认模型名 |
| `API_KEY` | 内置 Key | 阿里云百炼 API Key（已硬编码） |
| `DEFAULT_TEMPERATURE` | `0.9` | 采样温度 |
| `DEFAULT_MAX_TOKENS` | `300` | 单轮最大生成 token 数 |
| `HISTORY_LIMIT` | `20` | Agent 本地历史保留条数 |
| `SHARED_HISTORY_LIMIT` | `16` | 对骂演练共享历史保留条数 |
| `DEBATE_ROUNDS` | `6` | 对骂轮数 |
| `SPEAK_INTERVAL` | `2` | 每轮发言间隔秒数 |

## 工作原理

对骂演练通过**共享对话历史**串联两个 Agent：

1. 用开场触发语启动，交给当前发言 Agent。
2. Agent 调用 `ask(message, shared_history)`，内部先用 `shared_history` 覆盖本地历史，再追加本轮输入，调用模型生成回复。
3. 回复生成后，把本轮「用户输入 + 模型回复」追加回 `shared_history`，并按 `SHARED_HISTORY_LIMIT` 截断。
4. 切换发言方，把上一轮回复作为下一轮输入，循环 `DEBATE_ROUNDS` 次。

> 两个 Agent 使用相同的 `TAFFY_ROASTER_PROMPT`，因此都会以「塔菲」自居去攻击「对面」，形成自我对骂的直播效果。
