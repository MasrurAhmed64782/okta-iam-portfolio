ALERT_PRIORITIES = ["Highest", "High"]
JIRA_SITE = "https://identity-automation-demo.atlassian.net"


def should_alert(ticket):
    priority = ticket["fields"]["priority"]["name"]
    return priority in ALERT_PRIORITIES


def build_message(ticket):
    key = ticket["key"]
    summary = ticket["fields"]["summary"]
    priority = ticket["fields"]["priority"]["name"]
    summary = summary.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f":rotating_light: *{priority} priority ticket: {key}*\n{summary}\n{JIRA_SITE}/browse/{key}"


if __name__ == "__main__":
    urgent = {"key": "IT-100", "fields": {"summary": "VPN is down", "priority": {"name": "High"}}}
    minor = {"key": "IT-101", "fields": {"summary": "New mouse", "priority": {"name": "Low"}}}
    print(should_alert(urgent), should_alert(minor))
    print(build_message(urgent))