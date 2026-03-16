"""
codevigil/server/webhook_server.py — FastAPI Webhook server for codevigil.
Runs independently of the TUI.
"""

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
import hmac, hashlib, asyncio, os

app = FastAPI(title="CodeVigil Webhook Server")

# Semaphore for concurrency protection
scan_semaphore = asyncio.Semaphore(3)

@app.post("/webhook/github")
async def github_webhook(
  request: Request,
  x_hub_signature_256: str = Header(None)
):
  """
  Receives GitHub pull_request webhook events.
  Validates signature, then queues the scan.
  """
  try:
    body = await request.body()
    
    # Validate webhook signature
    secret = os.getenv("GITHUB_WEBHOOK_SECRET", "")
    if secret:
      expected = "sha256=" + hmac.new(
        secret.encode(), body, hashlib.sha256
      ).hexdigest()
      if not hmac.compare_digest(expected, x_hub_signature_256 or ""):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    payload = await request.json()
    action  = payload.get("action")
    
    # Only trigger on these events
    if action not in ["opened", "synchronize", "ready_for_review"]:
      return {"status": "skipped", "reason": f"action={action}"}
    
    # Extract PR details
    pr      = payload["pull_request"]
    repo    = payload["repository"]["full_name"]
    pr_num  = pr["number"]
    clone   = pr["head"]["repo"]["clone_url"]
    branch  = pr["head"]["ref"]
    sha     = pr["head"]["sha"]
    
    # Queue the scan (run in background, don't block webhook)
    if scan_semaphore.locked():
        return {"status": "dropped", "reason": "capacity"}
        
    asyncio.create_task(
      run_pr_scan_with_semaphore(repo, pr_num, clone, branch, sha)
    )
    
    return {"status": "queued", "pr": pr_num, "repo": repo}
  except HTTPException:
    raise
  except Exception as e:
    import logging
    logging.getLogger("uvicorn.error").error(f"Webhook error: {e}", exc_info=True)
    return JSONResponse(status_code=500, content={"error": "Internal server error", "detail": str(e)[:200]})


async def run_pr_scan_with_semaphore(repo: str, pr_num: int, clone_url: str, branch: str, sha: str):
    async with scan_semaphore:
        await run_pr_scan(repo, pr_num, clone_url, branch, sha)


async def run_pr_scan(repo: str, pr_num: int, 
                      clone_url: str, branch: str, sha: str):
  """
  Clones the PR branch, runs CodeVigil scan, posts results.
  Runs as a background asyncio task.
  """
  import tempfile, subprocess
  from ..core.orchestrator import CodeVigilOrchestrator
  from ..integrations.github_reporter import GitHubReporter
  import sys
  
  token = os.getenv("GITHUB_TOKEN")
  reporter = GitHubReporter(token, repo, pr_num) if token else None

  try:
      if reporter:
          try:
              reporter._pr.create_issue_comment("Review in progress...")
          except:
              pass
              
      with tempfile.TemporaryDirectory() as tmpdir:
        # Clone only the PR branch (shallow, fast)
        subprocess.run([
          "git", "clone", "--depth=1", 
          "--branch", branch, clone_url, tmpdir
        ], check=True, timeout=120)
        
        # Run the scan
        orchestrator = CodeVigilOrchestrator(
            target_path=tmpdir,
            diff_base="origin/main"
        )
        scan_result = await orchestrator.run_scan()
        
        # Post results to GitHub
        if reporter:
          reporter.post_review(scan_result, sha)
          
  except Exception as e:
      print(f"Error in background scan: {e}", file=sys.stderr)
      if reporter:
          try:
              reporter._pr.create_issue_comment(f"CodeVigil internal error: {e}")
          except:
              pass

@app.get("/health")
async def health():
  return {"status": "ok", "service": "codevigil-webhook"}
