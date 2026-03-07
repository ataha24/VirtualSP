import asyncio
import httpx

async def test():
    async with httpx.AsyncClient() as client:
        # Get cases
        resp = await client.get("http://localhost:8001/api/cases")
        cases = resp.json()["cases"]
        case_id = cases[0]["case_id"]
        
        # Start session
        resp = await client.post("http://localhost:8001/api/session/start", json={"case_id": case_id, "trainee_id": "test"})
        data = resp.json()
        session_id = data["session_id"]
        
        # Turn
        await client.post("http://localhost:8001/api/session/turn", json={"session_id": session_id, "trainee_utterance": "Hello, how are you?"})
        
        # Transcript
        resp = await client.get(f"http://localhost:8001/api/session/{session_id}/transcript")
        print(resp.status_code)
        print(resp.text)

asyncio.run(test())
