"""연습 사이트에 첫 요청을 보내고 응답을 들여다본다."""
import requests

URL = "https://crawlingstudy-dd3c9.web.app/01/"


def main():
    response = requests.get(URL, timeout=10)
    print("상태 코드:", response.status_code)
    print("content-type:", response.headers["content-type"])
    print("본문 글자 수:", len(response.text))
    print("본문 앞 200자:")
    print(response.text[:200])


if __name__ == "__main__":
    main()
