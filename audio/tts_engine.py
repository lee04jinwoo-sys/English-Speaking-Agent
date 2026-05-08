import os
import tempfile
import subprocess
import random
from gtts import gTTS
from config import Config

try:
    from google.cloud import texttospeech
    GOOGLE_TTS_AVAILABLE = True
except ImportError:
    GOOGLE_TTS_AVAILABLE = False

class TTSEngine:
    def __init__(self, voice_name=None, speaking_rate=1.0, pitch=0.0):
        """
        voice_name: Specific voice to use throughout the session.
                    If None, a random high-quality voice will be picked.
        speaking_rate: 0.25 ~ 4.0 (기본값 1.0)
        pitch: -20.0 ~ 20.0 (기본값 0.0, 양수면 높은 음, 음수면 낮은 음)
        """
        self.voice_name = voice_name or random.choice(Config.VOICE_LIST)
        self.lang_code = "-".join(self.voice_name.split("-")[:2]) # e.g., 'en-US'
        self.speaking_rate = speaking_rate
        self.pitch = pitch
        
        if GOOGLE_TTS_AVAILABLE:
            try:
                self.client = texttospeech.TextToSpeechClient()
                print(f"✨ AI Voice Initialized: {self.voice_name} (speed: {speaking_rate}x, pitch: {pitch})")
            except Exception as e:
                print(f"⚠️ Google Cloud TTS Init Error: {e}. Falling back to gTTS.")
                self.client = None
        else:
            self.client = None

    def speak(self, text: str):
        """
        Convert text to speech and play it.
        Uses Google Cloud TTS (Neural2/Studio) for human-like voice.
        """
        if not text:
            return

        print(f"🤖 Agent ({self.voice_name}): {text}")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            temp_filename = fp.name

        try:
            if self.client:
                # --- High Quality Google Cloud TTS ---
                synthesis_input = texttospeech.SynthesisInput(text=text)
                voice = texttospeech.VoiceSelectionParams(
                    language_code=self.lang_code,
                    name=self.voice_name
                )
                audio_config = texttospeech.AudioConfig(
                    audio_encoding=texttospeech.AudioEncoding.MP3,
                    speaking_rate=self.speaking_rate,
                    pitch=self.pitch
                )
                response = self.client.synthesize_speech(
                    input=synthesis_input, voice=voice, audio_config=audio_config
                )
                with open(temp_filename, "wb") as out:
                    out.write(response.audio_content)
            else:
                # --- Fallback to gTTS ---
                tts = gTTS(text=text, lang="en")
                tts.save(temp_filename)

            subprocess.run(["afplay", temp_filename], check=True)
            
        except Exception as e:
            print(f"⚠️ Playback error: {e}")
        finally:
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

if __name__ == "__main__":
    # Test session-consistent voice
    engine = TTSEngine()
    engine.speak("Hello! I will keep this voice for our entire conversation.")
    engine.speak("Does it sound more human to you now?")
