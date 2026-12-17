import time
import json
import requests
from pydantic import BaseModel

ASSIGN_URL = "https://evaluations.42berlin.de/backend/intra/teams/assign/"
REFRESH_URL = "https://evaluations.42berlin.de/backend/api/accounts/token/refresh/"
INTERVAL_SECONDS = 5

class ReqBody(BaseModel):
    team_id: int
    project_name: str

class Cookies(BaseModel):
    sessionid: str
    csrftoken: str
    access_token: str
    refresh_token: str


def get_payload() -> ReqBody:
    payload = input("Paste request payload: ")
    return ReqBody(**json.loads(payload))

def get_cookies() -> Cookies:
    cookie = input("Paste Cookie header: ")
    values = cookie.split(":")
    values = cookie.split("; ")
    return Cookies(**{v.split("=")[0]: v.split("=")[1] for v in values})

def make_session(tokens: Cookies) -> requests.Session:
    s = requests.Session()
    s.cookies.set("sessionid", tokens.sessionid, domain="evaluations.42berlin.de")
    s.cookies.set("csrftoken", tokens.csrftoken, domain="evaluations.42berlin.de")
    s.cookies.set("access_token", tokens.access_token, domain="evaluations.42berlin.de")
    s.cookies.set("refresh_token", tokens.refresh_token, domain="evaluations.42berlin.de")
    s.headers.update({
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "X-CSRFToken": tokens.csrftoken,
        "Origin": "https://evaluations.42berlin.de",
        "Referer": "https://evaluations.42berlin.de/profile",
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36",
    })
    return s

def refresh_token(session: requests.Session, cookies: Cookies) -> bool:
    print("   Refreshing...")

    res = session.post(REFRESH_URL)
    if res.status_code == 200:
        for cookie in res.cookies:
            if cookie.name == "access_token" and cookie.value:
                cookies.access_token = cookie.value
                print(f"   New access_token: {cookies.access_token}")
            elif cookie.name == "refresh_token" and cookie.value:
                cookies.refresh_token = cookie.value
                print(f"   New refresh_token: {cookies.refresh_token}")
        print("   Refreshed token.")
        return True
    else:
        print("   Failed to refresh token.")
        return False

def main():
    payload = get_payload()
    cookies = get_cookies()

    payload_json = payload.model_dump(mode="json")

    max_requests = 0
    count = 0

    while True:
        try:
            session = make_session(cookies)
            res = session.post(ASSIGN_URL, json=payload_json)
            count += 1
            print(f"[{count}] HTTP {res.status_code} — {res.text[:200]}")

            if res.status_code == 200:
                print("✓ Success! Stopping.")
                break

            if res.status_code == 401:
                print("\n⚠️  Token expired.")
                if not refresh_token(session, cookies):
                    print("   Stopping.")
                    break
                continue

        except Exception as e:
            print(f"[{count}] Error: {e}")

        if max_requests > 0 and count >= max_requests:
            print("Reached max requests. Stopping.")
            break

        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
