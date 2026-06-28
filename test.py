import os
from dotenv import load_dotenv
from langchain_community.tools import BraveSearch

load_dotenv()

api_key = os.getenv("BRAVE_API_KEY")

tool = BraveSearch.from_api_key(api_key=api_key, search_kwargs={"count": 3})

result = tool.run("obama middle name")

print(result)
