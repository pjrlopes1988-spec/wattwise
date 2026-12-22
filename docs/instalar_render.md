# Pôr a Wattwise no Render (Frankfurt) — passo a passo

Custo (preços oficiais do Render, dezembro de 2026): servidor `0.5c-512mb` 7 $/mês + base de dados
`0.1c-256mb` 6 $/mês + espaço em disco da base de dados. A conta "Hobby" não tem mensalidade.

## Uma vez

1. Cria conta em render.com (podes entrar com a conta do GitHub) e põe um cartão.
2. No painel do Render: **New > Blueprint**.
3. Carrega em **Connect** ao lado do repositório `wattwise`. O Render lê o ficheiro `render.yaml`.
4. Ele pede dois valores (ficam guardados só no Render, nunca no código):
   - `WATTWISE_CODIGO_CONVITE` — código que a inscrição pede durante a fase de testes. Dá-o só a quem convidares.
   - `WATTWISE_ADMINS` — o teu email (o mesmo com que te vais inscrever): dá acesso à área do treinador.
   - `WATTWISE_INTERVALS_KEY` — a tua chave de API do Intervals.icu (Settings → Developer Settings).
     Gera uma nova só para o servidor.
5. Confirma a lista (1 serviço web "wattwise" e 1 base de dados "wattwise-bd", ambos em Frankfurt) e carrega em
   **Deploy Blueprint**. A primeira instalação demora uns minutos.
6. No fim aparece o endereço, do tipo `https://wattwise-xxxx.onrender.com`. Abre-o no telemóvel ou no computador,
   carrega em **Criar conta**, escreve o email, uma palavra-passe e o código de convite, e preenche o teu perfil.

## Abrir a inscrição a todos

Só depois da revisão jurídica (política de privacidade e termos): no Render, em **Environment**, apaga
`WATTWISE_CODIGO_CONVITE` e cria `WATTWISE_INSCRICAO_ABERTA` com o valor `1`. Sem nenhuma das duas, a inscrição fica fechada.

## Depois

- Cada vez que houver alterações no GitHub (ramo `main`), o Render instala a nova versão sozinho.
- Voltas novas entram de 15 em 15 minutos (o servidor fica sempre ligado).
- No telemóvel, no menu do navegador, "Adicionar ao ecrã principal" deixa a app com ícone como se estivesse instalada.

## Limites desta fase

- Ligação de cada atleta ao Intervals ("Ligar com Intervals") ainda por fazer: precisa do registo da app no Intervals.
- É a versão web da app. A versão instalável (App Store / Google Play) vem depois.
