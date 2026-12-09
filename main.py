import re
import os
import secrets
import bcrypt
from html import escape
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner

from database import INTEGRITY_ERRORS, get_connection, init_db

app = FastAPI()
secret_key = os.getenv("SECRET_KEY")
if os.getenv("DATABASE_URL") and not secret_key:
    raise RuntimeError("SECRET_KEY must be configured when DATABASE_URL is set.")
signer = TimestampSigner(secret_key or secrets.token_urlsafe(32))
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS",
        "https://matheusbalog.github.io,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class CPFVerification(BaseModel):
    cpf: str


class VoteSubmission(BaseModel):
    token: str
    votes: dict[str, str]

# Coloque aqui suas categorias e opções reais
CATEGORIES = {
    "Pessoa que mais serve": ["Pessoa A", "Pessoa B", "Pessoa C"],
    "Líder inspiração": ["Pessoa 1", "Pessoa 2", "Pessoa 3"],
}

PAGE_STYLES = """
<style>
  :root {
    color-scheme: dark;
    --ink: #190609;
    --wine: #750d1b;
    --wine-light: #9c1825;
    --gold: #e8c879;
    --cream: #f7edda;
    --muted: #c9b8a7;
    --line: rgba(232, 200, 121, .28);
  }
  * { box-sizing: border-box; }
  body {
    min-height: 100vh;
    margin: 0;
    color: var(--cream);
    background:
      radial-gradient(ellipse at 50% 0, rgba(122, 18, 30, .35), transparent 55%),
      var(--ink);
    font-family: Arial, Helvetica, sans-serif;
  }
  a { color: inherit; }
  .site-header, .site-footer {
    width: min(1120px, calc(100% - 48px));
    margin: 0 auto;
  }
  .site-header {
    min-height: 88px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid var(--line);
  }
  .brand {
    color: var(--gold);
    font: 24px/1 Georgia, "Times New Roman", serif;
    letter-spacing: .04em;
    text-decoration: none;
    text-transform: uppercase;
  }
  .brand small {
    display: block;
    margin-top: 7px;
    color: var(--muted);
    font: 10px/1 Arial, Helvetica, sans-serif;
    letter-spacing: .2em;
  }
  .header-nav { display: flex; gap: 28px; }
  .header-nav a, .text-link {
    color: var(--gold);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: .12em;
    text-decoration: none;
    text-transform: uppercase;
  }
  .header-nav a:hover, .text-link:hover { color: var(--cream); }
  main {
    width: min(1120px, calc(100% - 48px));
    margin: 0 auto;
    padding: 64px 0 96px;
  }
  .hero {
    position: relative;
    overflow: hidden;
    padding: clamp(32px, 7vw, 76px);
    border: 1px solid rgba(232, 200, 121, .4);
    border-radius: 3px;
    background:
      linear-gradient(115deg, rgba(53, 5, 15, .12), rgba(32, 4, 9, .52)),
      linear-gradient(135deg, #a41b28, #710d1b 65%, #4b0913);
    box-shadow: 0 24px 70px rgba(0, 0, 0, .28);
  }
  .hero::after {
    position: absolute;
    right: -120px;
    bottom: -240px;
    width: 440px;
    height: 440px;
    border: 1px solid rgba(232, 200, 121, .13);
    border-radius: 50%;
    content: "";
    box-shadow: 0 0 0 34px rgba(232, 200, 121, .035), 0 0 0 72px rgba(232, 200, 121, .025);
    pointer-events: none;
  }
  .eyebrow {
    margin: 0 0 20px;
    color: var(--gold);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: .2em;
    text-transform: uppercase;
  }
  h1, h2, h3, p { margin-top: 0; }
  h1, h2, h3 { font-family: Georgia, "Times New Roman", serif; font-weight: 400; }
  h1 {
    max-width: 760px;
    margin-bottom: 22px;
    color: var(--gold);
    font-size: clamp(48px, 9vw, 100px);
    line-height: .92;
    letter-spacing: -.055em;
    text-transform: uppercase;
  }
  h2 { font-size: clamp(30px, 5vw, 48px); line-height: 1.05; }
  h3 { margin-bottom: 10px; font-size: 25px; }
  .hero-copy { max-width: 590px; color: var(--cream); font-size: 17px; line-height: 1.7; }
  .hero-note { margin: 28px 0 0; color: var(--gold); font-size: 12px; font-weight: 700; letter-spacing: .1em; }
  .section-label {
    display: flex;
    gap: 14px;
    align-items: center;
    margin-bottom: 18px;
    color: var(--gold);
    font-size: 11px;
    font-weight: 700;
    letter-spacing: .16em;
    text-transform: uppercase;
  }
  .section-label span:last-child { color: var(--muted); font-weight: 400; }
  .entry-layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(300px, .75fr);
    gap: clamp(32px, 7vw, 88px);
    align-items: center;
  }
  .entry-copy { color: var(--muted); font-size: 16px; line-height: 1.8; }
  .entry-card, .panel {
    padding: clamp(24px, 4vw, 40px);
    border: 1px solid var(--line);
    background: linear-gradient(145deg, rgba(255,255,255,.045), rgba(255,255,255,.015));
  }
  .card-kicker { color: var(--gold); font-size: 10px; font-weight: 700; letter-spacing: .18em; text-transform: uppercase; }
  .entry-card h2 { margin: 15px 0 10px; font-size: 34px; }
  .muted, .privacy-note { color: var(--muted); font-size: 13px; line-height: 1.7; }
  .field-label { display: block; margin: 26px 0 9px; color: var(--cream); font-size: 12px; font-weight: 700; letter-spacing: .08em; }
  input[type="text"], input[type="password"] {
    width: 100%;
    min-height: 52px;
    padding: 0 15px;
    border: 1px solid rgba(247,237,218,.25);
    border-radius: 2px;
    outline: none;
    color: var(--cream);
    background: rgba(0,0,0,.2);
    font: inherit;
  }
  input:focus { border-color: var(--gold); box-shadow: 0 0 0 2px rgba(232,200,121,.12); }
  .button {
    display: inline-flex;
    min-height: 52px;
    align-items: center;
    justify-content: center;
    width: 100%;
    margin-top: 14px;
    padding: 12px 20px;
    border: 1px solid var(--gold);
    border-radius: 2px;
    color: var(--ink);
    background: var(--gold);
    cursor: pointer;
    font: 700 12px Arial, Helvetica, sans-serif;
    letter-spacing: .12em;
    text-decoration: none;
    text-transform: uppercase;
    transition: background .2s, color .2s;
  }
  .button:hover { color: var(--gold); background: transparent; }
  .form-top {
    display: flex;
    justify-content: space-between;
    gap: 20px;
    align-items: center;
    margin-bottom: 30px;
  }
  .form-top p { margin: 0; }
  .category-list { display: grid; gap: 18px; margin: 0 0 26px; }
  .category-card { min-width: 0; margin: 0; padding: 24px; border: 1px solid var(--line); }
  .category-card legend { padding: 0 10px; color: var(--gold); font: 25px Georgia, "Times New Roman", serif; }
  .option-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; }
  .choice {
    display: flex;
    min-height: 54px;
    gap: 12px;
    align-items: center;
    padding: 12px 14px;
    border: 1px solid rgba(247,237,218,.16);
    color: var(--cream);
    cursor: pointer;
    transition: border-color .2s, background .2s;
  }
  .choice:hover, .choice:focus-within { border-color: var(--gold); background: rgba(232,200,121,.07); }
  .choice input { width: 16px; height: 16px; margin: 0; accent-color: var(--gold); }
  .choice span { line-height: 1.4; }
  .cpf-badge { padding: 9px 12px; border: 1px solid var(--line); color: var(--gold); font-size: 11px; letter-spacing: .06em; white-space: nowrap; }
  .form-actions { max-width: 360px; }
  .form-actions .text-link { display: inline-block; margin-top: 20px; }
  .admin-heading { margin-bottom: 34px; }
  .score-list { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; padding: 0; list-style: none; }
  .score-card { padding: 20px; border: 1px solid var(--line); color: var(--muted); }
  .score-card li { display: flex; justify-content: space-between; gap: 12px; padding: 9px 0; border-top: 1px solid rgba(232,200,121,.12); }
  .score-card li strong { color: var(--cream); }
  .notice { padding: 24px; border: 1px solid var(--line); color: var(--cream); background: rgba(117,13,27,.28); line-height: 1.7; }
  .site-footer {
    display: flex;
    justify-content: space-between;
    gap: 24px;
    padding: 22px 0 30px;
    border-top: 1px solid var(--line);
    color: var(--muted);
    font-size: 11px;
  }
  .site-footer p { margin: 0; }
  @media (max-width: 700px) {
    .site-header, .site-footer, main { width: min(100% - 32px, 1120px); }
    .site-header { min-height: 76px; }
    .brand { font-size: 20px; }
    .header-nav { gap: 15px; }
    .header-nav a { font-size: 10px; }
    main { padding: 34px 0 56px; }
    .entry-layout { grid-template-columns: 1fr; gap: 30px; }
    .hero { padding: 36px 26px; }
    .hero-copy { font-size: 15px; }
    .form-top { align-items: flex-start; flex-direction: column; }
    .category-card { padding: 18px; }
    .site-footer { flex-direction: column; }
  }
</style>
"""


def page_html(title: str, eyebrow: str, content: str) -> str:
    return f"""<!doctype html>
    <html lang="pt-BR">
      <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#190609" />
        <title>{escape(title)} | Voltz Gala 2k26</title>
        {PAGE_STYLES}
      </head>
      <body>
        <header class="site-header">
          <a class="brand" href="/">Voltz Gala<small>Premiação 2k26</small></a>
          <nav class="header-nav" aria-label="Navegação principal">
            <a href="/">Votação</a>
            <a href="/admin">Admin</a>
          </nav>
        </header>
        <main>
          <p class="eyebrow">{escape(eyebrow)}</p>
          {content}
        </main>
        <footer class="site-footer">
          <p>Eleve Voltz &nbsp;·&nbsp; Noite de honrar quem serviu.</p>
          <p>VOLTZ GALA &nbsp; / &nbsp; 2K26</p>
        </footer>
      </body>
    </html>"""


@app.on_event("startup")
def on_startup():
    init_db()


def validar_cpf(cpf: str) -> str | None:
    digits = re.sub(r"\D", "", cpf or "")
    if len(digits) != 11 or digits == digits[0] * 11:
        return None

    soma_1 = sum(int(digits[i]) * (10 - i) for i in range(9))
    digito_1 = (soma_1 * 10) % 11
    if digito_1 == 10:
        digito_1 = 0
    if digito_1 != int(digits[9]):
        return None

    soma_2 = sum(int(digits[i]) * (11 - i) for i in range(10))
    digito_2 = (soma_2 * 10) % 11
    if digito_2 == 10:
        digito_2 = 0
    if digito_2 != int(digits[10]):
        return None

    return digits


def get_verified_cpf(request: Request) -> str | None:
    token = request.cookies.get("cpf_verificado")
    if not token:
        return None
    try:
        return signer.unsign(token, max_age=600).decode("utf-8")
    except (BadSignature, SignatureExpired):
        return None


def cpf_from_token(token: str) -> str | None:
    try:
        return signer.unsign(token, max_age=600).decode("utf-8")
    except (BadSignature, SignatureExpired):
        return None


def get_logged_admin(request: Request):
    token = request.cookies.get("admin_session")
    if not token:
        return None
    try:
        admin_id = int(signer.unsign(token, max_age=28800).decode("utf-8"))
    except (BadSignature, SignatureExpired, ValueError):
        return None

    with get_connection() as conn:
        return conn.execute(
            "SELECT id, username FROM admins WHERE id = ?", (admin_id,)
        ).fetchone()


def mascarar_cpf(cpf_limpo: str) -> str:
    return f"***.{cpf_limpo[3:6]}.{cpf_limpo[6:9]}-**"


def get_voted_categories(cpf_limpo: str) -> set[str]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT category FROM votes WHERE cpf = ?", (cpf_limpo,)
        ).fetchall()
    return {r["category"] for r in rows}


def render_placar() -> str:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT category, choice, COUNT(*) AS total FROM votes GROUP BY category, choice"
        ).fetchall()

    counts = {
        cat: {opt: 0 for opt in opts} for cat, opts in CATEGORIES.items()
    }
    for r in rows:
        cat = r["category"]
        choice = r["choice"]
        if cat in counts and choice in counts[cat]:
            counts[cat][choice] = r["total"]

    html = []
    for cat, opts in CATEGORIES.items():
        itens = "".join(
            f"<li><strong>{escape(opt)}</strong><span>{counts[cat][opt]} voto(s)</span></li>"
            for opt in opts
        )
        html.append(
            f'<section class="score-card"><h3>{escape(cat)}</h3><ul>{itens}</ul></section>'
        )
    return "".join(html)


@app.post("/api/verify-cpf")
def api_verify_cpf(payload: CPFVerification):
    cpf_limpo = validar_cpf(payload.cpf)
    if not cpf_limpo:
        raise HTTPException(status_code=400, detail="CPF inválido.")

    votadas = get_voted_categories(cpf_limpo)
    pendentes = {
        cat: opts for cat, opts in CATEGORIES.items() if cat not in votadas
    }
    if not pendentes:
        raise HTTPException(
            status_code=409, detail="Este CPF já votou em todas as categorias."
        )

    return {
        "token": signer.sign(cpf_limpo).decode("utf-8"),
        "masked_cpf": mascarar_cpf(cpf_limpo),
        "categories": pendentes,
    }


@app.post("/api/vote")
def api_submit_vote(payload: VoteSubmission):
    cpf_limpo = cpf_from_token(payload.token)
    if not cpf_limpo:
        raise HTTPException(
            status_code=401, detail="Etapa expirada. Informe o CPF novamente."
        )

    votadas = get_voted_categories(cpf_limpo)
    pendentes = {
        cat: opts for cat, opts in CATEGORIES.items() if cat not in votadas
    }
    if not pendentes:
        raise HTTPException(
            status_code=409, detail="Este CPF já votou em todas as categorias."
        )
    if set(payload.votes) != set(pendentes):
        raise HTTPException(
            status_code=400, detail="Selecione uma opção em todas as categorias."
        )

    votos_para_salvar = []
    for categoria, opcoes in pendentes.items():
        escolha = payload.votes[categoria]
        if escolha not in opcoes:
            raise HTTPException(status_code=400, detail="Opção de voto inválida.")
        votos_para_salvar.append((cpf_limpo, categoria, escolha))

    try:
        with get_connection() as conn:
            conn.executemany(
                "INSERT INTO votes (cpf, category, choice) VALUES (?, ?, ?)",
                votos_para_salvar,
            )
    except INTEGRITY_ERRORS:
        raise HTTPException(
            status_code=409, detail="Este CPF já registrou voto em uma categoria."
        ) from None

    return {"message": "Voto registrado com sucesso."}


@app.get("/", response_class=HTMLResponse)
def passo_cpf():
    content = """
      <section class="hero entry-layout">
        <div>
          <div class="section-label"><span>01 /</span><span>Uma noite de reconhecimento</span></div>
          <h1>Voltz<br />Gala <br />IC Mogi</h1>
          <p class="hero-copy">A noite de honrar quem serviu. Escolha com carinho quem marcou o nosso ano.</p>
          <p class="hero-note">ELEVE VOLTZ &nbsp; // &nbsp; IC Mogi</p>
        </div>
        <section class="entry-card">
          <span class="card-kicker">01 / Identificação</span>
          <h2>Seu voto começa aqui.</h2>
          <p class="muted">Informe seu CPF para acessar as categorias da votação. Seus dados são usados para garantir um voto por pessoa.</p>
          <form action="/passo-cpf" method="post">
            <label class="field-label" for="cpf">CPF</label>
            <input id="cpf" name="cpf" type="text" inputmode="numeric" autocomplete="off" placeholder="000.000.000-00" required />
            <button class="button" type="submit">Continuar para votação &nbsp; →</button>
          </form>
          <p class="privacy-note">Seu CPF não será exibido nos resultados.</p>
        </section>
      </section>
    """
    return page_html("Início", "Eleve Voltz  /  IC Mogi", content)


@app.post("/passo-cpf")
def validar_passo_cpf(request: Request, cpf: str = Form(...)):
    cpf_limpo = validar_cpf(cpf)
    if not cpf_limpo:
        return HTMLResponse(
            page_html("CPF inválido", "Identificação", '<p class="notice">CPF inválido. Confira o número e tente novamente.</p><p><a class="text-link" href="/">Voltar ao início</a></p>'),
            status_code=400,
        )

    votadas = get_voted_categories(cpf_limpo)
    if len(votadas) >= len(CATEGORIES):
        return HTMLResponse(
            page_html("Voto registrado", "Votação", '<p class="notice">Este CPF já votou em todas as categorias.</p><p><a class="text-link" href="/">Voltar ao início</a></p>'),
            status_code=400,
        )

    token = signer.sign(cpf_limpo).decode("utf-8")
    redirect = RedirectResponse(url="/votar", status_code=303)
    redirect.set_cookie(
        key="cpf_verificado",
        value=token,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    return redirect


@app.get("/votar", response_class=HTMLResponse)
def tela_votar(request: Request):
    cpf_limpo = get_verified_cpf(request)
    if not cpf_limpo:
        return RedirectResponse(url="/", status_code=303)

    votadas = get_voted_categories(cpf_limpo)
    pendentes = {
        cat: opts for cat, opts in CATEGORIES.items() if cat not in votadas
    }
    if not pendentes:
        return RedirectResponse(url="/", status_code=303)

    blocos_html = []
    for idx, (cat, opts) in enumerate(pendentes.items()):
        radios = "".join(
            f'<label class="choice"><input type="radio" name="cat_{idx}" value="{escape(opt, quote=True)}" required /><span>{escape(opt)}</span></label>'
            for opt in opts
        )
        blocos_html.append(
            f'<fieldset class="category-card"><legend>{escape(cat)}</legend><div class="option-grid">{radios}</div></fieldset>'
        )

    content = f"""
      <div class="section-label"><span>02 /</span><span>Votação</span></div>
      <div class="form-top">
        <div>
          <h1>Escolha quem<br />fez a diferença.</h1>
          <p class="muted">Vote em quem você viu servir com dedicação, alegria e constância.</p>
        </div>
        <p class="cpf-badge">CPF verificado &nbsp; {escape(mascarar_cpf(cpf_limpo))}</p>
      </div>
      <form action="/vote" method="post">
        <div class="category-list">{"".join(blocos_html)}</div>
        <div class="form-actions">
          <button class="button" type="submit">Confirmar meus votos &nbsp; →</button>
          <a class="text-link" href="/">← Voltar / trocar CPF</a>
        </div>
      </form>
    """
    return page_html("Votação", "Eleve Voltz  /  Escolha com sinceridade", content)


@app.post("/vote")
async def vote(request: Request):
    cpf_limpo = get_verified_cpf(request)
    if not cpf_limpo:
        return HTMLResponse(
            page_html("Etapa expirada", "Votação", '<p class="notice">Etapa expirada ou inválida. Volte ao início e informe o CPF novamente.</p><p><a class="text-link" href="/">Voltar ao início</a></p>'),
            status_code=401,
        )

    form_data = await request.form()
    votadas = get_voted_categories(cpf_limpo)
    pendentes = {
        cat: opts for cat, opts in CATEGORIES.items() if cat not in votadas
    }

    votos_para_salvar = []
    for idx, (cat, opts) in enumerate(pendentes.items()):
        escolha = form_data.get(f"cat_{idx}")
        if escolha not in opts:
            return HTMLResponse(
                page_html("Opção inválida", "Votação", f'<p class="notice">Opção inválida ou não selecionada em “{escape(cat)}”.</p><p><a class="text-link" href="/votar">Voltar à votação</a></p>'),
                status_code=400,
            )
        votos_para_salvar.append((cpf_limpo, cat, escolha))

    try:
        with get_connection() as conn:
            conn.executemany(
                "INSERT INTO votes (cpf, category, choice) VALUES (?, ?, ?)",
                votos_para_salvar,
            )
    except INTEGRITY_ERRORS:
        return HTMLResponse(
            page_html("Voto registrado", "Votação", '<p class="notice">Este CPF já registrou voto em uma das categorias.</p><p><a class="text-link" href="/">Voltar ao início</a></p>'),
            status_code=400,
        )

    redirect = RedirectResponse(url="/", status_code=303)
    redirect.delete_cookie("cpf_verificado")
    return redirect


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request):
    admin = get_logged_admin(request)
    if not admin:
        content = """
          <section class="entry-card" style="max-width:520px">
            <span class="card-kicker">Acesso restrito</span>
            <h2>Login do admin.</h2>
            <form action="/admin/login" method="post">
              <label class="field-label" for="username">Usuário</label>
              <input id="username" name="username" type="text" autocomplete="username" placeholder="Usuário admin" required />
              <label class="field-label" for="password">Senha</label>
              <input id="password" type="password" name="password" autocomplete="current-password" placeholder="Sua senha" required />
              <button class="button" type="submit">Entrar &nbsp; →</button>
            </form>
            <p><a class="text-link" href="/">← Voltar para votação</a></p>
          </section>
        """
        return page_html("Admin", "Eleve Voltz  /  Painel", content)

    placar_html = render_placar()
    content = f"""
      <div class="admin-heading">
        <div class="section-label"><span>03 /</span><span>Painel de resultados</span></div>
        <h1>Apuração.</h1>
        <p class="muted">Logado como <strong>{escape(admin["username"])}</strong></p>
        <form action="/admin/logout" method="post">
          <button class="button" style="max-width:180px" type="submit">Sair</button>
        </form>
      </div>
      <div class="score-list">{placar_html}</div>
      <p style="margin-top:32px"><a class="text-link" href="/">← Voltar para votação</a></p>
    """
    return page_html("Apuração", "Eleve Voltz  /  Painel", content)


@app.post("/admin/login")
def admin_login(request: Request, username: str = Form(...), password: str = Form(...)):
    username = username.strip().lower()
    with get_connection() as conn:
        admin = conn.execute(
            "SELECT id, username, password_hash FROM admins WHERE username = ?",
            (username,),
        ).fetchone()

    if not admin or not bcrypt.checkpw(
        password.encode("utf-8"), admin["password_hash"].encode("utf-8")
    ):
        return HTMLResponse("Credenciais de admin inválidas.", status_code=401)

    token = signer.sign(str(admin["id"])).decode("utf-8")
    redirect = RedirectResponse(url="/admin", status_code=303)
    redirect.set_cookie(
        key="admin_session",
        value=token,
        max_age=28800,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
    )
    return redirect


@app.post("/admin/logout")
def admin_logout():
    redirect = RedirectResponse(url="/admin", status_code=303)
    redirect.delete_cookie("admin_session")
    return redirect