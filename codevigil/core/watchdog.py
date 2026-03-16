import os
import sys
import subprocess
from pathlib import Path

class SandboxWatchdog:
    """Spawns an external watchdog process to monitor the sandbox lifecycle."""
    
    def start(self, sandbox_path: str, timeout: int = 600) -> subprocess.Popen:
        """
        Spawns watchdog_process.py as a subprocess.
        Returns the Popen handle so the caller can .terminate() it on clean exit.
        """
        current_dir = Path(__file__).parent.resolve()
        script_path = current_dir / "watchdog_process.py"
        
        main_pid = os.getpid()
        
        # We use strict python executable to ensure compatibility
        cmd = [
            sys.executable,
            str(script_path),
            "--pid", str(main_pid),
            "--sandbox-path", str(sandbox_path),
            "--timeout", str(timeout)
        ]
        
        # Spawn detached so it survives if this Python process hangs
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            start_new_session=True  # Detach
        )
        return process
        
    def disarm(self, handle: subprocess.Popen):
        """
        Called on clean scan completion.
        Terminates the watchdog subprocess gracefully.
        """
        try:
            handle.terminate()
            handle.wait(timeout=2)
        except subprocess.TimeoutExpired:
            handle.kill()
        except OSError:
            pass
