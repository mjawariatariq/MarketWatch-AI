import requests
import pydantic
from dotenv import load_dotenv
from pydantic import BaseModel

print(" requests installed:", requests.__version__)
print(" python-dotenv installed")
print(" pydantic installed:", pydantic.__version__)

class Product(BaseModel):
    name: str
    price: int

product = Product(name="Summer Lawn Suit", price=4500)
print(" Pydantic test:", product.name, "-", product.price)
