# Pagamentos com o Stripe, em modo de teste (D-085)

Em **modo de teste** não se movimenta dinheiro real: usam-se cartões de teste. Quando tudo estiver confirmado, repetem-se
os passos em modo real (chaves `sk_live_…`).

## 1. Criar a conta e entrar em modo de teste
1. Cria a conta em **stripe.com** com os teus dados. Os dados bancários só são precisos para o modo real.
2. No painel, liga o interruptor **"Test mode"** (modo de teste). Tudo o que fizeres a seguir fica em teste.

## 2. Criar o produto e os dois preços
1. **Product catalog → Add product:**
   - nome: `Wattwise`;
   - preço 1: recorrente, **mensal**, em EUR, com o valor que escolheres;
   - preço 2: recorrente, **anual**, em EUR.
2. Abre cada preço e copia o **ID do preço** (começa por `price_…`).

Os 14 dias grátis são geridos pela Wattwise, a contar da criação da conta: **não** ponhas período de experiência no preço do Stripe.

## 3. Ativar o portal do cliente
**Settings → Billing → Customer portal:** ativa e guarda. Permite cancelar a subscrição, trocar o cartão e ver as faturas.
Sem este passo, o botão "Gerir subscrição" não funciona.

## 4. Criar o aviso automático (webhook)
**Developers → Webhooks → Add endpoint:**
- **URL:** `https://wattwise-exb4.onrender.com/pagamentos/stripe/webhook`
- **Eventos:** `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`,
  `customer.subscription.deleted`

Depois de criado, copia o **Signing secret** (começa por `whsec_…`).

## 5. Pôr as chaves no Render (nunca no chat)
Em Render → wattwise-exb4 → Environment:

| Variável | Valor |
| --- | --- |
| `WATTWISE_STRIPE_CHAVE` | a **Secret key** de teste (Developers → API keys, começa por `sk_test_…`) |
| `WATTWISE_STRIPE_WEBHOOK_SEGREDO` | o `whsec_…` do passo 4 |
| `WATTWISE_STRIPE_PRECO_MENSAL` | o `price_…` mensal |
| `WATTWISE_STRIPE_PRECO_ANUAL` | o `price_…` anual |
| `WATTWISE_PAGAMENTOS` | deixa **vazio** para só mostrar a subscrição; põe `1` para bloquear o treino quando acabam os dias grátis |
| `WATTWISE_PAGAMENTOS_DESDE` | opcional, por exemplo `2027-01-01`: os 14 dias contam a partir desta data para as contas criadas antes |
| `WATTWISE_ISENTOS` | opcional: emails que nunca pagam, separados por vírgulas (os administradores já não pagam) |

## 6. Testar
- No Perfil aparece o cartão **Subscrição**, com os dias grátis e os dois preços.
- Carrega num preço: abre a página do Stripe. Usa o cartão de teste `4242 4242 4242 4242`, com qualquer data futura e qualquer código.
- Voltas à app com "Obrigado!". Uns segundos depois, o Perfil mostra "Subscrição ativa".
- "Gerir subscrição" abre o portal do Stripe, onde podes cancelar.

## Antes de cobrar a sério
Atividade aberta nas Finanças, faturação certificada (por exemplo InvoiceXpress ou Moloni, ligada ao Stripe), IVA (com o
contabilista) e termos revistos pelo jurista, com preço, renovação, cancelamento e direito de livre resolução de 14 dias.
