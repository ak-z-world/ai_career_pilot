import os
import requests
from bs4 import BeautifulSoup
from langchain.tools import tool

class WebSearchTools:
    
    @tool("Search the web for job listings")
    def search_jobs(query: str) -> str:
        """Searches the internet using Serper API for open job listings matching criteria."""
        url = "https://google.serper.dev/search"
        payload = {
            "q": f"{query} hiring salary remote or hybrid",
            "gl": "in",
            "hl": "en"
        }
        headers = {
            'X-API-KEY': os.getenv("SERPER_API_KEY"),
            'Content-Type': 'application/json'
        }
        try:
            response = requests.post(url, headers=headers, json=payload).json()
            results = response.get('organic', [])
            output = []
            for item in results[:5]:
                output.append(f"Title: {item.get('title')}\nLink: {item.get('link')}\nSnippet: {item.get('snippet')}\n---")
            return "\n".join(output)
        except Exception as e:
            return f"Failed to perform search: {str(e)}"

    @tool("Extract text contents from a job description webpage")
    def scrape_job_details(url: str) -> str:
        """Scrapes text details from a raw job page link to get clean JD data."""
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            res = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            
            # Remove scripts and styling elements
            for element in soup(["script", "style", "nav", "footer"]):
                element.decompose()
                
            text = soup.get_text(separator=' ')
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            clean_text = '\n'.join(chunk for chunk in chunks if chunk)
            return clean_text[:4000] # Cap context window size safely
        except Exception as e:
            return f"Failed to retrieve job details: {str(e)}"