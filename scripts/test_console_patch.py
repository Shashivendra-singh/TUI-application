import sys
import rich.console
import threading
import time
import codevigil.core.orchestrator

class UILogger:
    def print(self, *args, **kwargs):
        print("INTERCEPTED:", *args)

ui_console = UILogger()
for mod_name, mod in list(sys.modules.items()):
    if mod_name.startswith("codevigil."):
        if hasattr(mod, "console"):
            mod.console = ui_console

codevigil.core.orchestrator.console.print("Testing 123")
from codevigil.agents.base_agent import console as agent_console
agent_console.print("Agent testing 123")
