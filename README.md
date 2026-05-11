# 🎙️ English Speaking Agent (영어 회화 에이전트)

[English](#english) | [한국어](#한국어)

---

## 한국어

Google의 **Gemini 멀티모달 AI**를 활용한 지능형 영어 회화 튜터링 시스템입니다. 음성 인식(STT), 고품질 음성 합성(TTS), 그리고 안키(Anki) 및 옵시디언(Obsidian)과의 자동 학습 동기화를 통합하여 자연스러운 회화 연습 환경을 제공합니다.

### ✨ 주요 기능

#### 1. 실시간 멀티모달 대화
*   **음성 상호작용**: AI에게 자연스럽게 말을 걸면, AI가 문맥을 이해하고 사람과 유사한 목소리로 응답합니다.
*   **동적 시나리오**: 커피 주문하기, 면접 준비, 일상 대화 등 다양한 실생활 상황을 연습할 수 있습니다.
*   **Gemini 기반 브레인**: 높은 수준의 문맥 이해력으로 자연스러운 대화 흐름을 유지합니다.

#### 2. 종합적인 피드백 및 학습
*   **자동 분석**: 각 세션이 끝나면 AI가 문법, 어휘, 자연스러움에 대한 피드백을 제공합니다.
*   **안키(Anki) 동기화**: 대화 중 배운 새로운 표현과 교정된 문장을 안키 덱에 자동으로 추가하여 장기 기억을 돕습니다.
*   **옵시디언(Obsidian) 기록**: 대화 내용과 피드백의 상세 이력을 옵시디언 금고에 저장합니다.

#### 3. 현대적인 사용자 인터페이스
*   **Flet 기반 GUI**: 노션(Notion) 스타일의 깔끔한 데스크톱 애플리케이션으로 집중력 있는 학습 환경을 제공합니다.
*   **인터랙티브 CLI**: 빠르고 간편한 사용을 선호하는 사용자를 위한 터미널 인터페이스를 지원합니다.

### 🚀 시작하기

#### 필수 조건
*   Python 3.10+
*   Google Gemini API Key ([Google AI Studio](https://aistudio.google.com/app/apikey)에서 발급 가능)
*   [Anki](https://apps.ankiweb.net/) + [AnkiConnect](https://ankiweb.net/shared/info/2055405234) (선택 사항, 동기화용)

#### 설치 및 실행
1.  저장소 클론 및 이동:
    ```bash
    git clone https://github.com/lee04jinwoo-sys/English-Speaking-Agent.git
    cd "English Speaking Agent"
    ```
2.  가상 환경 설정 및 패키지 설치:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```
3.  환경 설정:
    ```bash
    cp .env.template .env
    # .env 파일을 열어 GEMINI_API_KEY를 추가합니다.
    ```
4.  애플리케이션 실행:
    ```bash
    # GUI 버전 실행
    python main_gui.py

    # CLI 버전 실행
    python main_cli.py
    ```

---

## English

English Speaking Agent is an intelligent English conversation tutoring system that leverages Google's **Gemini Multimodal AI**. It provides a natural conversation environment by integrating Speech-to-Text (STT), high-quality Text-to-Speech (TTS), and automated learning synchronization with Anki and Obsidian.

### ✨ Key Features

#### 1. Real-time Multimodal Conversation
*   **Voice Interaction**: Speak naturally to the AI; it listens, understands context, and responds with human-like voices.
*   **Dynamic Scenarios**: Practice various real-life situations (Ordering coffee, Job interviews, Casual talk, etc.).
*   **Gemini-Powered Brain**: High-context understanding and natural dialogue flow.

#### 2. Comprehensive Feedback & Learning
*   **Automated Analysis**: At the end of each session, the AI provides feedback on your grammar, vocabulary, and naturalness.
*   **Anki Synchronization**: Automatically adds new expressions and corrections to your Anki decks for long-term retention.
*   **Obsidian Logging**: Maintains a detailed history of your conversations and feedback in your Obsidian vault.

#### 3. Modern User Interface
*   **Flet-based GUI**: A clean, Notion-inspired desktop application for a focused learning experience.
*   **Interactive CLI**: For those who prefer the speed and simplicity of the terminal.

### 🚀 Getting Started

#### Prerequisites
*   Python 3.10+
*   Google Gemini API Key (Available via [Google AI Studio](https://aistudio.google.com/app/apikey))
*   [Anki](https://apps.ankiweb.net/) + [AnkiConnect](https://ankiweb.net/shared/info/2055405234) (Optional, for syncing)

#### Installation & Usage
1.  Clone the repository:
    ```bash
    git clone https://github.com/lee04jinwoo-sys/English-Speaking-Agent.git
    cd "English Speaking Agent"
    ```
2.  Set up a virtual environment and install dependencies:
    ```bash
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```
3.  Configure your environment:
    ```bash
    cp .env.template .env
    # Open .env and add your GEMINI_API_KEY
    ```
4.  Run the application:
    ```bash
    # To run the GUI application
    python main_gui.py

    # To run the CLI version
    python main_cli.py
    ```
