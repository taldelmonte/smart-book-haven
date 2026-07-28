from typing import Any

import requests

from models.session import UserSession


class LoginPresenter:
    def __init__(self, view: object) -> None:
        self.view = view
        self.view.set_presenter(self)
        self.base_url = "http://127.0.0.1:8000"
        self.login_url = f"{self.base_url}/api/auth/login"
        self.register_url = f"{self.base_url}/api/auth/register"
        self.session: UserSession | None = None

    def handle_login(self, username: str, password: str) -> None:
        if not username.strip() or not password:
            self.view.show_error("Username and password are required.")
            return

        payload = {"username": username.strip(), "password": password}
        response = self._post(self.login_url, payload)
        if response is None:
            return

        if response.status_code == 200:
            self._complete_login(response.json())
            return

        detail = self._extract_error_detail(response)
        self.view.show_error(f"Login failed ({response.status_code}): {detail}")

    def handle_register(self, username: str, password: str, role: str) -> None:
        if len(username.strip()) < 3:
            self.view.show_error("Username must be at least 3 characters.")
            return
        if len(password) < 6:
            self.view.show_error("Password must be at least 6 characters.")
            return

        payload = {
            "username": username.strip(),
            "password": password,
            "role": role,
        }
        response = self._post(self.register_url, payload)
        if response is None:
            return

        if response.status_code == 201:
            self.view.show_success("Registration successful! You can now log in.")
            return

        detail = self._extract_error_detail(response)
        self.view.show_error(f"Registration failed ({response.status_code}): {detail}")

    def _complete_login(self, body: dict[str, Any]) -> None:
        self.session = UserSession(
            access_token=str(body["access_token"]),
            user_id=str(body.get("user_id", body.get("aggregate_id", ""))),
            username=str(body["username"]),
            role=str(body["role"]),
        )
        self.view.show_success("Successfully logged in!")
        self.view.accept()

    def _post(self, url: str, payload: dict[str, Any]) -> requests.Response | None:
        try:
            return requests.post(url, json=payload, timeout=10)
        except requests.exceptions.ConnectionError:
            self.view.show_error(
                "Backend unreachable. Start the API server with: "
                "py -3.13 -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"
            )
            return None

    @staticmethod
    def _extract_error_detail(response: requests.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict) and "detail" in body:
                detail = body["detail"]
                if isinstance(detail, list):
                    return "; ".join(str(item) for item in detail)
                return str(detail)
        except ValueError:
            pass
        return response.text or "Unknown error"
