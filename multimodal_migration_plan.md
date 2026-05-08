# Gemini 2.0 Multimodal Live API 마이그레이션 계획서

## 1. 목표
현재의 "텍스트 기반 LLM + Google Cloud TTS" 구조를 Gemini 2.0 Flash (Multimodal Live) API를 이용한 **실시간 멀티모달 오디오** 구조로 전환한다.

## 2. 현재 구조 vs 목표 구조 비교

| 항목 | 현재 (Legacy) | 목표 (Multimodal Live) |
| :--- | :--- | :--- |
| **SDK** | `google-genai` (텍스트 생성 메소드) | `google-genai` (`client.live.connect`) |
| **통신 방식** | 턴제 (STT -> LLM -> TTS) | 스트리밍 (실시간 음성 In/Out) |
| **음성 입력** | 파일 녹음 -> STT 변환 | 실시간 PCM 청크 스트리밍 |
| **음성 출력** | 텍스트 -> Cloud TTS -> MP3 재생 | 모델 생성 오디오 청크 (PCM) 즉시 재생 |
| **지연 시간** | 3~5초 (응답 대기 필요) | 1초 미만 (실시간 반응) |

## 3. 단계별 구현 절차

### 1단계: 의존성 및 환경 설정
- `google-genai>=0.3.0` 설치 확인 (최신 Live API 지원 버전).
- 실시간 오디오 처리를 위한 `pyaudio` 라이브러리 유지.
- `.env`의 `GEMINI_API_KEY` 사용.

### 2단계: `MultimodalLiveClient` 개발
- `client.live.connect(model="gemini-2.0-flash-exp", config=...)`를 사용하는 새로운 클라이언트 클래스 구현.
- 비동기(Asynchronous) 핸들러 구현:
    - `on_audio_out`: 모델로부터 받은 PCM 데이터를 재생 큐에 삽입.
    - `on_text_out`: 모델이 생성한 텍스트 전사(Transcript)를 로그용으로 수집.
- `send_audio_chunk`: 마이크로부터 입력받은 PCM 데이터를 WebSocket으로 전송.

### 3단계: 실시간 오디오 엔진 및 스페이스바 제어(PTT) 구현
- **Push-to-Talk (PTT) 필수 적용:** 사용자가 **스페이스바를 누르고 있을 때만** 마이크 음성 데이터를 Gemini 서버로 실시간 전송한다.
- **즉각 중단 (Interruption) 구현:** AI가 답변을 출력 중일 때 사용자가 스페이스바를 누르면, 즉시 AI의 오디오 출력을 중단(Mute/Clear)시키고 서버에 중단 신호를 보낸다.
- **입력:** 파일 기반 녹음을 버리고, `pyaudio` 스트림 콜백을 통해 16kHz Mono PCM 데이터를 실시간 캡처하되 스페이스바 상태에 따라 전송 여부를 결정한다.
- **출력:** 모델에서 오는 오디오 조각(Chunks)을 끊김 없이 재생할 수 있는 "연속 재생 버퍼(Continuous Playback Buffer)"를 구현한다.

### 4단계: 대화 관리 및 중단(Interruption) 처리
- **Truncation 구현:** AI가 말하는 도중 사용자가 말을 시작하면, 서버에 중단 신호를 보내고 현재 재생 중인 오디오를 즉시 멈추는 로직 추가.
- `DialogueManager`가 실시간 대화 흐름(비정형 턴)을 처리할 수 있도록 수정.

### 5단계: 피드백 및 옵시디언(Obsidian) 연동
- Live API 세션 종료 후, 실시간으로 수집된 텍스트 전사 데이터를 기반으로 전체 대화 로그를 복원.
- 복원된 로그를 기존 `FeedbackProcessor` 및 `ObsidianWriter`로 전달하여 학습 기록 및 피드백 생성 기능 유지.

## 4. 핵심 기술 사양 (Copilot 참고용)

- **오디오 설정:** 16000Hz, Mono, Linear PCM (int16).
- **통신:** WebSocket (Bidi-streaming).
- **중단 처리:** 사용자의 Voice Activity 감지 시 `session.send(input="...", end_of_model_turn=True)` 등을 통한 제어.

## 5. 성공 기준
1. 사용자의 음성 입력에 AI가 1초 이내로 즉각 응답한다.
2. AI의 목소리가 별도의 TTS 엔진 없이 Gemini에서 직접 생성된다.
3. 대화 종료 후 Obsidian에 로그가 남고 Anki 동기화가 정상 작동한다.
4. 사용자가 원할 때 대화를 시작하고 끊을 수 있는 제어권(PTT)이 유지된다.
