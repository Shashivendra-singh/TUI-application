import sys
import rich.console
from rich.text import Text

captured = []

class UILogger:
    def __init__(self):
        self._dummy = rich.console.Console(force_terminal=True, color_system="standard", width=80)
    def print(self, *args, **kwargs):
        with self._dummy.capture() as cap:
            self._dummy.print(*args, **kwargs)
        text_str = cap.get()
        captured.append(text_str)

ui_console = UILogger()
import codevigil.core.orchestrator
import codevigil.agents.base_agent

for mod_name, mod in list(sys.modules.items()):
    if mod_name.startswith("codevigil."):
        if hasattr(mod, "console"):
            mod.console = ui_console

codevigil.core.orchestrator.console.print("Testing 1")
codevigil.agents.base_agent.console.print("Testing 2")

print(repr(captured))
