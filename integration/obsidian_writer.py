"""
Obsidian 라이터 (Obsidian Writer)
- 피드백 데이터를 마크다운 파일에 저장
- 세션 메타데이터 기록
"""

import datetime
from typing import List, Dict, Optional
import os
import json


class ObsidianWriter:
    """Obsidian 노트 작성 클래스"""
    
    def __init__(self, file_path: str):
        """
        초기화
        
        Args:
            file_path: 저장할 마크다운 파일 경로
        """
        self.file_path = file_path
        self.ensure_file_exists()
    
    def ensure_file_exists(self) -> None:
        """파일이 없으면 생성"""
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', encoding='utf-8') as f:
                f.write("# English Speaking Log\n\n")
                f.write(f"Last Updated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
    
    def append_session_log(self, session_summary: Dict) -> None:
        """
        세션 로그 추가
        
        Args:
            session_summary: 세션 요약 정보
        """
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        log_entry = f"""
## Session: {session_summary.get('scenario', 'Unknown')}
- **Date**: {timestamp}
- **Turns**: {session_summary.get('turns', 0)}
- **Duration**: {session_summary.get('duration_seconds', 0):.1f}s

"""
        
        self._append_to_file(log_entry)
    
    def append_feedback_text(self, feedback_json: str) -> None:
        """
        피드백 텍스트 추가
        
        Args:
            feedback_json: JSON 형식의 피드백
        """
        feedback_entry = "### Feedback\n\n"
        
        try:
            # JSON 파싱 시도
            feedback_list = json.loads(feedback_json)
            
            for i, item in enumerate(feedback_list, 1):
                feedback_entry += f"**{i}. Original**\n"
                feedback_entry += f"> {item.get('original', 'N/A')}\n\n"
                
                feedback_entry += f"**Reason**\n"
                feedback_entry += f"> {item.get('reason', 'N/A')}\n\n"
                
                feedback_entry += f"**Corrections**\n"
                for j, correction in enumerate(item.get('corrections', []), 1):
                    feedback_entry += f"- {j}. {correction}\n"
                
                feedback_entry += "\n"
        
        except json.JSONDecodeError:
            # JSON 파싱 실패 시 원문 그대로 저장
            feedback_entry += f"```\n{feedback_json}\n```\n\n"
        
        self._append_to_file(feedback_entry)
    
    def append_feedback(self, parsed_feedback: List[Dict], scenario: str = "Unknown") -> None:
        """
        구조화된 피드백 추가
        
        Args:
            parsed_feedback: 파싱된 피드백 리스트
            scenario: 시나리오명 (선택)
        """
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        feedback_entry = f"\n---\n### 🎙️ Speaking Session: {now}\n"
        feedback_entry += f"**Scenario:** {scenario}\n\n"
        
        # 마크다운 테이블 형식
        feedback_entry += "| Original | Reason | Corrections |\n"
        feedback_entry += "| :--- | :--- | :--- |\n"
        
        for item in parsed_feedback:
            original = item.get('original', '').replace("|", "\\|")
            reason = item.get('reason', '').replace("|", "\\|")
            corrections = "<br>".join(item.get('corrections', [])).replace("|", "\\|")
            feedback_entry += f"| {original} | {reason} | {corrections} |\n"
        
        feedback_entry += "\n"
        
        self._append_to_file(feedback_entry)
    
    def _append_to_file(self, content: str) -> None:
        """
        파일에 내용 추가
        
        Args:
            content: 추가할 내용
        """
        try:
            with open(self.file_path, 'a', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            print(f"❌ 파일 쓰기 실패: {e}")
