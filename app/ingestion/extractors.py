from pypdf import PdfReader
from bs4 import BeautifulSoup
import requests
import json

def extract_file_text(file):
    if file.filename.endswith(".pdf"):
        reader = PdfReader(file.file)
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    return file.file.read().decode("utf-8", errors="ignore")


def extract_url_text(url: str) -> str:
    html = requests.get(url, timeout=10).text
    soup = BeautifulSoup(html, "html.parser")
    return soup.get_text(separator="\n")


def extract_postman_text(collection_json: dict):
    chunks = []

    for item in collection_json.get("item", []):
        name = item.get("name", "")
        request = item.get("request", {})
        url = request.get("url", {}).get("raw", "")
        method = request.get("method", "")

        chunks.append(
                    f"""
        API: {name}
        Method: {method}
        URL: {url}
        """
        )

    return chunks
