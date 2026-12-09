# Voltz Gala IC Mogi

O site público é servido pelo GitHub Pages. A validação de CPF e o registro de
votos são feitos pela API FastAPI no Render, com PostgreSQL persistente. O
GitHub Pages não executa o backend Python.

## Publicação

### 1. API e banco no Render

Crie um PostgreSQL persistente e um Web Service Python neste repositório, com:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
- **`DATABASE_URL`:** URL interna do PostgreSQL criado no Render
- **`SECRET_KEY`:** segredo aleatório longo, gerado pelo Render
- **`ALLOWED_ORIGINS`:** `https://matheusbalog.github.io`

Escolha planos com persistência adequada para a votação; bancos gratuitos de
alguns provedores podem expirar ou apagar dados. O endereço da API será algo
como `https://voltzgala-api.onrender.com`.

Para criar o usuário administrador no banco remoto, execute o comando abaixo
em um ambiente com `DATABASE_URL` apontando para esse banco e as dependências
instaladas:

```powershell
python create_admin.py
```

### 2. Site no GitHub Pages

1. Em **Settings → Pages**, selecione **GitHub Actions** como origem.
2. O workflow já usa a URL do Web Service Render deste projeto. Se o domínio
   da API mudar, atualize a variável `API_URL` em
   **Settings → Secrets and variables → Actions → Variables**.
3. Envie as alterações para a branch `master`. O workflow publica a pasta
   `site/` em `https://matheusbalog.github.io/voltzgala_icmogi/`.

O workflow usa a variável `API_URL` quando definida; caso contrário, usa o
domínio Render configurado neste projeto.

## Configuração da votação

Edite `CATEGORIES` em `main.py` com as categorias e finalistas reais antes de
abrir a votação. Os nomes de exemplo não devem ser usados em produção. Após
alterar categorias, faça novo deploy do serviço Render.

Para desenvolvimento local, deixe `DATABASE_URL` sem definir; o app usa
`votacao.db`. Configure `SECRET_KEY` e `ALLOWED_ORIGINS` no ambiente antes de
iniciar o servidor.