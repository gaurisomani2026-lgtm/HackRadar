import os
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("TINYFISH_API_KEY")
print("Key found!" if key else "Key NOT found")