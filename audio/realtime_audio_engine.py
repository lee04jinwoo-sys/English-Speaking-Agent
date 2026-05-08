"""
실시간 오디오 엔진 - PTT 및 스트리밍 지원 (pynput 버전)
"""

import pyaudio
import threading
import queue
import time
from typing import Optional, Callable
from pynput import keyboard  # 관리자 권한 없이 작동하는 라이브러리


class RealtimeAudioEngine:
    """실시간 오디오 엔진 (PTT 지원)"""

    def __init__(self, sample_rate: int = 16000, channels: int = 1, chunk_size: int = 1024):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.format = pyaudio.paInt16

        self.pyaudio = pyaudio.PyAudio()
        self.input_stream = None
        self.output_stream = None
        self.is_recording = False

        self.audio_chunk_callback: Optional[Callable[[bytes], None]] = None
        self.audio_end_callback: Optional[Callable[[], None]] = None
        self.ptt_start_callback: Optional[Callable[[], None]] = None

        self.playback_queue = queue.Queue()
        self.record_thread = None
        self.playback_thread = None
        self.ptt_pressed = False

        # pynput 리스너 시작
        self.listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release
        )
        self.listener.start()

    def set_audio_chunk_callback(self, callback: Callable[[bytes], None]):
        """오디오 청크 콜백 설정"""
        self.audio_chunk_callback = callback

    def set_audio_end_callback(self, callback: Callable[[], None]):
        """PTT 해제 시 오디오 스트림 종료 콜백"""
        self.audio_end_callback = callback

    def set_ptt_start_callback(self, callback: Callable[[], None]):
        """PTT 시작 시 호출되는 콜백"""
        self.ptt_start_callback = callback

    def _on_press(self, key):
        """키 눌림 감지"""
        try:
            if key == keyboard.Key.space:
                if not self.ptt_pressed:
                    print("🎤 [PTT] Recording started...") # 로그 추가
                    if self.ptt_start_callback:
                        self.ptt_start_callback()
                    self.ptt_pressed = True
        except AttributeError:
            pass

    def _on_release(self, key):
        """키 뗌 감지"""
        if key == keyboard.Key.space:
            print("🛑 [PTT] Recording ended. Waiting for AI...") # 로그 추가
            self.ptt_pressed = False
            if self.audio_end_callback:
                self.audio_end_callback()

    def start_recording(self):
        """녹음 시작"""
        if self.input_stream or self.output_stream:
            return

        try:
            # 녹음(입력)은 서버 안정성을 위해 16,000Hz 사용
            self.input_stream = self.pyaudio.open(
                format=self.format,
                channels=self.channels,
                rate=16000,
                input=True,
                frames_per_buffer=self.chunk_size,
            )
            # 재생(출력)은 AI 목소리 속도를 맞추기 위해 24,000Hz 사용
            self.output_stream = self.pyaudio.open(
                format=self.format,
                channels=self.channels,
                rate=24000,
                output=True,
                frames_per_buffer=self.chunk_size,
            )
        except Exception as e:
            print(f"❌ 오디오 장치 초기화 실패: {e}")
            self.stop_recording()
            return

        self.is_recording = True
        self.record_thread = threading.Thread(target=self._record_loop, daemon=True)
        self.record_thread.start()

        self.playback_thread = threading.Thread(target=self._playback_loop, daemon=True)
        self.playback_thread.start()

    def stop_recording(self):
        """녹음 중지"""
        self.is_recording = False

        if self.record_thread:
            self.record_thread.join(timeout=1.0)
        if self.playback_thread:
            self.playback_thread.join(timeout=1.0)

        if self.input_stream:
            self.input_stream.stop_stream()
            self.input_stream.close()
            self.input_stream = None

        if self.output_stream:
            self.output_stream.stop_stream()
            self.output_stream.close()
            self.output_stream = None
        
        if self.listener:
            self.listener.stop()

    def _record_loop(self):
        """녹음 루프"""
        while self.is_recording:
            try:
                # 스트림이 열려 있는지 확인
                if self.input_stream and self.input_stream.is_active():
                    data = self.input_stream.read(self.chunk_size, exception_on_overflow=False)
                    if self.ptt_pressed and self.audio_chunk_callback:
                        # 오디오 전송 로그 (더 촘촘하게)
                        if int(time.time() * 20) % 2 == 0:
                            print(".", end="", flush=True)
                        self.audio_chunk_callback(data)
            except Exception as e:
                # 중지 중 발생하는 에러 무시
                if self.is_recording:
                    print(f"녹음 오류: {e}")
                time.sleep(0.1)

    def _playback_loop(self):
        """재생 루프"""
        while self.is_recording:
            try:
                audio_data = self.playback_queue.get(timeout=0.1)
                if self.output_stream and self.output_stream.is_active():
                    self.output_stream.write(audio_data)
            except queue.Empty:
                continue
            except Exception as e:
                if self.is_recording:
                    print(f"재생 오류: {e}")
                time.sleep(0.1)

    def play_audio_chunk(self, audio_data: bytes):
        """오디오 청크 재생"""
        self.playback_queue.put(audio_data)

    def interrupt_playback(self):
        """재생 중단"""
        while not self.playback_queue.empty():
            try:
                self.playback_queue.get_nowait()
            except queue.Empty:
                break
