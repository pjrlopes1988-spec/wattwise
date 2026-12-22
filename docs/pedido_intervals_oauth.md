# Registar a Wattwise no Intervals.icu ("Ligar com Intervals")

Fonte: instruções oficiais do Intervals.icu, forum.intervals.icu/t/2759 (OAuth) e /t/80090 (guia da API).

## Passos (Paulo, com a tua conta do Intervals.icu)

1. Lê os termos da API do Intervals.icu (ligação "API Terms and Conditions" no guia acima): ao usar a API aceitas esses termos.
2. Abre **https://intervals.icu/oauth/apply** com a tua conta e preenche o formulário. Texto sugerido (adapta ao que o formulário pedir):
   - **Nome da app:** Wattwise
   - **Descrição:** Treinador de ciclismo adaptativo. Lê as atividades de ciclismo e os dados de bem-estar (VFC, FC de repouso,
     sono) do próprio atleta para ajustar o treino de cada dia, e põe os treinos planeados (hoje e os 6 dias seguintes) no
     calendário do Intervals.icu do atleta, para seguirem para o rolo ou o ciclocomputador. Só escreve treinos planeados
     criados pela própria app; ao desligar, retira os treinos futuros que criou.
   - **Site:** https://wattwise-exb4.onrender.com (ou o domínio próprio, quando houver)
   - **Âmbitos (scopes), se o formulário perguntar:** `ACTIVITY:READ,WELLNESS:READ,CALENDAR:WRITE`. Segundo as instruções oficiais, os âmbitos são pedidos pela app no momento de ligar (já está programado), e o atleta confirma-os no ecrã do Intervals (o CALENDAR:WRITE é para pôr os treinos no calendário do atleta, D-083)
   - **Redirect URI:** `https://wattwise-exb4.onrender.com/intervals/oauth/retorno`. Se não estiver no formulário, regista-se depois em Settings → Apps → Manage App (ver passo 4)
   - **Política de privacidade:** quando estiver publicada (rascunho em docs/legal/privacidade.md, por rever).
3. A app fica "Pending" até ser aprovada; recebes um aviso por email e na app do Intervals.
4. Em **Settings → Apps → Manage App** copia o **client_id** e o **client secret**. Confirma que o Redirect URI está lá registado.
5. No Render (serviço wattwise-exb4 → Environment) cria `WATTWISE_INTERVALS_CLIENT_ID` e `WATTWISE_INTERVALS_CLIENT_SECRET`
   com esses valores e guarda. O botão "Ligar com Intervals.icu" aparece no Perfil de cada atleta.
6. Quando estiver testado, para aparecer na lista pública de apps do Intervals: email para support@intervals.icu com a ligação
   para a página de gestão da app.

## Notas

- Quem ligou antes de a app pedir `CALENDAR:WRITE` tem de desligar e voltar a ligar para receber os treinos no calendário (o Perfil avisa).

- Não é preciso o atleta ter a app listada publicamente: basta ele carregar no botão.
- Atividades vindas do Strava não estão disponíveis pela API (regras do Strava).
- Aviso no fórum oficial (outubro de 2026): o acesso a dados Garmin pela API poderá mudar com os novos termos da Garmin.
