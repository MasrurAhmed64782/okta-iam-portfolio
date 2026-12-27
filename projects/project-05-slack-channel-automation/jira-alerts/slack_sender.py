import os
import requests

SLACK_WEBHOOK_URL = os.environ["SLACK_WEBHOOK_URL"]


def send_to_slack(message):
    response = requests.post(SLACK_WEBHOOK_URL, json={"text": message}, timeout=10)
    return response.status_code


if __name__ == "__main__":
    print(send_to_slack("Test alert from Python"))