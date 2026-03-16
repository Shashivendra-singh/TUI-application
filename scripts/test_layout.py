
from textual.app import App, ComposeResult
from codevigil.tui.screens.chat_screen import ChatScreen
class TestApp(App):
    CSS_PATH = "codevigil/tui/chat.tcss"
    def on_mount(self):
        self.push_screen(ChatScreen())
if __name__ == "__main__":
    app = TestApp()
    app.run()
