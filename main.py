import re
import sqlite3
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from database import get_connection, init_db

app = FastAPI()
OPTIONS = ["Python", "Rust", "Go", "TypeScript"]


@app.on_event("startup")
def on_startup():
    init_db()


def validar_cpf(cpf: str) -> str | None:
    digits = re.sub(r"\D", "", cpf or "")
    if len(digits) != 11 or digits == digits[0] * 11:
        return None

    # Calcula 1º dígito verificador (10º caractere)
    soma_1 = sum(int(digits[i]) * (10 - i) for i in range(9))
    digito_1 = (soma_1 * 10) % 11
    if digito_1 == 10:
        digito_1 = 0
    if digito_1 != int(digits[9]):
        return None

    # Calcula 2º dígito verificador (11º caractere)
    soma_2 = sum(int(digits[i]) * (11 - i) for i in range(10))
    digito_2 = (soma_2 * 10) % 11
    if digito_2 == 10:
        digito_2 = 0
    if digito_2 != int(digits[10]):
        return None

    return digits


@app.post("/vote")
def vote(cpf: str = Form(...), choice: str = Form(...)):
    cpf_limpo = validar_cpf(cpf)
    if not cpf_limpo:
        return HTMLResponse("CPF inválido.", status_code=400)

    if choice not in OPTIONS:
        return HTMLResponse("Opção inválida.", status_code=400)

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO votes (cpf, choice) VALUES (?, ?)",
                (cpf_limpo, choice),
            )
    except sqlite3.IntegrityError:
        return HTMLResponse("Este CPF já registrou seu voto.", status_code=400)

    return RedirectResponse(url="/", status_code=303)


@app.get("/", response_class=HTMLResponse)
def home():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT choice, COUNT(*) AS total FROM votes GROUP BY choice"
        ).fetchall()
        counts = {opt: 0 for opt in OPTIONS}
        for r in rows:
            counts[r["choice"]] = r["total"]

    placar_html = "".join(
        f"<li><strong>{opt}</strong>: {counts[opt]} voto(s)</li>" for opt in OPTIONS
    )
    radios_html = "".join(
        f'<label><input type="radio" name="choice" value="{opt}" required /> {opt}</label><br/>'
        for opt in OPTIONS
    )

    return f"""
    <!doctype html>
    <html>
      <body style="font-family: sans-serif; max-width: 520px; margin: 40px auto;">
        <h1>Sistema de Votação por CPF</h1>
        <form action="/vote" method="post">
          <label>
            CPF:<br/>
            <input name="cpf" placeholder="000.000.000-00" required />
          </label>
          <br/><br/>
          <strong>Escolha uma opção:</strong><br/>
          {radios_html}
          <br/>
          <button type="submit">Enviar voto</button>
        </form>
        <h2>Placar</h2>
        <ul>{placar_html}</ul>
      </body>
    </html>
    """