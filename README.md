# Sistema de Gestão de Assinaturas

Aplicação web em Django para gerenciar assinaturas recorrentes: clientes, planos, pagamentos e envio automático de mensagens no WhatsApp.

Projeto acadêmico desenvolvido em equipe por 6 programadores.

## Stack

- Python e Django
- PyWhatKit para automação de mensagens no WhatsApp
- HTML, CSS e JavaScript nas telas
- Deploy em Azure App Service via GitHub Actions

## Funcionalidades

- Cadastro de clientes com filtro por status
- Planos por nível — bronze, gold e black — com mensalidade por cliente
- Indicador de capacidade usada do plano
- Pagamento integrado com autenticação e confirmação automática
- Envio automático de mensagens por data e horário, com modo automático que liga e desliga
- Tema claro e escuro

## Estrutura do backend

- clients — cadastro e gestão de clientes
- plans — planos e mensalidades
- subscriptions — assinaturas
- payments — pagamentos
- whatsapp — automação de mensagens
- config — configuração do projeto Django
- templates — telas

## Como rodar

1. cd backend
2. pip install -r requirements.txt
3. python manage.py migrate
4. python manage.py runserver

---

# 📋 Backlog — Parte 2

> Projeto em grupo · 6 programadores

---

## Legenda

| Badge | Significado |
|-------|-------------|
| ✅ | Concluído |
| ⏳ | Pendente |
| 💡 | Ideia futura |

---

## 🎓 Ideias Futuras — Faculdade

| Status | Tarefa |
|--------|--------|
| ✅ | Padronizar telas de CSS — páginas |
| ✅ | Barra de calor / capacidade usada do plano |
| ✅ | Botão de alternar tema claro / escuro |
| ✅ | Mensagens automáticas sem botão por data / horário |
| ✅ | Botão ligar / desligar modo automático de mensagens |
| ✅ | Filtro de status do cliente |
| ✅ | Reformular banco de dados — mensalidade, plano por cliente (bronze, gold, black) |
| ✅ | Sistema de pagamento integrado com mensagem automática e autenticação |
| ⏳ | Dashboard |
| ⏳ | Otimizar tela home — barra lateral e planos só para clientes cadastrados |
| ⏳ | Mover plano ativo para dentro de configurações — dados do usuário e método de pagamento |

**Progresso: 8 / 11 tarefas concluídas (64%)**

---

## 🚀 Ideias de Projeto Real

| Status | Ideia |
|--------|-------|
| 💡 | Comprar um servidor próprio |
| 💡 | Adquirir biblioteca / API mais robusta para automação de mensagens |
| 💡 | Realizar testes com clientes reais — cobaia disponível |
| 💡 | Pagamento automático via cartão de crédito |
