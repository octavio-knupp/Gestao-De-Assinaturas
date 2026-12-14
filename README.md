# Gestão de Assinaturas

Aplicação web acadêmica desenvolvida em equipe para microempreendedores acompanharem clientes, mensalidades e vencimentos. O painel mostra o volume de clientes por situação e o valor das mensalidades em atraso. Cada conta gerencia os próprios clientes e acompanha a capacidade do plano.

Para a demonstração isolada, consulte o [guia do PythonAnywhere](PYTHONANYWHERE.md).

## Funcionalidades

- Cadastro de conta, autenticação, cadastro e edição de clientes, busca e filtros de vencimento.
- Painel de clientes e planos Bronze, Gold e Black com indicação de capacidade.
- Pagamento avulso de um plano via Stripe Checkout, com confirmação por webhook. A confirmação atualiza o vencimento para 30 dias a partir da data de processamento.
- Lembrete manual com texto preenchido no WhatsApp e automação opcional em sessão gráfica.
- Temas claro e escuro.

## Tecnologias e estrutura

Python 3.12 ou 3.13, Django 5.2 LTS, HTML, CSS e JavaScript. SQLite é o padrão local. SQL Server e Azure SQL são suportados por meio do backend opcional da Microsoft. WhiteNoise serve os arquivos estáticos coletados no ambiente de produção.

| Caminho | Responsabilidade |
| --- | --- |
| `backend/config` | Configuração, roteamento e pontos de entrada WSGI/ASGI |
| `backend/clients` | Contas, formulários, clientes e painel |
| `backend/plans`, `backend/subscriptions` | Catálogo, capacidade e assinaturas |
| `backend/payments` | Checkout, webhook e atualização do pagamento |
| `backend/whatsapp` | Preferência por conta e comando de lembretes |
| `backend/templates`, `static` | Interface e arquivos estáticos |
| `.github/workflows` | Verificação automática e deploy manual para Azure |

## Instalação local

No PowerShell, a partir da raiz do repositório:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
python -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
Set-Location backend
python manage.py migrate
python manage.py runserver
```

Em Linux ou macOS, ative com `source .venv/bin/activate`, copie com `cp` e use `cd backend`. Acesse [localhost:8000](http://127.0.0.1:8000/) e crie uma conta. As migrações criam os planos iniciais quando eles ainda não existem. Para acessar `/admin/`, crie um administrador com `python manage.py createsuperuser`.

## Configuração

Use [backend/.env.example](backend/.env.example) como referência. Em produção, mantenha `DJANGO_DEBUG=0`, defina uma `SECRET_KEY` aleatória e estável e informe `DJANGO_ALLOWED_HOSTS`. Configure `DJANGO_BEHIND_HTTPS_PROXY=1` quando o proxy confiável controlar o cabeçalho de protocolo. HSTS para subdomínios e preload são optativos. Ative essas opções apenas se o domínio atender aos respectivos requisitos. Execute `python manage.py check --deploy` e `python manage.py collectstatic --noinput`.

Para usar SQL Server, instale `backend/requirements-mssql.txt` e o Microsoft ODBC Driver 18. Defina `DB_ENGINE=mssql`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` e `DB_HOST`. A porta padrão é 1433. Valide a migração em uma cópia do banco antes de aplicá-la ao ambiente ativo. Para executar a suíte em uma máquina com um banco externo configurado, sobrescreva explicitamente `DB_ENGINE=sqlite`.

### Stripe

Configure `STRIPE_SECRET_KEY` e `STRIPE_WEBHOOK_SECRET` de teste. Registre `/payments/webhook/` para receber `checkout.session.completed` e `checkout.session.async_payment_succeeded`. Use a versão de endpoint compatível com eventos Stripe de snapshot. A tela de retorno consulta o registro local e pode exibir o estado pendente até a entrega do webhook. Para sessões legadas pendentes, confira o plano contratado ao reconciliar, pois registros antigos não guardavam o plano no pagamento. [Documentação da Stripe sobre confirmação de pedidos](https://docs.stripe.com/checkout/fulfillment).

### WhatsApp

A opção manual abre o WhatsApp com o texto preenchido para revisão e envio. Para automação, instale `backend/requirements-whatsapp.txt`, conecte o WhatsApp Web em uma sessão gráfica e ative a preferência na lista de clientes. Agende `python manage.py send_whatsapp_reminders --username conta@example.com` na máquina que mantém aberta a sessão de WhatsApp dessa conta. Execute uma instância por vez por sessão gráfica. O comando registra tentativas aceitas pela automação de interface e repete as que retornam erro. A configuração global legada exige nova ativação por conta.

### Azure

O workflow de deploy é manual. Configure o Azure App Service com build Oryx, Python 3.12, ODBC 18 para SQL Server e as variáveis de produção. Em ambientes com SQL Server anterior, mantenha as variáveis do banco e inclua `DB_HOST`. Aplique as migrações em etapa operacional com acesso ao banco. O workflow de verificação é executado em pushes e pull requests.

## Testes

Na raiz do repositório, instale `ruff` para as verificações de estilo:

```powershell
python -m pip install ruff
ruff check backend
ruff format --check backend
$env:DB_ENGINE = "sqlite"
$env:DJANGO_DEBUG = "1"
Set-Location backend
python manage.py makemigrations --check --dry-run
python manage.py test
```

A suíte usa uma base de teste isolada. Os testes de Stripe usam um checkout simulado e eventos com assinatura de teste. Os de WhatsApp usam um remetente simulado.
