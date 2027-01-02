# Registo de Decisões — Wattwise

Cada entrada: contexto, decisão (ou pergunta), estado.
Estados: **Proposta** · **Provisória** (em uso; o Paulo pode mudar a qualquer momento) · **Aprovada** · **Aberta** · **Substituída**.

> 18/11/2026 — o Paulo pediu para avançar com as propostas e mudar depois o que não gostar. Todas as propostas passaram a **Provisória**; nas perguntas abertas que bloqueavam código usa-se a proposta como valor por defeito.

---

## Arquitetura e tecnologia

### D-001 — Tecnologias base
- **Proposta:** Python 3.12+ / FastAPI / PostgreSQL 16 no backend; React Native + Expo (TypeScript) no telemóvel; gráficos com Victory Native XL. Detalhe em `ARQUITETURA.md` §3.
- **Estado:** Provisória.

### D-002 — Cálculos e motor em bibliotecas puras
- **Proposta:** `ww_metrics`, `ww_plan` e `ww_engine` sem base de dados, rede nem LLM. O backend só orquestra. (Spec 12: "motor isolado, testável sem interface nem base de dados.")
- **Estado:** Provisória.

### D-003 — Configuração única e versionada
- **Proposta:** `config/motor.yaml`, validado no arranque. Cada decisão do motor regista o hash da versão da configuração usada. As sobreposições por atleta ficam na base de dados.
- **Estado:** Provisória.

### D-004 — Fila de tarefas sobre o PostgreSQL (Procrastinate)
- **Proposta:** evitar o Redis no MVP. Reavaliar acima de alguns milhares de atletas ativos.
- **Estado:** Provisória.

### D-005 — Alojamento na UE
- **Pergunta:** tens preferência ou orçamento? Opções: Hetzner/Scaleway/OVH (mais barato, mais trabalho de operação) ou AWS/GCP em Frankfurt/Paris (mais caro, mais serviços geridos). Recomendo um fornecedor europeu com PostgreSQL gerido.
- **Estado:** Aberta (não bloqueia a Fase 1).

### D-006 — Onde fica o código
- **Contexto:** esta sessão corre num contentor temporário, sem repositório ligado. O que não for guardado num repositório Git perde-se quando a sessão termina.
- **Pergunta:** crias um repositório GitHub privado (ex.: `wattwise`) e ligas à sessão? Até lá, descarrega os ficheiros gerados.
- **Estado:** Aberta (**urgente**: sem repositório, o trabalho perde-se quando a sessão terminar).

## Métricas (secção 6)

### D-007 — Limites das zonas de potência
- **Contexto:** a spec diz Z1 <55% e Z2 56–75%, o que deixa 55–56% sem zona.
- **Proposta:** limites superiores inclusivos: Z1 ≤55%, Z2 >55–75%, Z3 >75–90%, Z4 >90–105%, Z5 >105–120%, Z6 >120–150%, Z7 >150%.
- **Estado:** Provisória.

### D-008 — Fórmula da média exponencial (Condição/Fadiga)
- **Contexto:** a spec indica `CTL_hoje = CTL_ontem + (TSS_hoje − CTL_ontem)/42`. A TrainingPeaks usa o fator `1 − e^(−1/42)` em vez de `1/42`. A diferença é de cerca de 1% e acumula-se pouco.
- **Proposta:** seguir a spec. Deixar a forma do fator configurável e confirmar na validação cruzada qual delas o Intervals.icu usa.
- **Estado:** Provisória.

### D-009 — Forma em percentagem com Condição baixa
- **Contexto:** Frescura ÷ Condição × 100 fica instável quando a Condição está perto de zero (atleta novo, regresso após paragem). Ex.: Condição 3, Frescura −6 dá −200%.
- **Proposta:** usar a mesma Condição de ontem que entra na Frescura. Abaixo de uma Condição mínima (por defeito 15, configurável), o motor usa a Frescura absoluta com limiares próprios e a app mostra "a calibrar".
- **Estado:** Provisória (proposta em uso; falta o valor/validação do Paulo).

### D-010 — eFTP a partir de um único esforço
- **Contexto:** o modelo de Morton tem 3 parâmetros (CP, W′, Pmax). Com um só esforço não é possível estimar os três: é preciso fixar dois.
- **Proposta:** com um esforço, fixar W′ e Pmax com os valores do próprio atleta (estimados da sua curva de potência), ou, sem histórico, com valores de população conservadores por sexo e nível (no ficheiro de configuração). Com 3 esforços válidos, ajuste completo. FTP = CP × fator configurável (a definir contigo; o Intervals.icu documenta o seu método e vou compará-lo na validação cruzada).
- **Estado:** Provisória (proposta em uso; falta o valor/validação do Paulo).

### D-011 — Carga por FC (HRSS)
- **Proposta:** TRIMP de Banister com reserva de FC (FC repouso, FC máx.), ponderação exponencial por sexo (homens 0,64·e^(1,92x); mulheres 0,86·e^(1,67x)), normalizado para que 1 h exatamente à FC limiar = 100. Confirmar com a documentação do Intervals.icu na implementação e registar diferenças.
- **Estado:** Provisória.

### D-012 — Exportação de treinos em .FIT
- **Contexto:** o SDK oficial da Garmin em Python só **lê** FIT. Para **escrever** ficheiros de treino há o SDK oficial noutras linguagens (JavaScript, Java, C#…) ou bibliotecas Python de terceiros.
- **Proposta:** começar por .ZWO e .ERG (formatos de texto simples). Para .FIT, usar o SDK oficial num pequeno serviço ou biblioteca testada, validando cada ficheiro gerado com o leitor oficial e num dispositivo Garmin real.
- **Estado:** Provisória.

### D-013 — Zonas de FC de Friel (ciclismo)
- **Proposta (por defeito, % da FC limiar):** Z1 <81%, Z2 81–89%, Z3 90–93%, Z4 94–99%, Z5a 100–102%, Z5b 103–106%, Z5c >106%. Configurável.
- **Estado:** Provisória.

### D-014 — Correspondência para as 3 zonas de Seiler
- **Contexto:** o modelo de Seiler define-se por limiares fisiológicos (LT1/LT2), que a app não mede diretamente.
- **Proposta:** Baixa = Z1–Z2 de potência (ou FC < ~limiar aeróbio); Limiar = Z3–Z4; Alta = Z5 ou mais. Configurável.
- **Estado:** Provisória; implementada em `ww.metrics.aerobio` (Baixa = Z1–Z2, Limiar = Z3–Z4, Alta = Z5+). Falta a validação do Paulo.

### D-015 — Linhas de base de VFC por fonte
- **Proposta:** uma linha de base por fonte e por métrica (rMSSD ≠ SDNN, spec 5). Se o atleta mudar de dispositivo, nova calibração de 14 dias; durante esse tempo o motor decide sem VFC e diz isso na explicação.
- **Estado:** Provisória.

## Explicações (LLM)

### D-016 — Fornecedor do LLM e transferência de dados
- **Contexto:** mesmo sem dados identificáveis, os registos de decisão contêm dados de saúde (VFC, sono, doença). Se o fornecedor processar dados fora da UE, é preciso enquadramento jurídico (acordo de tratamento de dados, cláusulas contratuais-tipo).
- **Proposta:** API da Anthropic (Claude), atrás de um interruptor. Na fase alfa, começar com **textos-modelo pré-escritos** (são obrigatórios de qualquer forma como reserva, spec 7.5) e ligar o LLM só depois de validado com jurista.
- **Estado:** Aberta (precisa de parecer jurídico).

## Fontes de dados

### D-017 — Estado das APIs de terceiros
- **Contexto:** a spec descreve mudanças de out./nov. 2026 (Garmin Starter, fim da Fitbit Web API, termos da Strava, fecho do "Intervals Pro"). Não as consigo confirmar a partir do meu conhecimento atual.
- **Decisão:** mantém-se o que a spec indica (Strava e Fitbit excluídas; Intervals.icu só como referência de métodos). Antes da Fase 5 confirmo cada fonte na documentação oficial atual e registo aqui o resultado. Na Fase 1 só há upload de FIT.
- **Estado:** Aprovada (segue a spec 0.4).

## RGPD

### D-018 — O que fica dos registos de auditoria após o atleta apagar a conta
- **Contexto:** a auditoria (7.6) serve para investigar queixas; o direito ao apagamento (spec 9) pede remoção total.
- **Proposta:** apagar tudo por defeito; manter apenas estatísticas agregadas e anónimas para afinar as regras. Validar com jurista.
- **Estado:** Aberta (jurista).

## Implementação (Fase 1)

### D-019 — Um único pacote Python com subpacotes
- **Decisão:** em vez de vários pacotes (`ww_fit`, `ww_metrics`…), um pacote `ww` em `core/` com subpacotes `ww.fit`, `ww.quality`, `ww.metrics`. Mesma separação, menos configuração. O motor e o plano entram como `ww.plan` e `ww.engine`.
- **Estado:** Provisória.

### D-020 — Representação interna das atividades
- **Decisão:** séries a 1 Hz em tempo de movimento. Intervalos sem registo ≤ 10 s (gravação inteligente) são preenchidos com o último valor; intervalos maiores são pausas e saem da série. Desconhecido = NaN; zero é um valor real.
- **Consequências:** a duração usada na carga é o tempo em movimento. A potência normalizada ignora janelas de 30 s com menos de metade das amostras válidas. A curva de potência só usa janelas sem falhas. As amostras de FC desconhecidas não somam carga. No saldo de W′, uma amostra desconhecida mantém o saldo (não se inventa recuperação).
- **Estado:** Provisória (comparar com o Intervals.icu na validação cruzada).

### D-021 — Carga por RPE na mesma escala
- **Decisão:** carga = RPE (0–10) × minutos × 100 / (RPE de limiar × 60), com RPE de limiar = 7. Assim, 1 h com RPE 7 vale 100, como 1 h ao FTP. Sempre marcada como estimada.
- **Estado:** Provisória (o Paulo confirma o RPE de limiar).

### D-022 — Falha de sinal de potência
- **Decisão:** potência 0 com cadência > 30 rpm = falha de sinal (passa a desconhecida). Potência 0 sem cadência = parou de pedalar (válido).
- **Estado:** Provisória.

### D-023 — Decaimento do eFTP com histórico
- **Decisão:** cada esforço vale por inteiro durante 28 dias; depois a sua potência desce 0,5% por semana (composto). Ex.: 10 semanas após a carência → ×0,951. O eFTP da época não decai.
- **Consequência:** sem esforços duros há ~6 semanas, o eFTP com histórico desce mais de 1% e gera uma proposta de descida ("sem esforços recentes"), que se aplica se o atleta não responder em 3 dias (spec 6.1).
- **Estado:** Provisória (o Paulo valida o ritmo de decaimento e se as descidas por decaimento devem aplicar-se sozinhas).

### D-024 — Subidas grandes de FTP sem confirmação
- **Decisão:** se o eFTP sobe mais de 3% e só há uma atividade a suportá-lo (sem treinos de limiar cumpridos), propõe-se subir **apenas até +3%** e explica-se que o resto aguarda confirmação. Com um 2.º esforço noutra atividade (também ≥ +3%) ou treinos de limiar cumpridos, propõe-se o valor completo.
- **Alternativa:** não propor nada até haver confirmação. Escolhi a subida parcial porque o atleta vê progresso sem risco grande.
- **Estado:** Provisória.

### D-025 — Pormenores do eFTP
- Esforços usados no método de 1 esforço: 5–30 min (configurável), só de atividades com qualidade suficiente.
- W′ e Pmax do próprio atleta: ajuste de Morton (3 parâmetros) aos melhores esforços dos últimos 90 dias, se houver um esforço ≤ 15 s, um de 2–6 min e um de 10–30 min, e W′ entre 5 000 e 40 000 J. Caso contrário, valores de população (W′ 15 000 J; Pmax 14 W/kg) — **a validar pelo Paulo**.
- Cada estimativa guarda os esforços que a determinaram (marcadores do gráfico 4).
- Alterações abaixo de 1% não geram proposta.
- **Estado:** Provisória.

### D-026 — Linha de base da VFC e da FC de repouso
- **Decisão:**
  - VFC transformada em ln, tanto rMSSD como SDNN (a spec só refere rMSSD; aplico o mesmo ao SDNN porque ambos têm distribuição assimétrica). Cada fonte + métrica tem linha de base própria.
  - Estado do dia: média dos últimos 7 dias (mín. 4 medições) comparada com a faixa normal = média ± **1,0** desvio-padrão dos valores diários dos últimos 60 dias.
  - "A calibrar" até a fonte em uso ter 14 dias com medição. Ao mudar de fonte, recomeça a calibração.
  - Várias medições no mesmo dia: média (em ln).
  - FC de repouso: mesma abordagem, sem ln; alerta quando a média de 7 dias está acima da faixa 3 dias seguidos.
  - Sono curto: < 6 h.
- **Estado:** Provisória (o Paulo valida a largura da faixa — 1,0 DP é uma escolha minha; há quem use 0,5 ou 0,75 — e os 3 dias de alerta da FC repouso).

### D-027 — Importação de bem-estar por CSV
- **Decisão:** até haver integrações (Fase 5), a VFC, a FC de repouso e o sono entram por CSV exportado da app do atleta. Formato base `data;fonte;rmssd;sdnn;fc_repouso;sono_h`; outros formatos com um mapa de colunas. Valores fora de limites plausíveis são rejeitados e reportados, nunca corrigidos.
- **Estado:** Provisória.

### D-028 — Atividades suspeitas
- **Decisão:** marcam-se como suspeitas (e ficam fora do eFTP/W′ até o atleta confirmar; a carga conta na mesma):
  - **transporte motorizado:** ≥ 60 s seguidos acima de 72 km/h;
  - **e-bike:** registada como tal no ficheiro (sub_sport);
  - **potência inconsistente:** potência ponderada / FC média a mais de 20% do habitual do atleta (potenciómetro ou rolo mal calibrado, outra bicicleta);
  - **potência muito acima do habitual:** melhor potência numa duração > 25% acima do melhor da época.
- Calibração por potenciómetro: escala e desvio por dispositivo, aplicados antes de qualquer cálculo.
- **Limitação:** e-bike sem indicação no ficheiro não é detetada (precisaria de altimetria; fica para depois).
- **Estado:** Provisória.

### D-029 — Deteção automática de intervalos
- **Decisão:** trabalho = potência suavizada (média centrada de 10 s) ≥ 88% do FTP, ou, sem potência, FC ≥ 92% da FC limiar. Quedas ≤ 10 s juntam-se ao mesmo intervalo; intervalos < 30 s ignorados; pontas acertadas no sinal original. HRRc = FC no fim − FC 60 s depois.
- **Limitação:** sprints curtos (< 30 s) e intervalos em Z3 (sweet spot abaixo de 88%) não são detetados com estes valores; podem precisar de uma segunda passagem com limiares próprios.
- **Estado:** Provisória.

### D-030 — Deduplicação
- **Decisão:** duplicado = início a ± 2 min e duração a ± 10%. Guardam-se os dois ficheiros; a atividade principal é a que tem potência → FC → melhor qualidade → origem (dispositivo > app > manual) → chegou primeiro.
- **Estado:** Provisória.

### D-031 — Modelo de carga por FC personalizado
- **Decisão:** regressão sem constante e com coeficientes ≥ 0 (carga por hora em cada zona de FC de Friel), ajustada às atividades do atleta com potência e FC dos últimos 180 dias. Só é usada com ≥ 20 atividades, R² ≥ 0,8 e coeficientes a subir com a zona (tolerância 5%). Caso contrário usa-se o HRSS.
- **Estado:** Provisória.

### D-032 — W′/Pmax do próprio atleta exigem 3 atividades
- **Contexto:** num teste, uma única sessão de intervalos (não máxima) bastou para a app ajustar um W′ "do atleta" de 33,7 kJ — pouco credível.
- **Decisão:** o perfil anaeróbio do atleta só é usado se os melhores esforços vierem de pelo menos 3 atividades diferentes; caso contrário, valores de população.
- **Estado:** Provisória.

### D-033 — Relatório de validação cruzada
- `python -m ww.relatorio analisar PASTA --ftp … --sexo … --peso … --saida validacao.csv` gera um CSV (';' e vírgula decimal) com os valores da Wattwise e colunas `iv_*` vazias para os valores do Intervals.icu; `python -m ww.relatorio comparar validacao.csv` lista as diferenças acima de 5%.
- **Estado:** Provisória.

### D-034 — Proteção contra descidas de FTP por sessões não máximas
- **Contexto (1.º ficheiro real, 17/11/2026):** uma sessão de intervalos no rolo, que não foi máxima, dá eFTP 279 W para um FTP de 334 W. Com as regras anteriores, a app propunha −16% e aplicava-o sozinha ao fim de 3 dias.
- **Decisão:** sem pelo menos 42 dias de dados de potência na app não se propõem descidas; com histórico, cada proposta desce no máximo 5%. As subidas mantêm as regras de D-024.
- **Estado:** Provisória.

### D-035 — Intervalos com histerese
- **Contexto (mesmo ficheiro):** um bloco de 12 min a 297–310 W com FTP 334 (limiar de 88% = 294 W) era partido em 3 pedaços por pequenas oscilações.
- **Decisão:** um intervalo começa com a potência suavizada ≥ 88% do FTP e só acaba quando desce abaixo de 80% (FC: 92% / 88% da FC limiar). Agora o bloco é detetado como um só intervalo de 11 min 53 s a 302 W.
- **Estado:** Provisória.

### D-036 — Ficheiros FIT reais fora do repositório
- **Decisão (o Paulo delegou, 19/11/2026):** os ficheiros FIT reais são dados pessoais de treino (do Paulo e, na fase alfa, dos atletas) e **não entram no repositório** (`.gitignore`). Ficam numa pasta local `core/tests/fixtures/fit/`; os testes com ficheiros reais correm quando os ficheiros existem e saltam-se quando não existem.
- No repositório ficam os valores de referência e os resultados de cada ficheiro (neste registo e nos testes).
- Se um dia se quiser que corram sempre (ex.: na integração contínua), a alternativa é guardá-los num armazenamento privado na UE, com consentimento dos atletas.
- 1.º ficheiro: Wahoo ELEMNT ROAM, rolo, 17/11/2026 (sem posição GPS nem perfil): potência ponderada 239,5 vs. 240 W (−0,2%), potência média 211,7 vs. 211 W (+0,3%), carga 64,2 vs. 63,9 (+0,5%), intensidade 0,717 vs. 0,717.
- **Estado:** Aprovada.

### D-037 — Tempo em movimento (alinhamento com o Intervals.icu)
- **Contexto:** comparação do ficheiro de 17/11/2026 com o Intervals.icu. Diferenças iniciais: potência ponderada 239,5 vs. 242, carga 62,7 vs. 60 (com o mesmo FTP), melhor 60 min sem valor vs. 223 W.
- **Decisão:**
  - **Parado** = velocidade 0 (roda livre a andar conta como movimento); sem dados de velocidade, potência 0 e cadência 0.
  - **Carga** calculada com o tempo em movimento.
  - **Potência ponderada:** média móvel de 30 s sobre a atividade inteira, contando só as janelas que terminam num segundo em movimento.
  - **Curva de potência:** segundos sem dados contam como 0 W (nunca aumentam a curva); janelas com < 90% de dados válidos são ignoradas.
- **Resultado (FTP 338, o do Intervals):** média +0,3%, potência ponderada +0,2%, intensidade +0,2%, carga +0,5%, melhores 5 s / 1 / 5 / 20 / 60 min entre 0,0% e +0,3%.
- **Nota:** o Wahoo usa o tempo total (potência ponderada 240, TSS 63,9); a referência passa a ser o Intervals.icu (spec 10.2).
- **Estado:** Provisória (confirmar com mais ficheiros, sobretudo de estrada).

### D-038 — Observações da tabela do Intervals.icu do Paulo (19/11/2026)
- O FTP definido no Intervals.icu (338 W) é diferente do do Wahoo (334 W), e o eFTP do próprio Intervals.icu é 313 W (W′ ≈ 25,3 kJ). A app tem de deixar claro qual é o FTP em vigor e de onde veio.
- O W′ do Paulo (≈ 25 kJ) está bem acima do valor de população em uso (15 kJ); rever esse valor (D-025).
- Uma atividade vinda da Strava não tem ficheiro original (como previsto).
- O desacoplamento que o Intervals.icu mostra para sessões de intervalos (25–51%) não tem significado fisiológico; na app só se calcula em esforços contínuos em Z2 (spec 6.2).
- **Estado:** Informação.

### D-039 — Potência média e 2.º ficheiro real (estrada, 14/11/2026)
- **Decisão:** potência média = soma da potência ÷ tempo total, com segundos sem dados a 0 W (como o Intervals.icu; 175,2 vs. 175 W).
- **Resultado (Wahoo ELEMNT ROAM + Quarq + cinta, 2 h 48 min, FTP ≈ 340):** média +0,1%, potência ponderada +0,2%, intensidade +0,2%, carga +0,6%, FC média +0,2%, melhores 5 s / 1 / 5 / 20 / 60 min entre 0,0% e +0,3%. Qualidade 0,99, sem suspeitas.
- **Desacoplamento: não comparável neste ficheiro.** Intervals.icu 6,3%; na Wattwise varia entre −3,7% e +6,9% consoante pormenores (aquecimento, média vs. potência ponderada), porque a volta é muito irregular (NP 224 vs. média 175). Como a spec indica, o desacoplamento só é calculado em esforços contínuos em Z2; validar com a volta estável de 10/11 (Intervals: 0,6%).
- **Por validar:** carga por FC (HRSS) — faltam a FC limiar, FC máxima e FC de repouso definidas no Intervals.icu.
- **Estado:** Provisória.

### D-040 — 3.º ficheiro real (rolo, 5 × 5 min em Z3, 09/11/2026) e intervalos a partir de 76%
- **Resultado (FTP 338):** média 0,0%, potência ponderada 0,0%, intensidade 0,0%, carga −0,4%, FC média +0,1%, melhores 5 s / 1 / 5 / 20 min entre 0,0% e +0,4%. Qualidade 0,999.
- **Desacoplamento:** Intervals.icu 10,9%; Wattwise 11,8% (média ÷ média por metade, método clássico). Variantes testadas: 10,2% (potência ponderada ÷ FC) a 11,8%. Mantém-se o método clássico; diferença < 1 ponto aceite (tolerância nos testes: ±1,5 pontos).
- **Intervalos (substitui os limiares de D-029/D-035):** com entrada a 88% nenhum dos 5 blocos a ~270 W (80% do FTP) era detetado; o Intervals.icu deteta-os. Novos limiares: **entrada 76% do FTP (início da Z3), saída 70%**. Resultado: 5 intervalos, durações a ≤ 9 s e potências a ≤ 2,6% da tabela do Intervals.icu; o bloco de 12 min de 17/11 passa a 716 s (planeado 720 s). Numa volta de estrada (14/11) são detetados 24 esforços (sobretudo subidas).
- **Pontas dos intervalos:** acertadas com o mínimo entre o segundo e a mediana dos 3 s à volta, para um pico isolado de ruído não esticar o intervalo.
- **Estado:** Provisória.

### D-041 — Carga por FC (HRSS) validada; perfil de FC impossível
- **Perfil de FC do Paulo no Intervals.icu (19/11/2026):** FC limiar 168, FC máx. 180, "RH Mínimo" 168 (impossível: igual à FC limiar). FC de repouso real indicada pelo Paulo: **48 bpm**.
- **Validação:** com FC limiar 168 e FC máx. 180 fixas, um único valor de repouso (~42 bpm) explica os dois treinos com FC: 09/11 → 49,9–50,6 vs. 50; 14/11 → 116,7–119,0 vs. 118 (≤ 1,1%). A fórmula (TRIMP de Banister normalizado, D-011) coincide com a do Intervals.icu; o Intervals estará a usar uma FC de repouso de outra origem (provavelmente bem-estar).
- Com a FC de repouso real (48): 09/11 → 48,6 (−2,8%); 14/11 → 112,7 (−4,5%). Diferença explicada pelo valor de repouso, não pelo método. **A confirmar** depois de o Paulo corrigir o "RH Mínimo" no Intervals.icu.
- **Correção na app:** um perfil com FC repouso ≥ FC limiar (ou FC limiar ≥ FC máx.) fazia a análise parar com erro. Agora não se calcula HRSS, a carga passa para o recurso seguinte (RPE) e a atividade leva o aviso `perfil_fc_invalido` para o atleta corrigir o perfil.
- **Estado:** Provisória.

## Fase 2 — perfil do atleta e geração do plano

### D-042 — Estimativas de perfil
- FTP em falta: 2,0 / 2,6 / 3,2 / 3,8 W/kg (iniciante / intermédio / avançado / competição) × 0,88 se feminino. FC máx. em falta: Tanaka (208 − 0,7 × idade). FC limiar em falta: 90% da FC máx. FC repouso em falta: 60. Sempre marcados "estimado"; nunca substituem valores do atleta.
- Teste guiado na 1.ª semana se o valor de referência for estimado: teste de 20 min (com potenciómetro) ou teste de FC limiar de 30 min (sem). Nunca é o primeiro treino do plano.
- **Estado:** Provisória (o Paulo valida os valores).

### D-043 — Carga semanal e limites de segurança do plano
- Carga-alvo das semanas de carga: a que sobe a Condição o máximo permitido (5 / 6 / 7 / 8 pontos por semana por nível). Recuperação: 60% da última semana de carga; afinação: 55%.
- A subida da Condição é verificada em **quaisquer 7 dias seguidos** (não só de segunda a domingo); se ultrapassar, encurtam-se os treinos de resistência. Um teste apanhou uma subida de 8,5 com limite 8 entre duas semanas.
- Recuperação após cada 3 semanas de carga; nunca mais de 2 dias seguidos de alta intensidade (também entre semanas e contando a prova); dias de descanso mínimos por nível (2 iniciante, 1 restantes; a prova conta como dia de treino).
- Quando a disponibilidade não chega, o plano fica abaixo do alvo (nunca acima) e regista "carga limitada pela disponibilidade".
- **Estado:** Provisória.

### D-044 — Biblioteca de treinos provisória
- `config/treinos.yaml`: 23 treinos (recuperação, resistência escalável, tempo, força em cadência baixa, sweet spot, limiar, VO2máx, anaeróbio, ativação pré-prova, testes). Carga prevista = horas × (intensidade)² × 100.
- Progressão: dificuldade sobe 1 por semana dentro da fase, a começar 2 abaixo do máximo do nível (iniciante 1, intermédio 1, avançado 2, competição 3). Afinação: o treino mais leve do tipo. Testes não dependem do nível.
- **Estado:** Provisória — **o Paulo valida/substitui** (spec 13).

### D-045 — Idade mínima 10 anos
- **Decisão do Paulo (19/11/2026):** idade mínima 10 anos (a spec tinha 18).
- Salvaguardas: abaixo dos 14 anos é obrigatório o consentimento de um responsável legal (RGPD: PT 13, ES 14 — usa-se 14); menores de 18 usam sempre as regras de treino de iniciante.
- **A validar com jurista:** consentimento para dados de saúde de menores. **A validar pelo Paulo:** regras próprias para jovens.
- **Estado:** Aprovada (idade); salvaguardas provisórias.

### D-046 — Alvos sem potenciómetro
- Zona de potência do passo → zona de FC de Friel (Z1 65–80%, Z2 81–89%, Z3 90–93%, Z4 94–100%, Z5 100–106% da FC limiar). Esforços curtos acima do limiar (< 3 min, Z5+) e Z6/Z7: esforço percebido (a FC não acompanha).
- **Estado:** Provisória.

### D-047 — Cenários de teste do plano
- 6 atletas fictícios em `core/tests/cenarios.py` (iniciante sem potenciómetro, intermédio com prova a 16 semanas, avançado com tudo, competição XCO com prova a 8 semanas, pouca disponibilidade, juvenil de 14 anos). Regras de segurança verificadas por testes em todos.
- Relatório para validação: `docs/cenarios_fase2.md` (`python -m ww.relatorio_plano`).
- **Estado:** Aguarda validação do Paulo (critério da Fase 2).

### D-048 — Biblioteca de treinos do Paulo (importada de ZWO, 19/11/2026)
- 21 ficheiros ZWO exportados do Intervals.icu (autor no ficheiro: "Paulo reis"): **10 de bicicleta** importados para `config/treinos_paulo.yaml` (6 de força em cadência baixa, 4 Express ≤ 30 min); **11 de força e mobilidade fora da bicicleta** guardados em `config/complementares_paulo.yaml` (ainda não usados: o MVP só planeia ciclismo).
- Conversor `python -m ww.zwo` (Warmup, Cooldown, Ramp, SteadyState, IntervalsT, FreeRide, MaxEffort, cadência). Carga das rampas exata: média de IF² = (a² + ab + b²) / 3. XML com DOCTYPE/ENTITY recusado.
- **Tipo e dificuldade são propostas automáticas** (tipo pela zona dominante do trabalho; "força" se ≥ 50% do trabalho em cadência ≤ 70 rpm; dificuldade pelos minutos de trabalho). **O Paulo confirma/corrige** em `config/treinos_paulo.yaml`.
- Os treinos do Paulo têm prioridade sobre os provisórios, à mesma dificuldade.
- Só entram treinos criados pelo Paulo (nada de planos comprados ou de outras plataformas).
- **Estado:** Provisória.

### D-049 — Alta intensidade pelo conteúdo do treino
- Conta como alta intensidade (regra dos 2 dias seguidos): tipos limiar, VO2máx, anaeróbio, teste e prova, **e qualquer treino com ≥ 5 min a ≥ 95% do FTP ou ≥ 1 min a ≥ 120%**. Ex.: "Torque ao Limiar 10×1" e "Arranques de Força" são de força mas contam como alta intensidade.
- **Estado:** Provisória.

### D-050 — Nomes de marca dos treinos (pedido do Paulo, 19/11/2026)
- Todos os treinos têm um nome ibérico (PT/ES) cuja família indica o tipo: **rios** (resistência/recuperação), **serras** (tempo/sweet spot), **subidas míticas** (limiar), **ventos** (VO2máx/anaeróbio), **castelos** (força), **faróis** (testes). Ex.: "Angliru · Limiar 2 × 20 min".
- Ficheiro `config/nomes_treinos.yaml` (editável); o nome técnico fica como subtítulo. Um teste garante que todos os treinos têm nome e que não há nomes repetidos.
- **Estado:** Provisória (o Paulo pode mudar qualquer nome). Nomes de lugares geográficos; confirmar com jurista ao registar a marca.

### D-051 — Ajustes do plano após leitura dos cenários
- Treinos curtos (ex.: Express) só quando o dia é curto: o treino escolhido tem de ocupar pelo menos ¾ do tempo disponível (até 45 min).
- Nas semanas de carga, a resistência concentra-se em menos dias, com pelo menos 60 min cada (em vez de muitas recuperações de 45 min).
- O controlo da rampa passa a encurtar (ou retirar) os treinos dos 7 dias onde está o excesso, em vez do treino mais longo da semana. Antes, um caso encolhia uma semana inteira para 3,6 h sem resolver o excesso.
- **Estado:** Provisória.

### D-052 — Treinos de outras plataformas não entram na biblioteca
- **Contexto (19/11/2026):** recebido um zip com 1 548 ficheiros ERG do catálogo do TrainerRoad (nomes de montanhas com nível de progressão, descrições traduzidas), exportados da conta do Paulo.
- **Decisão:** não importados e cópia local apagada. Conteúdo de concorrentes (TrainerRoad, Zwift, planos comprados, etc.) não entra na biblioteca da Wattwise, nem renomeado nem alterado. Estruturas genéricas de intervalos (ex.: 5 × 4 min a 110%) podem ser usadas quando descritas pelo Paulo e criadas de raiz.
- **Estado:** Aprovada (regra de propriedade intelectual; confirmar com jurista).

### D-053 — Biblioteca original da Wattwise (substitui a provisória de D-044)
- 50 treinos escritos de raiz a partir de estruturas genéricas de treino (conhecimento comum), gerados por `core/tools/gerar_biblioteca.py` para `config/treinos.yaml`: recuperação 2, resistência 5 (incl. Z2 longos com tempo/sweet spot), tempo 7, sweet spot 8, limiar 9 (incl. sobe e desce), VO2máx 10 (incl. pirâmide, 30/30, 40/20, ativação), anaeróbio 4, força 3, testes 2. Progressão de dificuldade 1–5 dentro de cada tipo. Descrições em PT-PT escritas para a app.
- Com os 10 do Paulo: 60 treinos, todos com nome de marca (D-050).
- Página de revisão: `docs/biblioteca.md` (`python -m ww.relatorio_biblioteca`).
- Os Z2 longos (Douro, Guadalquivir) ainda não são escolhidos pelo plano (o dia longo usa o Tejo escalável); fica para quando o Paulo validar a biblioteca.
- **Estado:** Provisória — o Paulo revê e acrescenta as pastas dele.

### D-054 — Biblioteca original alargada (81 originais + 10 do Paulo = 91)
- O Paulo pediu treinos "semelhantes" ao catálogo do TrainerRoad. Não se usou esse catálogo como modelo (seria cópia indireta; D-052) — os ficheiros já tinham sido apagados. Em vez disso, a biblioteca original foi alargada a partir de formatos clássicos de treino (15/15, 30/30, 40/20, 20/10, pirâmides, sobe e desce, progressivos, sprints, força em cadência baixa, Z2 longos com variações).
- Por tipo: recuperação 4, resistência 10, tempo 11, sweet spot 14, limiar 14, VO2máx 15, anaeróbio 9, força 12, testes 2. Níveis 1–5 cobertos em quase todos os tipos.
- **Estado:** Provisória — o Paulo revê em `docs/biblioteca.md`.

### D-055 — Regra única de dificuldade (todos os treinos, originais e importados)
- Minutos de trabalho a partir do início da zona do tipo (tempo 76%, sweet spot 88%, limiar 93%, VO2máx 105%, anaeróbio 121%) × fator de densidade = √(recuperação normal do tipo ÷ recuperação típica entre esforços), entre 1 e 1,5 (sem recuperação: 1,5). Recuperação "típica" = mediana dos descansos entre esforços ÷ mediana dos esforços (as pausas entre séries não diluem recuperações curtas como 40/20).
- Escalas (minutos efetivos que separam os níveis 1|2|3|4|5): tempo e sweet spot 20/30/40/55; limiar 15/24/32/40; VO2máx 10/15/20/24; anaeróbio 2/4/6/8. Força: +1 nível (cadência baixa) — a força começa no nível 2. Resistência: pela duração (1 h 15, 2 h 15, 3 h 30, 4 h 30) e +1 se tiver blocos de tempo/sweet spot.
- O conversor ZWO usa a mesma regra; os 10 treinos do Paulo foram reclassificados.
- **Estado:** Provisória (o Paulo valida as escalas).

### D-056 — Biblioteca completa e inspeção automática
- 118 treinos originais + 10 do Paulo = **128**. Tempo, sweet spot, limiar, VO2máx e anaeróbio: ≥ 2 treinos em cada nível 1–5 e uma versão até 60 min nos níveis 1–4 (dias de semana). Força ≥ 2 nos níveis 2–5; resistência ≥ 2 nos níveis 1–5.
- Descrições: o quê + sensação esperada (esforço percebido) + para quê.
- Teste de inspeção (`core/tests/test_biblioteca.py`) sobre todos os treinos: duração e carga/hora plausíveis, aquecimento ≥ 4 min e arrefecimento, trabalho na zona do tipo, recuperação entre esforços intensos, dificuldade pela regra única, descrição, nome único, nenhuma referência a outras plataformas, cobertura por nível.
- Correções apanhadas pela inspeção: "sobe e desce" com a parte de baixo em sweet spot (corrigido para 95–97%); versão curta de tempo com 61 min.
- **Estado:** Provisória — o Paulo revê `docs/biblioteca.md`.

### D-057 — Exportação ZWO, ERG e MRC
- `ww.exportar`: ZWO (% do FTP), ERG (watts, com o FTP do atleta) e MRC (% do FTP). Nos ERG/MRC, alvos em intervalo usam o meio do intervalo. Teste de ida e volta para todos os treinos (ZWO exportado e lido de volta sem diferenças; ERG com potência média e duração certas).
- Exportação para .FIT de treino e envio automático para o dispositivo: fases posteriores (spec 3).
- **Estado:** Provisória.

### D-058 — Bibliotecas indoor e outdoor separadas; o atleta escolhe (pedido do Paulo, 19/11/2026)
- **Indoor** (`config/treinos_indoor.yaml`): alvos **fixos** (no rolo em modo ERG não há descidas, vento nem trânsito); por defeito o meio do intervalo arredondado, ou o `alvo` indicado no passo. Só treinos até 150 min (`indoor.duracao_max_min`). Inclui os 10 treinos ZWO do Paulo (feitos para o rolo).
- **Outdoor** (`config/treinos_outdoor.yaml`): alvos em intervalo; inclui os Z2 longos (até 5 h).
- Mesmo treino nas duas bibliotecas = mesmo nome de marca (ex.: Angliru indoor a 98% / outdoor a 95–102%).
- **O atleta escolhe:** no perfil indica onde treina em cada dia (`ambiente`); sem indicação, com rolo inteligente = indoor de segunda a sexta e outdoor ao fim de semana (**regra por defeito a validar pelo Paulo**); sem rolo = outdoor. Cada treino do plano pode ser trocado (`trocar_ambiente`): usa a versão do outro ambiente ou, se não existir, a mais parecida (tipo, dificuldade, duração); indoor nunca passa de 150 min. A prova é sempre outdoor.
- Rolo inteligente sem potenciómetro: indoor tem alvos em watts (o rolo mede a potência); outdoor continua em FC/esforço percebido.
- Exportação: cada treino sai tal como está na sua biblioteca (indoor com alvos fixos; outdoor com intervalos).
- **Incidente corrigido:** um script de edição falhou a meio e esvaziou `test_exportar.py`; durante alguns minutos os testes de exportação "passavam" sem correr. Recuperado do Git; as edições passaram a escrever o ficheiro só depois de todas as substituições terem sucesso.
- **Estado:** Provisória.

### D-059 — Dois treinos lado a lado no calendário; "Onde vais treinar?" no perfil (Paulo, 19/11/2026)
- **Substitui** a escolha de ambiente por dia da semana de D-058 (e a regra "indoor seg–sex com rolo").
- Pergunta na configuração inicial: **"Onde vais treinar?"** — *Só outdoor* / *Só indoor* / *Indoor e outdoor*. Sugestão pelo equipamento: com rolo inteligente "Indoor e outdoor"; sem rolo "Só outdoor".
- **Indoor e outdoor:** cada dia tem as duas versões lado a lado (a mesma sessão da biblioteca outdoor e da indoor; se não existir, a mais parecida; indoor no máximo 150 min). O atleta toca numa e essa fica escolhida (`escolher`). **Só indoor / só outdoor:** uma versão. A prova é sempre só outdoor.
- **Segurança:** antes da escolha, a carga do dia é a da versão mais pesada e a alta intensidade conta se qualquer das versões o for (opção mais conservadora, spec 7.1); os limites (rampa, dias seguidos) ficam garantidos qualquer que seja a escolha.
- Interface (Fase 4): no "Hoje", as duas versões lado a lado com 🌳/🏠; a escolhida fica marcada.
- Nota para a interface: no sweet spot (88–93%) a etiqueta de zona pode diferir entre versões (Z4 no intervalo, Z3 no alvo fixo de 90%), porque o sweet spot está na fronteira das zonas.
- **Estado:** Aprovada (proposta do Paulo).

### D-060 — Calendário de provas com prioridade A–D (pedido do Paulo, 19/11/2026)
- O atleta regista as suas provas com prioridade **A** (objetivo da época) a **D** (prova-treino) e duração estimada. Um objetivo "prova" antigo, sem calendário, passa a ser uma prova A.
- **A:** ciclo completo para cada A (base → construção → específico → afinação de 1–2 semanas, com ativação 1–2 dias antes); 1 semana de recuperação depois. Com várias A, um ciclo para cada uma; depois da última A, ciclos do objetivo geral.
- **B:** mini-afinação: carga da semana × 0,8; 3 dias antes sem intensidade e com treinos ≤ 60 min; ativação (Brisa) 1–2 dias antes; dia seguinte só recuperação (≤ 45 min); sem dia longo nessa semana. Conta como sessão-chave.
- **C:** 1 dia antes sem intensidade (≤ 60 min); conta como sessão-chave; sem afinação.
- **D:** substitui um treino; conta como sessão-chave e para a carga; nada mais muda.
- Sem provas A: o plano segue o objetivo geral (sem afinação) e encaixa as B/C/D; o horizonte cobre a última prova.
- Carga estimada da prova = horas × IF² × 100, com IF pela duração (≤ 1 h 0,95; ≤ 2 h 0,88; ≤ 3 h 0,82; ≤ 5 h 0,76; mais 0,70). Sem duração: 2 h.
- Provas contam como alta intensidade e entram na regra dos 2 dias seguidos. Validação: prioridade A–D, data futura, uma prova por dia, duração 15 min–24 h.
- **Segurança:** se a rampa da Condição só puder ser cumprida mexendo numa sessão-chave (ex.: excesso numa janela de 7 dias que começa na semana anterior), a sessão-chave passa a uma versão mais leve do mesmo tipo (ou sai). Apanhado pelo novo cenário de época com provas A–D.
- Todos os valores em `config/motor.yaml` → `provas`.
- **Estado:** Provisória (o Paulo valida as regras de cada prioridade).

### D-061 — Ciclos 3+1 ou 2+1, à escolha do atleta (pedido do Paulo, 19/11/2026)
- Pergunta no perfil: "Como queres organizar os ciclos?" — **3 semanas de carga + 1 de recuperação** ou **2 + 1**. **O atleta escolhe sempre**; a opção adequada aparece já selecionada como sugestão: 2+1 a partir dos 50 anos (recuperação mais lenta), 3+1 abaixo (`perfil.idade_ciclo_2_1`, a validar). Sem escolha, usa-se a sugestão. (Atualizado a pedido do Paulo: não há opção "automático".)
- 4+1 não é oferecido: a spec 7.3 obriga a recuperação pelo menos a cada 4 semanas.
- Aplica-se a todas as fases e a todos os ciclos entre provas A. Na Fase 3, o motor poderá antecipar uma recuperação por sinais de cansaço/VFC, qualquer que seja o ciclo.
- **Estado:** Aprovada (proposta do Paulo); idade do automático provisória.

### D-062 — Provas por etapas (pedido do Paulo, 19/11/2026)
- Uma prova pode ter **várias etapas**, cada uma com data, duração e descrição (ex.: "CR 15 km", "montanha"); as datas não têm de ser seguidas (dias de descanso). Prioridade A–D para a prova toda. Validação: ≥ 2 etapas, por ordem, em dias diferentes, no máximo **7 dias** entre a 1.ª e a última (`provas.etapas_max_dias`; por norma as provas por etapas têm até uma semana, com etapas seguidas — Paulo, 19/11/2026), nenhuma no mesmo dia de outra prova.
- **Antes:** afinação (A), dias sem intensidade (B/C) e ativação contam a partir da **1.ª etapa**.
- **Durante:** cada etapa é um dia de prova com carga pela sua duração; dias de descanso entre etapas só com recuperação curta (≤ 45 min) ou descanso; sem sessões-chave. Uma prova A que continua na semana seguinte deixa essa semana leve.
- **Depois:** dias fáceis e (A) semana de recuperação contam a partir da **última etapa**.
- **Exceções assumidas** (a prova é a prova): sequências feitas só de dias de prova (etapas seguidas) não contam para o limite de 2 dias seguidos de alta intensidade — a regra continua a valer para tudo o resto (ex.: a ativação vai para 2 dias antes se a véspera a colasse às etapas); a rampa da Condição pode ser ultrapassada numa janela com etapas, depois de encurtar/aliviar tudo o resto, e o plano assinala "rampa acima do limite por causa da prova". Os testes de segurança verificam que só há excesso nessas condições.
- **Estado:** Provisória (o Paulo valida, sobretudo os dias de descanso entre etapas e a recuperação depois).

### D-063 — Prontidão depois de uma prova A (Paulo, 19/11/2026)
- Depois de uma prova A (incluindo por etapas) mantém-se **1 semana de recuperação**.
- A 1.ª semana a seguir fica marcada no plano (`Semana.verificar_prontidao`). O **motor diário (Fase 3)** avalia o atleta antes de retomar a carga (VFC, FC de repouso, questionário, sensações); se não estiver em condições, prolonga a recuperação (até `provas.prolongar_recuperacao_max_semanas`, por defeito 1 semana) e replaneia.
- **Estado:** Aprovada (regra do Paulo); implementação da avaliação na Fase 3.

### D-064 — Fase 2 aprovada (Paulo, 19/11/2026)
- Planos dos cenários e biblioteca aprovados "para já". As decisões provisórias da Fase 2 (D-042 a D-063) mantêm-se e podem ser afinadas.
- **Pendente para mais tarde:** biblioteca maior (mais treinos por tipo e nível), com treinos do Paulo quando os tiver.
- Próximo: Fase 3 — motor de adaptação diária e limites de segurança (critério: simulação de temporada sem violações).

## Fase 3 — motor de adaptação diária

### D-065 — Prontidão e decisão diária (spec 7.3, 7.4)
- **Sinais** (cada um conta 1; "fortes" = vermelho direto): VFC (média 7 d) abaixo da faixa (forte ao 3.º dia seguido); FC de repouso acima da faixa (forte com alerta sustentado); sono < 6 h; cansaço/dores/stress ≥ 4 (1–5); humor ≤ 2; frescura < −30% (forte < −45%); doença (forte, mantém-se até o atleta indicar melhoria); alarme (dor no peito, desmaio, palpitações, falta de ar anormal → **bloqueado**, procurar médico).
- **Estado:** 0 sinais verde; 1 amarelo; ≥ 2 ou um forte vermelho. Dados em falta (sem VFC, a calibrar, sem questionário…) ficam no registo; decide-se com o que há.
- **Ações:** verde mantém. Amarelo: sessão-chave → versão mais fácil do mesmo tipo (≤ 75% da carga) ou resistência; teste → adiado (resistência); resistência → 75% da duração. Vermelho → recuperação ativa 40 min. Doença com febre → descanso; sem febre → recuperação, nunca intensidade. Aplica-se às duas versões (indoor/outdoor).
- **Registo de decisão** (spec 7.1) com entradas (sinais com valor e limiar), regras, treino original e final, versões; sem dados pessoais (vai para a auditoria e para o LLM).
- **Estado:** Provisória (todos os limiares em `config/motor.yaml` → `motor`).

### D-066 — Frescura com Condição baixa
- **Problema encontrado na simulação:** no início do plano a frescura em % é instável (Condição 16, Fadiga 32 → −118%); o motor punha dias vermelhos em série e o atleta não construía condição (Condição 22 às 9 semanas).
- **Decisão:** o motor só usa a frescura em % com Condição ≥ 30; abaixo usa a absoluta (sinal < −25, vermelho < −40). Resultado: 65% → 72% de dias verdes no avançado, Condição 46 às 26 semanas.
- **Estado:** Provisória.

### D-067 — Dia de prova com prontidão vermelha ou doença
- A app **desaconselha** a prova (regra registada) mas a decisão é do atleta ("vou fazer na mesma"); a carga feita entra nas contas. Amarelo: prova mantida com alerta.
- **A validar pelo Paulo:** comportamento para provas A.

### D-068 — Semana, guarda da rampa e simulação
- **Reorganização** (spec 7.4): treino-chave falhado não se acumula — o mais importante passa para um dia de resistência ainda por fazer, se não criar mais de 2 dias seguidos de intensidade; fica marcado "falhado" no histórico. Intensidade a mais (volta de grupo, treino acima do previsto) → a sessão intensa seguinte troca com um dia de resistência ou passa a resistência. Carga real dos últimos 7 dias > 115% do planeado → encurta-se a resistência que vem.
- **Guarda da rampa:** antes de prescrever, o motor calcula com a carga REAL quanto a Condição subiria em 7 dias; se passar do limite do nível, o treino passa a recuperação mais curta ou descanso (a prova não é alterada).
- **Depois da recuperação de uma prova A** (D-063): na semana marcada, sessões intensas só com prontidão verde; senão, recuperação.
- **Simulação de temporada** (`ww.simulacao`, `core/tests/test_simulacao.py`): 7 cenários × 182 dias, comportamento realista; verificação dia a dia de todos os limites. **0 violações** em todos. Relatório: `docs/simulacao_fase3.md`.
- **Limitação conhecida:** teste de FTP adiado por amarelo ainda não é remarcado automaticamente.
- **Estado:** Provisória — a Fase 3 aguarda validação do Paulo.

### D-069 — Intensidade preferida do atleta, 1 (menos agressivo) a 5 (mais agressivo) (Paulo, 19/11/2026)
- Pergunta no perfil "Que intensidade de treino preferes?"; sugestão 3 (= comportamento anterior, planos validados não mudam); o atleta escolhe.
- Efeitos (`config/motor.yaml` → `plano.agressividade`): subida da carga 70 / 85 / 100 / 100 / 100% do máximo do nível; dificuldade das sessões-chave −1 / −1 / 0 / +1 / +1; sessões-chave por semana −1 / 0 / 0 / 0 / +1 (máximo 3); carga da semana de recuperação 55 / 60 / 60 / 65 / 70%.
- **A preferência nunca passa por cima da segurança:** a subida máxima de cada nível, os 2 dias seguidos de alta intensidade e todas as regras do motor diário mantêm-se. Menores de 18: limitado a 3.
- Exemplo (avançado, 12 semanas): carga total 3459 → 4850 e Condição final 38,5 → 52,9 do nível 1 ao 5. Simulação de 6 meses com nível 5: 0 violações.
- **Estado:** Provisória (o Paulo valida os valores de cada nível).

### D-070 — Fase 3 fechada (Paulo, 19/11/2026)
- Motor de adaptação diária aprovado; critério cumprido (simulação de temporada em 8 cenários × 6 meses, 0 violações). Limiares provisórios a rever com o Paulo (prontidão e rampa por nível) e a validar na fase alfa com atletas reais.
- Próximo: Fase 4 — app no telemóvel. Primeiro uma proposta dos ecrãs para aprovação; só depois o código.

### D-071 — O atleta pode definir o FTP manualmente (Paulo, 19/11/2026)
- No Perfil → "FTP e zonas", o atleta escreve o FTP; vale **a partir dessa data** (histórico `historico_ftp` com data e origem: manual, teste, eFTP aceite, estimado). As atividades anteriores mantêm o FTP que estava em vigor (`ftp_em_vigor`).
- Recusado fora de **1–7 W/kg** (erro de escrita); se ficar a mais de **15%** do eFTP, a app pede confirmação mas aceita.
- **Modo do FTP** (escolha do atleta): **automático** (sugerido; o valor manual é respeitado e a app continua a propor ajustes pelo eFTP, sempre com aceitar/recusar — D-024/D-034) ou **manual** (a app nunca propõe mudanças; o eFTP aparece só como informação).
- **Estado:** Aprovada (pedido do Paulo); limites provisórios.

## Fase 4 — app

### D-072 — Estilo dos ecrãs e servidor (API)
- Protótipo dos ecrãs (8): https://claude.ai/artifact/QJvfhiR2pQmn9xB2cDTn3a — estilo grafite + verde-lima "watt", cartões-herói escuros, Inter Tight nos números. Aprovado pelo Paulo ("manda").
- **Servidor** `backend/` (FastAPI + SQLAlchemy; SQLite nos testes, PostgreSQL na UE em produção): registo com consentimento explícito para dados de saúde (registado com versão do texto); perfil e preferências; provas A–D e etapas; FTP manual; plano; questionário da manhã; "Hoje" (prontidão + decisão + guarda da rampa + explicação) com **registo de auditoria** de cada decisão; escolha indoor/outdoor; upload de FIT (análise, deduplicação, ficheiro original guardado); exportação ZWO/ERG/MRC; exportação e apagamento de todos os dados (RGPD).
- **Explicações** (`ww.explicacao`): textos-modelo PT-PT a partir do registo, só com os números do registo; são a explicação por defeito e a reserva do LLM (spec 7.5). O LLM fica atrás de interruptor até parecer jurídico (D-016).
- **Por fazer nesta fase:** autenticação (Fase 6), app React Native/Expo, funcionamento offline, painel interno.
- **Estado:** Provisória.

### D-073 — App do atleta (Expo)
- `mobile/` em Expo + React Native + TypeScript (um código para iPhone, Android e web). Ecrãs: Hoje, Manhã, Semana, Progresso, Perfil, FTP e zonas — segundo o protótipo aprovado (D-072).
- Funciona sem rede com o último plano guardado (cache local); a escolha indoor/outdoor fica no telemóvel se não houver rede.
- Enquanto não existe o registo inicial (onboarding), a app cria um **atleta de demonstração** no servidor de desenvolvimento.
- Por fazer: registo inicial, adicionar provas na app, ecrã Atividade, modo escuro, sincronização offline dos envios, autenticação (Fase 6).
- **Estado:** Provisória.

### D-074 — Voltas do Intervals.icu entram sozinhas na Wattwise
- **Como:** com a chave de API do treinador (Paulo). Cada atleta, uma única vez, adiciona o Paulo como treinador no Intervals e autoriza as apps do treinador em Settings → Apps (regra do Intervals desde dezembro de 2026). Não é preciso registar a Wattwise como app OAuth enquanto os atletas forem do Paulo; para vender a ciclistas de fora, passa-se ao "Ligar ao Intervals" (OAuth).
- **O que se lê** (só leitura): lista de atletas do treinador, lista de atividades e ficheiro FIT original de cada volta. A Wattwise analisa o FIT com o seu próprio motor; não copia os números do Intervals.
- **Regras:** só ciclismo (Ride, VirtualRide, GravelRide, MountainBikeRide, EBikeRide…); voltas que chegam ao Intervals através do Strava são ignoradas (o Strava não deixa partilhar o ficheiro); cada volta é importada uma só vez (id do Intervals guardado); a deduplicação normal continua a valer (D-030).
- **Quando:** primeira ligação importa 90 dias; depois o servidor procura voltas novas de 15 em 15 minutos (`config/motor.yaml` → `intervals`; ligado com `WATTWISE_SINC_AUTO=1`). Também há sincronização a pedido por atleta.
- **Chave:** nunca no código nem na base de dados; vem da variável `WATTWISE_INTERVALS_KEY` no servidor.
- **Desligar:** apaga a ligação; as voltas já importadas ficam (são dados do atleta na Wattwise e apagam-se com o pedido RGPD).
- **Validação com as voltas reais do Paulo (30 dias, 19 voltas):** potência normalizada e carga iguais às do Intervals, diferenças de 0 a 2 pontos.
- **Estado:** Provisória.

### D-075 — Área do treinador: os atletas que o Paulo treina
- **Na app, separador "Atletas"**: todos os atletas, com o estado de hoje (pronto / atenção / recuperar / não treinar), o treino do dia, Condição, Frescura, carga dos últimos 7 dias e há quanto tempo foi a última volta. Tocar num atleta abre o dia, a semana e o progresso dele.
- **Atletas do Intervals ainda não adicionados** aparecem numa lista à parte com o botão "Adicionar". Do perfil do Intervals copiam-se **só** nome, sexo, data de nascimento, peso, FTP, FC limiar, FC máxima e FC de repouso (minimização, RGPD) — nunca email, cidade ou contas ligadas. O treinador escolhe o nível e a disciplina; se faltar algum dado obrigatório, a app pede-o.
- **Consentimento**: o treinador confirma que o atleta lhe deu consentimento para tratar dados de saúde; fica registado como `dados_saude_confirmado_pelo_treinador`. Provisório: quando o atleta tiver conta própria na app, passa a dar ele o consentimento (Fase 6) — confirmar com o parecer jurídico (D-016).
- **Forma de partida**: na primeira ligação lê-se do Intervals a Condição e a Fadiga da véspera do primeiro dia importado; daí em diante tudo é calculado pelo motor da Wattwise. Sem isto a Condição começava em zero 90 dias atrás e ficava baixa demais (no Paulo: 48 em vez de 58). Validado: no fim de 21/12, Wattwise 58,4 / Frescura +6,7 %; Intervals 58,4 / +7 %.
- O atleta de demonstração automático deixou de ser criado: o atleta escolhe-se na lista.
- **Estado:** Provisória.

### D-076 — VFC, FC de repouso e sono vindos do Intervals.icu
- Em cada sincronização (a mesma das voltas) lê-se o bem-estar diário do Intervals e copiam-se **só as medições**: `hrv` (rMSSD) → VFC, `restingHR` → FC de repouso, `sleepSecs` → horas de sono. Nomes confirmados na especificação oficial da API (`/api/v1/docs`).
- **Não se copiam** as escalas subjetivas do Intervals (dores, cansaço, stress, humor, motivação): a especificação não documenta a escala e o questionário da manhã é o da Wattwise.
- A VFC do Intervals tem a sua própria linha de base (fonte "intervals"), como qualquer outra fonte (D-026): 14 dias a calibrar antes de contar.
- **O que o atleta escreve prevalece**: se corrigir o sono no questionário, a sincronização seguinte não o sobrepõe. O questionário da manhã deixou de apagar o registo do dia: junta-se ao que já lá estava.
- Uma falha no bem-estar não impede a importação das voltas (fica um aviso).
- No painel do treinador cada atleta mostra "VFC ✓", "VFC a calibrar" ou "sem VFC".
- Conta do Paulo: o relógio não envia VFC/sono para o Intervals, por isso não há dados para validar com valores reais; testado com dados de teste.
- **Estado:** Provisória.

### D-077 — Primeira instalação num servidor (Render, Frankfurt) para o Paulo testar
- **Onde:** Render, região de Frankfurt (UE): servidor `0.5c-512mb` (7 $/mês, sempre ligado: o plano gratuito adormece ao fim de 15 minutos sem visitas e a sincronização parava) e PostgreSQL `0.1c-256mb` (6 $/mês: a base de dados gratuita é apagada ao fim de 30 dias). Preços e nomes dos planos lidos na documentação oficial do Render.
- **Como:** `render.yaml` (Blueprint) + `Dockerfile` que compila a versão web da app e a serve no mesmo endereço da API. A base de dados só aceita ligações do próprio servidor (`ipAllowList: []`).
- **Proteção provisória:** até haver contas (Fase 6), todo o acesso pede uma palavra-passe (`WATTWISE_SENHA`), exceto `/saude`. Chave do Intervals e palavra-passe ficam só nas variáveis do Render.
- **Verificado:** servidor contra PostgreSQL real (criar atleta, importar do Intervals, decisão do dia, questionário, painel, plano, apagar); passos da imagem repetidos numa pasta limpa; app web aberta com palavra-passe. A imagem Docker completa não foi compilada nesta sessão (o Docker Hub recusou o download das imagens base); o Render compila-a na instalação.
- **A confirmar com o jurista:** Render é uma empresa dos EUA com servidores na UE; alternativa europeia: Scaleway (Paris).
- **Estado:** Provisória. A palavra-passe única foi substituída pelas contas (D-078).

### D-078 — App aberta: cada pessoa inscreve-se no site e vê só os seus dados
- **Pedido do Paulo (22/12/2026):** "quero esta aplicação sem mim associado… cada pessoa entre" e "quero que entrem no site e façam a inscrição". A Wattwise passa de app do treinador a app do atleta.
- **Contas:** email + palavra-passe (mín. 10 caracteres, config `contas`). Palavra-passe guardada só como resumo scrypt com sal; sessão com código aleatório de 256 bits, guardado como resumo SHA-256, válida 30 dias (config). Erro de entrada igual para email desconhecido e palavra-passe errada.
- **Acesso:** cada conta tem no máximo um atleta e só chega aos dados dele (403 nos outros). A área do treinador e a ligação com a chave do Intervals ficam só para administradores (`WATTWISE_ADMINS`), escondidas para os restantes.
- **Primeiro perfil:** feito pelo próprio atleta (nome, nascimento, sexo, peso, nível, disciplina, tempo por dia, equipamento, FTP/FC máx. opcionais) com o seu próprio consentimento de dados de saúde; menores de 14 anos: autorização do responsável legal (regras de D-045, sem mudança).
- **RGPD:** apagar a conta (DELETE /eu) apaga conta, sessões e todos os dados do atleta. Ao sair, a app apaga do telemóvel as cópias guardadas.
- **Inscrição fechada por defeito:** com `WATTWISE_CODIGO_CONVITE` pede o código; só abre a todos com `WATTWISE_INSCRICAO_ABERTA=1`, depois da política de privacidade e dos termos revistos pelo jurista.
- **Por fazer:** recuperação de palavra-passe e limite de tentativas: D-079; ligação de cada atleta ao Intervals: D-080.
- **Estado:** Provisória.

### D-079 — Recuperar a palavra-passe, limite de tentativas e rascunho legal
- **Recuperar a palavra-passe:** "Esqueci-me da palavra-passe" envia por email uma ligação (`/?recuperar=…`) de uso único, válida 60 minutos (config `contas.recuperacao_min`), guardada só como resumo. A resposta é sempre a mesma, exista ou não a conta. Ao escolher a nova, todas as sessões abertas terminam. Envio por SMTP com STARTTLS (biblioteca padrão), para não depender de um fornecedor; dados SMTP nas variáveis do Render. Sem SMTP configurado responde 503. O envio real por SMTP não foi testado nesta sessão (sem servidor de email); o percurso completo foi testado com um envio simulado.
- **Limite de tentativas:** 5 palavras-passe erradas seguidas para o mesmo email bloqueiam a entrada nesse email 15 minutos (config). Contagem em memória (um só servidor); quem souber o email de alguém pode bloqueá-lo 15 minutos, aceite nesta fase.
- **Rascunho legal:** `docs/legal/privacidade.md` e `docs/legal/termos.md`, escritos a partir do que a app faz hoje, com campos por preencher e pontos marcados para o jurista (idades, garantias da Render como empresa dos EUA, cópias de segurança, contas inativas). Não publicar antes de revistos.
- **Estado:** Provisória.

### D-080 — "Ligar com Intervals": cada atleta liga a sua própria conta (OAuth)
- **Fonte:** instruções oficiais (forum.intervals.icu/t/2759 e /t/80090, lidas a 22/12/2026). Registo da app em intervals.icu/oauth/apply (fica "Pending" até aprovação); autorização em /oauth/authorize; troca do código em POST /api/oauth/token em menos de 2 minutos; chamadas com "Authorization: Bearer" e atleta "0"; ao desligar, DELETE /api/v1/disconnect-app.
- **Âmbitos pedidos:** só leitura, `ACTIVITY:READ,WELLNESS:READ` (minimização). Não se pede SETTINGS: o perfil é preenchido pelo próprio atleta na Wattwise.
- **Segurança:** PKCE S256 e `state` aleatório de uso único, válido 10 minutos, guardado no servidor (em memória: um só servidor); token guardado cifrado (Fernet, chave derivada por SHA-256 de `WATTWISE_CHAVE_CIFRA`, gerada pelo Render). Uma conta do Intervals só pode estar ligada a uma conta Wattwise.
- **Comportamento:** depois de autorizar, o atleta volta logo à app e as voltas dos últimos 90 dias são importadas em segundo plano; daí em diante, a sincronização automática de 15 em 15 minutos usa o token de cada atleta. Desligar ou apagar a conta revoga o token no Intervals. Os atletas ligados pela chave do treinador (D-074) continuam a funcionar.
- **Testado:** percurso completo com o Intervals simulado (testes e navegador). A troca real do código só pode ser testada depois de a app ser aprovada pelo Intervals.
- **Estado:** Provisória.

## D-081 — O atleta pode mudar o treino do dia e ver a galeria de treinos (22/12/2026)
- **Pedido:** "os atletas também deverão poder alterar o treino do dia e ir à galeria de treinos".
- **Galeria:** `GET /treinos` (com sessão) mostra os 240 treinos da biblioteca, com filtros de tipo, ambiente e duração, a dificuldade de 1 a 5 e os blocos. Os alvos em watts do atleta estão em `GET /atletas/{id}/treinos/{tid}`.
- **Troca:** `POST /atletas/{id}/hoje/trocar {treino_id, data?}` serve para hoje ou dias seguintes (não para dias passados). Fica guardada na tabela `trocas`, que é nova e por isso não precisa de migração. `DELETE` volta ao treino proposto. O `/hoje` passa a devolver `treino` (o que vai fazer), `treino_proposto`, `trocado` e `aviso_troca`, e a decisão guardada inclui `troca_atleta`.
- **O motor continua a mandar na segurança:**
  - Em dia **bloqueado** (não treinar) não é possível trocar.
  - Em dia **vermelho** (recuperar) só se pode trocar por recuperação ou resistência.
  - Se o estado piorar depois da troca (por exemplo, com o questionário respondido mais tarde), a troca é anulada e o atleta vê um aviso.
- **Exportar o ZWO** envia o treino que o Hoje mostra: o que o atleta escolheu ou o que o motor decidiu (já adaptado).
- O plano dos dias seguintes ajusta-se pela carga real que o atleta fizer, através da reorganização da semana que já existia. A troca não altera o plano guardado.

## D-082 — Guia de cada treino: o que é e no que ajuda (22/12/2026)
- **Pedido:** "quero que descrevas o treino e digas no que o vai ajudar".
- `ww.guia_treino.guiar()` gera o guia com regras fixas, sem LLM, a partir do tipo e dos passos. O guia tem:
  - **objetivo:** uma frase;
  - **no que te vai ajudar:** por tipo, mais extras detetados na estrutura (cadência baixa ou alta, sprints, sobe e desce à volta do limiar, duração ≥ 2h30);
  - **como se faz:** aquecimento, blocos agrupados ("5 × 4 min a … com … fácil entre cada"; "3 séries de: …") e arrefecimento, com os watts do atleta, FC ou esforço percebido (os mesmos de `ww.alvos`), ou em % do FTP na galeria;
  - **como te deves sentir:** escala 1–10 e o teste da fala;
  - **dicas:** ventoinha e ERG no rolo; estrada segura lá fora; 30–60 g de hidratos por hora a partir de 90 min; não começar forte demais nos VO2máx e anaeróbios.
- Aparece no Hoje (cartão "O treino de hoje"), na Galeria e no Calendário (sem as dicas).
- Os textos são de fisiologia geral do treino, sem conselho médico. **A rever pelo Paulo**, como treinador.

## D-083 — A app põe os treinos no calendário do Intervals.icu de cada atleta (22/12/2026)
- **Pedido:** "quero ser independente e cada atleta deverá ser independente; os treinos seguem diretos para o Intervals; o próprio treinador é a aplicação".
- **Fonte oficial** (openapi do Intervals.icu e forum.intervals.icu/t/2759):
  - Âmbito `CALENDAR:WRITE` (inclui a leitura).
  - `POST /api/v1/athlete/0/events/bulk?upsert=true`, com `EventEx` (category WORKOUT ou RACE_A/B/C, start_date_local, type, name, external_id, file_contents + filename .zwo). O upsert atualiza pelo external_id criado pela mesma app OAuth.
  - `PUT /api/v1/athlete/0/events/bulk-delete` com `[{external_id}]`.
- **Independência:** só com o token do próprio atleta (OAuth). Nada passa pela chave do treinador.
- **O que vai para o calendário:**
  - os treinos de hoje e dos dias seguintes (`intervals.dias_calendario: 7`);
  - **hoje** vai já adaptado pelo motor, ou com a troca do atleta;
  - os dias seguintes vão como no plano;
  - provas como RACE_A/B/C (as D vão como C);
  - num dia de descanso, ou se o dia ficar bloqueado, apaga-se o treino que lá estava.
- O ficheiro é um ZWO em % do FTP. A descrição leva o guia do treino (D-082). O tipo é VirtualRide (indoor) ou Ride (outdoor), conforme a versão principal.
- external_id = `wattwise-AAAA-MM-DD` (um treino da app por dia).
- **Quando se envia:**
  - depois de qualquer pedido que mude o plano ou o dia (troca, questionário da manhã, provas, perfil, FTP, sincronização), através do middleware `EnviarDepois`;
  - em cada ciclo de sincronização automática (15 min). Se nada mudou, não se envia (resumo SHA-256).
- **Falhas:** nunca estragam o pedido do atleta. Ficam no Perfil ("erro_envio") e tenta-se de novo no ciclo seguinte.
- **Desligar:** retira do calendário os treinos futuros criados pela app e revoga o token.
- **Ligações antigas** sem `CALENDAR:WRITE`: o Perfil pede para desligar e voltar a ligar.
- O que o Intervals faz depois (enviar para Garmin, Zwift, Wahoo…) depende do que o atleta lá ligar. Isso não foi verificado aqui.

## D-084 — Política de privacidade e termos publicados na aplicação (22/12/2026)
- **Pedido:** "temos de criar uma política de privacidade e colocar na aplicação". O Intervals também a pode pedir no registo da app.
- Os textos estão em `backend/app/legal/*.md`, atualizados com o que a app faz hoje: contas, galeria e troca de treino, leitura do Intervals e escrita no calendário (D-083), alojamento em Frankfurt e explicações sem IA.
- São páginas públicas, sem sessão: **/privacidade** e **/termos**, convertidas para HTML no servidor sem dependências novas.
- **Os dados pessoais do responsável não estão no repositório.** Vêm das variáveis do Render `WATTWISE_RESPONSAVEL` (nome ou empresa, NIF, morada) e `WATTWISE_EMAIL_PRIVACIDADE`. Se faltarem, a página mostra "[por preencher]".
- Enquanto `WATTWISE_LEGAL_REVISTO` ≠ `1`, a página mostra "Versão provisória, em revisão jurídica".
- **Ligações na app:**
  - no ecrã de entrada, com o aviso "Ao criares a conta aceitas os termos de utilização";
  - por baixo do consentimento dos dados de saúde, na inscrição;
  - no Perfil, em "A minha conta".
- **Decisões tomadas nos textos, a confirmar pelo jurista:**
  - idade mínima de 10 anos e autorização do responsável abaixo dos 14 (mais exigente do que os 13 anos da Lei 58/2019);
  - cópias de segurança guardadas até 30 dias;
  - serviço gratuito por agora;
  - litígios de consumo encaminhados para a lista do consumidor.gov.pt.

## D-085 — Subscrição paga com o Stripe, preparada em modo de teste (22/12/2026)
- **Pedido:** "prepara em modo de teste, 14 dias grátis".
- **Fontes oficiais:** especificação da API do Stripe (github.com/stripe/openapi, spec3.json, versão 2026-09-30) e a biblioteca stripe-python (assinatura dos webhooks).
  - Checkout `mode=subscription` com `client_reference_id`, `customer_email`, `locale=pt` e `subscription_data[trial_end|metadata]`.
  - Portal do cliente com `/v1/billing_portal/sessions`.
  - Webhook: HMAC-SHA256 de `t.corpo`, tolerância de 300 s.
  - O fim do período está em `items.data[].current_period_end`.
- **14 dias grátis sem cartão,** a contar da criação da conta (ou de `WATTWISE_PAGAMENTOS_DESDE`). Valor em `pagamentos.dias_experiencia`.
  - Quem subscreve durante os dias grátis só paga quando acabam (`trial_end`).
  - Se faltarem menos de 48 h, paga logo. A regra de mínimo de 48 h para o `trial_end` vem da documentação do Stripe e não está escrita na especificação: é conservadora.
- **Acesso:** subscrição em `active`, `trialing` ou `past_due` (pagamento falhado que o Stripe ainda está a tentar cobrar).
  - Administradores e `WATTWISE_ISENTOS` não pagam.
  - Sem acesso (402), ficam bloqueados o Hoje, o plano, a galeria, a troca e a exportação de treinos, e deixa-se de enviar treinos para o calendário do Intervals.
  - **Os dados nunca ficam presos:** o perfil, a exportação de dados (RGPD) e o apagar da conta funcionam sempre.
- **Só bloqueia com `WATTWISE_PAGAMENTOS=1`.** Sem isso, a subscrição aparece, mas nada fica bloqueado.
- O estado vem dos avisos do Stripe (`customer.subscription.*`, com `metadata.conta_id`) e fica na tabela nova `subscricoes`.
- Apagar a conta cancela a subscrição no Stripe.
- Os preços são lidos do Stripe (`GET /v1/prices/{id}`). O desconto do anual é calculado.
- **Falta fazer** antes de cobrar a sério: faturação certificada (AT), IVA e termos com as condições de pagamento.

## D-086 — Política de privacidade no estilo de puncheur.app/privacy (23/12/2026)
- **Pedido:** "deves fazer tipo isto https://puncheur.app/privacy". Segui a estrutura e o estilo dessa página, com texto escrito de raiz (nada copiado):
  - fundo escuro, "← Voltar" no topo e o email e o site com ícones;
  - listas curtas por origem dos dados ("Quando crias a conta", "As tuas voltas", "Do Intervals.icu"…);
  - uma lista do que a Wattwise **não** faz;
  - passos para apagar os dados, uma secção de fase de testes e o contacto no fim.
- **Mantém-se o que a lei portuguesa e o RGPD exigem** e o exemplo não tem: responsável, base legal, consentimento explícito para os dados de saúde, menores (10 e 14 anos), CNPD e transferências para fora da UE.
- **Acrescentado o Stripe** (D-085): os dados do cartão não passam pela Wattwise; só guardamos o id de cliente, o estado e a data de renovação.
- **Promessas novas:** confirmar um pedido de apagamento por email em 2 dias úteis e apagar em até 30 dias.
- **Botão novo "Exportar os meus dados" no Perfil** (o ficheiro JSON de `/atletas/{id}/exportar`), para que o que a política promete exista na app.
- Os termos usam o mesmo desenho.

## D-087 — Responsável pelo serviço: Paulo Lopes, NIF 241693020 (23/12/2026)
- **Pedido:** "mete o meu nome paulo lopes nif 241693020".
- O nome e o NIF são dados de identificação que a página publica (RGPD art. 13.º; DL 7/2004, art. 10.º). Ficam como valores por defeito em `backend/app/legal/__init__.py`:
  - na política, só o nome;
  - nos termos, o nome e o NIF.
- `WATTWISE_RESPONSAVEL`, `WATTWISE_NIF` e `WATTWISE_MORADA` no Render substituem-nos, por exemplo quando houver empresa.
- **O email de contacto não fica no repositório,** que é público: vai na variável `WATTWISE_EMAIL_PRIVACIDADE` do Render.
- A morada só aparece se for definida em `WATTWISE_MORADA`. A lei do comércio eletrónico exige-a quando houver cobrança.

## D-088 — Logo da Wattwise: blocos de treino (28/12/2026)
- **Pedido:** "faz um logo". Mostrei três propostas originais e o Paulo escolheu a **A**.
- **A marca:** cinco barras de um treino de intervalos, a verde-lima `#CCFF33` sobre grafite `#0E1116`. As barras altas ficam nas pontas e a do meio é mais suave, formando um "W". Há uma linha de base por baixo.
- **Desenho único:** a marca está num quadro 24×24 e é a mesma em todo o lado:
  - na app, no componente `Logo` (`mobile/src/componentes/base.tsx`), usado no cabeçalho do "Hoje" e no ecrã de entrada;
  - nas páginas legais, em `MARCA` (`backend/app/legal/__init__.py`), no cabeçalho e no ícone do separador.
- **Ficheiros gerados a partir do desenho:** `icon.png` (1024, quadrado cheio, porque o sistema arredonda os cantos), `favicon.png`, `splash-icon.png` e os ícones adaptativos de Android (frente, fundo grafite e monocromático).
- **app.json:** nome "Wattwise", fundo do ícone Android e ecrã de arranque em grafite.
- Saiu o ícone antigo `logo` (o traço em "W").

## D-089 — Progresso com os dados reais do atleta (28/12/2026)
- **Pedido:** "na parte do progresso gostava de dar mais dados aos atletas".
- **Cálculos:** o novo módulo `core/src/ww/progresso.py` (com testes) só agrega o que já está guardado. Não há modelos novos nem IA.
- **O pedido `GET /atletas/{aid}/progresso`** (só o próprio atleta, com acesso pago) devolve:
  - **Forma real**, nos últimos 90 dias: condição, fadiga e frescura com a faixa. Usa o mesmo ponto de partida do Intervals que o motor (D-075).
  - **Semanas**, nas últimas 12, de segunda a domingo: horas, carga e número de voltas.
  - **Melhores esforços** em 5 s, 15 s, 1, 5, 20 e 30 min, nos últimos 90 dias e nos 90 anteriores, com W/kg. Não há 60 min, porque cada volta só guarda até 30 min (`eftp.duracoes_curva_s`).
  - **Recordes:** o melhor dos últimos 28 dias que supere todo o histórico anterior. Sem histórico anterior não conta.
  - **Zonas** dos últimos 28 dias: tempo nas 7 zonas de potência e nas 3 de Seiler (`seiler.potencia_ultima_zona`).
  - **Recuperação:** VFC, FC de repouso e sono, com a média de 7 dias, a de 28 dias e a série.
- As janelas ficam em `config/motor.yaml`, na secção `progresso`.
- **Ecrã:** forma real em cima. Seguem-se as semanas, os recordes (só quando existem), os melhores esforços, as zonas, a recuperação, o FTP/eFTP e, no fim, a condição prevista pelo plano.
- **Nomes das faixas de frescura no ecrã:** Muito fresco, Fresco, Equilibrado, A construir, Cansaço elevado, A calibrar.
- **Frescura no mesmo momento (pedido do Paulo):** no Progresso, condição, fadiga e frescura são as três do fim de hoje, já com as voltas de hoje, com frescura = condição − fadiga. A faixa usa essa frescura ÷ condição.
  - O motor continua a usar a frescura de ontem (D-009) para decidir o treino do dia.
- **Texto do "Cansaço elevado":** passou a "atenção à recuperação" em vez de "o motor vai aliviar", porque o motor também pesa a VFC, o sono e o questionário.

## D-090 — FC média durante o sono (28/12/2026)
- **Pedido:** "tb estás a ter atenção à FC enquanto dorme o atleta". O Paulo deixou a forma ao meu critério.
- **Importação:** a FC média do sono vem do campo `avgSleepingHR` do bem-estar do Intervals (verificado na especificação oficial da API) e fica como `fc_sono`.
- **No motor, só substitui.** A FC média do sono é sempre uns batimentos mais alta do que a FC de repouso (a mais baixa da noite), por isso as duas não se misturam na mesma linha de base. Contá-las juntas também daria peso a dobrar ao mesmo sinal.
  - A FC de repouso continua a ser a principal.
  - A do sono só é usada quando não há nenhuma FC de repouso nos últimos `recuperacao.fcr_janela_escolha_dias` (28), com as mesmas regras de linha de base e de alerta (`ww.recuperacao.serie_fc_noturna`).
- **Progresso:** o cartão Recuperação mostra "FC no sono" (média de 7 dias comparada com a de 28) só quando o relógio a mede.
- **Política de privacidade:** a lista de dados vindos do Intervals inclui agora a FC média durante o sono.

## D-091 — Convite por atleta e treinos no calendário pela chave do treinador (29/12/2026)
- **Pedido:** os atletas treinados pelo Paulo devem conseguir usar a app já, antes de a app OAuth do Intervals ser aprovada.
- **Convite:**
  - No separador Atletas, o administrador carrega em "Convidar" e recebe uma ligação `/?convite=CÓDIGO`. É de uso único, vale `contas.convite_atleta_dias` (7) dias e um convite novo anula o anterior. Guarda-se só o resumo SHA-256 do código, como nas sessões.
  - O atleta abre a ligação (só aparece o primeiro nome dele), cria a conta com o seu email e palavra-passe e dá ele próprio o consentimento dos dados de saúde, registado em nome dele.
  - A conta fica ligada ao perfil que já tinha as voltas e o plano, e é permanente: o que expira é a ligação.
  - Funciona mesmo com as inscrições fechadas, porque o convite é a autorização.
- **Calendário pela chave do treinador** (`WATTWISE_INTERVALS_KEY`):
  - Liga-se atleta a atleta no painel ("Enviar treinos para o Intervals") e fica em `perfil._calendario_treinador`.
  - **Temporário:** segundo o fórum oficial (t/609), as apps usadas por várias pessoas devem usar OAuth. Com OAuth, usa-se sempre a ligação do próprio atleta.
  - **Como funciona:** o `upsert` e o apagar por `external_id` só valem para eventos criados pela mesma app OAuth (especificação oficial de `events/bulk` e `bulk-delete`). Por isso, com a chave, a app lê os eventos de hoje até aos 6 dias seguintes, apaga pelo número só os da Wattwise (`external_id` "wattwise-…" ou a marca "Planeado pela Wattwise" na descrição) e cria os novos. Os eventos do treinador ou do atleta nunca são tocados.
  - Ao desligar, retira os da Wattwise.
  - Erros como o 403 (o atleta não deu acesso pela API) ficam registados e aparecem no painel.
- **"Este sou eu":** o treinador que também treina liga a própria conta ao seu perfil de atleta (só se esse perfil não tiver a conta de outra pessoa) e continua a ver o separador Atletas.
- **Painel do treinador:** mostra se o atleta tem conta, se o calendário está ligado, o último envio, o erro e a permissão do Intervals (`icu_permission`).

## D-092 — Horas de treino por semana no perfil (29/12/2026)
- **Pedido do Paulo:** no perfil, o atleta escolhe quantas horas semanais tem para treinar.
- **No Perfil, "Tempo para treinar":** o atleta escolhe as horas por semana (de 2 a 25, de hora a hora), os dias em que pode treinar e o dia do treino longo. Ao guardar, o plano é refeito.
- **Regra (`ww.horas.repartir_horas`, valores em `perfil.*` no motor.yaml):**
  - Cada dia escolhido recebe uma parte proporcional ao seu peso: dia longo 2,5, o outro dia de fim de semana 1,75, dias úteis 1.
  - Cada parte é arredondada a 15 minutos, com pelo menos 30 minutos por dia.
  - A diferença do arredondamento vai para o dia longo, para a soma bater certo com as horas escolhidas.
  - São recusadas as combinações impossíveis: horas a menos para os dias escolhidos, mais de 12 h num dia, ou dia longo fora dos dias escolhidos.
- **Exemplo:** 8 h à terça, quinta, sábado e domingo, com o dia longo ao domingo, dá 1 h 15 + 1 h 15 + 2 h 15 + 3 h 15.
- **O resto do motor não muda:** continua a receber os minutos de cada dia (`disponibilidade`) e o `dia_longo`. O total escolhido fica em `perfil.horas_semana`. Se alguém mudar os minutos dia a dia, esse total deixa de valer.

## D-093 — Mais treinos na galeria (29/12/2026)
- **Pedido do Paulo:** mais treinos na galeria, nos tipos que mais faltam.
- **O que faltava** (contagem por tipo e duração): voltas longas com estrutura ao fim de semana (só havia Z2 simples e poucas variantes), sessões de qualidade de 30–40 min para dias de semana apertados, e treinos específicos de prova (ataques, subidas).
- **16 treinos novos**, escritos de raiz em `core/tools/gerar_biblioteca.py` e com nomes de marca nossos (D-052):
  - **Voltas longas, só na rua:** Sorraia (Z2 3 h 30), Sabor (Z2 4 h), Tua (3 h com 4 subidas de 8 min), Ave (volta de grupo 3 h com 8 acelerações de 30 s), Alva (4 h com 3 × 20 min a tempo), Mira (3 h 30 com final a tempo), Arade (3 h com 2 × 20 min de sweet spot).
  - **Voltas longas, também no rolo:** Ceira (2 h com 3 subidas de 10 min), Coura (1 h 45 com cadência).
  - **Sessões curtas:** Corgo (Z2 45 min), Soajo (sweet spot 2 × 8 min), Cabreira (tempo 20 min), Montachique (limiar 2 × 8 min), Montemor (força 3 × 5 min).
  - **Específicos de prova:** Somiedo (limiar com ataques 3 × 10 min), Xorret de Catí (subidas 5 × 6 min ao limiar).
- **As voltas longas ficam no tipo resistência**, com o trabalho abaixo de 95% do FTP. A Ave tem 4 min acima, abaixo do limite de 5 min, por isso não conta como dia de intensidade alta.
- **Ficaram de fora:**
  - um VO2máx 30/30 de 35 min: o motor escolhê-lo-ia em vez da ativação antes das provas, e conta como dia intenso;
  - uma simulação de corrida e um gravel com acelerações: misturam zonas e não cabem num tipo só. Ficam para uma futura categoria "prova".
- **Teste de segurança da simulação corrigido:** a verificação de dias seguidos de intensidade alta olhava para o pior momento de todo o histórico. Um excesso antigo do próprio atleta (uma volta de grupo num dia de descanso) marcava como erro todas as prescrições seguintes. Agora conta só a sequência do próprio dia.
- **Para já, o plano continua a usar a Resistência Z2 (Tejo), esticada até ao tempo do dia longo.** Os treinos novos estão na galeria e no "Mudar treino". Pô-los a rodar no plano fica para a fase dos dois dias longos.

## D-094 — Memória do servidor: os ficheiros FIT deixam de ser carregados em todos os pedidos (29/12/2026)
- **Problema:** o Render reiniciou o serviço por passar os 512 MB de memória, logo depois de se adicionar um segundo atleta com 90 dias de voltas.
- **Causa:** a tabela de atividades guarda o FIT original, e qualquer consulta às voltas de um atleta trazia todos esses ficheiros para a memória: Hoje, Progresso, painel e cada volta importada. A app nunca volta a ler esses ficheiros. Além disso, a importação inicial guardava as 90 voltas numa só transação, e cada volta nova voltava a carregar as anteriores com os ficheiros.
- **Correção:**
  - A coluna `ficheiro` passa a ser carregada só quando é pedida (`deferred`). Não muda nada na base de dados.
  - A sincronização grava cada volta logo a seguir a importá-la e larga o FIT da memória antes de passar à seguinte.
- **O FIT original continua guardado tal como está**, para auditoria e para o RGPD (D-018).

## D-095 — Ligar ao Intervals um perfil criado pelo próprio atleta (29/12/2026)
- **Caso:** o César criou conta sozinho, com o código geral, e o seu próprio perfil, sem ligação ao Intervals. Ao mesmo tempo, adicionou o Paulo como treinador no Intervals. Na Wattwise apareciam duas linhas: o perfil dele "sem Intervals" e o atleta do Intervals "por adicionar".
- **Solução:** no cartão de cada atleta "por adicionar", a app mostra os perfis da Wattwise ainda sem Intervals, com o botão "É o perfil de …". Ao carregar, liga esse perfil ao atleta do Intervals (`PUT /atletas/{id}/intervals`, só para o administrador) e importa logo as voltas.
- **Regra nova:** um atleta do Intervals só pode estar ligado a um perfil da Wattwise. A segunda ligação é recusada com o erro 409.

## D-096 — "Os meus dados" no Perfil e peso vindo do Intervals (30/12/2026)
- **Pedido do Paulo:** no perfil do atleta deve haver um campo para o peso e para mais alguns dados.
- **Cartão "Os meus dados"** (`PUT /atletas/{id}/dados`, o próprio atleta ou o administrador):
  - Campos: peso, FC máxima, FC de limiar, FC de repouso, nível, disciplina, sexo, data de nascimento e equipamento (potenciómetro, rolo inteligente, cinta FC).
  - Só muda o que vem no pedido. As FC escritas ficam com a fonte "atleta". Cada mudança refaz o plano.
  - Limites de FC em `perfil.fc_*_limites` (motor.yaml). A FC de repouso tem de ficar abaixo da de limiar, e a de limiar abaixo da máxima. O peso tem de estar entre 30 e 200 kg, como na inscrição.
- **Peso do Intervals:** em cada sincronização, entra no perfil a pesagem mais recente do bem-estar (campo oficial `weight`), mas só se for de um dia posterior ao último peso escrito à mão. As pesagens marcadas `tempWeight` ficam de fora. Não se guarda o histórico diário do peso: só o valor atual, no perfil.
- **Ficaram de fora a altura, a percentagem de gordura e afins:** o motor não os usa (minimização, RGPD).
- **Política de privacidade** (30/12/2026): passa a dizer que o peso mais recente registado no Intervals é usado para manter o perfil atualizado.

## D-097 — App OAuth do Intervals aprovada: passagem da chave do treinador para a ligação do atleta (31/12/2026)
- **O Intervals aprovou a app OAuth.** Basta pôr `WATTWISE_INTERVALS_CLIENT_ID` e `WATTWISE_INTERVALS_CLIENT_SECRET` no Render (nunca no código nem na conversa). O endereço de regresso é `{WATTWISE_URL_SITE}/intervals/oauth/retorno`, que tem de ser exatamente o que está registado na app do Intervals. Permissões pedidas: ACTIVITY:READ, WELLNESS:READ e CALENDAR:WRITE.
- **Atletas ligados pela chave do treinador** (D-091, como o Paulo e o César) passam a ver no Perfil o botão "Ligar com a minha conta do Intervals". As voltas já importadas ficam.
- **Ao ligar por OAuth**, os treinos que a chave do treinador pôs no calendário são retirados (só os da Wattwise) e o envio pela chave é desligado. O Intervals só deixa a app substituir os eventos que ela própria criou, por isso ficavam treinos repetidos. A partir daí o calendário vai pela ligação do atleta.
- **A chave do treinador continua a servir** para os atletas que ainda não ligaram a sua conta.

## D-098 — Wattwise no ecrã principal do telemóvel (31/12/2026)
- **Pedido do Paulo:** pôr a aplicação no ecrã principal do telemóvel.
- **Ficheiros novos em `mobile/public/`** (o Expo copia-os para a versão web):
  - `manifest.json`: nome Wattwise, abre em modo `standalone`, sem as barras do navegador;
  - ícones de 192 e 512 px, uma versão "maskable" para o Android (com margem, porque o Android corta em círculo) e `apple-touch-icon` de 180 px para o iPhone, todos feitos a partir de `assets/icon.png` (logo A, D-088);
  - `index.html`: o modelo da página com as etiquetas `apple-mobile-web-app-*`, `theme-color` e `viewport-fit=cover`.
- **Não é uma app de loja** (App Store ou Google Play): é o mesmo site, instalado a partir do navegador. Cada versão nova chega logo, sem atualizar nada.

## D-099 — A volta feita aparece no dia, mesmo que não seja o treino planeado (01/01/2027)
- **Pedido do Paulo:** fez 2h25 diferentes do plano e não via esse treino na app.
- `GET /atletas/{id}/hoje` devolve `feitas` (as voltas desse dia) e `GET /atletas/{id}/plano` devolve `feitas` por dia, desde a segunda-feira da primeira semana do plano. Cada volta traz a hora, a duração, a carga, a intensidade, a potência média e normalizada, a FC média e a origem (ficheiro ou Intervals). Só entram as voltas principais: os duplicados ficam de fora.
- **Hoje:** cartão "Volta feita hoje" por cima do treino do dia, a dizer que a volta conta para a carga e que o plano dos próximos dias se ajusta.
- **Calendário (vista Semana):** por baixo do treino de cada dia, "✓ Feito: …".
- O motor já contava estas voltas (carga real e reorganização da semana). Isto só as mostra.

## D-100 — Alerta quando o treino fica aquém ou passa do planeado; "Treino de hoje feito" (01/01/2027)
- **Pedido do Paulo:** avisar quando o treino não é cumprido, fica aquém, ou quando a carga é maior do que a planeada.
- **Regra no motor** (`ww/cumprimento.py`, determinística): compara a soma da carga das voltas do dia com a carga do treino proposto nesse dia. Limites em `cumprimento` (motor.yaml):
  - menos de 80 % é "aquém" (apertado a 01/01/2027 para 90 %, a pedido do Paulo);
  - mais de 130 % é "acima" (apertado para 115 %);
  - no meio é "cumprido";
  - em dia de descanso, até 30 de carga (apertado para 20) é "rolagem leve" e acima disso é "era dia de descanso".
- **Carga proposta:** a da decisão guardada desse dia (com a troca do atleta e a versão escolhida, se houver). Sem decisão guardada, usa a do plano.
- **Hoje:**
  - o cartão da volta mostra o resultado, a verde (cumprido) ou a amarelo (alerta), com a percentagem e o que fazer;
  - quando o treino já está feito (cumprido, acima, ou feito em dia de descanso), o cartão principal passa a "Treino de hoje feito" com a carga feita, a planeada e a percentagem, e um atalho para ver o treino planeado;
  - se ficou aquém, o treino planeado continua à vista.
- **Calendário:** os dias com alerta mostram "⚠ …" com a percentagem.
- As voltas já contavam para o motor. Isto só compara e avisa. Os textos são fixos, não há LLM.

## D-101 — Intervalo a intervalo e resumo dos atletas no painel do treinador (01/01/2027)
- **Pedido do Paulo:** as opções 2 e 3 da lista de melhorias.
- **Intervalo a intervalo** (`ww/execucao.py`, determinístico; limites em `execucao` no motor.yaml):
  - Intervalos de trabalho: passos do treino proposto com alvo a partir de 76 % do FTP e com pelo menos 1 min. Rampas não contam.
  - Cada intervalo é procurado na volta pela duração. Para cada duração escolhem-se as N janelas sem sobreposição com a potência média mais alta, atribuídas aos passos pela ordem do tempo. Funciona outdoor, com aquecimentos de duração diferente e sem depender do botão de volta.
  - Resultado de cada intervalo:
    - "no alvo": dentro dos limites do alvo, com 3 % de tolerância;
    - "abaixo", com o minuto em que a média de 60 s caiu abaixo do alvo;
    - "acima";
    - "não feito": média abaixo de 75 % do limite inferior.
  - `GET /atletas/{id}/execucao?data=`: treino proposto (decisão guardada, com a troca e a versão escolhida; escalado à duração proposta), comparado com a volta do dia com potência e maior carga. O FIT lê-se uma vez e o resultado fica em memória.
  - **Hoje:** no cartão da volta, "Intervalo a intervalo · X de N no alvo", com o alvo em watts, a média feita e o minuto da quebra.
- **Painel do treinador:** cada atleta mostra os últimos 7 dias (`cumprimento_7d`): a % da carga planeada que fez, quantos treinos foram cumpridos, ficaram aquém, acima, falhados (dia com treino planeado sem volta) ou feitos em dia de descanso, e alertas de hoje e de ontem. Hoje só conta depois de haver volta, porque o dia ainda não acabou. A regra de resumo está em `ww/cumprimento.resumir_dias`.
- O resultado pela carga (D-100) e o intervalo a intervalo são independentes. Um treino pode ter a carga cumprida e um intervalo abaixo do alvo, e a app mostra as duas coisas.

## D-102 — Cumprimento do plano semana a semana no Progresso (01/01/2027)
- **Pedido do Paulo:** a opção 4 da lista de melhorias.
- **Regra no motor:** `ww/cumprimento.semanas_cumprimento` agrupa por semana (segunda a domingo) a carga feita e a proposta de cada dia e resume-a com `resumir_dias`. Semanas sem nada ficam de fora. Número de semanas em `progresso.semanas_cumprimento` (8).
- **Dias que contam** (`dias_avaliaveis`, partilhado com o painel do treinador): só os dias em que se sabe o que foi proposto, ou seja, há decisão guardada ou o dia está dentro do plano atual. Antes do plano não há "falhados". Hoje só conta depois de haver volta. O painel do treinador (D-101) passou a usar a mesma regra.
- **Progresso:** cartão "Cumprimento do plano" com a % desta semana, a carga feita e a planeada, as contagens e a média das 4 semanas anteriores. Tem um gráfico de barras por semana com uma linha nos 100 %: verde dentro da margem de "cumprido", amarelo fora. Os limites vêm da configuração (`limites_cumprimento`), não estão escritos na app.

## D-103 — App para o atleta se treinar sozinho: "como correu?" e dificuldade que se ajusta (01/01/2027)
- **Direção (Paulo):** a Wattwise é para cada atleta se treinar sozinho. O separador Atletas fica só como painel de apoio do administrador. Deixam de se fazer as funções só de treinador (comentários, avisos ao treinador, calendário da equipa).
- **"Como correu?"** (`PUT /atletas/{id}/atividades/{volta}/sensacao`, 1 a 10): fica guardado na volta (`resumo.rpe`). No Hoje aparece no cartão da volta.
- **Classificação da sessão** (`ww/adaptacao.classificar_sessao`, determinística), só para os tipos de `adaptacao.tipos` (tempo, sweet spot, limiar, VO2máx, anaeróbio, força):
  - **falhou:** sensação 9 ou mais, um intervalo não feito, ou menos de 50 % dos intervalos no alvo;
  - **duro:** sensação 8, ou menos de 80 % no alvo;
  - **fácil:** sensação até 5, com os intervalos no alvo;
  - **bem:** o resto.
  - Sem potência conta só a sensação. Sem intervalos nem sensação, não conta. Se nenhum intervalo foi encontrado, o atleta fez outro treino e também não conta.
  - Guarda-se na tabela nova `sessoes_avaliadas`, uma linha por atleta e dia. É avaliada:
    - ao abrir o intervalo a intervalo;
    - ao responder ao "como correu?";
    - depois de cada sincronização, para as voltas dos últimos 3 dias.
- **Ajuste por tipo de treino** (`ajustes_por_tipo`): o ajuste de cada tipo calcula-se de novo a partir do histórico, por isso o mesmo histórico dá sempre o mesmo resultado.
  - 2 sessões seguidas falhadas ou duras, com pelo menos uma falhada, descem 1 nível;
  - 2 sessões fáceis seguidas, ou 3 bem ou fáceis seguidas, sobem 1 nível;
  - depois de cada mudança, a contagem desse tipo recomeça;
  - o ajuste fica entre −2 e +2.
  - Todos estes valores estão em `adaptacao` no motor.yaml.
- **No plano:** `plano.gerar(..., ajustes=)` soma o ajuste do tipo ao nível de dificuldade que escolhe, sempre dentro do nível máximo do atleta. Na afinação antes de provas e nos testes não há ajuste. Só contam as sessões até ontem: a de hoje muda o plano a partir de amanhã, para o treino de hoje e a comparação com ele não mudarem depois de feito.
- **Ecrãs:**
  - Hoje: diz como foi classificada a sessão e, quando o nível muda, que o próximo treino desse tipo vai ser mais fácil ou mais exigente;
  - Perfil: cartão "Os teus níveis", com o ajuste de cada tipo e as últimas sessões (`GET /atletas/{id}/niveis`).
- Os nomes, a escala e as regras são nossos. Nada vem de apps de terceiros (D-052).

## D-104 — Treino direcionado para a disciplina e tipo de prova (01/01/2027)
- **Pedido do Paulo:**
  - quem escolhe BTT treina para BTT e quem escolhe estrada treina para estrada;
  - quem faz os dois treina para a prova mais próxima;
  - cada prova tem tipo: BTT XCM, BTT XCO, estrada, contrarrelógio e cronoescalada.
- **Disciplinas:** estrada, BTT XCO, BTT XCM (chave interna `btt_maratona`, mantida para não mexer nos perfis), contrarrelógio, **cronoescalada (nova)** e gravel, que se mantém porque já existia. Os tipos da fase específica da cronoescalada são limiar e VO2máx (motor.yaml).
- **Perfil:**
  - disciplina principal, mais **"Também fazes"** (`outras_disciplinas`);
  - **cada prova tem `disciplina`**, que no formulário começa com a principal do atleta.
- **Disciplina de cada semana** (`perfil.disciplina_alvo`):
  - com provas por diante, é a da próxima prova com tipo;
  - prova sem tipo, ou depois das provas, é a principal;
  - sem provas por diante, a principal e as outras alternam entre sessões-chave e semanas.
- **Treinos por disciplina:** os treinos têm um campo novo `disciplinas` (vazio = servem a todas). Há 37 treinos novos, com nomes de marca nossos e versões indoor automáticas:
  - estrada 8: ataques, fuga, pelotão, sprint, tempo de grupo;
  - BTT XCO 6: largada, 30/30, arranques, acima/abaixo, sweet spot variado;
  - BTT XCM 9: subidas longas, tempo longo, limiar a subir, força, volta longa de maratona;
  - contrarrelógio 7: ritmo, 2 × 20, sweet spot na posição, partida, VO2 a cadência alta;
  - cronoescalada 7: subidas ao limiar, VO2 a subir, força em rampa, sweet spot a subir.
  - Cada disciplina tem treinos de nível 1–2 a 4–5.
- **Escolha no plano** (`_escolher_treino(..., disciplina=)`):
  - os treinos marcados só para outras disciplinas ficam de fora, se houver alternativa;
  - os da disciplina da semana têm prioridade quando estão a um nível do alvo;
  - o resto das regras (nível, duração, potência) mantém-se.
- **Galeria:** mostra a disciplina de cada treino.

## D-105 — O atleta mexe no próprio plano (01/01/2027)
- **Mudar de dia:**
  - no Calendário (vista Semana), toca-se num dia de hoje em diante e escolhe-se outro dia **da mesma semana**;
  - se esse dia já tem treino, os dois trocam;
  - as provas não mudam, nem se muda para um dia marcado como indisponível;
  - se a troca deixar mais dias intensos seguidos do que `plano.max_dias_alta_intensidade_seguidos`, é recusada com explicação.
- **Guardar as mudanças:** ficam em `perfil._mudancas` e reaplicam-se sempre que o plano é refeito. As que deixam de ser possíveis (ex.: o motor mudou a semana) ficam de fora sem erro. "Desfazer as mudanças de dia" volta ao plano do motor.
- **"Não posso treinar neste dia"** (`perfil.dias_indisponiveis`, no máximo `plano.max_dias_indisponiveis` = 120):
  - o motor tira esse dia da disponibilidade e volta a distribuir a carga e a sessão-chave pelos outros dias;
  - os dias passados saem da lista;
  - as decisões diárias de hoje em diante são limpas, para não ficarem presas ao plano antigo.
- **Pedidos:** `POST/DELETE /atletas/{id}/plano/mover` e `PUT /atletas/{id}/indisponiveis`. `/plano` devolve `indisponiveis` e `mudancas`.

## D-106 — Regresso depois de uma paragem (01/01/2027)
- **Marcar a paragem:** no Hoje, "Estou doente, lesionado ou de pausa": motivo (doença, lesão, pausa), desde e até. `PUT/DELETE /atletas/{id}/paragem`.
  - No máximo 60 dias parado e até 30 dias à frente.
  - Fica no perfil (`paragem`). Guardar limpa as decisões diárias de hoje em diante e refaz o plano.
- **Regras** (`regresso` em motor.yaml, **a validar pelo Paulo**):
  - dias parados: sem treino;
  - depois, dias **leves** (≤ 60 min, sem sessões-chave) e dias **progressivos** (sessões-chave 1 nível abaixo);
  - semanas com regresso: 80% da carga-alvo;
  - doença e lesão: fase leve 50% mais longa.

  | Dias parado | Dias leves | Dias progressivos |
  |---|---|---|
  | até 3 | 1 | 3 |
  | até 7 | 3 | 7 |
  | até 14 | 5 | 10 |
  | mais | 7 | 14 |
- **Hoje:** mostra "Regresso · dia X de N" ou "estás parado até…".

## D-107 — FTP automático (01/01/2027)
- O motor já tinha a regra das propostas (`ftp_proposta.py`, spec 6.1/7.6); agora o servidor usa-a **sempre que entram voltas** (sincronização com o Intervals ou ficheiro).
- **Quando não propõe:** modo manual, sem potenciómetro ou sem FTP.
- **Resposta do atleta:**
  - proposta pendente: cartão "O teu FTP pode subir / parece ter descido" no Hoje, com "Subir o FTP / Aceitar" ou "Agora não" (`POST /atletas/{id}/ftp/proposta`);
  - sem resposta em 3 dias: descidas aplicam-se (aviso no Hoje durante 7 dias), subidas expiram;
  - recusa ou subida expirada: não volta a propor durante `eftp.dias_apos_recusa` = 14 dias.
- **Treinos de limiar confirmam subidas:** ≥ 2 sessões de limiar ou sweet spot com resultado "bem"/"fácil" nos últimos 28 dias.
- **FTP aceite:** fonte "eftp" e novo registo no histórico. Se o atleta não tinha histórico, o FTP antigo fica a valer "desde sempre", para as voltas antigas não mudarem (`perfil.aplicar_ftp`). O FTP manual mantém o comportamento de D-071.

## D-108 — Estagnação: mudar o estímulo (01/01/2027)
- `estagnacao.avaliar_estagnacao` corre depois de cada importação.
- **Conta como estagnação quando:**
  - o eFTP de hoje sobe menos de 1% face ao de há 8 semanas (eFTP calculado só com as voltas até essa data);
  - o cumprimento do plano nesse período é ≥ 75% (abaixo disso o problema é a regularidade);
  - há ≥ 4 sessões de qualidade avaliadas.
- **Bloco de 3 semanas, a começar na segunda seguinte:**
  - quem fez sobretudo limiar/sweet spot passa a VO2máx/anaeróbio;
  - quem fez metade ou mais de VO2/anaeróbio passa a limiar/sweet spot;
  - só nas fases base e construção (não mexe na fase específica nem na afinação para provas);
  - sem esforço máximo há mais de 42 dias, a 1.ª semana tem um teste de FTP, que depois alimenta a proposta de FTP (D-107).
- Entre blocos, pelo menos 6 semanas. O Hoje explica o bloco e o calendário mostra a nota "bloco de estímulo".
- Os valores estão em `estagnacao` no motor.yaml, **a validar pelo Paulo**.

## D-109 — Duração do regresso, pelo Paulo (01/01/2027)
- **Fase leve** (só treinos leves), pelo Paulo: até 2 semanas parado → 1 semana leve; 2 a 4 semanas → semana e meia (10 dias); mais de 1 mês → 2 semanas.
- **Paragens de 1 a 3 dias** (ex.: constipação): 2 dias leves. Proposta do Claude, a confirmar pelo Paulo.
- **Depois da fase leve:** mantém-se 1 semana (3 dias nas paragens curtas) com as sessões-chave 1 nível abaixo.
- **Doença ou lesão:** o regresso deixa de ser mais longo (`fator_doenca` 1,0), porque estes dias já são os do Paulo. Substitui a tabela de D-106.

## D-110 — Notificação de manhã (Web Push) (01/01/2027)
- **Fontes oficiais** (webkit.org, "Web Push for Web Apps on iOS and iPadOS" e "Meet Web Push"; MDN Push API):
  - no iPhone/iPad funciona a partir do iOS 16.4, **só com a app adicionada ao ecrã principal**;
  - a autorização tem de ser pedida num toque do utilizador;
  - não é preciso conta de programador da Apple;
  - cada envio tem de mostrar uma notificação (`userVisibleOnly`), senão a subscrição é revogada.
  - Android/Chrome e computador usam o mesmo Push API normal, com VAPID.
- **Chaves VAPID:** geradas pelo próprio servidor na 1.ª utilização e guardadas cifradas na base de dados (`chaves_servidor`), com a `WATTWISE_CHAVE_CIFRA` que o Render já gera. O Paulo não precisa de configurar nada. O envio é feito com a biblioteca `pywebpush`.
- **Perfil → "Notificação de manhã":**
  - ligar, escolher a hora (06:00–09:00, 12:00, 18:00; por defeito 07:30, hora de Portugal), enviar uma de teste, desligar;
  - no iPhone fora do ecrã principal, explica como adicionar;
  - se as notificações estiverem bloqueadas, explica onde as autorizar.
- **Conteúdo** (`ww.notificacao`):
  - "Hoje: <treino>" com o tipo, a duração e "Responde à manhã para confirmar o treino";
  - em dia de prova: "Dia de prova";
  - durante o regresso: "Regresso, dia X de N";
  - se ficou por responder o "como correu?" da sessão de qualidade de ontem, junta esse lembrete;
  - nada nos dias parados, nem nos dias de descanso sem nada a lembrar.
- **Envio:**
  - verificação de 5 em 5 min, no máximo uma vez por dia;
  - passados 90 min da hora escolhida, já não se envia nesse dia (ex.: servidor reiniciado);
  - validade de 12 h no serviço de notificações;
  - dispositivos que o serviço diz já não existirem (404/410) são apagados.
- **Segurança:** o servidor só aceita endereços https dos serviços de notificações conhecidos (Apple, Google, Mozilla, Microsoft, em motor.yaml), para nunca fazer pedidos para endereços escolhidos por terceiros.
- **Privacidade:** política atualizada (01/01/2027). A mensagem vai cifrada até ao aparelho e o serviço de notificações não a lê.
- **Não testado num telemóvel real:** o Chromium de testes não tem o serviço de notificações da Google. Falta o teste do Paulo num iPhone e num Android.

## D-111 — Resumo mensal da evolução (01/01/2027)
- **Onde:** no topo do Progresso, "Resumo do mês". Por defeito mostra o último mês completo, com setas para os 6 meses anteriores e para o mês em curso ("Este mês, até agora"). `GET /atletas/{id}/resumo-mensal?mes=AAAA-MM`.
- **Conteúdo** (`ww.resumo_mensal`):
  - horas, voltas e carga contra o mês anterior (▲/▼ %);
  - FTP estimado no início e no fim do mês (eFTP calculado só com as voltas até cada data);
  - recordes do mês (melhor do mês acima de tudo o que havia antes);
  - dias do plano cumpridos, aquém ou falhados;
  - sessões de qualidade pelo "como correu?".
- **Frases por regras** (sem LLM), com os limites em `resumo_mensal` no motor.yaml:
  - FTP subiu, desceu ou manteve-se (±3 W);
  - recordes;
  - horas ±15% face ao mês anterior;
  - cumprimento ≥ 85% (elogio) ou abaixo (sugere ajustar a disponibilidade);
  - metade ou mais das sessões duras ou falhadas.
- **Previsão para a prova:** "A este ritmo chegas a <prova> com cerca de X W". Usa a próxima prova A (ou a mais próxima) e a tendência do eFTP nas últimas 8 semanas.
  - Só aparece com tendência positiva, com potenciómetro, e no mês atual ou no último mês completo.
  - Limites: no máximo +0,5% do FTP por semana e 16 semanas para a frente. Apresentada como estimativa.
- **Notificação do dia 1:** a notificação de manhã (D-110) junta "O resumo de <mês> está pronto no Progresso", se esse mês teve voltas.

## D-112 — Prontidão automática a partir do relógio (01/01/2027)
- **Objetivo:** o treino do dia ajusta-se sozinho com o que o relógio mandou para o Intervals.icu, mesmo que o atleta não responda à manhã.
- **O que já entrava** (D-074/D-090): VFC, FC de repouso, FC média no sono, horas de sono.
- **Novo:** qualidade do sono (`sleepQuality`) e as sensações `fatigue`, `soreness`, `stress`, `mood`. São campos oficiais do esquema `Wellness` da API (https://intervals.icu/api/v1/docs).
- **Escalas:** no Intervals vão de 1 a 4 e 1 é o melhor:
  - dores: 1 baixo … 4 extremo;
  - humor: 1 ótimo … 4 mal-disposto.
  - A fonte é o fórum oficial (tópico "Graphing Wellness Data", resposta do autor).
  - Passam para a escala 1–5 do questionário com mapas no motor.yaml: cansaço/dores/stress [1,3,4,5]; humor [5,4,3,1]. Assim "alto" e "mal-disposto" já contam como sinal, como a resposta 4/5 ou 2/5 na Wattwise.
  - `motivation` não entra: o questionário da Wattwise não a tem.
- **Sono de má qualidade** (4) é um sinal novo, `sono_mau`. Não soma se já houver o sinal "pouco sono", para não contar o mesmo sono duas vezes.
- **A resposta do atleta manda:**
  - o que responde na Wattwise apaga a marca "intervals" desses campos;
  - a sincronização seguinte já não lhes mexe;
  - altera a regra de D-076, que não copiava as sensações.
- **Ecrã Hoje:** cartão "Como acordaste" com sono, VFC, FC de repouso e sensações, a origem ("do teu relógio, via Intervals.icu") e se isso mudou o treino. O botão passa a "Do relógio · mudar" quando as sensações vieram do Intervals.
- **Notificação da manhã:** corre a decisão do dia antes de enviar. Se o treino foi ajustado diz porquê, por exemplo "Treino ajustado: VFC abaixo do normal e pouco sono".
- **Privacidade:** a política de privacidade lista os novos campos importados.

## D-113 — Dia de prova: plano de ritmo, aquecimento, alimentação e balanço (01/01/2027)
- **Quando aparece:** no Hoje, nos 7 dias antes de cada dia de prova (cada etapa conta como um dia). Fechado por defeito; aberto nos 2 últimos dias, com a lista "Antes de sair". Sem duração registada, pede-a com botões (20 min … 6 h+): `PUT /atletas/{id}/provas/duracao`.
- **Tipo do dia:** o da prova (D-104). Uma etapa com "CR"/"contra" na descrição conta como contrarrelógio; com "crono"/"escalada", como cronoescalada.
- **Ritmo** (`ww.dia_prova`, valores em `dia_prova` no motor.yaml; **PROVISÓRIOS, o Paulo valida**):
  - **Contrarrelógio e cronoescalada:**
    - alvo em W pela duração, em fração do FTP (10 min 110%, 20 min 103%, 30 min 100%, 40 min 98%, 60 min 95%, 90 min 90%, 120 min 86%; interpolado em log do tempo), com faixa ±2%;
    - partida no máximo +5%; subida ou vento contra até +8%.
  - **Provas em grupo** (estrada, gravel, XCO, maratona):
    - sem alvo fixo, só a potência normalizada esperada pela duração (IF 0,95 a 1 h … 0,70 a 8 h, ±0,03);
    - um limite para as subidas longas da 1.ª metade (105% do FTP a 1 h … 90% a 8 h);
    - conselhos por disciplina.
  - Sem potenciómetro ou sem FTP: só conselhos pelo esforço.
- **Aquecimento:** provas até 90 min e XCO: 20 min com 3 × 1 min ao ritmo de prova e 2 arranques. Provas mais longas: 10 min. Acabar 10 min antes da partida.
- **Alimentação** (consenso ACSM/AND/DC, Thomas et al. 2016; Jeukendrup 2014):
  - refeição 3 h antes com 2 g/kg de hidratos;
  - provas > 90 min: 7–10 g/kg/dia nos 2 dias antes;
  - durante: nada até 45 min, 20 g/h até 75 min, 60 g/h até 2,5 h, 80 g/h acima (com o aviso de treinar o intestino acima de 60 g/h), em géis de 25 g;
  - líquidos 400–800 ml/h, em bidões de 750 ml;
  - nada de novo no dia da prova.
- **Balanço** (até 3 dias depois; no próprio dia só depois de haver volta): "Como correu?" (1–5) e o que aconteceu (partida forte, fome, cãibras, pernas, mecânico, calor). `POST /atletas/{id}/provas/balanco`.
  - Usa a volta mais longa do dia.
  - No contrarrelógio compara as duas metades; diferença > 5% conta como partida forte ou conservadora.
  - Compara a média com o alvo; muito acima do alvo sugere FTP acima do registado.
  - Dá uma **lição**, que aparece no plano da prova seguinte ("Da última prova").
  - Fica em `perfil._balancos`.
- **Erro corrigido:** `validar` recusava o perfil inteiro quando uma prova já tinha passado. Depois da 1.ª prova, o atleta deixava de conseguir juntar provas, mudar a disponibilidade ou os dados. Agora, ao editar, as provas e o objetivo que já existiam não são recusados pela data. Uma prova nova no passado continua a ser recusada.

## D-114 — Força e mobilidade (01/01/2027)
- **Escolhas do Paulo:**
  - cada atleta escolhe no Perfil força "Não / Em casa / Ginásio";
  - a força entra por fase do plano;
  - a mobilidade é mais curta nos dias com treino e mais longa nos dias de descanso.
- **Exercícios** (`config/exercicios.yaml`): genéricos, com versão de casa (peso do corpo, elástico, mochila ou garrafão) e de ginásio (barra, halteres, máquina), dica de execução e "cada perna/lado" nos unilaterais.
  - Força: agachamento, peso morto romeno, afundo búlgaro, subida ao banco, ponte/hip thrust, gémeos, remada, flexões.
  - Core: prancha, prancha lateral, dead bug, bird dog, pallof.
  - Mobilidade: 10 exercícios para anca, costas, peito e pernas.
- **Sessões por fase** (`forca` no motor.yaml):
  - base 2 por semana ("carga", 3 × 6–8 pesado no ginásio; em casa 3 × 10–12 a descer em 3 s);
  - construção e específico 1 ("manutenção", 2 × 5–6);
  - afinação 1 ("ativação", leve, 15 min);
  - recuperação 0.
  - As 2 primeiras semanas depois de ligar a força são de "adaptação" (2 × 12–15, moderado).
- **Dias** (`ww.forca.planear_forca`):
  - nunca no dia longo, num teste ou numa prova;
  - nunca na véspera de um treino intenso, teste ou prova;
  - nunca nos dias antes de uma prova (A 4, B 3, C 2, D 1);
  - nunca num dia sem disponibilidade ou marcado como indisponível;
  - 48 h entre sessões.
  - Preferência:
    1. o dia de uma sessão intensa até 90 min ("dias duros duros", força depois da bicicleta);
    2. um dia de resistência ou recuperação;
    3. um dia sem bicicleta mas com disponibilidade.
  - A força não conta para a carga de treino (TSS) nem tira minutos à bicicleta.
- **Prontidão:** dia amarelo, menos uma série; vermelho ou bloqueado, sem força ("fica para a próxima sessão"), só mobilidade.
- **Mobilidade:** 8 min (5 exercícios × 60 s) nos dias com bicicleta; 20 min (10 × 90 s) nos dias de descanso. Ligada por defeito; desliga-se no Perfil.
- **Onde aparece:**
  - Hoje: cartões "Força" e "Mobilidade", com "Marcar como feito" (`perfil._forca_feito`);
  - calendário: "+ Força: … · N min" no dia;
  - API: `PUT /atletas/{id}/forca`, `POST /atletas/{id}/forca/feito`; `/plano` devolve `forca`; `/hoje` devolve `forca`, `forca_adiada` e `mobilidade`.

## D-115 — Porque é que o plano mudou? (01/01/2027)
- **Como funciona** (`ww.historico_plano`): guarda-se uma fotografia dos próximos 14 dias do plano (`perfil._agenda`: nome, tipo, minutos, papel). Sempre que o plano pode ter mudado, compara-se com a fotografia e regista-se o que mudou, dia a dia, com o motivo (`perfil._historico_plano`, no máximo 30 registos).
- **Não conta como mudança:**
  - diferenças de duração até 5 min;
  - dias já passados;
  - dias que só entram na janela com o passar do tempo;
  - um plano novo (não há fotografia anterior).
- **Juntar registos:** mudanças com o mesmo motivo no mesmo dia juntam-se num registo. Se o plano voltar ao que era, o registo desaparece.
- **Motivos** (textos fixos em `historico_plano.motivos`, sem LLM):
  - preferências; dados; paragem marcada ou apagada;
  - prova juntada, apagada ou com nova duração;
  - estímulo por estagnação do FTP;
  - voltas novas (sincronização ou envio de ficheiro);
  - "como correu?" que muda os níveis;
  - treino mudado de dia; dias indisponíveis;
  - "ajuste automático" para o que não passar por nenhum destes (verificado ao abrir o calendário).
- **No Calendário:** cartão "O plano mudou" durante 7 dias, com o motivo e, ao tocar, cada dia "antes → depois" ("Novo: …", "Sem treino (era …)") e "Ver as mudanças anteriores". API: `/plano` devolve `mudou`; `GET /atletas/{id}/plano/historico`.
- **Fora disto:** as mudanças do próprio dia pela prontidão continuam explicadas no Hoje (D-065).

## D-116 — Bonecos nos exercícios de força e mobilidade (01/01/2027)
- **O que é:** cada um dos 23 exercícios (`config/exercicios.yaml`) tem um boneco pequeno: figura de traço original, de lado, em SVG dentro da app (`mobile/src/componentes/Boneco.tsx`). Não usa imagens nem serviços externos.
- **Movimento:** nos exercícios com movimento, a posição de partida aparece a cinzento claro atrás da posição principal.
- **Adereços:** banco/degrau, parede, porta, halter e elástico.
- **Tamanho:** 60 px ao lado do nome; cresce para 96 px ao tocar, quando aparece a dica.
- **Um boneco para os dois sítios:** casa e ginásio usam o mesmo desenho (o movimento é o mesmo).
- **Textos ajustados aos desenhos:** "Remada inclinada com halteres" (ginásio) e "Alongamento do quadríceps, de pé".
- **Teste:** garante que todo o exercício do catálogo tem boneco.

## D-117 — Objetivo do atleta: "Para que queres usar a Wattwise?" (01/01/2027)
- **Escolhas do Paulo:** um só objetivo por atleta, numa lista de oito. O "Perder peso" mexe só no treino (sem peso-alvo nem acompanhamento do peso).
- **Onde se escolhe:** na inscrição, com sete opções (a prova junta-se depois no Perfil), e no Perfil em "O meu objetivo", com as oito. "Preparar uma prova" só fica disponível com pelo menos uma prova marcada.
  - API: `PUT /atletas/{id}/preferencias` com `objetivo`. A validação recusa objetivos desconhecidos.
- **O que cada objetivo muda** (`plano.objetivos` no motor.yaml; com provas por diante, as provas mandam nas fases e o objetivo muda o resto):
  - **Ficar mais forte** (`ftp`, o de antes) e **Preparar uma prova:** como estava (base se arranque a frio, depois construção).
  - **Perder peso** e **Aguentar voltas longas:** só base (volume aeróbio).
  - **Ganhar forma** (`saude`): no máximo 1 sessão de qualidade por semana, de tempo ou sweet spot.
  - **Subir melhor** (`subir`): base com sweet spot, tempo e força; construção com sweet spot, limiar e VO2máx.
  - **Acompanhar o grupo** (`grupo`): base com tempo e sweet spot; construção com VO2máx, anaeróbio e limiar.
  - **Recomeçar a pedalar** (`recomecar`): pelo menos 6 semanas de base (de calendário, com a recuperação), 3 semanas sem sessões de qualidade e rampa da condição a 70%.
- **Registo:** mudar de objetivo fica em "O plano mudou" (D-115), com o motivo "objetivo".
- **Nota:** o teste de FTP da 1.ª semana (quando o FTP é desconhecido) mantém-se mesmo no "Recomeçar".

## D-118 — Comparar com o Intervals (01/01/2027)
- **Pedido do Paulo:** confirmar se os números de forma são fiáveis, tirando os valores do próprio Intervals (sem descarregar ficheiros).
- **O que faz:** botão "Comparar com o Intervals" no cartão do Intervals (Perfil), com `GET /atletas/{id}/intervals/comparar`. Só lê; não muda nada em nenhuma das apps.
  - Para as voltas dos últimos 90 dias importadas do Intervals, põe lado a lado carga, potência normalizada e IF: os da Wattwise e os do Intervals (`icu_training_load`, `icu_weighted_avg_watts`, `icu_intensity`, `icu_ftp`, `power_load`, `hr_load` da lista de atividades; campos verificados no OpenAPI oficial).
  - Compara também a Condição e a Fadiga no dia da última volta (`icu_ctl`, `icu_atl`) e conta as voltas de ciclismo que estão só no Intervals.
  - Diferença acima de 5% (`intervals.comparar_tolerancia_pct`) → indica a causa provável: FTP diferente nesse dia (e se, com o mesmo FTP, a carga bateria certo), fonte diferente (potência vs FC), só sensação, ou NP diferente.
- **Privacidade:** não se guarda nada; os valores vêm do Intervals no momento e não saem da app.
- **1.º resultado real do Paulo (01/01/2027):** 56 de 60 voltas dentro de 5%; diferença média carga 1,5%, NP 0,5%, IF 0,5%; Condição 59 vs 60. Fadiga 53 vs 62.
- **Ajustes:** voltas com menos de 5 min (`comparar_min_minutos`) ficam fora (uma de 1 min dava NP 118 vs 104). Se a Fadiga difere, conta-se a carga das atividades fora da bicicleta que o Intervals tem nos últimos 7 (e 42) dias, que a Wattwise não conta por desenho.
- **Estado:** Provisória.

## D-119 — Corrida e ginásio contam na Fadiga (01/01/2027)
- **Pedido do Paulo:** depois da comparação (D-118: Fadiga 53 vs 62 no Intervals, com a Condição 59 vs 60), contar a corrida e o ginásio na Fadiga.
- **Decisão:**
  - As atividades do Intervals destes tipos entram com a carga calculada pelo próprio Intervals (`icu_training_load`): Run, TrailRun, VirtualRun, WeightTraining, Crossfit, HighIntensityIntervalTraining, Workout (`carga_forma.outros_tipos_intervals`; nomes verificados no OpenAPI oficial).
  - Contam **só na Fadiga**, como pedido; a Condição continua a medir a forma de ciclismo (`outros_contam_na_condicao: false`; pôr `true` para ficar igual ao Intervals).
  - Consequência: com corrida ou ginásio, a Frescura fica um pouco mais baixa do que no Intervals e o motor aconselha mais descanso nessas semanas.
  - Caminhar, natação e o resto continuam de fora.
- **Dados guardados:** só data, tipo, duração e carga (tabela `outras_atividades`); entram na exportação e são apagados com a conta. Ligações que já existiam vão buscar uma vez o histórico de 90 dias.
- **Comparação (D-118):** a explicação da diferença de Fadiga passa a contar só as atividades que a Wattwise não conta.
- **Estado:** Provisória.

### D-119a — Diagnóstico da Fadiga (01/01/2027)
- **2.º resultado do Paulo:** 56 de 59 voltas dentro de 5%; Fadiga continua 53 vs 62 sem corrida/ginásio nos últimos 7 dias.
- Com as cargas das capturas (20/12 186, 22/12 83, 24/12 115, 26/12 195, 27/12 177, 31/12 16, 01/01 80), a Fadiga de 7 dias dá ~51–54 com qualquer das fórmulas (x/7 ou exponencial) e constantes de 4 a 7 dias. 62 só se explica com mais carga no Intervals, provavelmente entre 28 e 31/12.
- A comparação passa a mostrar, nos últimos 14 dias, os dias em que a carga total é diferente nas duas apps; se não houver nenhum, diz que a diferença vem do cálculo do Intervals.
- As 3 voltas de outubro (carga +3 com NP e IF iguais) passam a ter a causa: tempo em movimento contado de forma diferente.

## D-120 — Mudanças de prioridade alta a partir da evidência científica (01/01/2027)
- **Origem:** pesquisa pedida pelo Paulo, relatório em `reports/Validade científica das métricas de carga.md` (referências confirmadas na PubMed).
- **FTP:** quando não há esforços recentes, ou o eFTP fica mais de 5% abaixo do FTP (`eftp.teste_se_descida_maior_pct`), a app deixa de propor uma descida (que se aplicava sozinha) e **pede um teste**. O pedido fica à vista 14 dias e nunca muda o FTP; "Marcar teste" põe o teste na semana seguinte (`_teste_em`, registado em "O plano mudou" como `teste_ftp`). Base: o FTP de 20 min erra o limiar no indivíduo em ±9–12% (Borszcz 2018; Lillo-Beviá 2022) e o CP só com dados de treino subestima o de prova.
  - Descidas pequenas (≤5%) com esforços recentes continuam como antes.
- **eFTP de um só esforço:** só com esforços de pelo menos 12 min (`duracao_minima_1_esforco_s: 720`). Com o W′ da população, um esforço de 5 min pode errar o CP ~8%.
- **VFC (o ln(rMSSD) e a base por dispositivo já existiam, D-026):** média de 7 dias contra a base das últimas **4 semanas ± 0,5 DP** (Vesterinen 2016, Javaloyes 2019, Nuuttila 2022); ± 1,0 DP (Kiviniemi 2007) durante 3 dias seguidos conta como sinal forte. Calibração de 14 → **28 dias**. A VFC **acima** da faixa passa a dar sinal (âmbar, nunca forte), como nos ensaios.
- **Vermelho só com fontes diferentes de acordo:** cada fonte conta uma vez, com peso — VFC 1, questionário 1, Frescura 1, FC de repouso 0,5, sono 0,5 (Saw 2016; Bosquet 2008; Walsh 2021). Vermelho com ≥ 2 pontos, ou ≥ 1,5 se houver um sinal forte. Um sinal forte sozinho passa a âmbar. O questionário com 3 ou mais itens maus vale 2 pontos (vermelho sozinho). A doença continua a dar vermelho sozinha; os alarmes continuam a bloquear.
- **Frescura:** as faixas passam a ser apresentadas como orientação (convenções sem validação): "zona ótima" → "a construir", "muita fadiga" → "muito cansaço acumulado", com o valor absoluto em pontos e uma nota no Hoje e no Progresso.
- **Estado:** Provisória (o Paulo valida os valores).

## D-121 — Mudanças de prioridade média a partir da evidência científica (01/01/2027)
- **Origem:** o mesmo relatório do D-120; o Paulo aprovou as 7 de prioridade média e as 3 pequenas.
- **1. Carga aproximada e faixa na Condição:** cada volta diz se a carga é aproximada e porquê: FTP estimado, FTP com mais de 90 dias (`incerteza.ftp_antigo_dias`), carga por FC ou só pela sensação. A Condição no Progresso mostra um intervalo quando a incerteza das últimas semanas passa 3%. A incerteza é a média das incertezas das voltas (10% / 15% / 25%), pesada pela carga e pela idade, como na própria Condição (42 dias). A fórmula da carga não muda. O FTP usado em cada volta já ficava guardado (`ftp_usado`).
- **2. FC observada:** uma FC máx. estimada (Tanaka, erro ~10 bpm) passa a ser a mais alta vista nas voltas do último ano (entre 120 e 225, em voltas com boa qualidade), se for maior. Uma FC de repouso estimada passa a ser a mediana das medições das últimas 4 semanas (pelo menos 7). O Hoje mostra um aviso durante 7 dias. Nunca muda um valor escrito pelo atleta ou de um teste, nem valores que deixem a FC incoerente. Com a FC máx. estimada, a limpeza deixa de cortar picos acima dela.
- **3. eFTP em intervalo:** o Progresso mostra "entre X e Y W" (± 5%, `eftp.faixa_pct`).
- **4. Decaimento do eFTP:** os esforços antigos só perdem valor se a Condição caiu mais de 10% face ao máximo das últimas 6 semanas. Quem continua a treinar sem esforços a fundo fica com o FTP "desatualizado" e recebe o pedido de teste do D-120, em vez de uma descida.
- **5. Carga pela sensação quadrática:** (RPE ÷ 7)² × horas × 100, como o TSS (`carga_forma.rpe_forma: quadratica`). 1 h a RPE 9 passa de 129 para 165; a RPE 5, de 71 para 51.
- **6. Sono comparado com o habitual:** a mediana das noites das últimas 4 semanas (pelo menos 7 noites). Dá sinal uma noite 1,5 h abaixo do habitual, ou 3 noites seguidas 45 min abaixo (`sono_curto_seguido`). Abaixo das 6 h conta sempre. A qualidade do sono continua só quando não há horas curtas. Dentro das regras do D-120, o sono vale 0,5.
- **7. Potência vs FC:** nas voltas com potência também se calcula a carga por FC. Se for 25% maior e a volta tiver pelo menos 30 min, o Hoje avisa: calor, cansaço, pouca água, pouco sono ou a FC limiar desatualizada.
- **Pequenas:**
  - O Progresso diz que corrida e ginásio contam só na Fadiga. O gráfico do Progresso passa a incluí-las (antes só o motor as contava, D-119).
  - A fórmula da Condição e da Fadiga passa a exponencial (`fator_media: exponencial`), igual à do Intervals.icu. A diferença é de ~0,1 ponto.
  - Bases separadas da FC da manhã e da FC do sono: já estavam feitas (D-090), as duas nunca se misturam.
- **Estado:** Provisória (o Paulo valida os valores).

### D-121a — Correções vistas ao preparar o guia para atletas (02/01/2027)
- **Registo:** a disciplina passa a 2 linhas de 3 botões ("Estrada" ficava cortado).
- **Calendário:** os dias antes do início do plano dizem "Antes do plano" e não recebem "Era dia de descanso" (não havia nada proposto). As notas do motor continuam em `notas` (treinador, testes); o atleta lê `notas_atleta`, em frases simples, uma por linha.
- **Perfil:** valores longos (equipamento) quebram linha à direita em vez de se sobreporem ao nome.
- **Como acordaste:** "do teu relógio, via Intervals.icu" só quando algum valor veio mesmo do Intervals (a VFC e a FC de repouso passam a ter `fonte`).
- **FC de repouso observada (D-121):** atualiza logo a seguir ao questionário da manhã com FC de repouso, não só depois da volta seguinte.
- **Pedido de teste de FTP (D-120):** já não se pede teste por "FTP desatualizado" se nas últimas 4 semanas houve um esforço de ≥ 3 min a ≥ 97% do melhor dos 90 dias nessa duração (`eftp.esforco_recente_pct`, `esforco_recente_min_s`). Antes só contavam os esforços que definiam a estimativa, que muitas vezes tinham mais de 28 dias.
- **Estado:** Provisória.

### D-122 — Email de teste para o administrador (02/01/2027)
- **Pedido:** testar o envio real de emails (recuperação da palavra-passe), que nunca tinha sido testado com um servidor SMTP verdadeiro (D-079).
- **Problema:** no envio normal, uma falha só fica no registo do Render; a resposta ao atleta é sempre a mesma (para não revelar se o email existe). O servidor online tem SMTP configurado (o pedido de recuperação responde 202, não 503), mas não havia forma de ver se o email chega.
- **Botão "Enviar email de teste"** no separador Atletas (só administradores): `POST /admin/email/teste` envia para o email do próprio administrador e devolve o resultado. Se falhar, mostra o tipo de erro e uma dica em português (login recusado, remetente não verificado, servidor ou porta errados). Nunca mostra valores secretos.
- **Cabeçalhos `Date` e `Message-ID`** (com o domínio do remetente) em todos os emails: o primeiro teste chegou ao lixo do Outlook, e a falta destes cabeçalhos é penalizada pelos filtros.
- **Porta 465:** passa a usar ligação cifrada direta (SMTPS). Nas outras portas (587) continua STARTTLS. Antes, um fornecedor configurado na 465 falhava sempre.
- **Estado:** Provisória.

### D-123 — Códigos de acesso grátis do treinador (02/01/2027)
- **Pedido:** "podemos fazer os pagamentos mas dar o código aos atletas e não pagarem?" Regras combinadas com o Paulo antes de fazer.
- **O treinador** cria códigos no separador Atletas ("Criar código grátis"): escreve o código ou a app gera um de 8 caracteres (sem 0/O nem 1/I). Limites opcionais: máximo de pessoas e "válido até". Vê quantas pessoas e quem usou cada código.
- **O atleta** escreve o código uma só vez: na inscrição ("Tens um código do treinador?") ou, se já tem conta, no Perfil → Subscrição ("Tenho um código do treinador", também no ecrã dos dias grátis acabados). Depois entra só com email e palavra-passe; o Perfil mostra "Acesso oferecido pelo treinador". Nunca vê o pagamento nem lhe é pedido cartão.
- **Maiúsculas, espaços e hífenes não contam** ("equipa 2027" = "EQUIPA2027").
- **Um código válido também serve de convite** enquanto a inscrição pedir `WATTWISE_CODIGO_CONVITE`.
- **Esgotado, fora de prazo ou anulado:** ninguém novo o usa; quem já o usou continua sem pagar.
- **Retirar a isenção** de uma pessoa: passa a ter os dias grátis (`pagamentos.dias_experiencia`) a contar dessa data e depois paga.
- **Quem pagava e usa um código:** fica logo com acesso grátis e a app avisa-o para cancelar a subscrição em "Gerir subscrição" (não é cancelada sozinha, para não mexer no Stripe sem ele querer).
- **Segurança:** códigos procurados pelo resumo SHA-256; o texto fica cifrado (Fernet, `WATTWISE_CHAVE_CIFRA`) só para o painel do treinador. Só os códigos inexistentes contam como tentativa: 5 erradas (`contas.tentativas_max`) bloqueiam 15 min (`contas.bloqueio_min`), por IP na inscrição e por conta no Perfil. Apagar a conta apaga a isenção.
- **Tabelas novas** `codigos_gratis` e `isencoes` (criadas sozinhas no arranque; a tabela `contas` não muda). Config: `pagamentos.codigo_gratis_min_caracteres` (4) e `codigo_gratis_gerado_caracteres` (8).
- `WATTWISE_ISENTOS` (emails no Render) continua a funcionar.
- **Estado:** Provisória.
