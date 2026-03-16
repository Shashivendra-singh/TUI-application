from textual.app import App, ComposeResult
from textual.widgets import RichLog
from rich.text import Text

class TestApp(App):
    def compose(self) -> ComposeResult:
        r = RichLog()
        yield r
        r.write(Text.from_ansi("\x1b[31mHello\x1b[0m"))

if __name__ == "__main__":
    app = TestApp()
    app.run(headless=True)
