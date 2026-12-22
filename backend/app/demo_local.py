"""Serve a API e a versão web da app no mesmo endereço (uma única porta): é o que corre no Render (D-077).

    WATTWISE_BD=sqlite:///caminho.db WATTWISE_WEB=../mobile/dist uvicorn app.demo_local:app --port 8000

A app web tem de ser compilada com EXPO_PUBLIC_API_URL="" para pedir os dados ao mesmo endereço.
"""

import os

from fastapi.staticfiles import StaticFiles

from app.main import app


class Web(StaticFiles):
    """A página (index.html) nunca fica guardada no navegador, para cada versão nova aparecer logo;
    os ficheiros com o resumo no nome (/_expo/static/...) mudam de nome a cada versão e podem ficar guardados."""

    async def get_response(self, path, scope):  # type: ignore[no-untyped-def]
        r = await super().get_response(path, scope)
        if path.startswith("_expo/static/") or path.startswith("assets/"):
            r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            r.headers["Cache-Control"] = "no-cache"
        return r


app.mount("/", Web(directory=os.environ.get("WATTWISE_WEB", "../mobile/dist"), html=True), name="web")
