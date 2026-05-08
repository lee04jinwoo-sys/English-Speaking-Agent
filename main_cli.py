import json
import random
import os
import sys
from config import Config
from core.gemini_multimodal_client import GeminiMultimodalClient
from core.dialogue_manager import DialogueManager
from core.feedback import FeedbackProcessor
from audio.stt_engine import STTEngine
from audio.tts_engine import TTSEngine

def load_scenarios():
    """시나리오 데이터 로드""" 
    
    if not os.path.exists(Config.SCENARIO_DATA_PATH):
        print(f"❌ 시나리오 파일을 찾을 수 없습니다: {Config.SCENARIO_DATA_PATH}")
        return []
    with open(Config.SCENARIO_DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def load_system_instruction():
    """외부 MD 파일에서 시스템 지침 로드"""
    if os.path.exists(Config.SYSTEM_INSTRUCTION_PATH):
        with open(Config.SYSTEM_INSTRUCTION_PATH, "r", encoding="utf-8") as f:
            return f.read()
    return "You are a helpful English conversation partner."

def run_multimodal_cli_session():
    """외부 지침 기반의 유연한 대화 세션 실행"""
    
    # 1. 초기 설정 및 컴포넌트 준비
    scenarios = load_scenarios()
    if not scenarios:
        return

    scenario = random.choice(scenarios)
    session_voice = random.choice(Config.VOICE_LIST)
    
    # 코어 컴포넌트 초기화
    client = GeminiMultimodalClient(api_key=Config.GEMINI_API_KEY)
    dialogue_manager = DialogueManager(max_turns=Config.MAX_TURNS)
    feedback_processor = FeedbackProcessor()
    
    stt = STTEngine()
    tts = TTSEngine(voice_name=session_voice)
    
    print("\n" + "🚀" + "="*55)
    print(f"  English Speaking Agent (Dynamic Version)")
    print("="*57)
    print(f"📍 Mode: {scenario.get('title', 'Conversation')}")
    print(f"📝 Topic: {scenario.get('description', 'No description')}")
    print(f"👤 Voice: {session_voice}")
    print(f"📊 Limit: {Config.MAX_TURNS} Turns")
    print("="*57)
    print("(Say 'exit' or 'stop' to end the session early)\n")

    # 2. 세션 시작 (외부 지침 로드)
    system_instruction = load_system_instruction()
    scenario_context = f"CURRENT SCENARIO/TOPIC: {scenario['title']}\nCONTEXT: {scenario['description']}"
    
    if not client.start_text_session(scenario_context, system_instruction):
        print("❌ 세션 초기화에 실패했습니다.")
        return

    # 첫 인사 유도
    print("⏳ Agent is preparing...")
    initial_prompt = "Based on the instructions and the scenario, please start the conversation naturally. Do not include any actions or narrations."
    initial_response = client.get_text_response(initial_prompt)
    
    if initial_response:
        dialogue_manager.add_agent_response(initial_response)
        print(f"\n🤖 Agent: {initial_response}\n")
        tts.speak(initial_response)
    else:
        print("❌ 초기 응답을 받지 못했습니다.")
        return
    
    # 3. 대화 루프
    try:
        while dialogue_manager.is_active:
            current_turn = dialogue_manager.get_current_turn() + 1
            print(f"\n--- Turn {current_turn} / {Config.MAX_TURNS} ---")
            
            # 사용자 입력 (음성 인식 루프)
            user_text = None
            while not user_text:
                user_text = stt.listen()
                if not user_text:
                    print("\n💡 Speech not recognized. Please try speaking again...")
                    # 다시 루프를 돌아 stt.listen() 실행
            
            # 종료 조건 확인
            if dialogue_manager.check_termination(user_text):
                break
            
            print(f"👤 You: {user_text}")
            dialogue_manager.add_user_utterance(user_text)
            dialogue_manager.increment_turn()
            
            # AI 응답 생성
            print("⏳ Gemini is thinking...")
            response = client.get_text_response(user_text)
            
            if response:
                print(f"🤖 Agent: {response}\n")
                dialogue_manager.add_agent_response(response)
                tts.speak(response)
            else:
                print("⚠️ 응답을 받을 수 없었습니다.")
                
    except KeyboardInterrupt:
        print("\n\n👋 Session stopped by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    
    # 4. 세션 종료 및 피드백
    print("\n" + "🏁" + "="*55)
    print("  Session Ended. Analyzing your performance...")
    print("="*57)
    
    user_utterances = dialogue_manager.get_user_utterances()
    if user_utterances:
        print("\n🔍 Generating detailed feedback...")
        raw_feedback = client.generate_feedback(user_utterances)
        
        if raw_feedback:
            feedback_processor.process_and_sync(raw_feedback, scenario['title'])
            print("\n✅ Feedback synced successfully.")
        else:
            print("⚠️  Failed to generate feedback.")

if __name__ == "__main__":
    run_multimodal_cli_session()
