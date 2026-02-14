import requests

url = "https://gigachat.devices.sberbank.ru/api/v1/models"

payload={}
headers = {
  'Accept': 'application/json',
  'Authorization': 'Bearer MDE5YzM2ZjctYTYxNi03MjM3LWFkZDMtMGY3MjAyMDQxODJjOjYwNDFmOWY1LWJlZWItNDBjYy1iMzk5LTkzM2I0MjgxNzg5Mg=='
}

response = requests.request("GET", url, headers=headers, data=payload)

print(response.text)