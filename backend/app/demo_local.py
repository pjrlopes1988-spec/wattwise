"""Só para testes: serve a API e a versão web da app no mesmo endereço (uma única porta).

    WATTWISE_BD=sqlite:///caminho.db WATTWISE_WEB=../mobile/dist uvicorn app.demo_local:app --port 8000

A app web tem de ser compilada com EXPO_PUBLIC_API_URL="" para pedir os dados ao mesmo endereço.
"""

import os

from fastapi.staticfiles import StaticFiles

from app.main import app

app.mount("/", StaticFiles(directory=os.environ.get("WATTWISE_WEB", "../mobile/dist"), html=True), name="web")
