from dotenv import load_dotenv
import os

load_dotenv()

class Config:
    # ===== Gemini API Configuration =====
    # GOOGLE_APPLICATION_CREDENTIALS가 설정되어 있으면 자동으로 서비스 계정 사용
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
    # 텍스트 기반 응답에 가장 안정적인 모델 사용
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
    
    # ===== Audio Configuration (STT/TTS) =====
    SAMPLE_RATE = 16000
    AUDIO_CHUNK_SIZE = 1024
    
    # ===== Dialogue Settings =====
    MAX_TURNS = 10
    TERMINATION_KEYWORDS = ["exit", "stop", "wrap up", "done", "finish", "bye"]
    
    # ===== Storage Paths =====
    OBSIDIAN_LOG_PATH = os.getenv("OBSIDIAN_LOG_PATH", "English_Speaking_Log.md")
    SCENARIO_DATA_PATH = "data/scenarios.json"
    SYSTEM_INSTRUCTION_PATH = "instructions.md"
    
    # ===== Anki Settings =====
    ANKI_URL = "http://localhost:8765"
    ANKI_DECK_SENTENCE = "1. Language::1.1. English::Sentence"
    ANKI_MODEL_SENTENCE = "English Sentence"
    
    # ===== TTS Voice List (Original) =====
    VOICE_LIST = [
        "en-US-Chirp3-HD-Vindemiatrix",
        "en-US-Chirp3-HD-Achernar",
        "en-US-Chirp3-HD-Schedar",
        "en-US-Chirp3-HD-Alnilam",
        "en-US-Chirp3-HD-Algenib",
        "en-US-Chirp3-HD-Autonoe",
        "en-GB-Chirp3-HD-Aoede",
        "en-GB-Chirp3-HD-Umbriel",
        "en-AU-Chirp3-HD-Kore",
        "en-AU-Chirp3-HD-Enceladus"
    ]
