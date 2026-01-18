import requests

url = "http://127.0.0.1:8001/api/chat"
data = {"question": "How to cancel a reservation?", "conversation_id": "test"}

response = requests.post(url, json=data)
print("Status:", response.status_code)
if response.status_code == 200:
    result = response.json()
    print("Answer:", result["answer"][:200] + "...")
else:
    print("Error:", response.text)