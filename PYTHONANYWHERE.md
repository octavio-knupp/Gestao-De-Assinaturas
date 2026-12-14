# Next Pay no PythonAnywhere

Guia para publicação futura da demonstração gratuita. Use uma cópia exclusiva do projeto, com as pastas irmãs `backend/` e `static/`. Não transfira bancos, ambientes virtuais, credenciais, arquivos .env ou staticfiles locais. Não habilite a integração do Azure para esta publicação.

## 1. Ambiente

No console Bash, entre na raiz da cópia. Use uma imagem com Python 3.12 e escolha a mesma versão na aba Web.

```bash
python3.12 -m venv "$HOME/.venvs/nextpay"
source "$HOME/.venvs/nextpay/bin/activate"
python -m pip install --no-cache-dir -r backend/requirements.txt
python -m pip check
cd backend
pwd
```

Anote o caminho absoluto de backend. Não instale os extras MSSQL ou PyWhatKit.

## 2. Configuração privada

Na aba Web escolha configuração manual, Python 3.12 e o caminho absoluto do virtualenv. Use o domínio exato mostrado pela plataforma. Em backend, crie um arquivo .env privado, sem copiar as opções de desenvolvimento. O comando abaixo cria a chave uma única vez e recusa sobrescrever um arquivo existente.

```bash
umask 077
python - <<'PY'
import secrets
with open(".env", "x") as env:
    env.write("SECRET_KEY=" + secrets.token_urlsafe(64) + "\n")
PY
```

Acrescente estas linhas ao arquivo, substituindo os campos entre sinais de menor e maior antes de executar comandos Django.

```dotenv
DEMO_MODE=1
DJANGO_DEBUG=0
DB_ENGINE=sqlite
DJANGO_ALLOWED_HOSTS=<domínio exato da aba Web>
DJANGO_CSRF_TRUSTED_ORIGINS=https://<mesmo domínio>
DJANGO_BEHIND_HTTPS_PROXY=1
DJANGO_HSTS_INCLUDE_SUBDOMAINS=0
DJANGO_HSTS_PRELOAD=0
```

Use o host sem protocolo e a origem HTTPS sem barra final. Mantenha a chave estável e privada. Não defina chaves Stripe ou dados de SQL Server. Variáveis exportadas no console prevalecem sobre o .env. Só confie no cabeçalho de protocolo atrás de um proxy que o substitua. Habilite Force HTTPS na plataforma. HSTS vale para o host por um ano. Os avisos W005 e W021 são esperados sem extensão a subdomínios e preload.

## 3. Validar, migrar e coletar

Na pasta backend, interrompa se algum comando falhar. A verificação inicial impede migrar o banco convencional por engano.

```bash
set -e
python manage.py shell -c 'from django.conf import settings as s; assert s.DEMO_MODE and not s.DEBUG and s.DATABASES["default"]["NAME"] == s.BASE_DIR / "demo.sqlite3"'
python manage.py check
python manage.py check --deploy
python manage.py migrate --noinput
python manage.py collectstatic --noinput
```

WhiteNoise serve /static/ a partir de backend/staticfiles com manifesto e compressão. Repita collectstatic após alterações. Não exponha backend, o repositório ou o banco por mapeamentos estáticos.

## 4. WSGI e verificação após autorização de publicação

Na aba Web edite o arquivo WSGI da plataforma. Substitua o campo pelo resultado de pwd da etapa 1.

```python
import sys
sys.path.insert(0, "<caminho absoluto de backend>")
from config.demo_wsgi import application
```

Esse ponto de entrada força a demonstração com debug desligado e identifica o proxy do PythonAnywhere. Use-o somente nessa plataforma. O WSGI convencional permanece em config.wsgi.

Quando autorizado, recarregue a aplicação. Confira HTTPS sem ciclos de redirecionamento, CSS, login em duas sessões independentes, painel, criação de clientes fictícios, pagamento local, reinício e resposta 404 em /admin/. Se houver falhas, consulte o log da aba Web mantendo o debug desligado.

## 5. Operação

- Prazo fixo de 60 minutos. A cada novo acesso demonstrativo, até dez contas expiradas e suas relações são removidas. Sem novas entradas, os dados podem permanecer após a expiração do acesso.
- Até 100 contas temporárias e cinco novas por origem em dez minutos. Redes compartilhadas dividem a cota. O identificador da origem usa HMAC com a chave da aplicação. No PythonAnywhere usa-se X-Real-IP fornecido pelo balanceador.
- Até dez reinícios por sessão, 30 pagamentos por conta incluindo os três iniciais e até 100 clientes conforme o plano. HTTP 429 indica limite de acesso, reinício ou pagamento.
- Monitore espaço, erros e renovação mensal no painel gratuito. Não requer agendador. Use exclusivamente dados fictícios.

Referências oficiais do PythonAnywhere sobre [Django e WSGI](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/), [IP do visitante](https://help.pythonanywhere.com/pages/WebAppClientIPAddresses) e [contas gratuitas](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/).
