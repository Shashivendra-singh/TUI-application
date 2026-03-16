import sys
import threading
import time

def module_a():
    from rich.console import Console
    console = Console()
    def do_print():
        console.print("Hello from A")
    return do_print, sys.modules[__name__] # wait, no

