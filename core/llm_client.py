import google.generativeai as genai
from typing import Dict, List

class GeminiClient:
    def __init__(self, api_key: str):
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-2.5-flash-lite')

    def start_chat_session(self, system_instruction: str):
        # 주어진 시나리오를 바탕으로 챗 세션 객체 생성 및 반환
        chat = self.model.start_chat(history=[])
        full_instruction = f"""
{system_instruction}

CRITICAL RULES:
- You are an English-speaking agent in this scenario.
- You MUST speak ONLY in English. Never use Korean or any other language under any circumstances.
- Respond naturally as the other party in the conversation.
- Keep responses immersive and in character.
"""
        chat.send_message(full_instruction)
        return chat

    def get_response(self, chat_session, user_message: str) -> str:
        # 사용자 메시지를 전송하고 에이전트의 응답 텍스트 반환
        response = chat_session.send_message(user_message)
        return response.text

    def generate_feedback(self, user_utterances: List[str]) -> str:
        # 사용자 발화 리스트를 바탕으로 JSON 형태의 피드백 생성 (Step 3)
        prompt = f"""
Analyze the following user utterances for English speaking practice. For each meaningful utterance (exclude simple interjections like "아", "음", or single meaningless words), provide feedback in the exact JSON format below.

Required JSON structure:
[
  {{
    "original": "the user's original sentence",
    "reason": "reason for awkwardness (grammar, vocabulary, or nuance)",
    "corrections": ["correction1", "correction2", "correction3"]
  }},
  ...
]

Utterances: {user_utterances}

Output only the JSON array, no additional text.
"""
        response = self.model.generate_content(prompt)
        return response.text