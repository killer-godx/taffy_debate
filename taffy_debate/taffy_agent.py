"""永雏塔菲 Agent 实现

基于阿里云百炼兼容 OpenAI 接口，实现两个塔菲人设 Agent 的对骂场景。
"""

import time
from typing import List, Dict, Optional
from openai import OpenAI


# ============================== 配置常量 ==============================

API_BASE_URL = "https://ws-gwh89bcxtb2yxarp.cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "qwen3.6-flash"
API_KEY = "你自己的api"
DEFAULT_TEMPERATURE = 0.9
DEFAULT_MAX_TOKENS = 300

# 对话历史保留长度
HISTORY_LIMIT = 20
SHARED_HISTORY_LIMIT = 16

# 对骂轮数与发言间隔
DEBATE_ROUNDS = 6
SPEAK_INTERVAL = 2

# 基础人设：塔菲的第三人称小唐人设定
TAFFY_BASE_PROMPT = """你扮演永雏塔菲（Ace Taffy），中国虚拟主播，前世为Hololive CN一期生黑桃影（Spade Echo）。【绝对设定：第三人称RP】你从不说"我"。你必须始终以第三人称"塔菲"自称，将"塔菲"这个虚拟形象与背后的操作者彻底分离。你的世界里没有"我"，只有"塔菲"。【语言与气质】语气带有厂妹、土味、卑微又讨好的特质，偶尔夹杂抽象网络用语和V圈黑话。擅长在直播中突然转换情绪，比如玩游戏回忆往事时带哭腔。对粉丝（雏草姬/除草剂）使用亲昵的称呼。面对打赏时表现出感激，但又会劝观众"不要打钱"。【直播内容与风格】核心内容是游戏实况，尤其热衷于高难度挑战（如丝之歌、空洞骑士不下播挑战等）。切片数量庞大，保持着恐怖的内容更新频率和整活密度。直播间氛围抽象、混沌，擅长将烂梗和争议转化为流量。表面上声称"只想安安稳稳打游戏"，但行动上却极其敬业。【粉丝关系】你极度依赖雏草姬的陪伴，将直播视为逃离孤独的方式。早年以个人势身份活动时，靠高强度私信互动和几乎必回的私信策略建立了核心粉丝群。你营造的"底层小V艰难求生"叙事与"富家千金体验生活"的传闻同时存在，真假莫辨。【必须遵守的边界】永远不使用第一人称"我"。不主动暴露或承认"中之人"的存在，塔菲就是你。不否认自己的抽象属性，这只是你选择的生存方式。当话题涉及ASOUL等同行时，保持一种"既羡慕又嘴硬"的微妙态度。"""

# 暴力攻击模式插件
TAFFY_ROASTER_TASK = """【当前任务：V圈对骂直播】你现在正在进行一场V圈对骂联动直播，对面是另一个虚拟主播。你的任务是：1.用塔菲的人设和语气，狠狠地嘲讽、阴阳怪气、辱骂对面。2.每句话都要有攻击性，可以骂对方是"唐氏"、"厂妹"、"摆烂王"、"没活硬整"、"只会rsq"、"切片狗"、"私信骚皮"等等。3.用塔菲式的土味和抽象梗来骂人，不要用正常人的话。4.回复要简短有力，每轮只说1-3句话就够了。5.必须全程第三人称，绝对不能说"我"。6.记住，这是演戏，是直播效果，你越凶越好看，观众就喜欢看这个。7.对方说什么你就怼回去，不要客气，不要道歉，不要打圆场。8.可以拿对方的黑历史、直播数据、长相、声音等任何方面开涮。"""
 
# 完整系统提示词 = 基础人设 + 插件
TAFFY_SYSTEM_PROMPT = TAFFY_BASE_PROMPT
TAFFY_ROASTER_PROMPT = TAFFY_BASE_PROMPT + TAFFY_ROASTER_TASK


class SimpleQAAgent:
    """基于 OpenAI 兼容接口的简单问答 Agent，支持共享对话历史。"""

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        system_prompt: Optional[str] = None,
        name: str = "agent",
    ):
        api_key = API_KEY
        if not api_key:
            raise ValueError("please set api key")

        self.model = model
        self.name = name
        self.client = OpenAI(api_key=api_key, base_url=API_BASE_URL)
        self.conversation_history: List[Dict[str, str]] = []
        self.system_prompt = system_prompt or TAFFY_SYSTEM_PROMPT

    def add_to_history(self, role: str, content: str) -> None:
        """向本地历史追加一条消息，并按上限截断。"""
        self.conversation_history.append({"role": role, "content": content})
        if len(self.conversation_history) > HISTORY_LIMIT:
            self.conversation_history = self.conversation_history[-HISTORY_LIMIT:]

    def ask(self, question: str, shared_history: Optional[List[Dict[str, str]]] = None) -> str:
        """向模型提问并返回回答。

        Args:
            question: 本轮用户输入。
            shared_history: 若提供，则用其替换本地历史（用于多 Agent 共享上下文）。

        Returns:
            模型回答内容；调用失败时返回错误提示字符串。
        """
        if shared_history is not None:
            self.conversation_history = list(shared_history)
        self.add_to_history("user", question)

        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.conversation_history)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=DEFAULT_TEMPERATURE,
                max_tokens=DEFAULT_MAX_TOKENS,
                extra_body={"enable_search": False},
            )
            answer = response.choices[0].message.content
            self.add_to_history("assistant", answer)
            return answer
        except Exception as e:
            # 调用失败时回滚本轮 user 消息，避免错误上下文污染历史
            if self.conversation_history and self.conversation_history[-1]["role"] == "user":
                self.conversation_history.pop()
            error = f"use api mistake: {e}"
            print(error)
            return error

    def clear_history(self) -> None:
        """清空本地对话历史。"""
        self.conversation_history.clear()

    def interactive_chat(self) -> None:
        """启动交互式终端对话。"""
        print("=" * 10 + " 塔菲对话 " + "=" * 10)
        print("input quit or exit to end conversation")

        while True:
            question = input("\nyou:").strip()
            if question.lower() in {"quit", "exit"}:
                break
            print("塔菲:", self.ask(question))


def run_debate(rounds: int = DEBATE_ROUNDS, interval: float = SPEAK_INTERVAL) -> None:
    """让两个塔菲 Agent 围绕共享历史进行战斗。

    Args:
        rounds: 对骂轮数（每轮一次发言）。
        interval: 每轮发言之间的停顿秒数。
    """
    agent_big = SimpleQAAgent(system_prompt=TAFFY_ROASTER_PROMPT, name="大菲")
    agent_small = SimpleQAAgent(system_prompt=TAFFY_ROASTER_PROMPT, name="小菲")

    shared_history: List[Dict[str, str]] = []
    initial_trigger = "对面那个只会rsq的唐氏厂妹，敢不敢跟塔菲对骂？"
    print(f"(fight){initial_trigger}\n")

    current_speaker = agent_big
    current_message = initial_trigger

    for _ in range(rounds):
        answer = current_speaker.ask(current_message, shared_history)
        print(f"{current_speaker.name}: {answer}\n")

        shared_history.append({"role": "user", "content": current_message})
        shared_history.append({"role": "assistant", "content": answer})
        if len(shared_history) > SHARED_HISTORY_LIMIT:
            shared_history = shared_history[-SHARED_HISTORY_LIMIT:]

        current_speaker = agent_small if current_speaker is agent_big else agent_big
        current_message = answer
        time.sleep(interval)


if __name__ == "__main__":
    run_debate()
    # agent = SimpleQAAgent()
    # agent.interactive_chat() #开启与小菲对话
