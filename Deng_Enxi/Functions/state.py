from httpx import AsyncClient, Timeout
from Python_ARQ import ARQ
from config import config

state = None
arq = None

def initialize_services():
    global state, arq
    state = AsyncClient(
        http2=True,
        verify=False,
        headers={
            "Accept-Language": "en-US,en;q=0.9,id-ID;q=0.8,id;q=0.7",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edge/107.0.1418.42",
        },
        timeout=Timeout(20),
    )
    arq_url = getattr(config, "ARQ_API_URL", "https://arq.hamker.dev")
    arq_key = getattr(config, "ARQ_API_KEY", "")
    arq = ARQ(arq_url, arq_key, state)