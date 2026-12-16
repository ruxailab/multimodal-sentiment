# Relatório — Sentiment Reports (`TMpTRuAThCwcvb60fXyl`)

Projeto Firebase: `ruxailab-develop` · Pipeline: **Multimodal Sentiment** (webcam + áudio + screen share) · Janela de fusão: 5 s

> **Aviso:** sentimento, valência, arousal, engajamento, carga cognitiva e risco de frustração são **proxies heurísticos auditáveis**, não diagnóstico clínico nem medição direta de estado interno.

## 1. Escopo e metodologia

- **Teste:** Sentiment Reports (6 tarefas, tipo `USER_UNMODERATED`). Criado por `julio.cs.bonow@gmail.com`.
- **Respondentes:** `ragoyex` e `Marc`.
- **Modalidades processadas:** webcam (MediaPipe Face Landmarker, 2 FPS), áudio (prosódia via pYIN + RMS; **ASR desativado**), screen share (0,5 FPS + OCR `por+eng`).
- **Artefatos por tarefa:** `webcam_features.jsonl`, `audio_features.jsonl`, `screen_features.jsonl`, `fused_timeline.jsonl`, `report.json`.
- **Estrutura:** `reports/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/` espelha `assets/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/`.
- **Regras dos sinais:** sentimento = média das valências proxy (webcam e áudio); `positivo ≥ 0,15`, `negativo ≤ -0,15`, senão neutro. Engajamento = presença facial/desvio de olhar. Carga cognitiva = pausas/fala (só avaliável com fala detectada). Frustração = termos de erro no OCR ou sobrancelha contraída. Confiança cresce com nº de modalidades disponíveis.

### Enunciados das tarefas (via OCR)

| Tarefa | Objetivo (resumo) |
|---|---|
| task_0 | Encontrar fones Bluetooth no Mercado Livre (até ~R$ 200, frete grátis) |
| task_1 | Encontrar notebook gamer com filtros (ex.: 16 GB RAM) |
| task_2 | Verificar frete e prazo de um produto / carrinho |
| task_3 | Encontrar uma oferta “vale a pena” (desconto, avaliações) |
| task_4 | Comparar 3 celulares e escolher 1 |
| task_5 | Ir até o checkout e parar antes de pagar |

## 2. Mouse tracking — foi usado na avaliação?

**Não. O mouse tracking NÃO foi utilizado para calcular nenhum dos sinais.**

- Os arquivos `.ndjson` de `browserTrackingURL` foram baixados e estão em `assets/.../mouse_tracking/`, e são **referenciados** no campo `mouse_tracking` de cada `report.json`.
- A Multimodal Sentiment processa apenas webcam, áudio e screen share (vídeo). O módulo de fusão não lê eventos de mouse/clique; o OCR e `scene_changes` vêm do vídeo da tela.
- Consequência: qualquer conclusão sobre engajamento/carga cognitiva/frustração **não incorpora** movimentos, cliques ou velocidade do cursor. Isso é uma limitação importante — o mouse tracking poderia contribuir (hesitação, cliques repetidos) e está disponível para **11 das 12** tarefas.
- Exceção: `Marc/task_2` não possui arquivo de mouse tracking (ausência do `browserTrackingURL` no Firestore).
- Observação: os `report.json` também registram *“Screen share é processado como vídeo; não há eventos de clique.”*

## 3. Resultado agregado por tarefa

Legenda: **Sent.** = distribuição do rótulo de sentimento por janela; **Val.** = média da valência proxy; **Eng./CC/Frust.** = moda (rótulo mais frequente); **Arous.** = média do arousal proxy; **MT** = mouse tracking disponível (não usado na fusão).

### Respondente: ragoyex

| Tarefa | Duração | Janelas | Sent. (janelas) | Val. | Arous. | Eng. | CC | Frust. (moda) | Frust. high | Confiança | Face | Fala | Mud. tela | MT |
|---|---:|---:|---|---:|---:|---|---|---|---:|---|---:|---:|---:|:---:|
| task_0 | 225 s | 46 | pos=1 (2%) neu=39 (85%) neg=5 (11%) unk=1 | -0.084 | 0.177 | high | high | low | 8 | medium-high | 1.00 | 36/46 | 35 | ✅ |
| task_1 | 186 s | 38 | neu=35 (92%) neg=3 (8%) | -0.082 | 0.173 | high | high | low | 4 | medium-high | 1.00 | 28/38 | 44 | ✅ |
| task_2 | 125 s | 25 | neu=24 (96%) neg=1 (4%) | -0.055 | 0.164 | high | high | low | 0 | medium-high | 1.00 | 16/25 | 19 | ✅ |
| task_3 | 160 s | 32 | neu=31 (97%) neg=1 (3%) | -0.077 | 0.194 | high | high | low | 0 | medium-high | 1.00 | 25/32 | 35 | ✅ |
| task_4 | 127 s | 26 | neu=25 (96%) neg=1 (4%) | -0.067 | 0.225 | high | high | low | 0 | medium-high | 1.00 | 24/26 | 28 | ✅ |
| task_5 | 59 s | 12 | pos=5 (42%) neu=7 (58%) | 0.195 | 0.235 | high | high | low | 0 | medium-high | 0.99 | 11/12 | 15 | ✅ |

### Respondente: Marc

| Tarefa | Duração | Janelas | Sent. (janelas) | Val. | Arous. | Eng. | CC | Frust. (moda) | Frust. high | Confiança | Face | Fala | Mud. tela | MT |
|---|---:|---:|---|---:|---:|---|---|---|---:|---|---:|---:|---:|:---:|
| task_0 | 160 s | 33 | neu=28 (85%) neg=4 (12%) unk=1 | -0.103 | 0.116 | high | unknown | low | 2 | medium-high | 1.00 | 4/33 | 28 | ✅ |
| task_1 | 133 s | 27 | neu=27 (100%) | -0.056 | 0.158 | high | unknown | low | 0 | medium-high | 0.99 | 6/27 | 37 | ✅ |
| task_2 | 72 s | 15 | neu=15 (100%) | -0.056 | 0.147 | high | unknown | low | 0 | medium | 0.99 | 0/15 | 13 | ❌ |
| task_3 | 62 s | 13 | neu=11 (85%) neg=2 (15%) | -0.125 | 0.232 | high | low | low | 0 | medium-high | 0.99 | 12/13 | 15 | ✅ |
| task_4 | 79 s | 16 | neu=7 (44%) neg=9 (56%) | -0.165 | 0.175 | high | high | low | 1 | medium-high | 0.99 | 11/16 | 21 | ✅ |
| task_5 | 9 s | 2 | neg=2 (100%) | -0.227 | 0.175 | high | unknown | low | 0 | medium-high | 0.95 | 0/2 | 4 | ✅ |

## 4. Leitura por tarefa — o que os sinais sugerem

### ragoyex

**Perfil geral:** 179 janelas · valência média **-0.057** (dominante `neutral`, 90%) · arousal 0.188 · engajamento quase sempre `high` · carga cognitiva frequentemente `high` quando há fala · presença facial ~1.00.

#### task_0 — Fones Bluetooth (~3,8 min)
- Sentimento predominantemente **neutro**, com 5 janelas negativas e 1 positiva (val. -0.084).
- Carga cognitiva **alta** na maior parte das janelas com fala (30 high / 5 low) — compatível com busca e comparação verbalizada.
- 8 janelas com `frustration_risk=high`: **falsos positivos de OCR** (ver §5) — texto de garantia (“falhas e defeitos”) e substrings tipo `perro…` / lixo OCR contendo `erro`. Sobrancelha baixa (brow ≈ 0,13–0,17 ≪ limiar 0,45).
- Engajamento alto; muita mudança de tela (35) → navegação ativa.

#### task_1 — Notebook gamer (~3,1 min)
- Quase todo **neutro** (92%); val. -0.082.
- CC alta em 18/38 janelas; fala em 28/38.
- 4 janelas `frustration_risk=high` novamente por OCR (substring `erro` em texto ruidoso de produto/frete), brow ≈ 0,04–0,09.
- Mais mudanças de tela (44) — filtros e listagens.

#### task_2 — Frete e prazo (~2,1 min)
- Quase 100% neutro; pouca negatividade (1 janela).
- Sem janelas de frustração alta.
- CC mista (11 high / 5 low / 9 unknown); fala em 16/25.

#### task_3 — Oferta “vale a pena” (~2,7 min)
- Neutro estável (97%); val. -0.077; arousal um pouco mais alto (0.194).
- CC alta em 19/32; fala intensa (25/32) — verbalização do “porquê” da oferta.
- Sem frustração alta.

#### task_4 — Comparar 3 celulares (~2,1 min)
- Neutro (96%); arousal mais elevado do respondente (0.225).
- CC alta (17/26) com quase fala contínua (24/26) — comparação exigindo esforço verbal.
- Sem frustração alta.

#### task_5 — Checkout (parar antes de pagar) (~1,0 min)
- **Única tarefa claramente positiva** do ragoyex: 42% positive, val. **+0.195**, arousal 0.235.
- Interpretação: possível alívio/conclusão ao chegar no checkout; sessão curta e engajada (fala 11/12).
- Sem frustração alta.

---

### Marc

**Perfil geral:** 106 janelas · valência média **-0.099** (dominante `neutral`, 83%; **16% negative**, sem janelas positive) · arousal 0.156 · engajamento `high` · **carga cognitiva frequentemente `unknown`** (pouca fala) · presença facial ~0.99.

#### task_0 — Fones Bluetooth (~2,7 min)
- Neutro com 4 janelas negativas (val. -0.103); arousal baixo (0.116).
- Quase sem fala (4/33) → CC quase toda `unknown`.
- 2 janelas `frustration_risk=high` por OCR (substring `erro` em ruído / nomes de produto); brow baixo.
- MT disponível, mas **não usado**.

#### task_1 — Notebook gamer (~2,2 min)
- 100% neutro; val. -0.056.
- Pouca fala (6/27); CC majoritariamente unknown, com 6 high.
- Sem frustração alta; muitas mudanças de tela (37).

#### task_2 — Frete e prazo (~1,2 min)
- 100% neutro; **sem fala** (0/15) → CC 100% unknown; confiança cai para `medium`.
- **Sem mouse tracking** (único caso).
- Interpretação limitada: sessão curta, silenciosa, com sinais faciais estáveis.

#### task_3 — Oferta “vale a pena” (~1,0 min)
- Neutro com 2 negativas (val. -0.125); arousal mais alto (0.232).
- Quase toda com fala (12/13); CC moda `low` (7 low / 5 high) — fala contínua sem muitas pausas longas.
- Sem frustração alta.

#### task_4 — Comparar 3 celulares (~1,3 min)
- **Tarefa mais negativa sustentada** do Marc: 56% negative, val. **-0.165**.
- CC alta (10/16) com fala em 11/16 — esforço de comparação.
- 1 janela `frustration_risk=high` com OCR ilegível contendo `erro` (ruído visual); brow ≈ 0,10.
- Leitura cautelosa: facial aponta desconforto/esforço; o “high” de frustração isolado **não** deve ser tomado como evidência forte.

#### task_5 — Checkout (~9 s)
- Apenas 2 janelas, ambas **negative** (val. -0.227); sem fala; CC unknown.
- Sessão extremamente curta — estatística frágil; não generalizar.

## 5. Observações e limitações

- **Carga cognitiva frequentemente `unknown`:** sem fala detectada, as regras não atribuem CC. Marc fala pouco → CC pouco informativa nele; ragoyex verbaliza mais → CC mais útil.

- **Sentimento é dominado pela webcam:** com ASR desativado, a valência do áudio é `null` na maioria das janelas; o score costuma ser só a proxy facial.

- **Frustração `high` é sinal frágil (falsos positivos de OCR):** as 15 janelas high (12 ragoyex + 3 Marc) **não** vieram de sobrancelha contraída (brow ≈ 0,03–0,21 ≪ limiar 0,45). Vieram de matches de texto:
  - **“falhas e defeitos”** em ofertas de garantia estendida (Mercado Livre / Amazon) — palavra `falha` no catálogo, não erro de UX.
  - Substring **`erro`** dentro de lixo de OCR (`perro…`, `openbrowser…`, caracteres ilegíveis).
  - Conclusão: **não interpretar essas janelas como frustração real do usuário.**

- **Marc/task_2 e task_5:** pouquíssimas amostras / sem fala / (task_2) sem MT — interpretação estatística limitada.

- **Sem ground truth:** NASA-TLX/SART e afins podem existir no documento `answers`, mas **não entram** na Multimodal Sentiment neste relatório.

- **Mouse tracking disponível mas não explorado:** 11 arquivos `.ndjson` poderiam alimentar extensão futura (movimento, cliques, hesitação) para enriquecer engajamento/CC.

## 6. Síntese comparativa

| Dimensão | ragoyex | Marc |
|---|---|---|
| Tom afetivo | Neutro com leve viés negativo; task_5 positiva | Neutro com mais negatividade; sem janelas positive |
| Pior valência | task_0 (-0.084) | task_5 (-0.227, n=2) / task_4 (-0.165) |
| Melhor valência | task_5 (+0.195) | task_1/task_2 (-0.056) |
| Carga cognitiva | Frequentemente high (fala) | Frequentemente unknown (pouca fala) |
| Engajamento | high (~99%) | high (~99%) |
| Frustração “high” | 12 janelas — **falsos positivos OCR** | 3 janelas — **falsos positivos OCR** |
| Mouse tracking na avaliação | Não usado (arquivos presentes) | Não usado (ausente só em task_2) |

## 7. Onde estão os dados

- Assets: `assets/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/{webcam,screen,audio,mouse_tracking}/`
- Relatórios: `reports/TMpTRuAThCwcvb60fXyl/<respondente>/task_N/` (5 arquivos por tarefa, 60 no total)
- Este MD: `relatorio-sentiment-reports.md`
- Firestore: `tests/TMpTRuAThCwcvb60fXyl` → `answers/J6Eyh5OYdzSWlKPLaFae`
