"""Dev tool: capture dashboard screenshots at an exact viewport via Chrome DevTools.

    python frontend_dashboard_ui/tools/capture.py <url> <out.png> <width> <height> [full]

Used only for design review; not needed to run the dashboard.
"""
import base64, json, subprocess, sys, tempfile, time, urllib.request

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def main(url, out, w, h, full=False):
    port = 9333
    prof = tempfile.mkdtemp()
    p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={port}", f"--user-data-dir={prof}",
                          "--hide-scrollbars", "--disable-gpu", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
                break
            except Exception:
                time.sleep(0.2)
        ws = websocket.create_connection([t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"], timeout=60)
        n = [0]

        def cmd(method, **params):
            n[0] += 1
            ws.send(json.dumps({"id": n[0], "method": method, "params": params}))
            while True:
                m = json.loads(ws.recv())
                if m.get("id") == n[0]:
                    return m.get("result", {})

        cmd("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=w < 600)
        cmd("Page.enable")
        cmd("Page.navigate", url=url)
        # wait until the active view has rendered (no loading placeholder), max 40 s
        for _ in range(80):
            time.sleep(0.5)
            done = cmd("Runtime.evaluate", returnByValue=True,
                       expression="!!document.querySelector('.view.on') && !document.querySelector('.view.on .loading')")
            if done.get("result", {}).get("value"):
                break
        time.sleep(1.5)  # let the numeral's cell transition settle
        if full:
            height = cmd("Runtime.evaluate", expression="document.documentElement.scrollHeight", returnByValue=True)["result"]["value"]
            cmd("Emulation.setDeviceMetricsOverride", width=w, height=int(height), deviceScaleFactor=1, mobile=w < 600)
            time.sleep(1.5)
        overflow = cmd("Runtime.evaluate", expression="document.documentElement.scrollWidth", returnByValue=True)["result"]["value"]
        data = cmd("Page.captureScreenshot", format="png")["data"]
        open(out, "wb").write(base64.b64decode(data))
        print(f"{out}: viewport {w}x{h}, document scrollWidth {overflow}")
    finally:
        p.kill()


if __name__ == "__main__":
    a = sys.argv
    main(a[1], a[2], int(a[3]), int(a[4]), len(a) > 5)
