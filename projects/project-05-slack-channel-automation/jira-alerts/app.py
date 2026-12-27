import hashlib
import hmac
import os

from flask import Flask, request

from slack_sender import send_to_slack
from ticket_rules import build_message, should_alert

JIRA_WEBHOOK_SECRET = os.environ["JIRA_WEBHOOK_SECRET"]

app = Flask(__name__)


def is_from_jira(body, signature):
    digest = hmac.new(JIRA_WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", signature)


@app.post("/jira")
def receive_ticket():
    signature = request.headers.get("X-Hub-Signature", "")
    if not is_from_jira(request.get_data(), signature):
        print("Rejected: signature did not match")
        return "Not allowed", 401

    ticket = request.get_json()["issue"]
    if not should_alert(ticket):
        print(f"{ticket['key']}: no alert needed")
        return "No alert needed", 200

    status = send_to_slack(build_message(ticket))
    print(f"{ticket['key']}: alert sent, Slack returned {status}")
    return "Alert sent", 200


if __name__ == "__main__":
    app.run(port=5000)