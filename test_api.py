import requests
import json

# Test the search to book flow question
url = "http://127.0.0.1:8000/api/chat"
data = {
    "question": "explain me entire search to book flow",
    "conversation_id": "test-flow"
}

try:
    response = requests.post(url, json=data)
    print("Status Code:", response.status_code)
    print("Response:")
    result = response.json()
    print("Answer:")
    print(result.get("answer", "No answer found"))
    print("\nConfidence:", result.get("confidence", "unknown"))
    print("Sources:", len(result.get("sources", [])))
except Exception as e:
    print(f"Error: {e}")