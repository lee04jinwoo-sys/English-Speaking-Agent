"""
Gemini 2.0 Multimodal Client (New SDK)
- google-genai 라이브러리를 사용한 최신 구현
- 네이티브 오디오 처리 및 실시간 스트리밍 지원 준비
"""

from google import genai
from google.genai import types
import json
import time
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass
from datetime import datetime
import asyncio
import queue


@dataclass
class SessionMetadata:
    """세션 메타데이터"""
    scenario: str
    start_time: datetime
    user_utterances: List[str]
    agent_responses: List[str]
    turn_count: int = 0


class GeminiMultimodalClient:
    """Gemini 2.0 Multimodal Live API 클라이언트 (New SDK)"""
    
    def __init__(self, api_key: str = None, model: Optional[str] = None):
        """
        초기화 - 가장 안정적인 인증 방식으로 복구
        """
        import os
        from config import Config
        # GOOGLE_APPLICATION_CREDENTIALS가 있으면 자동으로 Vertex AI 모드 사용
        if os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            self.client = genai.Client(vertexai=True)
            print(f"🔐 서비스 계정 인증 사용 중 (Vertex AI)")
        else:
            self.client = genai.Client(api_key=api_key)
            
        self.model_name = model or Config.GEMINI_MODEL
        self.session_metadata: Optional[SessionMetadata] = None
        self.chat_session = None
        self.async_chat_session = None

    def _retry_on_rate_limit(self, fn, *args, retries: int = 3, initial_delay: int = 2, **kwargs):
        delay = initial_delay
        for attempt in range(retries):
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                message = str(e)
                if 'RESOURCE_EXHAUSTED' in message or '429' in message:
                    if attempt < retries - 1:
                        print(f"⏳ API 제한 또는 자원 부족 응답을 받았습니다. {delay}s 후 재시도합니다... ({attempt+1}/{retries})")
                        time.sleep(delay)
                        delay *= 2
                        continue
                raise
        return None

    def start_text_session(self, scenario: str, system_instruction: str) -> bool:
        """
        텍스트 기반 채팅 세션 시작 (Phase 1 테스트용)
        
        Args:
            scenario: 롤플레잉 시나리오
            system_instruction: 시스템 프롬프트
            
        Returns:
            bool: 성공 여부
        """
        try:
            # 전체 시스템 명령어 구성
            full_instruction = f"""
{system_instruction}

SCENARIO: {scenario}

CRITICAL RULES:
- You are an English-speaking agent in this scenario.
- You MUST speak ONLY in English. Never use Korean or any other language.
- Respond naturally and stay in character.
- Keep the conversation immersive and engaging.
- If the user tries to exit, acknowledge briefly and end the conversation.
"""
            
            # 채팅 세션 시작 (New SDK 방식)
            self.chat_session = self._retry_on_rate_limit(
                self.client.chats.create,
                model=self.model_name,
                config=types.GenerateContentConfig(
                    system_instruction=full_instruction,
                    temperature=0.7
                )
            )
            
            # 메타데이터 초기화
            self.session_metadata = SessionMetadata(
                scenario=scenario,
                start_time=datetime.now(),
                user_utterances=[],
                agent_responses=[]
            )
            
            return True
        
        except Exception as e:
            print(f"❌ 세션 시작 실패: {e}")
            return False

    async def start_text_session_async(self, scenario: str, system_instruction: str) -> bool:
        """Asynchronous version of starting a text session."""
        try:
            full_instruction = f"""
{system_instruction}

SCENARIO: {scenario}

CRITICAL RULES:
- You are an English-speaking agent in this scenario.
- You MUST speak ONLY in English. Never use Korean or any other language.
- Respond naturally and stay in character.
- Keep the conversation immersive and engaging.
"""
            self.async_chat_session = self.client.aio.chats.create(
                model=self.model_name,
                config=types.GenerateContentConfig(
                    system_instruction=full_instruction,
                    temperature=0.7
                )
            )
            self.session_metadata = SessionMetadata(
                scenario=scenario,
                start_time=datetime.now(),
                user_utterances=[],
                agent_responses=[]
            )
            return True
        except Exception as e:
            print(f"❌ Async 세션 시작 실패: {e}")
            return False
    
    def get_text_response(self, user_message: str) -> Optional[str]:
        """
        텍스트 기반 응답 획득
        
        Args:
            user_message: 사용자 메시지
            
        Returns:
            str: 에이전트 응답 또는 None
        """
        if not self.chat_session:
            print("❌ 채팅 세션이 없습니다. start_text_session()을 먼저 호출하세요.")
            return None
        
        try:
            # 메타데이터에 발화 저장
            if self.session_metadata:
                self.session_metadata.user_utterances.append(user_message)
                self.session_metadata.turn_count += 1
            
            # 응답 획득 (New SDK 방식)
            response = self._retry_on_rate_limit(self.chat_session.send_message, user_message)
            if response is None:
                return None
            agent_response = response.text
            
            # 메타데이터에 응답 저장
            if self.session_metadata:
                self.session_metadata.agent_responses.append(agent_response)
            
            return agent_response
        
        except Exception as e:
            print(f"❌ 응답 획득 실패: {e}")
            return None

    async def get_text_response_stream_async(self, user_message: str):
        """Asynchronous version of getting a text response with streaming."""
        if not self.async_chat_session:
            return
        try:
            if self.session_metadata:
                self.session_metadata.user_utterances.append(user_message)
                self.session_metadata.turn_count += 1
            
            async for chunk in await self.async_chat_session.send_message_stream(user_message):
                yield chunk.text
                
            # Note: For simplicity in metadata, we'd need to collect the full text
            # but I'll skip that for now or handle it in the caller.
        except Exception as e:
            print(f"❌ Async 스트림 응답 획득 실패: {e}")
            yield ""
    
    def generate_feedback(self, utterances: List[str]) -> Optional[str]:
        """
        사용자 발화에 대한 피드백 생성
        
        Args:
            utterances: 사용자 발화 리스트
            
        Returns:
            str: JSON 형식의 피드백 또는 None
        """
        if not utterances:
            return None
        
        try:
            prompt = f"""
Analyze the following English utterances for a speaking practice session. 
For each meaningful utterance, provide feedback in JSON format.

Required JSON structure:
[
  {{
    "original": "the user's original sentence",
    "reason": "reason for awkwardness (grammar, vocabulary, or nuance)",
    "corrections": ["correction1", "correction2", "correction3"]
  }},
  ...
]

Utterances:
{json.dumps(utterances, ensure_ascii=False, indent=2)}

Output only the JSON array, no additional text.
"""
            
            # 피드백 생성 (New SDK 방식)
            response = self._retry_on_rate_limit(
                self.client.models.generate_content,
                model=self.model_name,
                contents=prompt
            )
            if response is None:
                return None
            feedback_json = response.text
            
            # JSON 유효성 검증
            try:
                # 가끔 마크다운 ```json ... ``` 코드가 포함될 수 있으므로 정규화
                clean_json = feedback_json.strip()
                if clean_json.startswith("```json"):
                    clean_json = clean_json[7:]
                if clean_json.endswith("```"):
                    clean_json = clean_json[:-3]
                
                json.loads(clean_json.strip())
                return clean_json.strip()
            except json.JSONDecodeError:
                print("⚠️ 반환된 피드백이 유효한 JSON이 아닙니다.")
                return feedback_json
        
        except Exception as e:
            print(f"❌ 피드백 생성 실패: {e}")
            return None
    
    def get_session_summary(self) -> Optional[Dict]:
        """
        세션 요약 정보 반환
        
        Returns:
            dict: 세션 메타데이터
        """
        if not self.session_metadata:
            return None
        
        return {
            "scenario": self.session_metadata.scenario,
            "start_time": self.session_metadata.start_time.isoformat(),
            "turn_count": self.session_metadata.turn_count,
            "user_utterances_count": len(self.session_metadata.user_utterances),
            "duration_seconds": (datetime.now() - self.session_metadata.start_time).total_seconds()
        }
    
    def reset_session(self):
        """세션 초기화"""
        self.chat_session = None
        self.session_metadata = None


class MultimodalLiveClient:
    """Gemini 2.0 Multimodal Live API 클라이언트"""

    def __init__(self, api_key: str = None, model: str = "gemini-2.0-flash-exp"):
        import os
        # 서비스 계정 인증 지원
        if os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            self.client = genai.Client(vertexai=True)
        else:
            self.client = genai.Client(api_key=api_key)
            
        self.model = model
        self.session = None
        self.session_context = None
        self.receive_task = None
        self.user_transcriptions: List[str] = []
        self.text_transcript: List[str] = []
        self.is_active = False
        self.scenario = ""
        self.audio_out_callback: Optional[Callable[[bytes], None]] = None
        self.text_out_callback: Optional[Callable[[str], None]] = None
        self.user_transcript_callback: Optional[Callable[[str], None]] = None

    def set_callbacks(
        self,
        audio_out_callback: Optional[Callable[[bytes], None]] = None,
        text_out_callback: Optional[Callable[[str], None]] = None,
        user_transcript_callback: Optional[Callable[[str], None]] = None,
    ):
        """콜백 함수 설정"""
        self.audio_out_callback = audio_out_callback
        self.text_out_callback = text_out_callback
        self.user_transcript_callback = user_transcript_callback

    async def start_live_session(self, system_instruction: str, scenario: str) -> bool:
        """라이브 세션 시작 - 딕셔너리 구조로 복구"""
        try:
            from config import Config
            voice_name = Config.VOICE_LIST[0] if Config.VOICE_LIST else "Aoede"
            
            config = {
                "response_modalities": ["AUDIO"],
                "speech_config": {
                    "voice_config": {
                        "prebuilt_voice_config": {
                            "voice_name": voice_name
                        }
                    }
                }
            }
            
            if system_instruction:
                config["system_instruction"] = {
                    "parts": [{"text": f"{system_instruction}\n\nSCENARIO: {scenario}"}]
                }

            # 세션 연결
            self.session_context = self.client.aio.live.connect(
                model=self.model,
                config=config,
            )
            self.session = await self.session_context.__aenter__()
            self.is_active = True
            self.user_transcriptions = []
            self.text_transcript = []
            self.scenario = scenario
            
            print(f"✅ 라이브 세션 연결 성공 (Model: {self.model}, Voice: {voice_name})")
            return True

        except Exception as e:
            print(f"❌ 라이브 세션 시작 실패: {e}")
            return False

    async def receive_messages(self):
        """모델 응답 수신 및 콜백 처리"""
        if not self.session:
            return

        try:
            async for message in self.session.receive():
                self._process_server_message(message)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            error_str = str(e)
            if '1008' in error_str:
                print("⚠️ Vertex AI: audio_stream_end 미지원 (무시하고 계속)")
                # 세션 유지 시도 (re-entry)
                try:
                    async for message in self.session.receive():
                        self._process_server_message(message)
                except Exception:
                    pass
            else:
                print(f"❌ 메시지 수신 중 오류 발생: {e}")
            self.is_active = False

    def _process_server_message(self, message):
        """서버 메시지 처리 - 디버그 로그 추가"""
        print(f"📨 RAW MESSAGE: {message}") # 원본 메시지 디버그 활성화
        
        # 1. 서버 컨텐츠(오디오/텍스트) 처리
        server_content = getattr(message, 'server_content', None)
        if server_content:
            # 모델의 답변(Model Turn) 확인
            model_turn = getattr(server_content, 'model_turn', None)
            if model_turn:
                parts = getattr(model_turn, 'parts', None)
                if parts:
                    for part in parts:
                        self._process_part(part)
            
            # 실시간 받아쓰기(Transcription) 확인
            input_transcription = getattr(server_content, 'input_transcription', None)
            if input_transcription:
                text = getattr(input_transcription, 'text', None)
                if text:
                    print(f"👂 AI가 들은 내용: {text}")
                    if getattr(input_transcription, 'finished', False):
                        self.user_transcriptions.append(text)
                        if self.user_transcript_callback:
                            self.user_transcript_callback(text)

    def _process_part(self, part):
        """파트별 처리 (텍스트/오디오)"""
        # 텍스트 데이터 추출
        text = getattr(part, 'text', None)
        if text:
            self.text_transcript.append(text)
            if self.text_out_callback:
                self.text_out_callback(text)

        # 오디오 데이터 추출 (가장 중요)
        audio_data = None
        inline_data = getattr(part, 'inline_data', None)
        if inline_data:
            audio_data = getattr(inline_data, 'data', None)
        
        if audio_data and self.audio_out_callback:
            # print("🔊", end="", flush=True) # 재생 시 로그
            self.audio_out_callback(audio_data)

    async def send_audio_chunk(self, audio_chunk: bytes):
        """오디오 청크 전송 - 소리가 났던 정석 방식으로 복구"""
        if self.session and self.is_active:
            try:
                # types.Blob을 사용하여 명확하게 전송
                audio_blob = types.Blob(data=audio_chunk, mime_type="audio/pcm;rate=16000")
                await self.session.send_realtime_input(audio=audio_blob)
            except Exception as e:
                print(f"❌ 오디오 전송 실패: {e}")

    async def send_audio_end(self):
        """발화 종료 신호 - Vertex AI 호환 방식"""
        if self.session and self.is_active:
            try:
                # Vertex AI는 audio_stream_end 대신 activity_end 신호를 시도하거나 VAD에 의존
                await self.session.send_realtime_input(
                    activity_end=types.ActivityEnd()
                )
            except Exception:
                try:
                    # activity_end도 거부되면 아주 짧은 무음 청크로 발화 끝 유도
                    silent_blob = types.Blob(data=b'\x00' * 320, mime_type="audio/pcm;rate=16000")
                    await self.session.send_realtime_input(audio=silent_blob)
                except Exception:
                    pass # 최종적으로 VAD 자동 감지에 맡김

    async def send_text_input(self, text: str):
        """텍스트 입력 전송"""
        if self.session and self.is_active:
            content = types.Content(
                role="user",
                parts=[types.Part(text=text)]
            )
            await self.session.send_client_content(turns=content)

    async def interrupt(self):
        """AI 응답 중단"""
        if self.session and self.is_active:
            await self.session.send_realtime_input(activity_end=types.ActivityEnd())

    async def close_session(self):
        """세션 종료"""
        if self.receive_task:
            self.receive_task.cancel()
            try:
                await self.receive_task
            except asyncio.CancelledError:
                pass

        if self.session:
            try:
                await self.session.close()
            except Exception:
                pass
            self.session = None

        if self.session_context:
            try:
                await self.session_context.__aexit__(None, None, None)
            except Exception:
                pass
            self.session_context = None

        self.is_active = False

    def get_user_transcriptions(self) -> List[str]:
        """사용자 음성 전사 반환"""
        return self.user_transcriptions.copy()

    async def generate_feedback(self, utterances: List[str]) -> Optional[str]:
        """사용자 발화에 대한 피드백 생성"""
        if not utterances:
            return None

        prompt = f"""
Analyze the following English utterances for a speaking practice session. 
For each meaningful utterance, provide feedback in JSON format.

Required JSON structure:
[
  {{
    "original": "the user's original sentence",
    "reason": "reason for awkwardness (grammar, vocabulary, or nuance)",
    "corrections": ["correction1", "correction2", "correction3"]
  }},
  ...
]

Utterances:
{json.dumps(utterances, ensure_ascii=False, indent=2)}

Output only the JSON array, no additional text.
"""
        try:
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            feedback_json = response.text
            clean_json = feedback_json.strip()
            if clean_json.startswith("```json"):
                clean_json = clean_json[7:]
            if clean_json.endswith("```"):
                clean_json = clean_json[:-3]
            return clean_json.strip()
        except Exception as e:
            print(f"❌ 피드백 생성 실패: {e}")
            return None

    def get_transcript(self) -> List[str]:
        """모델 및 대화 텍스트 전사 반환"""
        return self.text_transcript.copy()
