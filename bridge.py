import json
import urllib.request
from http.server import HTTPServer, BaseHTTPRequestHandler

MM_URL = "http://mattermost:8065"
HOOK = f"{MM_URL}/hooks/39ck1cifdid8txf6411bawoq5r"

def send_to_mm(text):
    try:
        req = urllib.request.Request(HOOK, data=json.dumps({"text": text}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req) as resp:
            return resp.status
    except Exception:
        # Fallback: публикация напрямую через REST API в Town Square
        login_req = urllib.request.Request(f"{MM_URL}/api/v4/users/login", data=json.dumps({"login_id": "instable", "password": "InStable0072"}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(login_req) as r:
            token = r.headers.get("Token")
        auth = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        team = json.loads(urllib.request.urlopen(urllib.request.Request(f"{MM_URL}/api/v4/teams/name/devops", headers=auth)).read())
        chan = json.loads(urllib.request.urlopen(urllib.request.Request(f"{MM_URL}/api/v4/teams/{team['id']}/channels/name/town-square", headers=auth)).read())
        post_req = urllib.request.Request(f"{MM_URL}/api/v4/posts", data=json.dumps({"channel_id": chan["id"], "message": text}).encode(), headers=auth)
        with urllib.request.urlopen(post_req) as r:
            return r.status

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8", errors="ignore")
        text = "Alert from Grafana"
        try:
            data = json.loads(body)
            status = str(data.get("status", "FIRING")).upper()
            alerts = data.get("alerts") or []
            if alerts:
                lines = []
                for a in alerts:
                    name = a.get("labels", {}).get("alertname", "Alert")
                    summary = a.get("annotations", {}).get("summary") or a.get("annotations", {}).get("description") or ""
                    lines.append(f"**[{status}] {name}** {summary}".strip())
                text = "\n".join(lines)
            elif data.get("message"):
                text = str(data["message"]).strip() or text
        except Exception:
            pass

        send_to_mm(text)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

HTTPServer(("0.0.0.0", 8089), Handler).serve_forever()
