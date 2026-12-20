import httpx

# calling ask api to get the result without defining the tool once again, as it also helps to deploy saperately
# what below function is doing is hitting the ask api locally and storing the result

API_URL = "http://localhost:8000/ask"

async def ask_rag(question: str)->str: 
    """this is a rag based application and this tool hits ask api internally"""
    async with httpx.AsyncClient(timeout=60.0) as client:

        response = await client.post(
            API_URL,
            json={
                "question": question
            }
        )
        response.raise_for_status()

        data = response.json()

        return data.get("answer", str(data))

 
