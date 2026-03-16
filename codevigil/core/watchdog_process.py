import argparse
import os
import signal
import sys
import time
import subprocess
import shutil

def is_process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

def main():
    parser = argparse.ArgumentParser(description="CodeVigil Sandbox Watchdog")
    parser.add_argument("--pid", type=int, required=True, help="Main process PID")
    parser.add_argument("--sandbox-path", type=str, required=True, help="Path to tmpfs sandbox")
    parser.add_argument("--timeout", type=int, default=600, help="Max runtime in seconds")
    
    args = parser.parse_args()
    
    pid = args.pid
    sandbox_path = args.sandbox_path
    timeout_seconds = args.timeout
    
    elapsed = 0
    poll_interval = 5
    
    while elapsed < timeout_seconds:
        if not is_process_alive(pid):
            # Main process exited before timeout
            sys.exit(0)
            
        time.sleep(poll_interval)
        elapsed += poll_interval
        
    # Timeout reached
    if is_process_alive(pid):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
            
    # Purge sandbox
    try:
        subprocess.run(["umount", "-f", sandbox_path], check=False, stderr=subprocess.DEVNULL)
    except Exception:
        pass
        
    try:
        shutil.rmtree(sandbox_path, ignore_errors=True)
    except Exception:
        pass
        
    sys.stderr.write("[Watchdog] T_max exceeded. Sandbox purged.\n")
    sys.exit(5)

if __name__ == "__main__":
    main()
