# Revisão literária — Mouse tracking para estados afetivos e cognitivos

Objetivo: fundamentar como incorporar os `.ndjson` de `browserTrackingURL` (RUXAILAB) na **Multimodal Sentiment**, de forma auditável e alinhada às evidências em HCI.

> Escopo: proxies heurísticos para engajamento, carga cognitiva e frustração/dificuldade. Não é diagnóstico clínico.

## 1. O que a literatura sustenta (e o que não)

| Domínio | Evidência | Força relativa | Implicação para a Multimodal Sentiment |
|---|---|---|---|
| **Carga cognitiva / workload** | Mais pausas (hesitação e contemplação), onset mais lento, mais submovimentos, maior curvatura/desvios de trajetória, velocidade menor e mais mudanças de direção sob carga alta | **Mais forte** (vários estudos controlados) | Usar mouse como **fonte primária alternativa** de CC quando áudio não tem fala |
| **Dificuldade / hesitação na tarefa** | Pausas antes do clique (>0,2 s), movimentos não diretos, inatividade prolongada, padrões de hesitação correlacionam com dificuldade subjetiva | **Moderada–forte** | Elevar risco de frustração/dificuldade com hesitação pré-clique e idle |
| **Engajamento / atividade** | Taxa de movimento, aceleração e idle diferenciam atividade vs ociosidade; correlações com engajamento auto-reportado existem, mas são contextuais | **Moderada** | Usar idle/activity como reforço (ou fallback) de engajamento |
| **Valência / sentimento** | Em laboratório há classificadores por velocidade/aceleração; em uso longitudinal naturalista a relação é **fraca/esporádica** (TAFFC 2024) | **Fraca fora de tarefa padronizada** | **Não** derivar sentimento só do mouse; manter valência em webcam/áudio |
| **Frustração “pura”** | Correlação com variância do intervalo entre movimentos / aceleração em jogos e GBL; efeito não universal | **Moderada e contextual** | Tratar como risco de dificuldade/frustração, não como emoção isolada |

## 2. Trabalhos de referência

### 2.1 Carga cognitiva

1. **Thorpe et al. (2022)** — *Mouse Movement Trajectories as an Indicator of Cognitive Workload* (IJHCI).  
   Sob maior workload: onset mais lento e **mais submovimentos**; trajetórias batem com DRT (detection response task).  
   → Métricas: latência de início de movimento, picos/submovimentos, curvatura.

2. **Rheem, Verma & Becker (2018)** — *Use of Mouse-tracking Method to Measure Cognitive Load* (HFES).  
   Dual-task: RT mais lento sob carga cognitiva; desvio de trajetória comporta-se diferente de dificuldade motora (tamanho do alvo).  
   → Separar **carga cognitiva** de **dificuldade motora**.

3. **Grimes & Valacich / “Mind Over Mouse” (ICIS 2015)** — *The Effect of Cognitive Load on Mouse Movement Behavior*.  
   Sob carga alta: mais tempo, maior distância percorrida, **mais lento**, **mais mudanças de direção**. Cliques pouco discriminativos no setup deles.  
   → Priorizar velocidade, path length e direction changes; **não** superestimar click count.

4. **Arshad (tese UNSW)** — *Real-time cognitive workload measures… mouse activity*.  
   Distingue **hesitation pauses** (~0,1–1 s) e **contemplation pauses** (~1–5 s); frequência de pausas sobe com carga. Hesitação sozinha é fraca; ganha força com forma da trajetória.  
   → Contar os dois tipos de pausa por janela.

5. **CEP (2013)** — *Analysing mouse activity for cognitive load detection* (OzCHI).  
   Foco em pause/break como indicador de carga.  
   → `pause_ratio` / idle como feature de primeira linha.

### 2.2 Hesitação, dificuldade e usabilidade

6. **Arroyo / ClickTale-style attributes; Arroyo et al. em Simple Mouse Attribute Analysis (HCI 2019, Leuphana)**  
   Padrões: movimentos diretos vs não-diretos, pausas antes do clique, hovers, pausas longas (>4 s), velocidade. Movimentos não-diretos e pausas correlacionam com pior usabilidade percebida; movimentos longos e diretos com melhor.  
   → `pauses_before_click`, `direction_changes`, `path_length`.

7. **Christodoulakis et al. — CogniMouse** (*On Detecting Users’ Task Completion Difficulty…*)  
   Modelos de hesitação a partir de streams de mouse ligam a dificuldade de conclusão de tarefa (estudo piloto com adultos 56+).  
   → Hesitação como sinal de **dificuldade**, próximo de frustração operacional em UX.

### 2.3 Afeto / engajamento / frustração

8. **Kaklauskas / GBL mouse tracking (IHU repository)**  
   Variância do intervalo entre movimentos ↔ frustração; aceleração média ↔ engajamento (correlações significativas no estudo de quiz/GBL).  
   → Usar `inter_move_interval_std` e activity/accel com cautela e notas auditáveis.

9. **“Empowering Affect-Aware Systems by Monitoring Mouse Speed and Acceleration” (IEEE ISC 2022)**  
   Speed + acceleration classificam frustração/confusão em jogos (~81–85% em setups específicos).  
   → Útil como evidência complementar, não como ground truth.

10. **“Show me How You Use Your Mouse…” (IEEE TAFFC 2024)** — estudo longitudinal (14 dias, N=179).  
    Relação mouse↔valência/arousal no uso cotidiano é **fraca**; arousal um pouco mais promissora que valência; tarefa padronizada > uso contextless.  
    → **Não** sobrescrever sentimento facial com mouse em testes de usabilidade abertos (Mercado Livre etc.).

11. **Review: Emotion Recognition from Keystroke, Mouse, and Touchscreen Dynamics (IEEE Access 2021)**  
    Mouse features úteis em combinação; dependem fortemente de contexto e features escolhidas.  
    → Manter fusão multimodal por regras, com mouse como 4ª modalidade.

## 3. Métricas adotáveis com os dados RUXAILAB

Formato local (`.ndjson`): `meta` (viewport, `sessionStartedAt`), `input` (`move`/`down`/`up`/`wheel`), `browser` (`mousemove`/`click`/`submit` + `target`).

| Feature (por janela de fusão) | Como calcular | Sinal sugerido | Base literária |
|---|---|---|---|
| `move_count`, `click_count`, `wheel_count` | Contagem de eventos | Atividade / engajamento | Arroyo; GBL |
| `path_length_px` | Soma das distâncias entre moves consecutivos | CC / esforço motor | ICIS 2015 |
| `mean_speed_px_s` | path_length / tempo ativo | CC ↓ velocidade | ICIS 2015; speed/accel papers |
| `direction_changes` | Mudanças angulares acima de limiar | CC / hesitação | ICIS 2015; Thorpe |
| `pause_ratio` | Fração da janela em gaps > limiar de idle | CC / idle | OzCHI; UNSW |
| `hesitation_pauses` | Gaps ∈ [0,1 s, 1 s] | Hesitação | UNSW |
| `contemplation_pauses` | Gaps ∈ (1 s, 5 s] | CC | UNSW |
| `pauses_before_click` | Gap pré-`down`/`click` > 0,2 s | Dificuldade / frustração | Arroyo / ClickTale |
| `idle_ratio` | Tempo sem eventos / duração da janela | Engajamento ↓ | CogniMouse |
| `activity_rate_hz` | Eventos / duração | Engajamento | GBL |

**Não implementar agora (faltam dados ou são frágeis no nosso caso):** onset latency a alvo conhecido (sem ground-truth de alvo), AUC de curvatura a alvo ideal, classificador ML de valência.

## 4. Como incorporar na Multimodal Sentiment (desenho)

1. **Novo módulo** `mouse.py`: lê `.ndjson`, normaliza tempo relativo a `sessionStartedAt`, agrega por janelas de `window_seconds` (mesmo da fusão).
2. **CLI** `--mouse-tracking PATH`.
3. **Fusão** (`fusion.py`):
   - Conta mouse como 4ª modalidade em `evidence` / confiança.
   - **Engajamento:** se webcam ausente ou idle mouse extremo, ajustar; idle alto → `low`/`medium`.
   - **Carga cognitiva:** se áudio não avaliar (sem fala), usar contemplação/pause_ratio/direction_changes+baixa velocidade.
   - **Frustração/dificuldade:** hesitação pré-clique e muita mudança de direção elevam risco **sem** depender só de OCR de “erro/falha”.
   - **Sentimento:** mouse **não** altera `sentiment_score` (literatura fraca em campo aberto).
4. **Saídas:** `mouse_features.jsonl` + bloco `mouse` em cada janela de `fused_timeline.jsonl`.
5. **Limiares:** nominais e auditáveis (como o resto da Multimodal Sentiment), documentados em `metricas-regras-fusao.md`; calibráveis depois com NASA-TLX/SART do próprio teste.

## 5. Riscos e cuidados

- **Confundir dificuldade da UI com estado interno** (Rheem: carga cognitiva ≠ dificuldade motora).
- **Falsos positivos de OCR** já observados (“falhas e defeitos”, substring `erro`) — mouse ajuda a **corroborar** ou a não depender só do texto.
- Sincronização temporal: timestamps do NDJSON são absolutos; o zero é `sessionStartedAt` e deve alinhar com o início do vídeo da tarefa.
- Sem mouse (`Marc/task_2`): sinais caem para o comportamento anterior (webcam+áudio+screen).
- Proxies continuam heurísticos; validação futura contra questionários do `answers`.

## 6. Decisão de implementação (desta revisão)

Implementar na Multimodal Sentiment as features da tabela da §3 e as regras da §4, mantendo sentimento centrado em webcam/áudio e usando mouse sobretudo para **carga cognitiva (fallback)**, **engajamento (idle/atividade)** e **risco de frustração/dificuldade (hesitação)**.

## Referências (links)

- Thorpe et al., IJHCI 2022: https://www.tandfonline.com/doi/full/10.1080/10447318.2021.2002054  
- Rheem et al., HFES 2018: https://journals.sagepub.com/doi/10.1177/1541931218621449  
- Mind Over Mouse, ICIS 2015: https://aisel.aisnet.org/cgi/viewcontent.cgi?article=1446&context=icis2015  
- CogniMouse (dificuldade/hesitação): https://cui.unige.ch/~christod/publications/CogniMouse%20-%20On%20Detecting%20Users%20Task%20Completion.pdf  
- Simple Mouse Attribute Analysis (HCI 2019): https://ml3.leuphana.de/team/content/HCI2019.pdf  
- TAFFC 2024 (limite afetivo longitudinal): https://doi.org/10.1109/taffc.2024.3357733  
- Review keystroke/mouse/touch (Access 2021): https://doi.org/10.1109/access.2021.3132233  
- Speed/acceleration → frustração/confusão (ISC 2022): https://doi.org/10.1109/isc255366.2022.9921873  
