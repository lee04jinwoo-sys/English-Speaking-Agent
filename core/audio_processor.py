"""
오디오 프로세서 (Audio Processor)
- 마이크 입력 스트리밍 (Phase 2용)
- 스피커 출력 관리
- 오디오 형식 변환
"""

from typing import Callable, Optional
import pyaudio
import threading
import queue
from config import Config


class AudioProcessor:
    """오디오 입출력 관리 클래스"""
    
    def __init__(self, sample_rate: int = None, chunk_size: int = None):
        """
        초기화
        
        Args:
            sample_rate: 샘플링 레이트 (기본값: Config.SAMPLE_RATE)
            chunk_size: 청크 크기 (기본값: Config.AUDIO_CHUNK_SIZE)
        """
        self.sample_rate = sample_rate or Config.SAMPLE_RATE
        self.chunk_size = chunk_size or Config.AUDIO_CHUNK_SIZE
        
        # PyAudio 설정
        self.audio_interface = pyaudio.PyAudio()
        self.input_stream = None
        self.output_stream = None
        
        # 오디오 데이터 큐
        self.audio_queue: queue.Queue = queue.Queue()
        self.is_recording = False
        self.recording_thread: Optional[threading.Thread] = None
    
    def list_available_devices(self) -> None:
        """
        사용 가능한 오디오 장치 목록 출력 (디버깅용)
        """
        print("\n🔊 사용 가능한 오디오 장치:")
        print("=" * 60)
        
        device_count = self.audio_interface.get_device_count()
        for i in range(device_count):
            device_info = self.audio_interface.get_device_info_by_index(i)
            print(f"ID {i}: {device_info['name']}")
            print(f"   입력 채널: {device_info['maxInputChannels']}")
            print(f"   출력 채널: {device_info['maxOutputChannels']}")
    
    def open_input_stream(self) -> bool:
        """
        마이크 입력 스트림 열기
        
        Returns:
            bool: 성공 여부
        """
        try:
            self.input_stream = self.audio_interface.open(
                format=pyaudio.paFloat32,
                channels=1,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._input_callback
            )
            return True
        except Exception as e:
            print(f"❌ 입력 스트림 열기 실패: {e}")
            return False
    
    def open_output_stream(self) -> bool:
        """
        스피커 출력 스트림 열기
        
        Returns:
            bool: 성공 여부
        """
        try:
            self.output_stream = self.audio_interface.open(
                format=pyaudio.paFloat32,
                channels=1,
                rate=self.sample_rate,
                output=True,
                frames_per_buffer=self.chunk_size
            )
            return True
        except Exception as e:
            print(f"❌ 출력 스트림 열기 실패: {e}")
            return False
    
    def _input_callback(self, in_data, frame_count, time_info, status):
        """
        입력 스트림 콜백 (phase 2용)
        
        Args:
            in_data: 입력 오디오 데이터
            frame_count: 프레임 수
            time_info: 타이밍 정보
            status: 상태 플래그
            
        Returns:
            tuple: (data, flag)
        """
        if status:
            print(f"⚠️ 오디오 상태: {status}")
        
        # 큐에 데이터 추가
        try:
            self.audio_queue.put(in_data, block=False)
        except queue.Full:
            pass  # 큐가 가득 차면 가장 오래된 데이터 버림
        
        return (in_data, pyaudio.paContinue)
    
    def start_microphone_stream(self, callback: Optional[Callable] = None) -> bool:
        """
        마이크 스트리밍 시작
        
        Args:
            callback: 각 청크 수신 시 호출할 함수 (optional)
            
        Returns:
            bool: 성공 여부
        """
        if not self.open_input_stream():
            return False
        
        try:
            self.is_recording = True
            self.input_stream.start_stream()
            print("🎤 마이크 스트리밍 시작...")
            
            # 콜백 제공 시 별도 스레드에서 처리
            if callback:
                self.recording_thread = threading.Thread(
                    target=self._stream_handler,
                    args=(callback,),
                    daemon=True
                )
                self.recording_thread.start()
            
            return True
        except Exception as e:
            print(f"❌ 마이크 스트리밍 시작 실패: {e}")
            return False
    
    def _stream_handler(self, callback: Callable) -> None:
        """
        스트림 핸들러 (별도 스레드에서 실행)
        
        Args:
            callback: 오디오 청크 처리 함수
        """
        while self.is_recording:
            try:
                audio_chunk = self.audio_queue.get(timeout=0.1)
                callback(audio_chunk)
            except queue.Empty:
                continue
    
    def stop_microphone_stream(self) -> None:
        """마이크 스트리밍 중지"""
        self.is_recording = False
        if self.input_stream:
            self.input_stream.stop_stream()
            self.input_stream.close()
            self.input_stream = None
        print("🎤 마이크 스트리밍 중지됨")
    
    def play_audio_chunk(self, audio_data: bytes) -> bool:
        """
        오디오 청크 재생
        
        Args:
            audio_data: 오디오 데이터
            
        Returns:
            bool: 성공 여부
        """
        if not self.output_stream:
            if not self.open_output_stream():
                return False
        
        try:
            self.output_stream.write(audio_data)
            return True
        except Exception as e:
            print(f"❌ 오디오 재생 실패: {e}")
            return False
    
    def close(self) -> None:
        """모든 스트림 종료 및 리소스 해제"""
        self.stop_microphone_stream()
        
        if self.output_stream:
            self.output_stream.stop_stream()
            self.output_stream.close()
            self.output_stream = None
        
        self.audio_interface.terminate()
        print("🔊 오디오 스트림 종료")
    
    def get_audio_chunk(self, timeout: float = 0.1) -> Optional[bytes]:
        """
        큐에서 오디오 청크 획득
        
        Args:
            timeout: 타임아웃 (초)
            
        Returns:
            bytes: 오디오 데이터 또는 None
        """
        try:
            return self.audio_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def record_to_file(self, filename: str, duration_seconds: int) -> bool:
        """
        오디오를 파일로 저장 (피드백 분석용)
        
        Args:
            filename: 저장할 파일 이름
            duration_seconds: 녹음 시간
            
        Returns:
            bool: 성공 여부
        """
        import wave
        
        if not self.open_input_stream():
            return False
        
        try:
            print(f"🎙️  {duration_seconds}초 동안 녹음 중...")
            
            frames = []
            frames_to_record = int(self.sample_rate / self.chunk_size * duration_seconds)
            
            self.input_stream.start_stream()
            
            for _ in range(frames_to_record):
                data = self.input_stream.read(self.chunk_size)
                frames.append(data)
            
            self.input_stream.stop_stream()
            self.input_stream.close()
            self.input_stream = None
            
            # WAV 파일로 저장
            with wave.open(filename, 'wb') as wave_file:
                wave_file.setnchannels(1)
                wave_file.setsampwidth(self.audio_interface.get_sample_size(pyaudio.paFloat32))
                wave_file.setframerate(self.sample_rate)
                wave_file.writeframes(b''.join(frames))
            
            print(f"✅ 녹음 완료: {filename}")
            return True
        
        except Exception as e:
            print(f"❌ 녹음 실패: {e}")
            return False
