import requests

URL = "http://127.0.0.1:8001/api/repositories/12/search/"

queries = [
    "How is add_one implemented?",
    "Where is the application entry point defined?",
    "What function increments a number by one?",
    "How does this project connect to PostgreSQL?",
    "How does the React frontend render components?",
]

for i, query in enumerate(queries, start=1):
    print(f"\n{'=' * 60}")
    print(f"Q{i}: {query}")
    print("=" * 60)

    try:
        response = requests.post(
            URL,
            json={
                "query": query,
                "top_k": 5
            },
            timeout=60,
        )

        print("HTTP Status:", response.status_code)
        print("Response:")

        data = response.json()
        print(data)

    except requests.RequestException as error:
        print("Request failed:", error)