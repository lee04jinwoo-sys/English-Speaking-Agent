import os
import threading
import pyaudio
import speech_recognition as sr

class STTEngine:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 4000
        self.recognizer.dynamic_energy_threshold = True
        self.pa = pyaudio.PyAudio()
        self.recording = False
        self.frames = []
        self.stream = None
        self.stop_event = threading.Event()

    def start_recording(self):
        """Starts the audio recording in a non-blocking way."""
        if self.recording:
            return
        
        self.recording = True
        self.frames = []
        self.stop_event.clear()

        try:
            device_info = self.pa.get_default_input_device_info()
            self.rate = int(device_info.get("defaultSampleRate", 16000))
        except Exception:
            self.rate = 16000

        try:
            self.stream = self.pa.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.rate,
                input=True,
                frames_per_buffer=1024
            )
        except Exception as e:
            print(f"❌ Microphone 열기 실패: {e}")
            self.recording = False
            return

        def record_loop():
            try:
                while self.recording:
                    data = self.stream.read(1024, exception_on_overflow=False)
                    self.frames.append(data)
            finally:
                if self.stream:
                    self.stream.stop_stream()
                    self.stream.close()
                    self.stream = None

        self.thread = threading.Thread(target=record_loop, daemon=True)
        self.thread.start()
        print("🎤 Recording started...")

    def stop_recording_and_recognize(self) -> str:
        """Stops the recording and returns the recognized text."""
        if not self.recording:
            return ""

        self.recording = False
        if self.thread:
            self.thread.join()
        
        print("🛑 Recording stopped. Processing...")

        if not self.frames:
            return ""

        audio_data = sr.AudioData(b"".join(self.frames), self.rate, 2)
        try:
            text = self.recognizer.recognize_google(audio_data, language="en-US")
            print(f"📝 You said: {text}")
            return text
        except sr.UnknownValueError:
            print("❓ Could not understand what you said.")
            return ""
        except sr.RequestError as e:
            print(f"❌ Google STT Service error: {e}")
            return ""
        except Exception as e:
            print(f"❌ Error during STT: {e}")
            return ""

    def _wait_for_stop(self, stop_event: threading.Event):
        input("Press Enter again to stop recording...\n")
        stop_event.set()

    def listen(self) -> str:
        """
        CLI compatibility: Enter 키로 녹음을 시작하고 다시 Enter 키로 녹음을 종료합니다.
        """
        input("Press Enter to start recording...")
        self.start_recording()
        input("Press Enter again to stop recording...")
        return self.stop_recording_and_recognize()

if __name__ == "__main__":
    engine = STTEngine()
    print("Testing stable STT...")
    result = engine.listen()
    print(f"Final Result: {result}")

if __name__ == "__main__":
    engine = STTEngine()
    print("Testing stable STT...")
    result = engine.listen()
    print(f"Final Result: {result}")
