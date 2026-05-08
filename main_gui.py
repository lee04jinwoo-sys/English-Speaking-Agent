import flet as ft
import threading
import asyncio
import time
import json
import random
import os
from config import Config
from core.gemini_multimodal_client import GeminiMultimodalClient
from core.dialogue_manager import DialogueManager
from core.feedback import FeedbackProcessor
from audio.stt_engine import STTEngine
from audio.tts_engine import TTSEngine


# ─────────────────────────────────────────────
#  Design Tokens  (Notion-inspired palette)
# ─────────────────────────────────────────────
COLORS = {
    "bg":           "#FFFFFF",
    "surface":      "#F7F6F3",
    "surface_hover":"#EFEDE9",
    "border":       "#E8E6E1",
    "border_focus": "#C7C3BC",
    "text_primary": "#1A1A1A",
    "text_secondary":"#6B6B6B",
    "text_tertiary": "#9B9B9B",
    "accent":       "#2F2F2F",
    "accent_light": "#F0EEE9",
    "user_bubble":  "#F0EEE9",
    "agent_bubble": "#FFFFFF",
    "red":          "#E03E3E",
    "red_light":    "#FDF2F2",
    "green":        "#0F7B6C",
    "green_light":  "#F0FBF9",
    "orange":       "#D9730D",
    "orange_light": "#FFF3E7",
    "blue":         "#0B6BCB",
    "blue_light":   "#EEF4FF",
    "dot_idle":     "#D3D0CB",
    "dot_active":   "#1A1A1A",
}


# ─────────────────────────────────────────────
#  Typing Indicator  (three animated dots)
# ─────────────────────────────────────────────
class TypingIndicator(ft.Container):
    """Three pulsing dots that animate while the agent is thinking."""

    def __init__(self):
        super().__init__()
        self._running = False
        self._dots: list[ft.Container] = []
        self._thread = None
        
        self._dots = [
            ft.Container(
                width=7, height=7,
                border_radius=4,
                bgcolor=COLORS["dot_idle"],
                animate=ft.Animation(600, ft.AnimationCurve.EASE_IN_OUT),
            )
            for _ in range(3)
        ]
        self.content = ft.Row(self._dots, spacing=5)
        self.padding = ft.Padding.symmetric(horizontal=14, vertical=12)
        self.bgcolor = COLORS["agent_bubble"]
        self.border_radius = ft.BorderRadius.only(
            top_left=2, top_right=12, bottom_left=12, bottom_right=12
        )
        self.border = ft.Border.all(1, COLORS["border"])

    def start(self):
        self._running = True
        self._thread = threading.Thread(target=self._animate, daemon=True)
        self._thread.start()

    def stop(self):
        self._running = False

    def _animate(self):
        idx = 0
        while self._running:
            for i, dot in enumerate(self._dots):
                dot.bgcolor = COLORS["dot_active"] if i == idx % 3 else COLORS["dot_idle"]
            try:
                self.update()
            except Exception:
                break
            idx += 1
            time.sleep(0.35)
        for dot in self._dots:
            dot.bgcolor = COLORS["dot_idle"]
        try:
            self.update()
        except Exception:
            pass


# ─────────────────────────────────────────────
#  Status Badge
# ─────────────────────────────────────────────
STATUS_CONFIGS = {
    "idle":        ("●  Idle",          COLORS["text_tertiary"],  COLORS["surface"]),
    "listening":   ("◉  Listening",     COLORS["red"],            COLORS["red_light"]),
    "processing":  ("◌  Processing",    COLORS["blue"],           COLORS["blue_light"]),
    "thinking":    ("◌  Thinking",      COLORS["blue"],           COLORS["blue_light"]),
    "speaking":    ("♪  Speaking",      COLORS["green"],          COLORS["green_light"]),
    "analyzing":   ("◌  Analyzing",     COLORS["orange"],         COLORS["orange_light"]),
    "complete":    ("✓  Complete",       COLORS["green"],          COLORS["green_light"]),
    "error":       ("✕  Error",         COLORS["red"],            COLORS["red_light"]),
    "initializing":("◌  Connecting",    COLORS["text_secondary"], COLORS["surface"]),
}


def make_status_badge(key: str = "idle") -> ft.Container:
    label, color, bg = STATUS_CONFIGS.get(key, STATUS_CONFIGS["idle"])
    return ft.Container(
        content=ft.Text(label, size=11, color=color, weight="w500"),
        bgcolor=bg,
        border_radius=20,
        padding=ft.Padding.symmetric(horizontal=10, vertical=4),
        border=ft.Border.all(1, COLORS["border"]),
    )


# ─────────────────────────────────────────────
#  Chat Bubble
# ─────────────────────────────────────────────
def make_bubble(text: str, is_user: bool) -> ft.Row:
    bubble = ft.Container(
        content=ft.Text(
            text,
            size=16, 
            color=COLORS["text_primary"],
            selectable=True,
            no_wrap=False,
        ),
        bgcolor=COLORS["user_bubble"] if is_user else COLORS["agent_bubble"],
        border_radius=ft.BorderRadius.only(
            top_left=2 if is_user else 12,
            top_right=12 if is_user else 2,
            bottom_left=12,
            bottom_right=12,
        ),
        border=ft.Border.all(1, COLORS["border"] if not is_user else "transparent"),
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
        width=380,
    )

    name = ft.Text(
        "You" if is_user else "Agent",
        size=12,
        color=COLORS["text_tertiary"],
        weight="w500",
    )

    return ft.Row(
        controls=[
            ft.Column(
                [name, bubble],
                tight=True,
                horizontal_alignment=(
                    ft.CrossAxisAlignment.END if is_user
                    else ft.CrossAxisAlignment.START
                ),
            )
        ],
        alignment=(
            ft.MainAxisAlignment.END if is_user
            else ft.MainAxisAlignment.START
        ),
    )


# ─────────────────────────────────────────────
#  Turn Progress Bar
# ─────────────────────────────────────────────
def make_turn_bar(current: int, total: int) -> ft.Column:
    segments = []
    for i in range(total):
        filled = i < current
        segments.append(
            ft.Container(
                width=None,
                height=3,
                border_radius=2,
                bgcolor=COLORS["accent"] if filled else COLORS["border"],
                expand=True,
                animate=ft.Animation(300, ft.AnimationCurve.EASE_IN_OUT),
            )
        )
    return ft.Column(
        [
            ft.Row(segments, spacing=3),
            ft.Row(
                [
                    ft.Text(f"{current} of {total} turns", size=11, color=COLORS["text_tertiary"]),
                ],
                alignment=ft.MainAxisAlignment.END,
            )
        ],
        spacing=4,
    )


# ─────────────────────────────────────────────
#  Divider helper
# ─────────────────────────────────────────────
def notion_divider() -> ft.Container:
    return ft.Container(height=1, bgcolor=COLORS["border"])


# ─────────────────────────────────────────────
#  Main App
# ─────────────────────────────────────────────
class EnglishSpeakingApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self._configure_page()

        # Core Components
        self.client = GeminiMultimodalClient(api_key=Config.GEMINI_API_KEY)
        self.dialogue_manager = DialogueManager(max_turns=Config.MAX_TURNS)
        self.feedback_processor = FeedbackProcessor()
        self.stt = STTEngine()

        # Voice setup
        self.session_voice = random.choice(Config.VOICE_LIST)
        self.tts = TTSEngine(voice_name=self.session_voice)

        # State
        self.is_recording = False
        self.is_processing = False
        self.user_topic = ""
        self._typing_row: ft.Row | None = None
        self._typing_indicator: TypingIndicator | None = None

        # Key event listener
        self.page.on_keyboard_event = self._on_keyboard_event

        self._show_setup_view()

    def _on_keyboard_event(self, e: ft.KeyboardEvent):
        # Only activate mic in chat view (where _mic_btn exists)
        if hasattr(self, "_mic_btn") and e.key == " " and not self.is_processing:
            asyncio.create_task(self._on_mic_click_async(None))

    # ── Page config ──────────────────────────
    def _configure_page(self):
        self.page.title = "AI English Interviewer"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.bgcolor = COLORS["bg"]
        self.page.window_width = 440
        self.page.window_height = 850
        self.page.window_min_width = 380
        self.page.fonts = {
            "Geist": "https://fonts.gstatic.com/s/geist/v1/gyBhhwUxId7gqsnbRIFmwA.woff2",
        }
        self.page.theme = ft.Theme(font_family="Geist")
        self.page.padding = 0

    def _show_setup_view(self):
        self.page.controls.clear()
        
        topic_input = ft.TextField(
            label="What do you want to talk about? (Optional)",
            hint_text="e.g. Space exploration, My career, Philosophy...",
            border_color=COLORS["border"],
            focused_border_color=COLORS["accent"],
            text_size=14,
            on_submit=lambda e: asyncio.create_task(self._start_chat(topic_input.value))
        )

        setup_content = ft.Container(
            content=ft.Column(
                [
                    ft.Text("Welcome!", size=24, weight="bold", color=COLORS["text_primary"]),
                    ft.Text("Set your topic or just start a random interview.", size=14, color=COLORS["text_secondary"]),
                    ft.Container(height=20),
                    topic_input,
                    ft.Container(height=10),
                    ft.FilledButton(
                        "Start Interview",
                        on_click=lambda e: asyncio.create_task(self._start_chat(topic_input.value)),
                        style=ft.ButtonStyle(
                            bgcolor=COLORS["accent"],
                            color=COLORS["bg"],
                            shape=ft.RoundedRectangleBorder(radius=8),
                        ),
                        height=50,
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=40,
            expand=True,
        )
        self.page.add(setup_content)
        self.page.update()

    async def _start_chat(self, topic):
        self.user_topic = topic
        self.page.controls.clear()
        self._build_ui()
        # Start session ONLY after UI is built
        await self.start_session_async()

    # ── UI Build ─────────────────────────────
    def _build_ui(self):
        # ── Header ───────────────────────────
        self._status_badge = make_status_badge("initializing")
        self._turn_bar_ref = ft.Ref[ft.Column]()

        self._header = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(
                                        "Adaptive AI Interview",
                                        size=16,
                                        weight="w600",
                                        color=COLORS["text_primary"],
                                    ),
                                    ft.Text(
                                        f"Topic: {self.user_topic if self.user_topic else 'AI Choice'}",
                                        size=12,
                                        color=COLORS["text_secondary"],
                                    ),
                                ],
                                expand=True,
                                spacing=2,
                            ),
                            self._status_badge,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    ft.Container(height=12),
                    ft.Container(
                        ref=self._turn_bar_ref,
                        content=make_turn_bar(0, Config.MAX_TURNS),
                    ),
                ],
                spacing=0,
            ),
            padding=ft.Padding(20, 16, 20, 14),
            bgcolor=COLORS["bg"],
        )

        # ── Chat area ────────────────────────
        self._chat_column = ft.Column(
            spacing=12,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )
        self._chat_area = ft.Container(
            content=self._chat_column,
            expand=True,
            padding=ft.Padding.symmetric(horizontal=20, vertical=16),
        )

        # ── Footer ───────────────────────────
        self._mic_icon = ft.Icon(ft.Icons.MIC_ROUNDED, color=COLORS["bg"], size=22)
        self._mic_btn = ft.Container(
            content=self._mic_icon,
            width=52,
            height=52,
            border_radius=26,
            bgcolor=COLORS["accent"],
            alignment=ft.Alignment(0, 0),
            on_click=self._on_mic_click_async,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_IN_OUT),
            ink=True,
        )

        self._footer_hint = ft.Text(
            "Tap the mic or SPACE to speak",
            size=12,
            color=COLORS["text_tertiary"],
        )

        self._footer = ft.Container(
            content=ft.Column(
                [
                    notion_divider(),
                    ft.Container(
                        content=ft.Row(
                            [
                                self._footer_hint,
                                self._mic_btn,
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        ),
                        padding=ft.Padding(20, 14, 20, 20),
                    ),
                ],
                spacing=0,
            ),
            bgcolor=COLORS["bg"],
        )

        # ── Page layout ──────────────────────
        self.page.add(
            ft.Column(
                [
                    self._header,
                    notion_divider(),
                    self._chat_area,
                    self._footer,
                ],
                spacing=0,
                expand=True,
            )
        )
        self.page.update()

    # ── Helpers (Async) ──────────────────────
    async def _set_status_async(self, key: str):
        label, color, bg = STATUS_CONFIGS.get(key, STATUS_CONFIGS["idle"])
        self._status_badge.content.value = label
        self._status_badge.content.color = color
        self._status_badge.bgcolor = bg
        self._footer_hint.value = {
            "idle":         "Tap the mic or SPACE to speak",
            "listening":    "Tap again or SPACE to stop",
            "processing":   "Transcribing…",
            "thinking":     "Agent is thinking…",
            "speaking":     "Agent is speaking…",
            "analyzing":    "Generating feedback…",
            "complete":     "Session complete!",
            "error":        "Something went wrong",
            "initializing": "Setting up session…",
        }.get(key, "")
        self.page.update()

    async def _update_turn_bar_async(self):
        cur = self.dialogue_manager.get_current_turn()
        self._turn_bar_ref.current.content = make_turn_bar(cur, Config.MAX_TURNS)
        self.page.update()

    async def _add_message_async(self, text: str, is_user: bool):
        self._chat_column.controls.append(make_bubble(text, is_user))
        self.page.update()
        await self._chat_column.scroll_to(offset=-1, duration=400)

    # ── Typing indicator ─────────────────────
    async def _show_typing_async(self):
        self._typing_indicator = TypingIndicator()
        self._typing_row = ft.Row(
            [self._typing_indicator],
            alignment=ft.MainAxisAlignment.START,
        )
        self._chat_column.controls.append(self._typing_row)
        self.page.update()
        await self._chat_column.scroll_to(offset=-1, duration=300)
        self._typing_indicator.start()

    async def _hide_typing_async(self):
        if self._typing_indicator:
            self._typing_indicator.stop()
        if self._typing_row and self._typing_row in self._chat_column.controls:
            self._chat_column.controls.remove(self._typing_row)
        self._typing_row = None
        self._typing_indicator = None
        self.page.update()

    # ── Mic button visual state (Async) ───────
    async def _set_mic_recording_async(self, recording: bool):
        if recording:
            self._mic_btn.bgcolor = COLORS["red"]
            self._mic_icon.name = ft.Icons.STOP_ROUNDED
            self._mic_icon.color = COLORS["bg"]
        else:
            self._mic_btn.bgcolor = COLORS["accent"]
            self._mic_icon.name = ft.Icons.MIC_ROUNDED
            self._mic_icon.color = COLORS["bg"]
        self.page.update()

    async def _set_mic_disabled_async(self, disabled: bool):
        self._mic_btn.bgcolor = COLORS["border"] if disabled else (
            COLORS["red"] if self.is_recording else COLORS["accent"]
        )
        self._mic_btn.on_click = None if disabled else self._on_mic_click_async
        self.page.update()

    # ── Session flow (Async) ──────────────────
    async def start_session_async(self):
        await self._set_status_async("initializing")
        
        # Super Concise AI Interviewer Prompt
        topic_clause = f"The user wants to talk about: {self.user_topic}." if self.user_topic else "Pick a random, deep topic."
        system_instruction = (
            "You are a charismatic, very concise AI Interviewer. "
            f"{topic_clause} "
            "STRICT RULE: Your responses MUST be only 2 to 3 sentences long. "
            "Never explain too much. Just acknowledge the user and ask one deep follow-up question. "
            "Your goal is to make the USER do all the talking."
        )
        
        scenario_context = f"AI Interview: {self.user_topic if self.user_topic else 'Random Topic'}"

        if await self.client.start_text_session_async(scenario_context, system_instruction):
            initial_prompt = (
                "Start the interview immediately by asking the first deep question about the topic. "
                "Be brief (max 2 sentences)."
            )
            await self._show_typing_async()
            
            # Streaming initial response
            bubble_row = make_bubble("", is_user=False)
            self._chat_column.controls.append(bubble_row)
            text_control = bubble_row.controls[0].controls[1].content
            
            full_response = ""
            first_chunk = True
            async for chunk in self.client.get_text_response_stream_async(initial_prompt):
                if first_chunk:
                    await self._hide_typing_async()
                    first_chunk = False
                full_response += chunk
                text_control.value = full_response
                self.page.update()
                await self._chat_column.scroll_to(offset=-1, duration=100)

            if full_response:
                self.dialogue_manager.add_agent_response(full_response)
                await self._set_mic_disabled_async(False)
                await self._set_status_async("idle")
                threading.Thread(target=self.tts.speak, args=(full_response,), daemon=True).start()
            else:
                await self._set_status_async("error")
        else:
            await self._set_status_async("error")

    async def _on_mic_click_async(self, e):
        if self.is_processing:
            return

        if not self.is_recording:
            # ── Start recording ──
            self.is_recording = True
            await self._set_mic_recording_async(True)
            await self._set_status_async("listening")
            self.stt.start_recording()
        else:
            # ── Stop recording ──
            self.is_recording = False
            self.is_processing = True
            await self._set_mic_recording_async(False)
            await self._set_mic_disabled_async(True)
            await self._set_status_async("processing")
            # Process in background but await the result
            asyncio.create_task(self._process_turn_async())

    async def _process_turn_async(self):
        # 1. STT
        user_text = await asyncio.to_thread(self.stt.stop_recording_and_recognize)

        if not user_text:
            await self._set_status_async("error")
            self._footer_hint.value = "Could not understand. Try again."
            self.page.update()
            await asyncio.sleep(1.5)
            self.is_processing = False
            await self._set_mic_disabled_async(False)
            await self._set_status_async("idle")
            return

        # 2. Display user message & update turn
        await self._add_message_async(user_text, is_user=True)
        self.dialogue_manager.add_user_utterance(user_text)
        self.dialogue_manager.increment_turn()
        await self._update_turn_bar_async()

        if self.dialogue_manager.check_termination(user_text):
            await self._finish_session_async()
            return

        # 3. Agent response with streaming
        await self._set_status_async("thinking")
        await self._show_typing_async()
        
        # Create empty bubble for streaming
        bubble_row = make_bubble("", is_user=False)
        self._chat_column.controls.append(bubble_row)
        text_control = bubble_row.controls[0].controls[1].content
        
        full_response = ""
        first_chunk = True
        
        async for chunk in self.client.get_text_response_stream_async(user_text):
            if first_chunk:
                await self._hide_typing_async()
                first_chunk = False
            
            full_response += chunk
            text_control.value = full_response
            self.page.update()
            # Scroll as text grows
            await self._chat_column.scroll_to(offset=-1, duration=100)

        if full_response:
            self.dialogue_manager.add_agent_response(full_response)
            await self._set_status_async("speaking")
            # Play TTS in background
            threading.Thread(target=self.tts.speak, args=(full_response,), daemon=True).start()
        else:
            await self._set_status_async("error")

        # 4. Check turn limit
        if not self.dialogue_manager.is_active:
            await self._finish_session_async()
        else:
            await self._set_status_async("idle")
            self.is_processing = False
            await self._set_mic_disabled_async(False)

    async def _finish_session_async(self):
        await self._set_status_async("analyzing")
        await self._set_mic_disabled_async(True)

        user_utterances = self.dialogue_manager.get_user_utterances()
        if user_utterances:
            # Feedback can be slow, run in background
            raw_feedback = await asyncio.to_thread(self.client.generate_feedback, user_utterances)
            if raw_feedback:
                await asyncio.to_thread(
                    self.feedback_processor.process_and_sync, 
                    raw_feedback, "AI Interview"
                )
                await self._set_status_async("complete")
                await self._show_completion_dialog_async()
            else:
                await self._set_status_async("error")
        else:
            await self._set_status_async("complete")

    async def _show_completion_dialog_async(self):
        async def close(e):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                "Session complete",
                size=16,
                weight="w600",
                color=COLORS["text_primary"],
            ),
            content=ft.Column(
                [
                    ft.Container(height=4),
                    ft.Text(
                        "Your feedback has been synced.",
                        size=14,
                        color=COLORS["text_secondary"],
                    ),
                    ft.Container(height=8),
                    ft.Row(
                        [
                            ft.Container(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.STYLE_OUTLINED, size=14,
                                                color=COLORS["orange"]),
                                        ft.Text("Anki", size=12,
                                                color=COLORS["orange"], weight="w500"),
                                    ],
                                    spacing=4,
                                ),
                                bgcolor=COLORS["orange_light"],
                                border_radius=6,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                            ),
                            ft.Container(
                                content=ft.Row(
                                    [
                                        ft.Icon(ft.Icons.DESCRIPTION_OUTLINED, size=14,
                                                color=COLORS["blue"]),
                                        ft.Text("Obsidian", size=12,
                                                color=COLORS["blue"], weight="w500"),
                                    ],
                                    spacing=4,
                                ),
                                bgcolor=COLORS["blue_light"],
                                border_radius=6,
                                padding=ft.Padding.symmetric(horizontal=10, vertical=5),
                            ),
                        ],
                        spacing=8,
                    ),
                ],
                tight=True,
                spacing=0,
            ),
            actions=[
                ft.TextButton(
                    "Done",
                    style=ft.ButtonStyle(color=COLORS["text_primary"]),
                    on_click=close,
                ),
            ],
            bgcolor=COLORS["bg"],
            shape=ft.RoundedRectangleBorder(radius=12),
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()


# ─────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────
async def main(page: ft.Page):
    # App handles its own initial view (Setup)
    EnglishSpeakingApp(page)


if __name__ == "__main__":
    ft.app(target=main)
