import sys
import rich.console
import threading
import time

# Simulate module A
from rich.console import Console
console = Console()

def run_a():
    console.print("Module A print")

# Simulate module B
class UILogger:
    def print(self, *args, **kwargs):
        print("INTERCEPTED:", *args)

ui_console = UILogger()
import test_a_mod
for name, mod in list(sys.modules.items()):
    if hasattr(mod, "console"):
        mod.console = ui_console

test_a_mod.run_a()
