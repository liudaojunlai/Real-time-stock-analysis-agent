from __future__ import annotations
import json
from typing import AsyncGenerator
from openai import AsyncOpenAI
from loguru import logger

from config.settings import get_settings
from backend.agent.prompts import SYSTEM_PROMPT
from backend.agent.tools import TOOLS
from backend.agent.tool_executor import tool_executor


class AgentOrchestrator:
    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )
        self.model = settings.deepseek_model
        self.max_rounds = settings.max_tool_rounds

    async def run(self, user_message: str, conversation_history: list | None = None) -> dict:
        """非流式执行 Agent 循环，返回最终结果"""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})

        tool_calls_log = []
        rounds = 0

        while rounds < self.max_rounds:
            rounds += 1
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
            )

            assistant_message = response.choices[0].message
            messages.append(assistant_message.model_dump())

            if not assistant_message.tool_calls:
                break

            for tc in assistant_message.tool_calls:
                logger.info(f"Agent 调用工具: {tc.function.name}({tc.function.arguments})")
                result = await tool_executor.execute(
                    tc.function.name,
                    json.loads(tc.function.arguments),
                )
                tool_calls_log.append({
                    "tool": tc.function.name,
                    "args": json.loads(tc.function.arguments),
                    "result_preview": result[:200],
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })

        final_content = assistant_message.content or ""
        chart_data = self._extract_chart_data(messages)

        return {
            "response": final_content,
            "chart_data": chart_data,
            "tool_calls": tool_calls_log,
            "rounds": rounds,
        }

    async def run_stream(self, user_message: str, conversation_history: list | None = None) -> AsyncGenerator[dict, None]:
        """流式执行 Agent 循环，yield 中间结果"""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        if conversation_history:
            messages.extend(conversation_history)
        messages.append({"role": "user", "content": user_message})

        rounds = 0

        while rounds < self.max_rounds:
            rounds += 1

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                stream=True,
            )

            collected_content = ""
            collected_tool_calls = []
            current_tool_call = None

            async for chunk in response:
                delta = chunk.choices[0].delta if chunk.choices else None
                if not delta:
                    continue

                if delta.content:
                    collected_content += delta.content
                    yield {"type": "content_chunk", "content": delta.content}

                if delta.tool_calls:
                    for tc_delta in delta.tool_calls:
                        if tc_delta.index is not None:
                            while len(collected_tool_calls) <= tc_delta.index:
                                collected_tool_calls.append({
                                    "id": "",
                                    "function": {"name": "", "arguments": ""},
                                })
                            tc = collected_tool_calls[tc_delta.index]
                            if tc_delta.id:
                                tc["id"] = tc_delta.id
                            if tc_delta.function:
                                if tc_delta.function.name:
                                    tc["function"]["name"] = tc_delta.function.name
                                if tc_delta.function.arguments:
                                    tc["function"]["arguments"] += tc_delta.function.arguments

            if not collected_tool_calls:
                yield {"type": "done", "chart_data": self._extract_chart_data(messages)}
                break

            messages.append({
                "role": "assistant",
                "content": collected_content or None,
                "tool_calls": [
                    {
                        "id": tc["id"],
                        "type": "function",
                        "function": {
                            "name": tc["function"]["name"],
                            "arguments": tc["function"]["arguments"],
                        },
                    }
                    for tc in collected_tool_calls
                ],
            })

            for tc in collected_tool_calls:
                tool_name = tc["function"]["name"]
                tool_args = tc["function"]["arguments"]
                yield {"type": "tool_call", "tool": tool_name, "args": tool_args}

                logger.info(f"Agent 调用工具: {tool_name}({tool_args})")
                result = await tool_executor.execute(tool_name, json.loads(tool_args))
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result,
                })
                yield {"type": "tool_result", "tool": tool_name, "result_preview": result[:300]}

    def _extract_chart_data(self, messages: list) -> dict:
        """从工具调用结果中提取图表数据"""
        chart_data = {}
        for msg in messages:
            if isinstance(msg, dict) and msg.get("role") == "tool":
                try:
                    content = json.loads(msg["content"])
                    if content.get("type") == "history":
                        chart_data["price_data"] = content.get("price_data", [])
                        chart_data["symbol"] = content.get("symbol")
                        chart_data["name"] = content.get("name")
                    elif content.get("type") == "technical_indicators":
                        chart_data["indicators"] = content.get("indicators", {})
                        if not chart_data.get("symbol"):
                            chart_data["symbol"] = content.get("symbol")
                            chart_data["name"] = content.get("name")
                    elif content.get("type") == "fundamental":
                        chart_data["fundamental"] = content.get("data", {})
                except (json.JSONDecodeError, KeyError):
                    continue
        return chart_data


agent_orchestrator = AgentOrchestrator()
