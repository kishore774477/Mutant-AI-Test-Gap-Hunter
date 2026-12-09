import os
import webbrowser
import uvicorn

PORT = int(os.environ.get("MUTANT_PORT", 8320))

if __name__ == "__main__":
    url = f"http://127.0.0.1:{PORT}/web/index.html"
    print(f"Mutant running at {url}")
    if not os.environ.get("QWEN_API_KEY"):
        print("QWEN_API_KEY not set -- the test-gap hunter will use its mechanical boundary-test fallback only.")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    uvicorn.run("mutant.server:app", host="127.0.0.1", port=PORT, reload=False)
