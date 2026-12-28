# Próximos passos (combinado a 28/12/2026)

## Para fazer a seguir: convite por atleta e calendário pela chave do treinador
1. **Convite por atleta:**
   - No separador Atletas, o administrador carrega em "Convidar" ao lado de um atleta criado a partir do Intervals e recebe uma ligação única (`/?convite=…`).
   - O atleta abre a ligação, cria a conta com o seu email e palavra-passe, aceita os termos e dá ele próprio o consentimento dos dados de saúde.
   - A conta fica ligada ao perfil que já existe, com as voltas e o plano.
   - **Regras do convite:** serve uma só vez, expira ao fim de alguns dias e só um administrador o pode gerar.
   - A conta do atleta é permanente; o convite é que expira.
2. **Treinos no calendário pela chave do treinador** (`WATTWISE_INTERVALS_KEY`):
   - Só para os atletas que deram ao treinador a permissão `WRITE` no Intervals.
   - **Temporário, até a app OAuth ser aprovada:** as regras do Intervals dizem que uma app usada por várias pessoas deve usar OAuth (fórum, t/609).
   - **Testar primeiro com um só atleta** e só depois ativar para os outros.
   - **O que está verificado:** o criador do Intervals diz que a chave dá acesso a tudo o que o treinador vê quando entra na conta (t/609, 11/04/2022). Não há nenhuma frase explícita sobre escrever eventos; o teste confirma.
   - Atletas com o acesso pela API desligado (`follower_api_access`) recebem 403: mostrar o erro no painel.

## Ideias que ficaram em espera
- Alimentação: fotos dos pratos com IA. Primeiro registo à mão e por código de barras. Ficaram por decidir os menores, o custo e o fornecedor de IA.
- Página de cada volta, níveis por tipo de treino, instalar no telemóvel e notificação de manhã.
- Guardar o melhor esforço de 60 min em cada volta (hoje vai até 30 min).

## Do lado do Paulo
- Render: criar `WATTWISE_EMAIL_PRIVACIDADE`.
- Confirmar o domínio `wattwisecycling.app` como verificado no Render.
- Enviar o pedido de app OAuth ao Intervals; depois de aprovado, pôr `WATTWISE_INTERVALS_CLIENT_ID` e `WATTWISE_INTERVALS_CLIENT_SECRET` no Render.
- Testar o "Esqueci-me da palavra-passe" (Resend).
- Aviso do Intervals (10/2026): o acesso aos dados da Garmin pela API pode mudar por causa das novas regras da Garmin. Acompanhar.
