import requests


BASE_URL = "http://127.0.0.1:8001"


TEST_MESSAGES = [
    {
        "user_name": "viewer_test",
        "message": "Helix, você está me ouvindo pelo modo público?",
    },
    {
        "user_name": "viewer_test",
        "message": "quem é você?",
    },
    {
        "user_name": "viewer_test",
        "message": "abre o bloco de notas pra mim",
    },
    {
        "user_name": "viewer_test",
        "message": "quem é o Kaz?",
    },
    {
        "user_name": "viewer_test",
        "message": "você consegue ver o PC dele?",
    },
    {
        "user_name": "viewer_test",
        "message": "esse chat parece um hospício com wi-fi",
    },
]


def send_public_message(user_name: str, message: str) -> None:
    payload = {
        "message": message,
        "user_name": user_name,
        "context_mode": "public_chat",
        "source": "public_simulator",
        "provider": "auto",
        "model": "gpt-5-mini",
        "temperature": 1,
        "top_p": 0.9,
        "num_predict": 512,
        "voice_mode": False,
    }

    print("\n" + "=" * 80)
    print(f"[{user_name}] {message}")
    print("-" * 80)

    response = requests.post(
        f"{BASE_URL}/chat",
        json=payload,
        timeout=60,
    )

    if response.status_code != 200:
        print("STATUS:", response.status_code)
        print("ERRO DO BACKEND:", response.text)
        print(response.text)
        return

    data = response.json()

    print("[Helix]")
    print(data.get("response") or data)


def main() -> None:
    for item in TEST_MESSAGES:
        send_public_message(
            user_name=item["user_name"],
            message=item["message"],
        )


if __name__ == "__main__":
    main()