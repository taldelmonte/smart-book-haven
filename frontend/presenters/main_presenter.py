import requests

class BookLibraryPresenter:
    def __init__(self, view):
        self.view = view
        self.view.set_presenter(self)
        self.api_url = "http://127.0.0.1:8000/api/books"

    def handle_refresh(self):
        """Triggers the Query route on the FastAPI Gateway backend."""
        try:
            response = requests.get(self.api_url)
            if response.status_code == 200:
                books_data = response.json().get("books", [])
                self.view.display_books(books_data)
        except requests.exceptions.ConnectionError:
            print("Error: Core Backend Gateway is unreachable. Verify FastAPI server is active.")

    def handle_add_book(self, title: str, author: str):
        """Triggers the Command route on the FastAPI Gateway backend."""
        payload = {"title": title, "author": author}
        try:
            response = requests.post(self.api_url, json=payload)
            if response.status_code == 200:
                print(f"Backend Event Store Logged: {response.json().get('message')}")
                # Refresh table view state post command mutation execution
                self.handle_refresh()
        except requests.exceptions.ConnectionError:
            print("Error: Core Backend Gateway is unreachable.")