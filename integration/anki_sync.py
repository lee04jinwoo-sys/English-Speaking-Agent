import requests
import json
from config import Config

class AnkiSync:
    def __init__(self, url=Config.ANKI_URL):
        self.url = url

    def _invoke(self, action, **params):
        try:
            response = requests.post(self.url, json={
                'action': action,
                'version': 6,
                'params': params
            }).json()
            if len(response) != 2:
                raise Exception('response has an unexpected number of fields')
            if 'error' not in response:
                raise Exception('response is missing required error field')
            if 'result' not in response:
                raise Exception('response is missing required result field')
            if response['error'] is not None:
                raise Exception(response['error'])
            return response['result']
        except Exception as e:
            print(f"AnkiConnect Error: {e}")
            return None

    def sync_to_anki(self, feedback_list):
        """
        feedback_list: List of dicts with 'original', 'reason', 'corrections'
        """
        notes = []
        for item in feedback_list:
            original = item.get('original', '')
            reason = item.get('reason', '')
            corrections = item.get('corrections', [])
            
            # Anki 카드 형식에 맞춰 필드 구성 (사용자 환경에 따라 필드명은 다를 수 있음)
            # 여기서는 'English Sentence' 모델의 '문장', '해설' 필드를 가정
            correction_text = "<br>".join([f"• {c}" for c in corrections])
            explanation = f"<b>Reason:</b> {reason}<br><br><b>Corrections:</b><br>{correction_text}"
            
            notes.append({
                "deckName": Config.ANKI_DECK_SENTENCE,
                "modelName": Config.ANKI_MODEL_SENTENCE,
                "fields": {
                    "문장": original,
                    "해설": explanation
                },
                "options": {
                    "allowDuplicate": False
                },
                "tags": ["english_speaking_agent"]
            })

        if notes:
            return self._invoke('addNotes', notes=notes)
        return []
