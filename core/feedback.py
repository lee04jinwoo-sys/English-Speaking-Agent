import json
import re
from typing import Any, Dict, List
from integration.obsidian_writer import ObsidianWriter
from integration.anki_sync import AnkiSync
from config import Config

class FeedbackProcessor:
    """Processes Gemini-generated feedback and routes it to storage integrations"""
    
    def __init__(self):
        self.obsidian = ObsidianWriter(Config.OBSIDIAN_LOG_PATH)
        self.anki = AnkiSync()

    def _extract_json(self, text: str) -> List[Dict]:
        """Extract JSON array from a potentially markdown-formatted string"""
        # Remove markdown code blocks if present
        json_match = re.search(r'\[\s*{.*}\s*\]', text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Try direct parse
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            print("Failed to parse feedback JSON")
            return []

    def process_and_sync(self, raw_feedback: str, scenario: str):
        """Parse raw feedback and sync to Obsidian and Anki"""
        feedback_list = self._extract_json(raw_feedback)
        
        if not feedback_list:
            print("No valid feedback items to process.")
            return False

        # 1. Obsidian Sync
        try:
            self.obsidian.append_feedback(feedback_list, scenario)
            print("✅ Synced to Obsidian.")
        except Exception as e:
            print(f"❌ Failed to sync to Obsidian: {e}")

        # 2. Anki Sync
        try:
            results = self.anki.sync_to_anki(feedback_list)
            if results:
                print(f"✅ Synced to Anki: {len(results)} cards added.")
        except Exception as e:
            print(f"❌ Failed to sync to Anki: {e}")
            
        return True
