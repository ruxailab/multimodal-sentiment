# Relatório — Sentiment Reports (`TMpTRuAThCwcvb60fXyl`)

Projeto Firebase: `ruxailab-develop` · Pipeline: **Multimodal Sentiment** (webcam + áudio + screen share + **mouse tracking**) · Janela de fusão: 5 s

## 1. Escopo e metodologia

- **Teste:** Sentiment Reports (6 tarefas, tipo `USER_UNMODERATED`). Criado por `julio.cs.bonow@gmail.com`.
- **Respondentes:** `ragoyex` e `Marc`.
- **Modalidades processadas:** webcam (MediaPipe Face Landmarker, 2 FPS), áudio (prosódia via pYIN + RMS; **ASR desativado**), screen share (0,5 FPS + OCR `por+eng`), **mouse tracking** (`.ndjson` / `browserTrackingURL`).
- **Artefatos por tarefa:** `webcam_features.jsonl`, `audio_features.jsonl`, `screen_features.jsonl`, `mouse_features.jsonl`, `fused_timeline.jsonl`, `report.json`.

### Enunciados das tarefas

| Tarefa | Objetivo (resumo) |
|---|---|
| task_0 | Encontrar fones Bluetooth no Mercado Livre (até ~R$ 200, frete grátis) |
| task_1 | Encontrar notebook gamer com filtros (ex.: 16 GB RAM) |
| task_2 | Verificar frete e prazo de um produto / carrinho |
| task_3 | Encontrar uma oferta “vale a pena” (desconto, avaliações) |
| task_4 | Comparar 3 celulares e escolher 1 |
| task_5 | Ir até o checkout e parar antes de pagar |

## 3. Resultado agregado por tarefa

Legenda: **Sent.** = distribuição do rótulo de sentimento por janela; **Val.** = média da valência proxy; **Eng./CC/Frust.** = moda; **Arous.** = média do arousal proxy; **MT** = janelas com mouse disponível na fusão / total; **PBC** = pausas antes do clique (soma).

### Respondente: ragoyex

| Tarefa | Duração | Janelas | Sent. (janelas) | Val. | Arous. | Eng. | CC | Frust. (moda) | Frust. med/high | Confiança | Face | Fala | Mud. tela | MT | Cliques | PBC |
|---|---:|---:|---|---:|---:|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| task_0 | 225 s | 46 | pos=1 (2%) neu=39 (85%) neg=5 (11%) unk=1 | -0.084 | 0.177 | high | high | low | 2 | high* | 1.00 | 36/46 | 35 | 19/46 | 9 | 7 |
| task_1 | 186 s | 38 | neu=35 (92%) neg=3 (8%) | -0.082 | 0.173 | high | high | low | 0 | high* | 1.00 | 28/38 | 44 | 37/38 | 9 | 7 |
| task_2 | 125 s | 25 | neu=24 (96%) neg=1 (4%) | -0.055 | 0.164 | high | high | low | 0 | high* | 1.00 | 16/25 | 19 | 24/25 | 7 | 5 |
| task_3 | 160 s | 32 | neu=31 (97%) neg=1 (3%) | -0.077 | 0.194 | high | high | low | 1 | high* | 1.00 | 25/32 | 35 | 31/32 | 4 | 3 |
| task_4 | 127 s | 26 | neu=25 (96%) neg=1 (4%) | -0.067 | 0.225 | high | high | low | 0 | high* | 1.00 | 24/26 | 28 | 25/26 | 3 | 2 |
| task_5 | 59 s | 12 | pos=5 (42%) neu=7 (58%) | 0.195 | 0.235 | high | high | low | 0 | high* | 0.99 | 11/12 | 15 | 11/12 | 4 | 4 |

**Legenda da tabela**

| Coluna | Significado |
|---|---|
| **Tarefa** | Identificador da tarefa (`task_0` … `task_5`) |
| **Duração** | Duração do vídeo/áudio da tarefa (segundos) |
| **Janelas** | Quantidade de janelas de fusão de 5 s analisadas |
| **Sent. (janelas)** | Distribuição do sentimento por janela: `pos` = positivo, `neu` = neutro, `neg` = negativo, `unk` = desconhecido |
| **Val.** | Valência proxy média (−1 mais negativo … +1 mais positivo) |
| **Arous.** | Arousal proxy médio (ativação; valores mais altos = mais “ligado”) |
| **Eng.** | Engajamento (moda): `high` / `medium` / `low` / `unknown` |
| **CC** | Carga cognitiva (moda): `high` / `medium` / `low` / `unknown` |
| **Frust. (moda)** | Risco de frustração/dificuldade mais frequente na tarefa |
| **Frust. med/high** | Contagem de janelas com frustração `medium` ou `high` |
| **Confiança** | Cobertura multimodal da janela (`low` … `high`). `high*` = moda `high` nas janelas com mouse; sem mouse costuma ser `medium-high` |
| **Face** | Taxa média de presença facial (0–1) |
| **Fala** | Janelas com fala detectada / total de janelas |
| **Mud. tela** | Soma de mudanças de cena detectadas no screen share |
| **MT** | Janelas com mouse tracking na fusão / total |
| **Cliques** | Total de cliques no mouse na tarefa |
| **PBC** | *Pauses Before Click* — pausas ≥ 0,2 s antes do clique (hesitação) |

### Respondente: Marc

| Tarefa | Duração | Janelas | Sent. (janelas) | Val. | Arous. | Eng. | CC | Frust. (moda) | Frust. med/high | Confiança | Face | Fala | Mud. tela | MT | Cliques | PBC |
|---|---:|---:|---|---:|---:|---|---|---|---:|---|---:|---:|---:|---:|---:|---:|
| task_0 | 160 s | 33 | neu=28 (85%) neg=4 (12%) unk=1 | -0.103 | 0.116 | high | high | low | 2 | high* | 1.00 | 4/33 | 28 | 31/33 | 11 | 6 |
| task_1 | 133 s | 27 | neu=27 (100%) | -0.056 | 0.158 | high | medium | low | 6 | high* | 0.99 | 6/27 | 37 | 25/27 | 16 | 13 |
| task_2 | 72 s | 15 | neu=15 (100%) | -0.056 | 0.147 | high | unknown | low | 0 | medium | 0.99 | 0/15 | 13 | 0/15 | — | — |
| task_3 | 62 s | 13 | neu=11 (85%) neg=2 (15%) | -0.125 | 0.232 | high | low | low | 0 | high* | 0.99 | 12/13 | 15 | 12/13 | 3 | 3 |
| task_4 | 79 s | 16 | neu=7 (44%) neg=9 (56%) | -0.165 | 0.175 | high | high | low | 2 | high* | 0.99 | 11/16 | 21 | 14/16 | 11 | 3 |
| task_5 | 9 s | 2 | neg=2 (100%) | -0.227 | 0.175 | high | high | low | 0 | high* | 0.95 | 0/2 | 4 | 1/2 | 1 | 0 |

**Legenda:** mesma da tabela de `ragoyex` acima. Em `task_2`, `—` em Cliques/PBC indica ausência de arquivo de mouse tracking.

## 4. Leitura por tarefa — o que os sinais sugerem

### ragoyex

**Perfil geral:** 179 janelas · valência média **-0.028** (dominante `neutral`, 90%) · arousal ~0.195 · engajamento majoritariamente `high` (83%; 17% `medium` por idle de mouse) · carga cognitiva **high em 72%** das janelas (fala + fallback de mouse) · frustração quase toda `low` (só 3 janelas `medium`) · face ~1.00.

#### task_0 — Fones Bluetooth (~3,8 min)
- **O que estava sentindo:** tom **neutro** dominante (85%), com 5 janelas negativas e 1 positiva (val. -0.084). Sem pico afetivo claro — busca “de trabalho”.
- **Carga cognitiva:** **alta** (33/46 high). Fala em 36/46 janelas + muitas pausas de contemplação no mouse (19) — busca/comparação exigente.
- **Engajamento:** alto na moda; mouse cobre só 19/46 janelas (stream mais curto que o vídeo ~225 s).
- **Frustração/dificuldade:** 2 janelas `medium` por hesitação de mouse (7 PBC, 9 cliques) — **não** há mais `high` por OCR falso.
- **Leitura:** sessão longa, engajada e cognitivamente carregada, afetivamente estável/neutra.

#### task_1 — Notebook gamer (~3,1 min)
- **Sentindo:** quase todo **neutro** (92%); val. -0.082.
- **CC:** high em 27/38 (71%); contemplação de mouse elevada (35); fala 28/38.
- **Frustração:** toda `low` (os 4 “high” antigos por OCR sumiram).
- **Mouse:** 37/38 janelas cobertas, 9 cliques, 7 PBC — navegação com filtros ativa.
- **Leitura:** esforço cognitivo alto na filtragem, sem sinal afetivo negativo sustentado.

#### task_2 — Frete e prazo (~2,1 min)
- **Sentindo:** neutro (~96%); val. -0.055.
- **CC:** high 19/25 — mouse preenche parte do que antes era `unknown`.
- **Frustração:** low em 100%.
- **Leitura:** tarefa objetiva, emocionalmente estável, com carga moderada-alta de verificação.

#### task_3 — Oferta “vale a pena” (~2,7 min)
- **Sentindo:** neutro estável (97%); val. -0.077; arousal 0.194.
- **CC:** high 25/32; fala intensa (25/32) — verbaliza o “porquê” da oferta.
- **Frustração:** 1 janela `medium` (hesitação de mouse); 4 cliques, 3 PBC.
- **Leitura:** decisão deliberada, cognitivamente ativa, sem frustração relevante.

#### task_4 — Comparar 3 celulares (~2,1 min)
- **Sentindo:** neutro (96%); arousal mais alto do respondente (0.225).
- **CC:** high 18/26; fala quase contínua (24/26) — comparação verbalizada.
- **Frustração:** low; poucos cliques (3) e 2 PBC.
- **Leitura:** esforço cognitivo alto na comparação; afetivamente neutro/ativado, sem irritação.

#### task_5 — Checkout (parar antes de pagar) (~1,0 min)
- **Sentindo:** **única tarefa claramente positiva** — 42% positive, val. **+0.195**, arousal 0.235.
- **CC:** ainda high em 7/12, com fala 11/12.
- **Frustração:** low; 4 cliques e 4 PBC em sessão curta.
- **Leitura:** possível alívio/conclusão ao chegar no checkout; engajado e positivamente valenciado.

---

### Marc

**Perfil geral:** 106 janelas · valência média **-0.122** (neutro 83%; **16% negative**; **sem positive**) · arousal ~0.167 · engajamento high 87% / medium 12% · **CC deixou de ser majoritariamente unknown**: agora high 48% + medium 21% (fallback de mouse) · frustração low 89%, medium 8%, high 1% · face ~0.99.

#### task_0 — Fones Bluetooth (~2,7 min)
- **O que estava sentindo:** neutro com 4 janelas negativas (val. -0.103); arousal baixo (0.116) — pouco “ligado” afetivamente.
- **Carga cognitiva:** **grande mudança vs relatório antigo.** Antes ~29/33 `unknown` (quase sem fala: 4/33). Agora **22 high + 7 medium** via mouse (23 contemplações, 11 cliques, 6 PBC).
- **Frustração:** 2 `medium` por hesitação de mouse (não mais OCR falso `high`).
- **Engajamento:** idle de mouse rebaixa algumas janelas para `medium`.
- **Leitura:** pouco fala em voz alta, mas o cursor mostra busca ativa e carga/hesitação; tom levemente negativo.

#### task_1 — Notebook gamer (~2,2 min)
- **Sentindo:** 100% neutro; val. -0.056.
- **CC:** moda **medium** (13) + high (11) — mouse domina (pouca fala 6/27).
- **Frustração/dificuldade:** **6 janelas `medium`** — maior concentração de hesitação do Marc (16 cliques, **13 PBC**). Compatível com filtros/listagens e indecisão de clique.
- **Leitura:** tarefa neutra afetivamente, mas com **dificuldade operacional** visível no mouse.

#### task_2 — Frete e prazo (~1,2 min)
- **Sentindo:** 100% neutro; val. -0.056.
- **CC:** 100% `unknown` — **sem fala e sem mouse**.
- **Confiança:** cai para `medium`.
- **Leitura:** interpretação limitada; só face/tela. Única tarefa sem MT.

#### task_3 — Oferta “vale a pena” (~1,0 min)
- **Sentindo:** neutro com 2 negativas (val. -0.125); arousal alto (0.232).
- **CC:** moda `low` (7) com 5 high — fala contínua (12/13) sem muitas pausas longas de voz.
- **Frustração:** low; 3 cliques / 3 PBC.
- **Leitura:** mais ativado e um pouco mais negativo que a média neutra; fala reduz `unknown` de CC.

#### task_4 — Comparar 3 celulares (~1,3 min)
- **Sentindo:** **tarefa mais negativa sustentada** — 56% negative, val. **-0.165**.
- **CC:** high 12/16 (fala 11/16 + mouse).
- **Frustração:** 1 `high` + 1 `medium` (hesitação + possível OCR residual com palavra `erro` isolada).
- **Leitura:** desconforto/esforço na comparação; evidência facial + CC alta; frustração pontual.

#### task_5 — Checkout (~9 s)
- **Sentindo:** 2 janelas, ambas **negative** (val. -0.227).
- **CC:** 1 high (mouse) / 1 unknown; sem fala.
- **Leitura:** amostra mínima — não generalizar; só snapshot negativo curto.

## 5. Observações e limitações

- **Mouse agora conta na análise** — principal ganho em Marc (CC deixa de ficar cega sem fala) e em engajamento/hesitação.
- **Sentimento continua dominado pela webcam** (ASR off; mouse deliberadamente fora da valência).
- **Falsos positivos de OCR foram mitigados** (word-boundary; sem `falha(s)` genérico). Os `high` antigos de frustração por garantia/lixo OCR **não reaparecem**.
- **Cobertura temporal do mouse ≠ duração do vídeo** (ex.: ragoyex/task_0 mouse ~95 s vs vídeo ~225 s).
- **Marc/task_2 e task_5:** amostras frágeis (sem MT / n=2).
- **Sem ground truth** NASA-TLX/SART neste relatório (podem existir em `answers`, mas não entram na fusão).
- Detalhes das regras: `metricas-regras-fusao.md` · literatura: `revisao-mouse-tracking.md`.

## 6. Síntese comparativa

| Dimensão | ragoyex | Marc |
|---|---|---|
| Tom afetivo | Neutro com leve viés negativo; **task_5 positiva** | Neutro com mais negatividade; **sem janelas positive** |
| Pior valência | task_0 (-0.084) | task_5 (-0.227, n=2) / task_4 (-0.165) |
| Melhor valência | task_5 (+0.195) | task_1 / task_2 (-0.056) |
| Carga cognitiva | Frequentemente **high** (fala + mouse) | Antes unknown; agora **high/medium** via mouse (exceto task_2) |
| Engajamento | high (~83%), medium por idle (~17%) | high (~87%), medium (~12%) |
| Frustração | Quase só `low`; 3× `medium` (hesitação real) | 9× `medium`, 1× `high`; task_1 com mais hesitação (13 PBC) |
| Mouse na avaliação | **Usado** (cobre 11 tarefas; stream parcial em algumas) | **Usado** (ausente só em task_2) |

## 7. Onde estão os dados

- Assets: `assets/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/{webcam,screen,audio,mouse_tracking}/`
- Relatórios (com mouse): `reports/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/` (inclui `mouse_features.jsonl`)
- Relatório anterior (sem mouse na fusão): `reports/old-TMpTRuAThCwcvb60fXyl/`
- Este MD: `reports/TMpTRuAThCwcvb60fXyl/relatorio-sentiment-reports.md`
- Firestore: `tests/TMpTRuAThCwcvb60fXyl` → `answers/J6Eyh5OYdzSWlKPLaFae`
