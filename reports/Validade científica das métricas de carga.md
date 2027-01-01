# A carga da Wattwise está certa, a incerteza ainda não aparece

A Wattwise calcula bem as métricas de carga e forma: a carga por potência bate com a do Intervals.icu a menos de 1,5% em 59 voltas, e a VFC já usa ln(rMSSD) com uma linha de base por dispositivo. Calcular bem não chega, porque quase todas estas métricas são convenções com validação científica fraca ou parcial. O TSS é a melhor carga de campo para ciclistas, mas depende do FTP ao quadrado: um FTP 5% alto ou baixo muda a carga em cerca de −9% ou +11%, e esse erro passa para a Condição, a Fadiga e a Frescura. O FTP do teste de 20 min é reprodutível (CV 2,9%), mas no atleta individual erra o limiar metabólico em ±9–12%. As constantes 42/7 e as faixas de Frescura não têm validação empírica, e o rótulo "risco elevado" não tem qualquer base em dados de lesão ou doença. Os valores por defeito de FC (Tanaka, 90% para a FC limiar, 60 bpm em repouso) erram ~10–15 bpm no indivíduo. Na prontidão, a faixa de ±1,0 DP sobre a média de 7 dias é mais larga e menos sensível do que a de qualquer ensaio publicado, que usaram ±0,5 DP. Para os valores não falharem aos atletas, a app não precisa de fórmulas novas. Precisa de três coisas: (1) mostrar de onde vem cada número e quão incerto é, (2) trocar os valores por defeito por valores medidos logo que possível, e (3) deixar de usar linguagem de risco que a ciência não suporta. As alterações de prioridade alta estão na tabela final.

## O que "validade" quer dizer aqui, e porque bater com o Intervals não a prova

A comparação com o Intervals.icu (59 voltas, diferença <1,5%) mostra que a Wattwise **implementa corretamente** as fórmulas canónicas: NP com média móvel de 30 s e 4.ª potência, IF, TSS, e HRSS normalizado. Não diz nada sobre se essas fórmulas medem bem a "dose" fisiológica de treino. Esta segunda pergunta tem uma resposta desconfortável. Numa revisão de 2022 no *IJSPP*, Passfield e colegas escrevem que a carga de treino "nunca foi validada como medida de dose de treino". Os estudos que comparam a quebra aguda de desempenho após uma sessão com as métricas de carga dessa sessão sugerem que "a maioria das métricas não é consistente com a dose nocional" e que a duração do exercício confunde o seu cálculo ([Passfield et al. 2022](https://pubmed.ncbi.nlm.nih.gov/35247874/)). Isto não torna as métricas inúteis. Torna-as ferramentas de planeamento e de tendência, não medições físicas exatas, e é assim que a app as deve apresentar.

A força da evidência é classificada neste relatório em quatro níveis. **Forte**: vários estudos independentes, com números concordantes. **Moderada**: poucos estudos pequenos, mas coerentes. **Fraca**: um estudo, um caso, ou só evidência indireta. **Sem evidência**: convenção de software ou de treinadores, sem estudo que a teste. Cada recomendação tem uma das quatro ações pedidas (manter, mudar valor, mostrar incerteza, personalizar) e uma prioridade. **Alta** quer dizer que o valor atual pode enganar o atleta numa decisão de treino. **Média** quer dizer que melhora a exatidão ou a honestidade. **Baixa** quer dizer que é um refinamento.

## O TSS é a melhor carga de campo, e o FTP é o seu ponto fraco

### Carga por potência: NP, IF e TSS

**O que a app faz agora.** NP = raiz 4.ª da média da 4.ª potência da potência suavizada a 30 s; IF = NP/FTP; TSS = duração × NP × IF / (FTP × 3600) × 100. Os valores batem com os do Intervals.

**O que dizem os estudos.** O NP, o IF e o TSS vêm do trabalho de Coggan, publicado em livro e na TrainingPeaks, e não de um artigo de validação revisto por pares. As revisões aceitam a lógica de fundo: a potência média "é incomensurável com a tensão fisiológica do ciclista" em voltas variáveis, e uma média ponderada como o "normalized power" é uma alternativa útil ([Jobson et al. 2009](https://pubmed.ncbi.nlm.nih.gov/19757861/)). Passfield e colegas acrescentam que métodos de resumo simples "não conseguem refletir a distribuição variável da potência numa sessão" e pedem métodos novos ([Passfield et al. 2017](https://pubmed.ncbi.nlm.nih.gov/27686573/)). A melhor evidência de que o TSS funciona é indireta. No único estudo de dose-resposta em ciclistas (15 ciclistas competitivos, 10 semanas de pré-época), o TSS acumulado relacionou-se com a melhoria da potência a 2 e 4 mmol/L com **r = 0,75 (IC 95% 0,31–0,93) e r = 0,79 (0,40–0,94)**. Isto é comparável ao iTRIMP individualizado (r = 0,81 e 0,77), o melhor método baseado em FC. Todos os métodos ficaram entre r = 0,54 e 0,81 ([Sanders et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28095061/)). Num estudo com VO2 como critério, o trabalho externo foi o método mais válido (r = 0,88–0,97) e o mais fiável ([Wallace et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24662229/)).

O TSS também tem defeitos documentados. Numa equipa profissional (21 ciclistas, 4 anos, 11 655 sessões), o TSS diferiu **120% entre treino e corrida**, contra 67–73% para os kJ, a sRPE e o luTRIMP ([van Erp, Foster & de Koning 2019](https://pubmed.ncbi.nlm.nih.gov/30300025/)). Noutro estudo com os mesmos atletas (11 716 sessões), a relação kJ–TSS mudou entre sessões de IF baixo e alto, e os autores apontam a relação quadrática entre o IF e o TSS como explicação provável ([van Erp et al. 2019](https://pubmed.ncbi.nlm.nih.gov/30958053/)). Em termos práticos, uma Condição construída com TSS sobe mais depressa em blocos de corridas do que uma construída com outras métricas.

**Força da evidência.** Moderada para o TSS como carga de planeamento. Sem evidência para os parâmetros específicos: não existe nenhum estudo revisto por pares que teste a janela de 30 s ou o expoente 4 contra um critério fisiológico.

**Limites.** O FTP entra ao quadrado (TSS ∝ 1/FTP²). Por aritmética exata: com um FTP 5% alto, o TSS desce 9,3%; com um FTP 5% baixo, sobe 10,8%; a ±10%, o erro é de −17% / +23%. Nenhum estudo publicado quantificou isto, mas a fórmula não deixa dúvidas. O TSS também não separa sistemas energéticos e não representa o custo extra de voltas de 5–6 h (depleção de glicogénio, durabilidade).

**Recomendação.** *Manter* o TSS como carga principal. *Mostrar incerteza* em todas as voltas em que o FTP usado é estimado ou antigo: o aviso "estimado" tem de passar para a Condição e a Frescura, com uma banda calculada a partir de um intervalo plausível de FTP. Guardar o FTP usado em cada volta. **Prioridade alta.** Marcar como "baixa confiança" as voltas com menos de ~20 min, as sessões de sprint e as voltas com falhas de dados de potência. **Prioridade média** (a regra dos 20 min vem da literatura cinzenta; ver a lista de não confirmados).

### Carga por FC: TRIMP e HRSS

**O que a app faz agora.** HRSS = TRIMP de Banister / TRIMP de 1 h à FC limiar × 100, com x = fração da reserva de FC e coeficiente b = 1,92 (homens) e 1,67 (mulheres). Com pelo menos 20 voltas com potência e FC, e R² ≥ 0,8, a app passa a usar um modelo personalizado que aprende a carga por potência a partir do tempo em cada zona de FC.

**O que dizem os estudos.** Como o HRSS é normalizado, o fator multiplicativo do TRIMP (0,64 ou 0,86) anula-se; só contam o expoente b e as três âncoras (FC de repouso, FC máx., FC limiar). O expoente vem de uma relação FC–lactato genérica, não de dados do atleta. Kontro et al. descrevem o TRIMP de Banister como calculado a partir da relação "esperada" entre FC e lactato ([Kontro et al., preprint arXiv 2503.14841](https://arxiv.org/pdf/2503.14841)). A fonte primária exata dos valores 1,92/1,67 não foi confirmada. As versões individualizadas têm melhor evidência. Em corredores, o TRIMP individual (iTRIMP, a partir da curva FC–lactato de cada atleta) relacionou-se com a velocidade a 2 mmol/L (r = 0,87) e com o desempenho em 10 km (r = −0,82), e **o TRIMP genérico de grupo não teve relação significativa** ([Manzi et al. 2009, MSSE](https://pubmed.ncbi.nlm.nih.gov/19812506/)). Em ciclistas, Sanders et al. concluíram que "os métodos que integram características fisiológicas individuais têm as relações dose-resposta mais fortes": iTRIMP r = 0,63 e luTRIMP r = 0,70 com a melhoria no contrarrelógio de 8 min ([Sanders et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28095061/)). A fiabilidade teste-reteste por sessão é fraca: **CV de 15,6% para o TRIMP de Banister** e 10,7% para o de Lucia ([Wallace et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24662229/)).

A FC é sensível às condições. A desidratação faz subir a FC de forma linear (r = 0,99 em 8 ciclistas, 2 h a 33 °C) ([Montain & Coyle 1992](https://pubmed.ncbi.nlm.nih.gov/1447078/)), menos em atletas treinados do que em não treinados ([Merry, Ainslie & Cotter 2010](https://pubmed.ncbi.nlm.nih.gov/19807723/)). No calor (35 °C), a FC subiu 12% entre os 15 e os 45 min a potência constante, mas o VO2max caiu 19%, por isso a intensidade relativa subiu mesmo de 63% para 78% do VO2max ([Wingo et al. 2005](https://pubmed.ncbi.nlm.nih.gov/15692320/)). A FC nos limiares não mudou entre 18 °C e 35 °C, enquanto a potência nos limiares caiu cerca de 10–17% ([Maunder et al. 2021](https://pubmed.ncbi.nlm.nih.gov/33735834/)). Conclusão: em voltas longas ou com calor, uma carga por FC acima do TSS reflete em parte uma tensão interna real. Nesses casos é o TSS que subestima a carga, não a FC que a inflaciona.

**Força da evidência.** Moderada para a superioridade das versões individualizadas. Fraca para o b genérico.

**Limites.** O HRSS depende das três âncoras. A equipa já viu que só bateu com o Intervals depois de usar a mesma FC de repouso. Com os valores por defeito da app (ver a secção sobre valores por defeito), cada âncora pode errar 10–15 bpm.

**Recomendação.** *Manter* o b de Banister como método inicial. *Mostrar incerteza* quando alguma âncora é estimada (hoje só o FTP tem esse aviso) e quando o TSS e o HRSS da mesma volta diferem muito: é um sinal útil de calor, desidratação, doença ou valores desatualizados, e deve aparecer ao atleta em vez de ficar escondido numa média. **Prioridade alta.** *Personalizar*: manter o modelo de FC personalizado (20 voltas, R² ≥ 0,8), que é conceptualmente próximo do iTRIMP, mostrar o erro do ajuste e não o usar fora do intervalo de intensidades e condições em que foi ajustado. **Prioridade média.**

### Carga por RPE

**O que a app faz agora.** É o último recurso, quando não há potência nem FC: carga = RPE × min × 100 / (7 × 60). Ou seja, RPE 7 (CR-10) durante 1 h vale 100.

**O que dizem os estudos.** A sRPE de Foster (CR-10 × minutos) foi comparada com um método objetivo por FC em ciclismo e basquetebol, com uma relação "altamente consistente", embora com valores absolutos mais altos ([Foster et al. 2001](https://pubmed.ncbi.nlm.nih.gov/11708692/)). Uma revisão de 36 estudos de validade e fiabilidade apoia a sua validade em vários desportos, sexos e idades ([Haddad et al. 2017](https://pubmed.ncbi.nlm.nih.gov/29163016/)). Há dois problemas. A fiabilidade por sessão é fraca (**CV 28,1%**; [Wallace et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24662229/)). E a relação com o TRIMP piora com a intensidade: r = 0,70 em sessões de baixa intensidade, 0,46 em moderada e 0,31 em alta (10 esquiadores, 273 sessões; [Yang et al. 2024](https://pubmed.ncbi.nlm.nih.gov/38846717/)). Em sentido positivo, a razão sRPE:TSS subiu de forma moderada a grande (d = 0,79–1,79) ao longo de duas Grandes Voltas, e os autores sugerem que capta fadiga que as métricas isoladas não mostram ([Sanders, Heijboer et al. 2018](https://pubmed.ncbi.nlm.nih.gov/29016241/)).

**Força da evidência.** Forte para a sRPE como carga interna. Sem evidência para a conversão para a escala do TSS.

**Limites.** A fórmula da app é linear na RPE, e o TSS é quadrático no IF. Por cálculo próprio, 1 h a RPE 9 dá ~129 em vez de ~150–165 numa escala tipo TSS, e 1 h a RPE 3 dá ~43 em vez de ~30. A âncora "RPE 7 = limiar" é plausível, mas nunca foi testada.

**Recomendação.** *Manter* como último recurso, *mostrar incerteza* (rotular "carga por sensação, baixa precisão") e nunca decidir com base numa única sessão. **Prioridade média.** Opcional: testar a forma quadrática (RPE/7)² × horas × 100, se o objetivo for a coerência com o TSS; é uma inferência sem validação. Mostrar a tendência da razão sRPE:TSS quando o atleta regista a RPE numa volta com potência. **Prioridade baixa.**

## A Condição, a Fadiga e a Frescura são convenções úteis, não medições

### O modelo 42/7

**O que a app faz agora.** Condição e Fadiga como médias exponencialmente ponderadas com constantes de 42 e 7 dias, com o fator **linear** (1/42, 1/7). Frescura = Condição de ontem − Fadiga de ontem. Os valores iniciais vêm do Intervals.

**O que dizem os estudos.** O 42/7 é uma convenção das plataformas. O preprint de Kontro et al. nota que as plataformas usam parâmetros fixos, "muitas vezes estimados em 42 dias para a forma e 7 para a fadiga" ([Kontro et al.](https://arxiv.org/pdf/2503.14841)). Quando se ajusta o modelo impulso-resposta a cada atleta, os valores afastam-se do 42/7 e são instáveis. Em 9 nadadores de elite, o ajuste a dados passados foi bom (R² 0,79 ± 0,13, entre 0,61 e 0,97), mas as constantes médias foram **τ forma = 38 ± 16 d e τ fadiga = 19 ± 11 d**, com IC bootstrap de 17–59 d e 6–32 d. As estimativas dos dois τ tiveram correlação de **0,99**, o que os autores dizem tornar "a sua interpretação inútil" ([Hellard et al. 2006](https://pubmed.ncbi.nlm.nih.gov/16608765/)). Uma análise bayesiana de 2025 concluiu que o modelo é mal condicionado, que a componente de fadiga não é identificável quando os dois τ são estimados juntos, e que acrescentar a fadiga **não melhorou a previsão (p > 0,40)** ([Marchal et al. 2025](https://pubmed.ncbi.nlm.nih.gov/39881202/)). Nos testes fora da amostra, a previsão não foi suficiente para planear. Em 11 nadadores, os modelos treinados com 20 semanas previram as 8 semanas seguintes com erro absoluto médio de ~2,0–2,7%, o que os autores consideraram "não satisfatório para o planeamento individual do treino" ([Busso & Chalencon 2023](https://pubmed.ncbi.nlm.nih.gov/36791017/)). Em 7 patinadores de elite, métodos de regressão regularizada generalizaram melhor do que o modelo dose-resposta ([Imbach et al. 2022, Sci Rep](https://pubmed.ncbi.nlm.nih.gov/35091649/)). Um comentário no *IJSPP* desaconselha constantes gerais e recomenda usar o modelo de forma "informada pelos dados" e não "conduzida pelos dados" ([Vermeire et al. 2022](https://pubmed.ncbi.nlm.nih.gov/35320776/)). Em ciclistas de estrada, os parâmetros diferiram entre ciclistas e, no mesmo ciclista, entre medidas de desempenho ([Scarf et al., preprint arXiv 1902.02061](https://arxiv.org/pdf/1902.02061)).

O que tem apoio é a carga **acumulada**, a ideia por trás da Condição: em Sanders et al. 2017, a carga acumulada em 10 semanas relacionou-se com a melhoria da aptidão submáxima (r = 0,54–0,81) ([Sanders et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28095061/)).

**Força da evidência.** Moderada para a carga crónica como indicador de tendência. Fraca a nula para a Fadiga a 7 dias e para a Frescura como preditor de desempenho. Não encontrei nenhum estudo que teste o 42/7 fixo fora da amostra em ciclistas.

**Limites.** A Fadiga de 7 d fica abaixo da maioria dos τ publicados (cerca de 8–19 d; só Marchal 2025 encontra 2,9–8,7 d). Com 7 d, a Frescura provavelmente recupera mais depressa do que a fadiga real em muitos atletas. Personalizar os τ automaticamente não resolve: o ajuste é mal condicionado, e o modelo não linear de Busso precisaria de cerca de 90 medições de desempenho ([Busso 2003](https://pubmed.ncbi.nlm.nih.gov/12840641/); [Hellard et al. 2006](https://pubmed.ncbi.nlm.nih.gov/16608765/)).

**Recomendação.** *Manter* 42/7 por defeito. É o padrão da indústria e permite comparar com o Intervals. *Personalizar* só de forma manual: permitir Fadiga de 7–10 d (como o Intervals permite) para atletas veteranos ou que recuperam devagar, sem ajuste automático. **Prioridade baixa.** *Mudar valor*: passar o fator de `linear` para `exponencial` (1 − e^(−1/τ)), que é a fórmula do Intervals e da TrainingPeaks. Numa simulação própria de 120 dias, a diferença foi de 0,1 pontos, por isso isto é coerência e não exatidão. **Prioridade média** (a opção já existe em `config/motor.yaml`, `fator_media`). *Mostrar incerteza*: apresentar a Condição e a Frescura como tendências, não como números exatos à unidade. Diferenças de ±5 entre apps são ruído de implementação. **Prioridade média.**

### As faixas de Frescura

**O que a app faz agora.** Frescura em % da Condição: > 25 transição; 5–25 fresco; −10 a 5 neutro; −30 a −10 "ótima"; < −30 "**risco elevado**". Com Condição < 15, mostra "a calibrar".

**O que dizem os estudos.** Não encontrei nenhuma validação empírica destas faixas, nem de nenhuma faixa de TSB, em ciclistas. O único estudo prospetivo recente de lesões e doenças em ciclistas profissionais (47 atletas; 4,14 lesões por 1000 h em corrida contra 1,23 em treino) **não analisou o TSB nem outras métricas de carga** ([Fallon et al. 2025](https://pubmed.ncbi.nlm.nih.gov/39852616/)). Não é evidência de ausência de relação, é ausência de dados. O pico de desempenho modelado ocorreu 17 ± 9 d (entre 7 e 35 d) depois de parar o treino, e varia de atleta para atleta, o que torna improvável que um único valor "ótimo" de TSB sirva para todos ([Hellard et al. 2006](https://pubmed.ncbi.nlm.nih.gov/16608765/)).

**Força da evidência.** Sem evidência. São heurísticas de treinadores (Coggan, Friel, Intervals).

**Limites.** O rótulo "risco elevado" sugere um risco de lesão ou doença que ninguém mediu, e "ótima" sugere um alvo validado.

**Recomendação.** *Mudar* os rótulos. "Risco elevado" passa a algo como "Carga muito alta – confirma sensações e recuperação"; "Ótima" passa a "Zona produtiva (típica de blocos de carga)". Indicar na interface que são orientações de treinadores e não limiares validados. Os limites numéricos podem ficar, porque não há melhores. **Prioridade alta**, porque é a única parte do modelo em que a app afirma mais do que a ciência sustenta, e o atleta pode decidir com base nisso.

### EWMA, ACWR e a Frescura em %

**O que a app faz agora.** A Frescura em % é Frescura ÷ Condição × 100 = (1 − Fadiga/Condição) × 100. É matematicamente a razão aguda:crónica (ACWR), reescrita. A app também calcula a subida de 7 dias da Condição e aplica rampas por nível.

**O que dizem os estudos.** A EWMA dá mais peso à carga recente e, em 59 jogadores de futebol australiano, foi mais sensível do que as médias móveis simples para associar um ACWR > 2,0 ao risco de lesão ([Murray et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28003238/); ver também [Williams et al. 2017](https://pubmed.ncbi.nlm.nih.gov/27650255/)). O ACWR em si está muito contestado. O acoplamento matemático entre o numerador e o denominador gera correlação espúria ([Lolli et al. 2019](https://pubmed.ncbi.nlm.nih.gov/29101104/)). Impellizzeri et al. concluem que "não há evidência que suporte o uso do ACWR" e que ele "acrescenta ruído e cria artefactos estatísticos" ([Impellizzeri et al. 2020](https://pubmed.ncbi.nlm.nih.gov/32502973/)). Num reexame de dados originais, dividir a carga aguda por uma carga crónica **fictícia e fixa** deu uma associação com lesão semelhante à do ACWR real: OR 1,95 contra 2,45. Nem o ACWR nem a carga aguda acrescentaram capacidade preditiva relevante (c-statistic 0,574 e 0,544, contra 0,5 por acaso) ([Impellizzeri et al. 2021](https://pubmed.ncbi.nlm.nih.gov/33332011/)). Não há evidência para taxas "seguras" de subida da Condição. A regra "> 12 por semana = risco de lesão", que circula atribuída a Busso 2003, é uma **atribuição errada**: esse artigo é um estudo de modelação em 6 sujeitos não treinados, sem dados de lesão ([Busso 2003](https://pubmed.ncbi.nlm.nih.gov/12840641/)).

**Força da evidência.** Forte para as críticas estatísticas ao ACWR. Sem evidência para as rampas.

**Limites.** Com Condição baixa, a % é instável, e uma só volta longa muda-a muito. O corte "Condição < 15 → a calibrar" já protege contra o pior caso.

**Recomendação.** *Manter* o corte de 15. *Mostrar* também a Frescura absoluta e a Fadiga absoluta ao lado da %, porque a maior parte da informação de uma razão vem da carga aguda. **Prioridade média.** Descrever as rampas por nível como convenção ajustável, travada por sinais subjetivos (RPE, sono, VFC, dor), sem afirmar que são "seguras". **Prioridade média.**

### Corrida e ginásio só na Fadiga

**O que a app faz agora.** Corrida, trail, ginásio, crossfit e HIIT que vêm do Intervals (com a carga calculada pelo Intervals) contam na Fadiga, mas não na Condição (`outros_contam_na_condicao: false`).

**O que dizem os estudos.** A sRPE é uma moeda comum válida entre desportos ([Haddad et al. 2017](https://pubmed.ncbi.nlm.nih.gov/29163016/)), mas com CV por sessão de 28% ([Wallace et al. 2014](https://pubmed.ncbi.nlm.nih.gov/24662229/)). Os parâmetros do modelo dependem do método de quantificar a carga, e misturar métodos muda o modelo ([Vermeire et al. 2022](https://pubmed.ncbi.nlm.nih.gov/35320776/)). Não encontrei nenhum estudo que valide somar corrida ou força à Condição de ciclismo, nem que justifique contá-las só na Fadiga.

**Força da evidência.** Sem evidência direta. A opção "só Fadiga" é uma heurística defensável: reconhece o custo de fadiga e a transferência específica limitada.

**Limites.** Em atletas multidesporto, a Frescura fica sistematicamente mais negativa do que no Intervals, que por omissão conta todas as atividades com carga nas duas métricas (literatura cinzenta). O ginásio tem um perfil de fadiga (neuromuscular, DOMS) que a carga por FC do Intervals capta mal.

**Recomendação.** *Mostrar incerteza*: dizer na interface que a corrida e o ginásio entram só na Fadiga, e que por isso a Frescura não é diretamente comparável com a do Intervals. **Prioridade média.** *Personalizar*: considerar um fator de escala por desporto (p. ex. 0,5–1,0) em vez de tudo ou nada. **Prioridade baixa.**

## O FTP do teste de 20 min é reprodutível, mas erra ±9–12% no indivíduo

### FTP = 95% da potência de 20 min

**O que a app faz agora.** `fator_teste_20min: 0.95`. Pede um esforço de confirmação antes de subir o FTP mais de 3%.

**O que dizem os estudos.** O teste é **muito reprodutível** em ciclistas treinados: CV 2,9% e ICC 0,97 em 25 ciclistas ([Klitzke Borszcz et al. 2020](https://pubmed.ncbi.nlm.nih.gov/31952081/)); SEM ±3 W e menor alteração detetável ±9 W ([Lillo-Beviá et al. 2022](https://pubmed.ncbi.nlm.nih.gov/31714462/)); erro típico 4,6 W e ICC 0,99 ([MacInnis et al. 2019](https://pubmed.ncbi.nlm.nih.gov/29809063/)); viés +2 W com LoA −17/+13 W em atletas altamente treinados ([McGrath et al. 2019](https://pubmed.ncbi.nlm.nih.gov/31839854/)).

**A validade como limiar é outra história.** Em média, o FTP fica perto do MLSS: viés 1,4% ± 9,2% (LoA) em 15 ciclistas, e os autores consideram-no uma alternativa prática ([Klitzke Borszcz et al. 2019](https://pubmed.ncbi.nlm.nih.gov/30676826/)). Mas o fator 0,95 tende a sobrestimar o limiar. O MLSS foi **91%** da potência de 20 min ([Lillo-Beviá et al. 2022](https://pubmed.ncbi.nlm.nih.gov/31714462/)) e **88,5%** noutra amostra, onde o MLSS correspondeu a 93,1% do FTP a 95%. Nessa amostra, o MLSS subiu 12 W em 7 meses e o FTP não acompanhou ([Inglis et al. 2020](https://pubmed.ncbi.nlm.nih.gov/31689684/)). Os limites de concordância individuais são largos: FTP vs LT4 −45 a +51 W ([Jeffries et al. 2021](https://pubmed.ncbi.nlm.nih.gov/31269000/)); FTP20 vs FTP60 vs limiar anaeróbio individual entre [−40; 32 W] e [−62; 60 W] ([Borszcz et al. 2018](https://pubmed.ncbi.nlm.nih.gov/29801189/)). O viés depende do nível: sem diferença em treinados, e FTP significativamente abaixo do limiar em recreativos (LoA −6,5% [8,3%]) ([Valenzuela et al. 2018](https://pubmed.ncbi.nlm.nih.gov/29745765/)). Num estudo de 2022, o tempo até à exaustão no FTP foi de apenas **33,7 ± 7,6 min**, e os autores concluem que o FTP "não é um marcador válido do estado estacionário metabólico máximo" ([Wong et al. 2022](https://pubmed.ncbi.nlm.nih.gov/36803419/)). A mediana do tempo até à exaustão no FTP foi de **35 min em recreativos, 42 em treinados, 47 em bem treinados e 51 em profissionais**: o "1 hora" do FTP não se verifica na maioria ([Sitko et al. 2022, JSAMS](https://pubmed.ncbi.nlm.nih.gov/35835698/)). A exceção foram atletas altamente treinados, em que 17 de 19 aguentaram 60 min no FTP calculado ([McGrath et al. 2019](https://pubmed.ncbi.nlm.nih.gov/31839854/)).

**Força da evidência.** Forte para a fiabilidade. Moderada para a concordância média com o MLSS. Forte para a **não** intermutabilidade individual.

**Limites.** Estudos pequenos (n = 9–46), quase só com homens treinados. Um TT20 mal doseado dá valores baixos.

**Recomendação.** *Manter* 0,95 como convenção (é o que os atletas e o Intervals esperam). *Mostrar incerteza*: explicar que o fator real observado vai de ~0,88 a 0,95, e apresentar o FTP como estimativa com banda. **Prioridade média.** *Manter* a regra da confirmação para subidas > 3%: é coerente com a importância do pacing.

### eFTP a partir de um esforço com W′ de população

**O que a app faz agora.** Método por defeito `morton_1_esforco`: o CP é calculado a partir de um único esforço entre **300 e 1800 s**, com o modelo de Morton de 3 parâmetros. Usa o W′ e a Pmax do atleta se houver esforços de pelo menos 3 atividades em 90 dias e o W′ ficar entre 5 e 40 kJ; caso contrário, usa valores de população (**W′ = 15 kJ, Pmax = 14 W/kg**). FTP = CP × 1,0.

**O que dizem os estudos.** O CP é, segundo uma revisão de posição, o melhor marcador do estado estacionário metabólico máximo ([Jones et al. 2019](https://pubmed.ncbi.nlm.nih.gov/31124324/)), mas depende muito do protocolo. Em 13 ciclistas, o CP foi "consideravelmente sobrestimado" quando só se usaram esforços **< 10 min**, fosse qual fosse o modelo. O modelo hiperbólico de 3 parâmetros foi o mais exato, e dois esforços entre 12 e 20 min concordaram bem com o critério ([Mattioni Maturana et al. 2018](https://pubmed.ncbi.nlm.nih.gov/29203319/)). O CP de 2 parâmetros ficou ~20 W (~9%) acima do MLSS ([Mattioni Maturana et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28302463/)). O W′ é muito menos fiável do que o CP: no teste all-out de 3 min, CV de 5,4–8,4% para o W′ contra 1,2–1,9% para o CP ([Wright et al. 2017](https://pubmed.ncbi.nlm.nih.gov/28388783/)). Em sub-23 profissionais, o CP estimado a partir de **90 dias de dados de corrida** (MMP de 2, 5 e 12 min) diferiu só 5–7 W do CP de teste (r = 0,87–0,92), mas o W′ estimado **não se correlacionou** com o de teste ([Spragg, Leo & Swart 2023](https://pubmed.ncbi.nlm.nih.gov/37660315/)). Os testes de campo de CP tiveram erro-padrão de estimativa de **4,5–5,8%** ([Karsten et al. 2015](https://pubmed.ncbi.nlm.nih.gov/25260244/)). Uma revisão recomenda "evitar ensaios de previsão com um único esforço, como o FTP" ([Leo et al. 2022](https://pubmed.ncbi.nlm.nih.gov/34708276/)). A relação CP–FTP não tem sentido consistente: CP 7 W acima do FTP ([Karsten et al. 2021](https://pubmed.ncbi.nlm.nih.gov/33551839/)), 16 W acima ([McGrath et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34055164/)), 3 W abaixo com LoA de +30 a −36 W ([Morgan et al. 2019](https://pubmed.ncbi.nlm.nih.gov/30387374/)) e, em juniores, FTP em subida 33 W acima do CP ([Vinetti et al. 2023](https://pubmed.ncbi.nlm.nih.gov/36692223/)).

**Sensibilidade (cálculo próprio, com o modelo de Morton, CP ≈ 340 W, Pmax ≈ 980 W).** Num esforço de 20 min, um erro de 10 kJ no W′ muda o CP em ~8 W (~2,4%). Num esforço de **5 min**, o mesmo erro muda o CP em **~28 W (~8%)**. Como o TSS depende do FTP ao quadrado, um erro de 8% no eFTP dá um erro de ~15–19% na carga.

**Força da evidência.** Forte para "esforços curtos sobrestimam o CP" e para "o W′ é pouco fiável". Moderada para o CP a partir de dados de corrida. Não há estudos sobre o método específico "1 esforço + W′ de população"; a análise é cálculo próprio.

**Limites.** O mínimo atual de 300 s permite exatamente o caso mais arriscado.

**Recomendação.** *Mudar valor*: subir a duração mínima do método de 1 esforço para ≥ 12 min (idealmente 20–30), ou ponderar cada esforço pela duração. Preferir o ajuste de Morton de 3 parâmetros com vários esforços (≥ 3 durações entre 3 e 20 min, com 1–2 entre 12 e 20 min, nos últimos 90 dias) logo que existam. **Prioridade alta.** *Mostrar incerteza*: apresentar o eFTP como intervalo (±4–6%, o erro dos testes de campo de CP) e avisar quando o W′ sai de ~10–30 kJ. **Prioridade alta.** *Manter* FTP = CP × 1,0 com o modelo de 3 parâmetros (que dá CP mais baixo do que o de 2), mas documentar que a relação CP–FTP varia entre estudos. **Prioridade baixa.**

### Decaimento e descida do FTP

**O que a app faz agora.** Sem esforços comparáveis há 28 dias, o eFTP "com histórico" desce 0,5% por semana (composto). Não propõe descidas sem 42 dias de dados de potência, e cada descida tem no máximo 5%.

**O que dizem os estudos.** Com paragem total, o VO2max cai marcadamente (−11% a −16% a longo prazo; [Barbieri et al. 2024](https://pubmed.ncbi.nlm.nih.gov/38344385/); [Mujika & Padilla 2000, Parte I](https://pubmed.ncbi.nlm.nih.gov/10966148/); [Mujika & Padilla 2001](https://pubmed.ncbi.nlm.nih.gov/11252068/)). Mas **com treino reduzido que mantém a intensidade e baixa a frequência só moderadamente, estes efeitos podem ser evitados ou limitados** ([Mujika & Padilla 2000, Parte II](https://pubmed.ncbi.nlm.nih.gov/10999420/)). O CP a partir de dados só de corrida foi validado ([Spragg et al. 2023](https://pubmed.ncbi.nlm.nih.gov/37660315/)); a ideia de que dados só de treino subestimam o CP vem de um artigo não confirmado.

**Força da evidência.** Moderada para o destreino com paragem. Sem evidência para a taxa de 0,5%/semana.

**Limites.** 0,5%/semana dá ~6% em 12 semanas, da mesma ordem que o destreino com paragem total, aplicado a quem continua a treinar mas só não fez esforços máximos. O caso real (FTP 340 W, eFTP ~10% abaixo durante 6 meses) é maior do que o erro de qualquer teste, e é compatível com um FTP inflacionado ou com ausência de esforços máximos.

**Recomendação.** *Mudar*: aplicar o decaimento só quando a Condição cai (p. ex. > 20%) ou a intensidade desaparece; com treino continuado sem esforços máximos, marcar o FTP como "desatualizado" sem o baixar. **Prioridade média.** *Manter* as regras dos 42 dias e dos 5%. Quando o eFTP fica > 5% abaixo durante > 6 semanas, pedir ativamente um teste ou um esforço máximo de ≥ 20 min. **Prioridade média.**

## Os valores por defeito de FC erram 10–15 bpm e devem ser provisórios

### FC máxima (Tanaka)

**O que a app faz agora.** 208 − 0,7 × idade, marcada "estimado".

**O que dizem os estudos.** A equação de Tanaka vem de uma meta-análise de 351 estudos (18 712 sujeitos), sem diferenças por sexo ou nível de atividade ([Tanaka, Monahan & Seals 2001](https://pubmed.ncbi.nlm.nih.gov/11153730/)). As alternativas são muito semelhantes: 211 − 0,64 × idade, com **SEE de 10,8 bpm** ([Nes et al. 2013](https://pubmed.ncbi.nlm.nih.gov/22376273/)); 207 − 0,7 × idade ([Gellish et al. 2007](https://pubmed.ncbi.nlm.nih.gov/17468581/)); e equações de ~208,6–209,3 num estudo com 28 137 sujeitos ([Shargal et al. 2015](https://pubmed.ncbi.nlm.nih.gov/25389634/)). Em 4 043 corredores e 1 026 ciclistas, 9 de 13 fórmulas diferiram do valor medido, com **RMSE de 9,1–10,5 bpm**; a FC máx. no ciclismo foi ~2 bpm mais baixa do que na corrida (182,7 vs 184,6) ([Kasiak et al. 2023](https://pubmed.ncbi.nlm.nih.gov/37109218/)). Tanaka foi a segunda melhor fórmula numa amostra de 3 374 adultos ativos ([Lach et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34393819/)).

**Força da evidência.** Forte para Tanaka como média populacional e para um erro individual de ~10 bpm.

**Limites.** ±2 SEE ≈ ±20 bpm: as zonas de FC feitas só com a fórmula podem errar uma zona inteira, e o HRSS herda o erro.

**Recomendação.** *Manter* Tanaka como valor inicial. *Mudar* para a FC máx. observada (percentil alto dos últimos ~90 dias, com os picos de artefacto filtrados) logo que exista, e *mostrar incerteza* enquanto for estimada. **Prioridade alta.**

### FC limiar = 90% da FC máx.

**O que a app faz agora.** `fc_limiar_fator_fc_max: 0.90`.

**O que dizem os estudos.** Em 10 ciclistas treinados, a FC no limiar de lactato foi **88,6% (LaT), 92,2% (OBLA) e 91,0% (Dmax)** da FC máx., e a FC média num contrarrelógio de 30 min foi 90,3% ([Dumke et al. 2006](https://pubmed.ncbi.nlm.nih.gov/16977709/)). Não encontrei validação científica do teste de 30 min de Friel.

**Força da evidência.** Fraca (um estudo, n = 10), mas o valor 90% está no centro.

**Limites.** O erro combinado da FC máx. prevista (~10 bpm) e da variação da %FC máx. no limiar dá cerca de ±12–15 bpm. É a âncora que normaliza o HRSS.

**Recomendação.** *Manter* 90% como valor inicial, *mostrar incerteza* ("muito incerto") e *personalizar* a partir de dados reais: a FC média dos últimos 20 min de um esforço de 30 min, ou a FC no FTP/CP em voltas com potência. **Prioridade alta.**

### FC de repouso = 60 bpm

**O que a app faz agora.** 60 bpm por defeito; usa a medida do dispositivo quando existe, e a FC média do sono como substituto se não houver FC de repouso em 28 dias.

**O que dizem os estudos.** Nenhum estudo verificado testa um valor por defeito. A evidência é indireta: no HRSS, x = (FC − FCrep)/(FCmax − FCrep), por isso a FC de repouso desloca todas as amostras. A própria equipa viu que só bateu com o Intervals com a mesma FC de repouso.

**Força da evidência.** Sem evidência para o valor; a sensibilidade é aritmética.

**Recomendação.** *Mostrar incerteza* enquanto for o valor por defeito, e *personalizar* com a medida real. Nunca misturar a FC de repouso da manhã com a FC média do sono na mesma linha de base (ver a prontidão). **Prioridade alta.**

### FTP inicial em W/kg por nível e fator de 0,88 para mulheres

**O que a app faz agora.** FTP estimado de 2,0 / 2,6 / 3,2 / 3,8 W/kg (iniciante a competição), × 0,88 para mulheres, marcado "estimado", com teste guiado na 1.ª semana.

**O que dizem os estudos.** Não encontrei nenhuma fonte revista por pares para as tabelas de W/kg por nível; vêm de literatura cinzenta (tabela de Coggan). Sobre o sexo: em 12 mulheres e 12 homens **emparelhados pela aptidão aeróbia**, o CP absoluto diferiu (225 vs 170 W), mas o CP por kg não (3,0 vs 2,7 W/kg, p = 0,267) ([Caswell et al. 2024](https://pubmed.ncbi.nlm.nih.gov/38779761/)). Como o estudo emparelhou pela aptidão, não diz nada sobre as diferenças médias na população.

**Força da evidência.** Sem evidência para as tabelas. Fraca para o fator de sexo.

**Limites.** Escolher o nível errado (p. ex. "avançado" em vez de "intermédio") muda o FTP em 0,6 W/kg, ~20%, muito mais do que o fator de sexo.

**Recomendação.** *Manter* como arranque conservador (subestimar o FTP é mais seguro do que sobrestimar), mas garantir que o valor não sobrevive à 1.ª semana: se o teste guiado não for feito, continuar a marcar toda a carga como estimada e voltar a pedir o teste. **Prioridade média.**

## A prontidão está perto dos ensaios, exceto na largura da faixa

### VFC

**O que a app faz agora.** Média de 7 dias de **ln(rMSSD)**, com pelo menos 4 valores, comparada com uma faixa de **média ± 1,0 DP** dos últimos 60 dias; **linha de base separada por fonte e métrica**. Com menos de 14 dias de dados, "a calibrar". Vermelho quando a média de 7 dias fica abaixo da faixa 3 dias seguidos.

**O que dizem os estudos.** A transformação ln é o padrão: o rMSSD bruto é assimétrico à direita, e os índices em log são quase simétricos ([Kobayashi et al. 2012](https://pubmed.ncbi.nlm.nih.gov/22738348/)). A média semanal é muito melhor do que um dia isolado: correlação com a melhoria da velocidade aeróbia máxima de r = 0,72 (semana) contra −0,06 (dia) em 10 corredores ([Plews et al. 2013, IJSPP](https://pubmed.ncbi.nlm.nih.gov/23479420/)). Chegam **3 valores válidos por semana** (o patamar surge aos 3–4) ([Plews et al. 2014, IJSPP 9(5)](https://pubmed.ncbi.nlm.nih.gov/24334285/)). Uma gravação de 60 s é aceitável face a 5 min (ICC 0,98) ([Esco & Flatt 2014](https://pmc.ncbi.nlm.nih.gov/articles/PMC4126289/)). Sobre a faixa: nos ensaios que compararam uma **média de 7 dias** com a linha de base, a faixa foi **média ± 0,5 DP** de uma linha de base de 4 semanas (Javaloyes 2019/2020, Vesterinen 2016, segundo a tabela metodológica de [Manresa-Rocamora et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34639599/)), e 4 semanas móveis ± 0,5 DP no ensaio de Nuuttila ([Nuuttila et al. 2022](https://pubmed.ncbi.nlm.nih.gov/35975912/)). Os ensaios que usaram **média − 1 DP** fizeram-no com **valores diários**, não com médias de 7 dias ([Kiviniemi et al. 2007](https://pubmed.ncbi.nlm.nih.gov/17849143/)).

Os resultados dos ensaios justificam uma regra simples e prometem pouco. Com treino guiado pela VFC, os ciclistas de Javaloyes melhoraram o contrarrelógio de 40 min em 7,3%, sem diferença significativa face ao grupo tradicional ([Javaloyes et al. 2019](https://pubmed.ncbi.nlm.nih.gov/29809080/); [Javaloyes et al. 2020](https://pubmed.ncbi.nlm.nih.gov/31490431/)). Os corredores de Vesterinen fizeram **13,2 sessões moderadas/duras contra 17,7** com resultados iguais ou melhores ([Vesterinen et al. 2016](https://pubmed.ncbi.nlm.nih.gov/26909534/)). As meta-análises mostram um efeito pequeno e não significativo no desempenho (**g = 0,079**) e um efeito médio na fisiologia submáxima (g = 0,296), com menos não respondedores ([Düking et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34489178/); [Manresa-Rocamora et al. 2021](https://pubmed.ncbi.nlm.nih.gov/34639599/); [Granero-Gallegos et al. 2020](https://pubmed.ncbi.nlm.nih.gov/33143175/); [Düking et al. 2020](https://pubmed.ncbi.nlm.nih.gov/32785959/)). Em atletas de resistência, a VFC nem sempre cai quando há sobrecarga. Em 13 triatletas em sobrecarga funcional, os índices parassimpáticos **subiram** e a FC de repouso desceu ([Le Meur et al. 2013](https://pubmed.ncbi.nlm.nih.gov/24136138/)). Uma meta-análise de 27 estudos encontrou um pequeno aumento do rMSSD em repouso com a sobrecarga (SMD 0,26) ([Bellenger et al. 2016](https://pubmed.ncbi.nlm.nih.gov/26888648/)). Em atletas de elite, tanto subidas como descidas da VFC já foram associadas a má adaptação ("saturação da VFC") ([Plews et al. 2013, Sports Med](https://pubmed.ncbi.nlm.nih.gov/23852425/)). A queda do CV da lnRMSSD antes de uma sobrecarga não funcional foi vista num só caso ([Plews et al. 2012](https://pubmed.ncbi.nlm.nih.gov/22367011/)).

A validade dos dispositivos noturnos varia. Em 13 adultos (536 noites) comparados com ECG, a concordância da VFC noturna foi CCC 0,99 (Oura Gen 4), 0,94 (WHOOP), 0,87 (Garmin Fenix 6) e 0,82 (Polar Grit X Pro) ([Dial et al. 2025](https://pubmed.ncbi.nlm.nih.gov/40834291/)). A exatidão melhora com critérios exigentes de batimentos válidos e agregação ≥ 30 min ([Liang et al. 2024](https://pubmed.ncbi.nlm.nih.gov/39686012/)).

**Força da evidência.** Forte para ln + média de 7 dias + ≥ 3–4 valores. Moderada para ±0,5 DP com médias de 7 dias. Fraca para o benefício no desempenho.

**O que já está cumprido.** A app já usa ln(rMSSD) e linhas de base por fonte e métrica, por isso as duas recomendações mais citadas na literatura (transformação ln e não misturar dispositivos nem métodos) **já estão satisfeitas**. O mínimo de 4 valores e a linha de base de 60 dias também estão bem.

**Limites.** ±1,0 DP sobre médias de 7 dias é mais larga e menos sensível do que qualquer protocolo publicado. Os 3 dias seguidos por cima da média de 7 dias fazem na prática uma janela de ~9 dias, demasiado lenta para decisões de intensidade do dia a dia. A calibração de 14 dias fica abaixo das ~4 semanas dos ensaios. A app só assinala a VFC **abaixo** da faixa.

**Recomendação.** *Mudar valor* para dois níveis: **atenção** (trocar treino duro por fácil) quando a média de 7 dias fica abaixo de média − 0,5 DP; **vermelho candidato** abaixo de média − 1,0 DP, ou abaixo de −0,5 DP durante ≥ 3 dias, e sempre com confirmação de outro sinal. **Prioridade alta.** *Mudar valor* da calibração de 14 para 21–28 dias; entre 14 e 28 dias, mostrar a VFC como "provisória" sem mudar o treino por si só. **Prioridade média.** Acrescentar o padrão "VFC **acima** da faixa + carga alta + bem-estar mau" como âmbar (possível sobrecarga funcional); VFC alta com bem-estar bom continua verde. **Prioridade média.** Na mensagem, apresentar a prontidão como orientação para acertar o momento das sessões duras, sem prometer ganhos de desempenho. **Prioridade baixa.**

### FC de repouso

**O que a app faz agora.** Média de 7 dias contra faixa de ±1,0 DP; "elevada" 3 dias seguidos → sinal de alerta. Usa a FC média do sono como substituto se não houver FC de repouso em 28 dias.

**O que dizem os estudos.** As alterações da FC de repouso com a sobrecarga são pequenas e de sentido inconsistente: sobe com sobrecarga de curto prazo (SMD 0,55), não muda a longo prazo, e as mudanças podem caber na variação diária normal ([Bosquet et al. 2008](https://pubmed.ncbi.nlm.nih.gov/18308872/)); desce na sobrecarga funcional ([Le Meur et al. 2013](https://pubmed.ncbi.nlm.nih.gov/24136138/)). A média semanal liga-se muito melhor à adaptação do que um dia isolado (r = −0,62 contra 0,35) ([Plews et al. 2013, IJSPP](https://pubmed.ncbi.nlm.nih.gov/23479420/)). As alterações devem ser lidas contra o erro de medição e o contexto de treino ([Buchheit 2014](https://pubmed.ncbi.nlm.nih.gov/24578692/)).

**Força da evidência.** Moderada para "sinal fraco quando isolado".

**Recomendação.** *Manter* como sinal secundário: âmbar, **nunca vermelho sozinho**. Manter linhas de base separadas para a FC da manhã e a FC do sono, e recalibrar quando a fonte muda. **Prioridade média.**

### Sono

**O que a app faz agora.** < 6 h → sinal; qualidade 4 ("má") no Intervals → sinal.

**O que dizem os estudos.** O consenso de especialistas diz que os atletas de elite tendem a dormir pouco (< 7 h). Uma noite sem dormir reduz o desempenho, mas o efeito de 1–3 noites de restrição parcial não é claro. Um alvo único (p. ex. 7–9 h) dificilmente serve a todos, e os autores recomendam uma abordagem individual ([Walsh et al. 2021](https://pubmed.ncbi.nlm.nih.gov/33144349/); [Fullagar et al. 2015](https://pubmed.ncbi.nlm.nih.gov/25315456/)). Os dispositivos são válidos para a duração, mas fracos para as fases do sono: concordância sono/vigília de 86–89%, mas só 50–65% nas fases (κ 0,20–0,52) ([Miller et al. 2022](https://pubmed.ncbi.nlm.nih.gov/36016077/)), e especificidade de 29–52% para a vigília ([Schyvens et al. 2025](https://pubmed.ncbi.nlm.nih.gov/40303381/); [Robbins et al. 2024](https://pubmed.ncbi.nlm.nih.gov/39460013/)).

**Força da evidência.** Moderada para a duração; fraca para qualquer limite numérico; fraca para a "qualidade" medida por dispositivo.

**Recomendação.** *Manter* < 6 h como componente âmbar de uma noite, não como vermelho. *Personalizar*: dar mais peso a ≥ 2 de 3 noites curtas, ou a uma noite muito abaixo da mediana pessoal de 30 dias. Dar pouco peso à "qualidade" calculada pelo dispositivo. **Prioridade média.**

### Questionários de bem-estar

**O que a app faz agora.** Questionário de 5 itens (1–5), semelhante ao de McLean; as sensações do Intervals (1–4) são convertidas para 1–5.

**O que dizem os estudos.** Numa revisão sistemática de 56 estudos, as medidas subjetivas refletiram a carga aguda e crónica **com mais sensibilidade e consistência** do que as objetivas (FC, VFC, marcadores sanguíneos), e em geral não se correlacionaram com elas ([Saw, Main & Gastin 2016](https://pubmed.ncbi.nlm.nih.gov/26423706/)). O ensaio de Nuuttila combinou VFC noturna, recuperação percebida e um índice FC–velocidade, e teve menos maus respondedores ([Nuuttila et al. 2022](https://pubmed.ncbi.nlm.nih.gov/35975912/)). Os questionários curtos do tipo Hooper/McLean são muito usados, mas têm pouca validação formal ([Hooper et al. 1995](https://pubmed.ncbi.nlm.nih.gov/7898325/); [Hooper & Mackinnon 1995](https://pubmed.ncbi.nlm.nih.gov/8571005/); [McLean et al. 2010](https://pubmed.ncbi.nlm.nih.gov/20861526/)).

**Força da evidência.** Forte para a sensibilidade das medidas subjetivas. Fraca para questionários específicos.

**Recomendação.** *Personalizar*: analisar cada item e a soma como z-scores contra a linha de base do próprio atleta, não como valores absolutos; calcular os z-scores dentro de cada fonte em vez de converter 1–4 em 1–5. Dar ao bem-estar (sobretudo fadiga e dor muscular) pelo menos o mesmo peso que à VFC. **Prioridade média.**

### Combinar sinais

Não existe nenhum algoritmo validado que combine VFC, FC de repouso, sono e bem-estar. A evidência apoia a confirmação por vários marcadores antes de ações fortes ([Bosquet et al. 2008](https://pubmed.ncbi.nlm.nih.gov/18308872/); [Buchheit 2014](https://pubmed.ncbi.nlm.nih.gov/24578692/); [Bellenger et al. 2016](https://pubmed.ncbi.nlm.nih.gov/26888648/)) e a troca de intensidade como resposta habitual, reservando o descanso para sinais convergentes. Proposta de lógica (de desenho, não validada): verde sem sinais; âmbar com um sinal primário (VFC fora da faixa, queda do bem-estar) ou dois secundários (FC de repouso alta, sono curto); vermelho com ≥ 2 sinais primários convergentes, VFC persistentemente abaixo de −1 DP com confirmação, ou sintomas de doença. O atleta pode sempre sobrepor-se à decisão, e isso fica registado. **Prioridade média.**

## Tabela de recomendações

| # | Métrica | Ação | O que mudar | Evidência | Prioridade |
|---|---|---|---|---|---|
| 1 | TSS / Condição / Frescura | Mostrar incerteza | Passar o aviso "FTP estimado ou antigo" para a carga, a Condição e a Frescura, com banda; guardar o FTP usado em cada volta | Aritmética exata (TSS ∝ 1/FTP²); LoA do FTP ±9–12% | **Alta** |
| 2 | Faixas de Frescura | Mudar (rótulos) | "Risco elevado" → "Carga muito alta – confirma sensações"; "Ótima" → "Zona produtiva"; indicar que são orientações | Sem validação; Fallon 2025 sem dados de TSB | **Alta** |
| 3 | eFTP de 1 esforço | Mudar valor | Duração mínima 300 s → ≥ 12 min (ideal 20–30), ou ponderar pela duração; preferir Morton 3P com vários esforços | Mattioni Maturana 2018; Wright 2017; Spragg 2023 | **Alta** |
| 4 | eFTP | Mostrar incerteza | Intervalo ±4–6%; aviso quando o W′ sai de ~10–30 kJ | Karsten 2015 | **Alta** |
| 5 | FC máx., FC limiar, FC repouso por defeito | Mostrar incerteza + personalizar | Marcar "estimado" como o FTP; trocar por valores observados logo que possível | Nes 2013; Kasiak 2023; Dumke 2006 | **Alta** |
| 6 | HRSS vs TSS | Mostrar incerteza | Mostrar a diferença grande entre TSS e HRSS como sinal (calor, desidratação, valores desatualizados) | Wingo 2005; Maunder 2021; Montain & Coyle 1992 | **Alta** |
| 7 | Faixa da VFC | Mudar valor | ±1,0 DP → dois níveis: −0,5 DP (trocar duro por fácil) e −1,0 DP (vermelho com confirmação) | Manresa-Rocamora 2021; Nuuttila 2022 | **Alta** |
| 8 | Fator da média | Mudar valor | `linear` → `exponencial`, como o Intervals e a TrainingPeaks | Cálculo próprio (diferença ~0,1 pontos) | Média |
| 9 | Condição / Frescura | Mostrar incerteza | Tendências em vez de números exatos; mostrar Frescura e Fadiga absolutas ao lado da % | Hellard 2006; Impellizzeri 2021 | Média |
| 10 | Corrida e ginásio | Mostrar incerteza | Dizer que contam só na Fadiga e que a Frescura não é comparável com a do Intervals | Sem evidência direta | Média |
| 11 | Rampas de Condição | Mostrar incerteza | Descrever como convenção ajustável; nunca como "segura" | Sem evidência; atribuição errada a Busso 2003 | Média |
| 12 | Carga por RPE | Mostrar incerteza | Rotular "baixa precisão"; nunca decidir com uma só sessão | Wallace 2014 (CV 28%) | Média |
| 13 | Modelo de FC personalizado | Personalizar | Mostrar o erro do ajuste; não extrapolar | Sanders 2017; Manzi 2009 | Média |
| 14 | 0,95 × P20 | Mostrar incerteza | Explicar que o fator real vai de ~0,88 a 0,95 | Inglis 2020; Lillo-Beviá 2022 | Média |
| 15 | Decaimento do eFTP | Mudar | Decair só com quebra da Condição; senão "desatualizado" + pedido de teste | Mujika & Padilla 2000 (II) | Média |
| 16 | Calibração da VFC | Mudar valor | 14 → 21–28 dias; entre 14 e 28 dias, "provisória" | Ensaios com 4 semanas | Média |
| 17 | VFC acima da faixa | Mudar | "Acima + carga alta + bem-estar mau" → âmbar | Le Meur 2013; Bellenger 2016 | Média |
| 18 | FC de repouso, sono | Manter como secundários | Nunca vermelho sozinhos; sono com regra pessoal e cumulativa | Bosquet 2008; Walsh 2021 | Média |
| 19 | Bem-estar | Personalizar | z-scores por item e por fonte; peso ≥ VFC | Saw 2016 | Média |
| 20 | W/kg por nível, × 0,88 | Manter | Só como arranque; insistir no teste da 1.ª semana | Sem evidência; Caswell 2024 | Média |
| 21 | Voltas < 20 min, sprints | Mostrar incerteza | Marcar TSS como "baixa confiança" | Literatura cinzenta | Média |
| 22 | Constante da Fadiga | Personalizar (manual) | Permitir 7–10 d, sem ajuste automático | Hellard 2006; Marchal 2025 | Baixa |
| 23 | FTP = CP × 1,0 | Manter | Documentar a variação CP–FTP entre estudos | Karsten 2021; Morgan 2019; McGrath 2021 | Baixa |
| 24 | Razão sRPE:TSS | Acrescentar | Mostrar a tendência como sinal de fadiga | Sanders, Heijboer 2018 | Baixa |
| 25 | Multidesporto | Personalizar | Fator de escala por desporto (0,5–1,0) | Sem evidência | Baixa |
| 26 | Mensagem da prontidão | Mudar texto | Orientação, sem promessa de ganhos | Düking 2021 (g = 0,079) | Baixa |

Já cumpridas, sem alteração: ln(rMSSD); linha de base separada por dispositivo e método; média de 7 dias com ≥ 4 valores; linha de base de 60 dias; corte "Condição < 15 → a calibrar"; regra de confirmação para subidas de FTP > 3%; regras de 42 dias e 5% para descidas; b de Banister normalizado (o fator 0,64/0,86 anula-se).

**Diferenças em relação ao Intervals.icu.** A carga por volta é a mesma (< 1,5%). As diferenças que o atleta vai ver vêm de três escolhas. (1) A app conta a corrida e o ginásio só na Fadiga, e o Intervals conta-os nas duas métricas, por isso a Frescura da app fica mais negativa em atletas multidesporto. (2) A app usa o fator linear, e o Intervals o exponencial (diferença numérica pequena). (3) Depois das alterações de prioridade alta, a app vai mostrar incerteza e rótulos sem linguagem de risco onde o Intervals mostra um número e uma zona.

## Conclusão

A lição principal não é que as métricas estejam erradas, mas que cada uma é tão boa quanto o valor de referência de que depende. O TSS depende do FTP, o HRSS das três âncoras de FC, e a faixa da VFC da linha de base. Nos três casos, os piores erros não vêm das fórmulas, que a app já implementa como as referências da indústria, mas dos valores por defeito e das estimativas que ficam em uso sem aviso. Um FTP estimado com um esforço de 5 min e um W′ de população pode pôr a carga ~15–19% fora, e nada na interface atual o diz. É por isso que a maioria das alterações de prioridade alta são de transparência (mostrar a origem e a incerteza) e de governação dos valores (trocar os valores por defeito por medidos), e não fórmulas novas.

A segunda lição é sobre o que a app pode prometer. A ciência apoia a carga acumulada como tendência, a média de 7 dias de ln(rMSSD) para decidir entre sessão dura e fácil, e o bem-estar subjetivo como o sinal mais sensível. Não apoia faixas de Frescura como limiares de risco, rampas "seguras", nem a previsão do desempenho num dia concreto, e nenhum estudo testou o 42/7 fixo fora da amostra em ciclistas. Uma app que diz "isto é uma estimativa, e é assim que a tornamos melhor" é mais fiável para o atleta do que uma que mostra números exatos com uma precisão que não tem.

## Referências (verificadas nas notas)

Barbieri A, et al. (2024). Cardiorespiratory and metabolic consequences of detraining in endurance athletes. *Front Physiol* 14:1334766. PMID 38344385.

Bellenger CR, et al. (2016). Monitoring athletic training status through autonomic heart rate regulation: a systematic review and meta-analysis. *Sports Med* 46(10):1461–1486. PMID 26888648.

Borszcz FK, Tramontin AF, Bossi AH, Carminatti LJ, Costa VP (2018). Functional threshold power in cyclists: validity of the concept and physiological responses. *Int J Sports Med* 39(10):737–742. DOI 10.1055/s-0044-101546. PMID 29801189.

Bosquet L, Merkari S, Arvisais D, Aubert AE (2008). Is heart rate a convenient tool to monitor over-reaching? A systematic review of the literature. *Br J Sports Med* 42(9):709–714. PMID 18308872.

Buchheit M (2014). Monitoring training status with HR measures: do all roads lead to Rome? *Front Physiol* 5:73. PMID 24578692.

Busso T (2003). Variable dose-response relationship between exercise training and performance. *Med Sci Sports Exerc* 35(7):1188–1195. DOI 10.1249/01.MSS.0000074465.13621.37. PMID 12840641.

Busso T, Chalencon S (2023). Validity and accuracy of impulse-response models for modeling and predicting training effects on performance of swimmers. *Med Sci Sports Exerc* 55(7):1274–1285. DOI 10.1249/MSS.0000000000003139. PMID 36791017.

Caswell AM, et al. (2024). The influence of sex, hemoglobin mass, and skeletal muscle characteristics on cycling critical power. *J Appl Physiol* 137(1):10–22. PMID 38779761.

Cipryan L (2016). Within-session stability of short-term heart rate variability measurement. *J Hum Kinet* 50:85–92. PMC5260644.

Dial MB, et al. (2025). [Validação de VFC e FC de repouso noturnas em dispositivos de consumo vs ECG]. *Physiol Rep* 13(16):e70527. PMID 40834291.

Düking P, et al. (2020). [HRV-guided training in runners: systematic review and meta-analysis]. *Scand J Med Sci Sports* 30(12):2291–2304. PMID 32785959.

Düking P, et al. (2021). [HRV-guided vs predefined training: systematic review and meta-analysis]. *J Sci Med Sport* 24(11):1180–1192. PMID 34489178.

Dumke CL, Brock DW, Helms BH, Haff GG (2006). Heart rate at lactate threshold and cycling time trials. *J Strength Cond Res* 20(3):601–607. PMID 16977709.

Esco MR, Flatt AA (2014). Ultra-short-term heart rate variability indexes at rest and post-exercise in athletes: evaluating the agreement with accepted recommendations. *J Sports Sci Med* 13(3):535–541. PMC4126289.

Fallon T, Nolan R, Peters J, Heron N (2025). "Beyond the Finish Line": the epidemiology of injury and illness in professional cycling. *Sports (Basel)* 13(1):20. PMID 39852616.

Foster C, Florhaug JA, Franklin J, et al. (2001). A new approach to monitoring exercise training. *J Strength Cond Res* 15(1):109–115. PMID 11708692.

Fullagar HH, et al. (2015). Sleep and athletic performance. *Sports Med* 45(2):161–186. PMID 25315456.

Gellish RL, et al. (2007). Longitudinal modeling of the relationship between age and maximal heart rate. *Med Sci Sports Exerc* 39(5):822–829. PMID 17468581.

Granero-Gallegos A, et al. (2020). Heart rate variability-based training for improving VO2max in endurance athletes: a systematic review with meta-analysis. *Int J Environ Res Public Health* 17(21):7999. PMID 33143175.

Haddad M, Stylianides G, Djaoui L, Dellal A, Chamari K (2017). Session-RPE method for training load monitoring: validity, ecological usefulness, and influencing factors. *Front Neurosci* 11:612. DOI 10.3389/fnins.2017.00612. PMID 29163016.

Hellard P, Avalos M, Lacoste L, Barale F, Chatard JC, Millet GP (2006). Assessing the limitations of the Banister model in monitoring training. *J Sports Sci* 24(5):509–520. DOI 10.1080/02640410500244697. PMID 16608765.

Hooper SL, Mackinnon LT (1995). Monitoring overtraining in athletes: recommendations. *Sports Med* 20(5):321–327. DOI 10.2165/00007256-199520050-00003. PMID 8571005.

Hooper SL, et al. (1995). Markers for monitoring overtraining and recovery. *Med Sci Sports Exerc* 27(1):106–112. PMID 7898325.

Imbach F, Perrey S, Chailan R, Méline T, Candau R (2022). Training load responses modelling and model generalisation in elite sports. *Sci Rep* 12(1):1586. DOI 10.1038/s41598-022-05392-8. PMID 35091649.

Imbach F, Sutton-Charani N, Montmain J, Candau R, Perrey S (2022). The use of fitness-fatigue models for sport performance modelling: conceptual issues and contributions from machine-learning. *Sports Med Open* 8(1):29. DOI 10.1186/s40798-022-00426-x. PMID 35239054.

Impellizzeri FM, Tenan MS, Kempton T, Novak A, Coutts AJ (2020). Acute:chronic workload ratio: conceptual issues and fundamental pitfalls. *Int J Sports Physiol Perform* 15(6):907–913. DOI 10.1123/ijspp.2019-0864. PMID 32502973.

Impellizzeri FM, Woodcock S, Coutts AJ, Fanchini M, McCall A, Vigotsky AD (2021). What role do chronic workloads play in the acute to chronic workload ratio? Time to dismiss ACWR and its underlying theory. *Sports Med* 51(3):581–592. PMID 33332011.

Inglis EC, Iannetta D, Passfield L, Murias JM (2020). Maximal lactate steady state versus the 20-minute functional threshold power test in well-trained individuals: "watts" the big deal? *Int J Sports Physiol Perform* 15(4):541–547. PMID 31689684.

Javaloyes A, et al. (2019). Training prescription guided by heart-rate variability in cycling. *Int J Sports Physiol Perform* 14(1):23–32. PMID 29809080.

Javaloyes A, et al. (2020). Training prescription guided by heart rate variability vs. block periodization in well-trained cyclists. *J Strength Cond Res* 34(6):1511–1518. PMID 31490431.

Jeffries O, Simmons R, Patterson SD, Waldron M (2021). Functional threshold power is not equivalent to lactate parameters in trained cyclists. *J Strength Cond Res* 35(10):2790–2794. PMID 31269000.

Jobson SA, Passfield L, Atkinson G, Barton G, Scarf P (2009). The analysis and utilization of cycling training data. *Sports Med* 39(10):833–844. DOI 10.2165/11317840-000000000-00000. PMID 19757861.

Jones AM, Burnley M, Black MI, Poole DC, Vanhatalo A (2019). The maximal metabolic steady state: redefining the "gold standard". *Physiol Rep* 7(10):e14098. PMID 31124324.

Karsten B, Jobson SA, Hopker J, Stevens L, Beedie C (2015). Validity and reliability of critical power field testing. *Eur J Appl Physiol* 115(1):197–204. PMID 25260244.

Karsten B, Petrigna L, Klose A, Bianco A, Townsend N, Triska C (2021). Relationship between the critical power test and a 20-min functional threshold power test in cycling. *Front Physiol* 11:613151. DOI 10.3389/fphys.2020.613151. PMID 33551839.

Kasiak P, et al. (2023). Validity of the maximal heart rate prediction models among runners and cyclists. *J Clin Med* 12(8):2884. PMID 37109218.

Kiviniemi AM, et al. (2007). Endurance training guided individually by daily heart rate variability measurements. *Eur J Appl Physiol* 101(6):743–751. PMID 17849143.

Kiviniemi AM, et al. (2010). Daily exercise prescription on the basis of HR variability among men and women. *Med Sci Sports Exerc* 42(7):1355–1363. PMID 20575165.

Klitzke Borszcz F, Tramontin AF, Costa VP (2019). Is the functional threshold power interchangeable with the maximal lactate steady state in trained cyclists? *Int J Sports Physiol Perform* 14(8):1029–1035. PMID 30676826.

Klitzke Borszcz F, Tramontin AF, Costa VP (2020). Reliability of the functional threshold power in competitive cyclists. *Int J Sports Med* 41(3):175–181. DOI 10.1055/a-1018-1965. PMID 31952081.

Kobayashi H, et al. (2012). [Normative HRV distribution in 417 young men]. *J Physiol Anthropol* 31:9. PMID 22738348.

Kontro H, Mastracci A, Cheung SS, MacInnis MJ. The three-dimensional impulse-response model. Preprint, arXiv 2503.14841 (não revisto por pares; verificado no texto completo).

Lach J, et al. (2021). [Maximal heart rate prediction in active adults]. *Front Physiol* 12:695950. PMID 34393819.

Le Meur Y, et al. (2013). Evidence of parasympathetic hyperactivity in functionally overreached athletes. *Med Sci Sports Exerc* 45(11):2061–2071. PMID 24136138.

Leo P, Spragg J, Podlogar T, Lawley JS, Mujika I (2022). Power profiling and the power-duration relationship in cycling: a narrative review. *Eur J Appl Physiol* 122(2):301–316. PMID 34708276.

Liang, et al. (2024). [Oura HRV accuracy by signal quality and aggregation]. *Sensors* 24(23):7475. PMID 39686012.

Lillo-Beviá JR, et al. (2022). Is the functional threshold power a valid metric to estimate the maximal lactate steady state in cyclists? *J Strength Cond Res* 36(1):167–173. PMID 31714462.

Lolli L, Batterham AM, Hawkins R, et al. (2019). Mathematical coupling causes spurious correlation within the conventional acute-to-chronic workload ratio calculations. *Br J Sports Med* 53(15):921–922. DOI 10.1136/bjsports-2017-098110. PMID 29101104 (carta; verificados metadados e título).

MacInnis MJ, Thomas ACQ, Phillips SM (2019). The reliability of 4-minute and 20-minute time trials and their relationships to functional threshold power in trained cyclists. *Int J Sports Physiol Perform* 14(1):38–45. PMID 29809063.

Manresa-Rocamora A, et al. (2021). Heart rate variability-guided training for enhancing cardiac-vagal modulation, aerobic fitness, and endurance performance: a methodological systematic review with meta-analysis. *Int J Environ Res Public Health* 18(19):10299. PMID 34639599.

Manzi V, Iellamo F, Impellizzeri F, D'Ottavio S, Castagna C (2009). Relation between individualized training impulses and performance in distance runners. *Med Sci Sports Exerc* 41(11):2090–2096. DOI 10.1249/MSS.0b013e3181a6a959. PMID 19812506.

Marchal A, Benazieb O, Weldegebriel Y, Méline T, Imbach F (2025). Statistical flaws of the fitness-fatigue sports performance prediction model. *Sci Rep* 15(1):3706. DOI 10.1038/s41598-025-88153-7. PMID 39881202.

Mattioni Maturana F, Keir DA, McLay KM, Murias JM (2017). Critical power testing or self-selected cycling: which one is the best predictor of maximal metabolic steady-state? *J Sci Med Sport* 20(8):795–799. PMID 28302463.

Mattioni Maturana F, Fontana FY, Pogliaghi S, Passfield L, Murias JM (2018). Critical power: how different protocols and models affect its determination. *J Sci Med Sport* 21(7):742–747. PMID 29203319.

Maunder E, Plews DJ, Merien F, Kilding AE (2021). Stability of heart rate at physiological thresholds between temperate and heat stress environments in endurance-trained males. *Int J Sports Physiol Perform* 16(8):1204–1207. PMID 33735834.

McGrath E, Mahony N, Fleming N, Donne B (2019). Is the FTP test a reliable, reproducible and functional assessment tool in highly-trained athletes? *Int J Exerc Sci* 12(4):1334–1345. PMID 31839854.

McGrath E, Mahony N, Fleming N, Raleigh C, Donne B (2021). Do critical and functional threshold powers equate in highly-trained athletes? *Int J Exerc Sci* 14(4):45–59. PMID 34055164.

McLean BD, et al. (2010). Neuromuscular, endocrine, and perceptual fatigue responses during different length between-match microcycles in professional rugby league players. *Int J Sports Physiol Perform* 5(3):367–383. PMID 20861526.

Merry TL, Ainslie PN, Cotter JD (2010). Effects of aerobic fitness on hypohydration-induced physiological strain and exercise impairment. *Acta Physiol* 198(2):179–190. PMID 19807723.

Miller DJ, Sargent C, Roach GD (2022). [Validação de seis dispositivos de sono vs polissonografia]. *Sensors* 22(16):6317. PMID 36016077.

Montain SJ, Coyle EF (1992). Influence of graded dehydration on hyperthermia and cardiovascular drift during exercise. *J Appl Physiol* 73(4):1340–1350. PMID 1447078.

Morgan PT, Black MI, Bailey SJ, Jones AM, Vanhatalo A (2019). Road cycle TT performance: relationship to the power-duration model and association with FTP. *J Sports Sci* 37(8):902–910. PMID 30387374.

Morton RH, Fitz-Clarke JR, Banister EW (1990). Modeling human performance in running. *J Appl Physiol* 69(3):1171–1177. DOI 10.1152/jappl.1990.69.3.1171. PMID 2246166.

Mujika I, Padilla S (2000). Detraining: loss of training-induced physiological and performance adaptations. Part I: short term insufficient training stimulus. *Sports Med* 30(2):79–87. PMID 10966148.

Mujika I, Padilla S (2000). Detraining: loss of training-induced physiological and performance adaptations. Part II: long term insufficient training stimulus. *Sports Med* 30(3):145–154. PMID 10999420.

Mujika I, Padilla S (2001). Cardiorespiratory and metabolic characteristics of detraining in humans. *Med Sci Sports Exerc* 33(3):413–421. PMID 11252068.

Murray NB, Gabbett TJ, Townshend AD, Blanch P (2017). Calculating acute:chronic workload ratios using exponentially weighted moving averages provides a more sensitive indicator of injury likelihood than rolling averages. *Br J Sports Med* 51(9):749–754. PMID 28003238.

Nes BM, Janszky I, Wisløff U, Støylen A, Karlsen T (2013). Age-predicted maximal heart rate in healthy subjects: the HUNT fitness study. *Scand J Med Sci Sports* 23(6):697–704. PMID 22376273.

Nuuttila OP, et al. (2022). Individualized endurance training based on recovery and training status in recreational runners. *Med Sci Sports Exerc* 54(10):1690–1701. PMID 35975912.

Passfield L, Hopker JG, Jobson S, Friel D, Zabala M (2017). Knowledge is power: issues of measuring training and performance in cycling. *J Sports Sci* 35(14):1426–1434. DOI 10.1080/02640414.2016.1215504. PMID 27686573.

Passfield L, Murias JM, Sacchetti M, Nicolò A (2022). Validity of the training-load concept. *Int J Sports Physiol Perform* 17(4):507–514. DOI 10.1123/ijspp.2021-0536. PMID 35247874.

Plews DJ, Laursen PB, Kilding AE, Buchheit M (2012). Heart rate variability in elite triathletes, is variation in variability the key to effective training? A case comparison. *Eur J Appl Physiol* 112(11):3729–3741. PMID 22367011.

Plews DJ, Laursen PB, Kilding AE, Buchheit M (2013). Evaluating training adaptation with heart-rate measures: a methodological comparison. *Int J Sports Physiol Perform* 8(6):688–691. PMID 23479420.

Plews DJ, Laursen PB, Stanley J, Kilding AE, Buchheit M (2013). Training adaptation and heart rate variability in elite endurance athletes: opening the door to effective monitoring. *Sports Med* 43(9):773–781. PMID 23852425.

Plews DJ, Laursen PB, Le Meur Y, Hausswirth C, Kilding AE, Buchheit M (2014). Monitoring training with heart rate-variability: how much compliance is needed for valid assessment? *Int J Sports Physiol Perform* 9(5):783–790. PMID 24334285.

Robbins R, et al. (2024). [Validação de Oura, Fitbit e Apple vs polissonografia]. *Sensors* 24(20):6532. PMID 39460013.

Sanders D, Abt G, Hesselink MKC, Myers T, Akubat I (2017). Methods of monitoring training load and their relationships to changes in fitness and performance in competitive road cyclists. *Int J Sports Physiol Perform* 12(5):668–675. DOI 10.1123/IJSPP.2016-0454. PMID 28095061.

Sanders D, Heijboer M, Hesselink MKC, Myers T, Akubat I (2018). Analysing a cycling grand tour: can we monitor fatigue with intensity or load ratios? *J Sports Sci* 36(12):1385–1391. DOI 10.1080/02640414.2017.1388669. PMID 29016241.

Saw AE, Main LC, Gastin PB (2016). Monitoring the athlete training response: subjective self-reported measures trump commonly used objective measures: a systematic review. *Br J Sports Med* 50(5):281–291. PMID 26423706.

Scarf P, Shrahili M, Alotaibi N, Jobson S, Passfield L. Modelling the effect of training on performance in road cycling: estimation of the Banister model parameters using field data. Preprint, arXiv 1902.02061 (não revisto por pares; verificado no texto completo).

Schyvens AM, et al. (2025). [Validação de seis dispositivos de pulso vs polissonografia]. *Sleep Adv* 6(2):zpaf021. PMID 40303381.

Shargal E, et al. (2015). Age-related maximal heart rate: examination and refinement of prediction equations. *J Sports Med Phys Fitness* 55(10):1207–1218. PMID 25389634.

Sitko S, Cirer-Sastre R, López-Laval I (2022). Time to exhaustion at estimated functional threshold power in road cyclists of different performance levels. *J Sci Med Sport* 25(9):783–786. PMID 35835698.

Spragg J, Leo P, Swart J (2023). An improved methodology for estimating critical power from mean maximal power output data. *J Sports Sci* 41(10):964–971. DOI 10.1080/02640414.2023.2254574. PMID 37660315.

Tanaka H, Monahan KD, Seals DR (2001). Age-predicted maximal heart rate revisited. *J Am Coll Cardiol* 37(1):153–156. PMID 11153730.

Valenzuela PL, Morales JS, Foster C, Lucia A, de la Villa P (2018). Is the functional threshold power a valid surrogate of the lactate threshold? *Int J Sports Physiol Perform* 13(10):1293–1298. PMID 29745765.

van Erp T, Foster C, de Koning JJ (2019). Relationship between various training-load measures in elite cyclists during training, road races, and time trials. *Int J Sports Physiol Perform* 14(4):493–500. DOI 10.1123/ijspp.2017-0722. PMID 30300025.

van Erp T, Hoozemans M, Foster C, de Koning JJ (2019). The influence of exercise intensity on the association between kilojoules spent and various training loads in professional cycling. *Int J Sports Physiol Perform* 14(10):1395–1400. DOI 10.1123/ijspp.2018-0877. PMID 30958053.

Vermeire K, Ghijs M, Bourgois JG, Boone J (2022). The fitness-fatigue model: what's in the numbers? *Int J Sports Physiol Perform* 17(5):810–813. DOI 10.1123/ijspp.2021-0494. PMID 35320776.

Vesterinen V, et al. (2016). Individual endurance training prescription with heart rate variability. *Med Sci Sports Exerc* 48(7):1347–1354. PMID 26909534.

Vinetti G, et al. (2023). Functional threshold power field test exceeds laboratory performance in junior road cyclists. *J Strength Cond Res* 37(9):1815–1820. PMID 36692223.

Wallace LK, Slattery KM, Impellizzeri FM, Coutts AJ (2014). Establishing the criterion validity and reliability of common methods for quantifying training load. *J Strength Cond Res* 28(8):2330–2337. DOI 10.1519/JSC.0000000000000416. PMID 24662229.

Walsh NP, et al. (2021). Sleep and the athlete: narrative review and 2021 expert consensus recommendations. *Br J Sports Med* 55(7):356–368. PMID 33144349.

Williams S, West S, Cross MJ, Stokes KA (2017). Better way to determine the acute:chronic workload ratio? *Br J Sports Med* 51(3):209–210. DOI 10.1136/bjsports-2016-096589. PMID 27650255 (carta; verificados metadados).

Wingo JE, Lafrenz AJ, Ganio MS, Edwards GL, Cureton KJ (2005). Cardiovascular drift is related to reduced maximal oxygen uptake during heat stress. *Med Sci Sports Exerc* 37(2):248–255. PMID 15692320.

Wong CK, Burnley M, Mauger AR, Fenghua S, Hopker J (2022). Functional threshold power is not a valid marker of the maximal metabolic steady state. *J Sports Sci* 40(23):2578–2584. PMID 36803419.

Wright J, Bruce-Low S, Jobson SA (2017). The reliability and validity of the 3-min all-out cycling critical power test. *Int J Sports Med* 38(6):462–467. PMID 28388783.

Yang S, Yin Y, Qiu Z, Meng Q (2024). Research application of session-RPE in monitoring the training load of elite endurance athletes. *Front Neurosci* 18:1341972. PMID 38846717.

Nota: nas entradas com título entre parênteses retos, o título exato não estava transcrito nas notas; os metadados (revista, volume, PMID) e os números citados foram verificados no PubMed. Confirmar o título no registo PubMed antes de publicar.

## Não confirmado (não usado como base das recomendações)

Os pontos seguintes aparecem nas notas, mas não foram confirmados numa fonte primária, ou vêm de literatura cinzenta. Não devem ser citados como evidência sem nova verificação.

A derivação do NP (janela de 30 s e 4.ª potência a partir de uma regressão do lactato, expoente ~3,5 arredondado para 4) e a afirmação de que o NP é "inválido abaixo de ~20 min" vêm da TrainingPeaks, de Coggan e de blogues técnicos (literatura cinzenta); o estudo de fórum com n = 5 (r² = 0,978) não tem citação. A fonte primária dos coeficientes 1,92/1,67 (Banister 1991; Morton 1990 no texto completo) não foi aberta, e o GoldenCheetah usa 0,64 também para mulheres. Não foram confirmados: o luTRIMP de Lucia 2003, o TRIMP de Edwards 1993, a tese de Kent, os "728 sessões" e "as medidas por FC e RPE foram as mais fracas" atribuídos a Sanders 2017, o resumo de Sanders 2017 por van Erp, o estudo de HR-TRIMP vs sRPE em provas por etapas (possivelmente Rodriguez-Marroyo 2013, PMID 23584322), e os "76 sessões, 1 ciclista" de Bossi 2026. Não existe nenhum estudo dose-resposta "Sanders 2019"; a referência é provavelmente uma citação errada de 2017.

No modelo de forma: Banister 1975 e Calvert 1976 (não indexados); o estudo de Ferguson, Hopkins & Paton (AUT) sobre as métricas do PMC e as potências em corrida, que terá encontrado correlações fracas; o conteúdo das cartas de Williams 2017 e Lolli 2019 (decaimento 7/28 d; ACWR "desacoplado"); o editorial Zouhal 2021; Wang 2020; a frase "um modelo aditivo foi transformado em razão" atribuída a Impellizzeri 2020; os valores de τ de Busso 2003 e Morton 1990 citados via Kontro; o artigo de escalada de velocidade (MDPI, confirmado no editor mas não no PubMed); a origem das faixas de Frescura em % e das rampas de Condição (TrainingPeaks, Strava, Intervals, Roadman Cycling: literatura cinzenta); a fórmula EWMA do Intervals e o facto de o Intervals contar todos os desportos nas duas métricas (fórum do Intervals); a regra "> 12 de Condição por semana = risco", atribuída erradamente a Busso 2003.

No FTP: Spragg et al. ~2021 (*J Sci Cycling*), sobre CP a partir de dados só de treino; "−9% de VO2max em 9–12 semanas"; os CV de W′ de "vários estudos" (2,4–4,3% vs 9,3–13,6%, etc.); a tese de Sitko (potência de 1 h = 88–92% da de 20 min); "7 bpm" de diferença de FC máx. em triatletas; as tabelas de W/kg de Coggan e os dados da Cycling Analytics (mediana 3,80 W/kg); os dados de Wingate de 2026; o teste de 30 min de Friel (sem validação encontrada); o estudo "which model is best?" (não existe no PubMed com esse título); o conteúdo da errata de Borszcz 2018.

Na prontidão: o guia de boas práticas de VFC do AIS; a revisão narrativa de S&C (SWC = ±0,5 ou ±1 DP); a fórmula de SWC de Plews; os valores de assimetria/curtose de Kobayashi (1,24/2,04); a afirmação de que a VFC em repouso só mudou depois da semana 4 (Buchheit 2014); os itens do questionário de McLean descritos pela World Rugby; a tese da UCLan; o the5krunner sobre as diferenças de cálculo da VFC noturna entre marcas; a correlação em remadores atribuída a PMC4586373 (o artigo é outro); se Javaloyes usou lnRMSSD e o que fez com valores acima da faixa.
