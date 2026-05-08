"""
대화 관리자 (Dialogue Manager)
- 턴 제어 및 히스토리 관리
- 종료 조건 감지
- 사용자 발화 추적
- 실시간 모드 지원 (비정형 턴)
"""

from typing import List, Optional
from datetime import datetime
from config import Config


class DialogueManager:
    """대화 세션 관리 클래스"""
    
    def __init__(self, max_turns: int = None, realtime_mode: bool = False):
        """
        초기화
        
        Args:
            max_turns: 최대 턴 수 (기본값: Config.MAX_TURNS)
            realtime_mode: 실시간 모드 활성화 여부
        """
        self.max_turns = max_turns or Config.MAX_TURNS
        self.realtime_mode = realtime_mode
        self.current_turn = 0
        self.user_utterances: List[str] = []
        self.agent_responses: List[str] = []
        self.is_active = True
        self.session_start_time = datetime.now()
        self.interrupted = False  # 중단 플래그
    
    def check_termination(self, text: str) -> bool:
        """
        종료 조건 확인
        
        Args:
            text: 사용자 텍스트 또는 인식된 음성
            
        Returns:
            bool: 세션 종료 여부
        """
        # 실시간 모드에서는 턴 수 제한을 적용하지 않음
        if not self.realtime_mode:
            if self.current_turn >= self.max_turns:
                print(f"⏹️  최대 턴({self.max_turns})에 도달했습니다.")
                self.is_active = False
                return True
        
        # 2. 종료 키워드 감지 (대소문자 무시)
        text_lower = text.lower().strip()
        for keyword in Config.TERMINATION_KEYWORDS:
            if keyword in text_lower:
                print(f"🛑 종료 키워드 감지: '{keyword}'")
                self.is_active = False
                return True
        
        return False
    
    def add_user_utterance(self, text: str) -> None:
        """
        사용자 발화 저장
        
        Args:
            text: 사용자 메시지
        """
        self.user_utterances.append(text)
    
    def add_agent_response(self, text: str) -> None:
        """
        에이전트 응답 저장
        
        Args:
            text: 에이전트 메시지
        """
        self.agent_responses.append(text)
    
    def increment_turn(self) -> None:
        """턴 카운트 증가"""
        if not self.realtime_mode:
            self.current_turn += 1
    
    def interrupt_conversation(self) -> None:
        """대화 중단"""
        self.interrupted = True
        print("🔇 대화가 중단되었습니다.")
    
    def clear_interrupt(self) -> None:
        """중단 플래그 초기화"""
        self.interrupted = False
    
    def is_interrupted(self) -> bool:
        """중단 상태 확인"""
        return self.interrupted
    
    def get_current_turn(self) -> int:
        """현재 턴 번호 반환"""
        return self.current_turn
    
    def get_remaining_turns(self) -> int:
        """남은 턴 수 반환"""
        return max(0, self.max_turns - self.current_turn)
    
    def get_user_utterances(self) -> List[str]:
        """모든 사용자 발화 반환"""
        return self.user_utterances.copy()
    
    def get_agent_responses(self) -> List[str]:
        """모든 에이전트 응답 반환"""
        return self.agent_responses.copy()
    
    def get_conversation_history(self) -> List[dict]:
        """
        전체 대화 히스토리 반환 (교대로)
        
        Returns:
            list: [{"role": "user/agent", "text": "..."}, ...]
        """
        history = []
        for i in range(max(len(self.user_utterances), len(self.agent_responses))):
            if i < len(self.user_utterances):
                history.append({
                    "role": "user",
                    "text": self.user_utterances[i]
                })
            if i < len(self.agent_responses):
                history.append({
                    "role": "agent",
                    "text": self.agent_responses[i]
                })
        return history
    
    def get_session_summary(self) -> dict:
        """
        세션 요약 정보 반환
        
        Returns:
            dict: 세션 통계
        """
        elapsed_seconds = (datetime.now() - self.session_start_time).total_seconds()
        
        return {
            "total_turns": self.current_turn,
            "max_turns": self.max_turns,
            "user_utterance_count": len(self.user_utterances),
            "agent_response_count": len(self.agent_responses),
            "session_duration_seconds": elapsed_seconds,
            "is_active": self.is_active,
            "start_time": self.session_start_time.isoformat()
        }
    
    def print_conversation_preview(self, max_lines: int = 10) -> None:
        """
        대화 미리보기 출력 (디버깅용)
        
        Args:
            max_lines: 표시할 최대 줄 수
        """
        print("\n" + "="*60)
        print("📝 대화 미리보기")
        print("="*60)
        
        history = self.get_conversation_history()
        for i, msg in enumerate(history[-max_lines:]):
            role = "👤 You" if msg["role"] == "user" else "🤖 Agent"
            print(f"{role}: {msg['text'][:80]}...")
        
        print(f"\n📊 진행상황: Turn {self.current_turn}/{self.max_turns}")
        print("="*60 + "\n")
    
    def reset(self) -> None:
        """세션 초기화"""
        self.current_turn = 0
        self.user_utterances.clear()
        self.agent_responses.clear()
        self.is_active = True
        self.session_start_time = datetime.now()
