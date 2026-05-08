# 🎙️ English Speaking Agent: Multimodal AI Tutor

English Speaking Agent is an intelligent English conversation tutoring system that leverages Google's **Gemini Multimodal AI**. It provides a natural conversation environment by integrating Speech-to-Text (STT), high-quality Text-to-Speech (TTS), and automated learning synchronization with Anki and Obsidian.

## ✨ Key Features

### 1. Real-time Multimodal Conversation
*   **Voice Interaction**: Speak naturally to the AI; it listens, understands context, and responds with human-like voices.
*   **Dynamic Scenarios**: Practice various real-life situations (Ordering coffee, Job interviews, Casual talk, etc.).
*   **Gemini-Powered Brain**: High-context understanding and natural dialogue flow.

### 2. Comprehensive Feedback & Learning
*   **Automated Analysis**: At the end of each session, the AI provides feedback on your grammar, vocabulary, and naturalness.
*   **Anki Synchronization**: Automatically adds new expressions and corrections to your Anki decks for long-term retention.
*   **Obsidian Logging**: Maintains a detailed history of your conversations and feedback in your Obsidian vault.

### 3. Modern User Interface
*   **Flet-based GUI**: A clean, Notion-inspired desktop application for a focused learning experience.
*   **Interactive CLI**: For those who prefer the speed and simplicity of the terminal.

## 🛠 Project Structure
```text
English Speaking Agent/
├── main_gui.py          # Desktop application (Flet)
├── main_cli.py          # Terminal-based interface
├── core/                # Dialogue management, Gemini client, Feedback logic
├── audio/               # STT (Speech-to-Text) and TTS (Text-to-Speech) engines
├── integration/         # Anki (AnkiConnect) and Obsidian sync modules
├── data/                # Conversation scenarios and system prompts
└── config.py            # Global settings and environment configuration
```

## 🚀 Getting Started

### Prerequisites
*   Python 3.10+
*   Google Gemini API Key (Available via [Google AI Studio](https://aistudio.google.com/app/apikey))
*   [Anki](https://apps.ankiweb.net/) + [AnkiConnect](https://ankiweb.net/shared/info/2055405234) (Optional, for syncing)

### Installation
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

### Usage
Choose your preferred interface:
```bash
# To run the GUI application
python main_gui.py

# To run the CLI version
python main_cli.py
```

## 📄 License
This project is for personal educational use.
