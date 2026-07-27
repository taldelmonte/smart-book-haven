from typing import Any

import requests


class AiChatPresenter:
    def __init__(self, view: object, user_role: str) -> None:
        self.view = view
        self.user_role = user_role
        self.view.set_presenter(self)
        self.base_url = "http://127.0.0.1:8000"
        self.chat_url = f"{self.base_url}/api/ai/chat"
        self.history: list[dict[str, str]] = []

    def handle_send_message(self, message: str) -> None:
        cleaned = message.strip()
        if not cleaned:
            return

        self.view.append_message("user", cleaned)
        self.view.clear_input()
        self.view.set_busy(True)

        payload: dict[str, Any] = {
            "message": cleaned,
            "history": self.history,
            "user_role": self.user_role,
        }

        try:
            response = requests.post(self.chat_url, json=payload, timeout=90)
        except requests.exceptions.ConnectionError:
            self.view.set_busy(False)
            self.view.show_error("Backend unreachable.")
            return
        except requests.exceptions.RequestException:
            self.view.set_busy(False)
            self.view.show_error("Network error while contacting AI assistant.")
            return

        self.view.set_busy(False)

        if response.status_code != 200:
            detail = self._extract_error_detail(response)
            self.view.show_error(f"AI request failed ({response.status_code}): {detail}")
            return

        body = response.json()
        reply = str(body.get("reply", ""))
        source = str(body.get("source", "mock"))
        self.history.append({"role": "user", "content": cleaned})
        self.history.append({"role": "assistant", "content": reply})
        self.view.append_message("assistant", reply)
        self.view.show_error(f"Answer source: {source}")

    @staticmethod
    def _extract_error_detail(response: requests.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict) and "detail" in body:
                return str(body["detail"])
        except ValueError:
            pass
        return response.text or "Unknown error"
