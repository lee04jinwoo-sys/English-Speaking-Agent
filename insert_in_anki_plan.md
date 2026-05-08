# Anki 선택적 문장 추가 시스템 (Selective Review System) 구축 계획

## 1. 목표
대화 종료 후 모든 문장을 자동으로 Anki에 넣는 대신, 사용자가 직접 **(1) 교정된 자신의 문장**과 **(2) AI의 자연스러운 표현**을 선별하여 Anki에 추가할 수 있는 CLI 기반 리뷰 도구를 구축한다.

## 2. 데이터 흐름 (Data Flow)
1. **수집:** 대화 중 생성된 Gemini 피드백과 AI의 응답을 `data/pending_review.json`에 저장한다.
2. **리뷰:** `review_anki.py`를 실행하여 저장된 문장들을 사용자에게 보여준다.
3. **선택:** 사용자가 번호를 입력하여 Anki에 넣을 문장을 선택한다.
4. **전송 및 삭제:** 선택된 문장은 Anki로 전송되고, 검토 완료된 문장은 JSON 파일에서 삭제된다.

## 3. 세부 구현 단계

### 1단계: 데이터 수집 로직 수정 (`core/feedback.py` 및 `main_cli.py`)
- `FeedbackProcessor`: `process_and_sync` 메서드에서 즉시 Anki에 동기화하는 로직을 제거한다.
- 대신, 받은 피드백 데이터를 `data/pending_review.json` 파일에 **추가(Append)** 하는 로직을 구현한다.
- `main_cli.py`: 세션 종료 시 AI가 했던 답변들(Agent Responses) 중 학습 가치가 있는 문장들도 `pending_review.json`에 함께 저장하도록 수정한다.

### 2단계: 리뷰 도구 개발 (`review_anki.py`)
- **기능 1 (로드):** `data/pending_review.json`을 읽어온다.
- **기능 2 (UI):** CLI 화면에 다음 형식으로 문장을 출력한다.
    - `[U]` (User): 원래 문장 -> 교정된 문장 (이유)
    - `[A]` (Agent): AI가 사용한 자연스러운 문장
- **기능 3 (선택):** 사용자로부터 선택할 번호(예: `1, 3, 5`)를 입력받는다.
- **기능 4 (번역):** (필요시) 선택된 문장에 대해 Gemini를 사용해 자연스러운 한국어 해설을 생성한다.
- **기능 5 (Anki 전송):** `AnkiSync`를 사용하여 `English Sentence` 모델의 `문장`, `해설` 필드에 맞춰 카드를 생성한다.
- **기능 6 (정리):** 검토한 문장들을 파일에서 삭제하여 중복 노출을 방지한다.

### 3단계: 자동 실행 연동
- `main_cli.py` 세션 종료 시, `subprocess`를 사용하여 `review_anki.py`가 자동으로 실행되도록 설정한다.
- 사용자는 원할 때 언제든 `python review_anki.py`를 직접 실행하여 밀린 문장들을 처리할 수 있다.

## 4. Anki 카드 명세 (Anki Manager 호환)
- **Deck:** `1. Language::1.1. English::Sentence`
- **Model:** `English Sentence`
- **Fields:**
    - `문장`: 학습할 영어 문장 (교정된 문장 또는 AI 문장)
    - `해설`: 해당 문장의 한국어 번역 및 부가 설명

## 5. 핵심 로직 예시 (Copilot 참고용)

```python
# pending_review.json 구조 예시
[
  {
    "type": "user_correction",
    "original": "I want refund.",
    "correction": "I'd like to get a refund.",
    "explanation": "More polite and natural.",
    "translation": "환불받고 싶습니다."
  },
  {
    "type": "agent_expression",
    "sentence": "Certainly, I can help you with that refund right away.",
    "translation": "네, 그 환불 처리를 바로 도와드리겠습니다."
  }
]
```

## 6. 성공 기준
1. 대화 종료 후 `review_anki.py`가 자동으로 실행된다.
2. 사용자가 번호를 입력하여 원하는 문장만 골라낼 수 있다.
3. 선택된 문장이 Anki의 지정된 덱과 모델로 정확히 전송된다.
4. 한 번 훑어본 문장은 다시 나타나지 않는다.
