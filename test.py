import requests

url = "http://localhost:5678/webhook/b54d73ef-b506-4f10-86e9-f8f84a7a6616"  # use Production URL
payload = [
    {
        "name": "Universities",
        "message": ""
    },
    {
        "name": "Schools",
        "message": "mirzaalirazafsd@gmail.com"
    }
]

response = requests.post(url, json=payload)
print("n8n responded with:", response.text)

print("Holla Amigo!")
