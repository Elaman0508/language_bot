import requests

url = "https://api.mymemory.translated.net/get"

params = {
    "q": "Hello, how are you?",
    "langpair": "en|ru"
}

response = requests.get(url, params=params, timeout=15)
response.raise_for_status()

data = response.json()

if data.get("responseStatus") == 200:
    print(data["responseData"]["translatedText"])
else:
    print("Ошибка:", data.get("responseDetails"))