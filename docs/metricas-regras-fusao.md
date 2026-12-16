# Métricas, cortes e regras da Multimodal Sentiment

Este documento descreve as métricas, os limiares de corte, o cálculo das proxies e as regras de fusão usadas na implementação em `implementacao_arquitetura_b/`.

> **Aviso**: os sinais gerados são proxies heurísticas e auditáveis. Não são diagnóstico clínico, psicológico ou de verdade.

## 1. Visão geral do pipeline

Fluxo (Multimodal Sentiment):

1. **Webcam** (`src/arquitetura_b/webcam.py`): MediaPipe Face Landmarker extrai landmarks/blendshapes/pose e calcula proxies faciais.
2. **Áudio** (`src/arquitetura_b/audio.py`): prosódia com `librosa` e, opcionalmente, ASR com `faster-whisper`.
3. **Screen share** (`src/arquitetura_b/screen.py`): amostragem de frames de vídeo, detecção de mudança de cena e OCR opcional (`pytesseract`).
4. **Mouse tracking** (`src/arquitetura_b/mouse.py`): lê `.ndjson` (RUXAILAB `browserTrackingURL`) e agrega cinemática/pausas por janela.
5. **Sincronização** (`src/arquitetura_b/sync.py`): alinha amostras em janelas temporais.
6. **Fusão por regras** (`src/arquitetura_b/fusion.py`): agrega métricas por janela e aplica regras explícitas.
7. **Saída** (`src/arquitetura_b/pipeline.py`): grava `*_features.jsonl` e `fused_timeline.jsonl`, além de `report.json`.

Fundamento literário do mouse: ver `revisao-mouse-tracking.md`.

## 2. Configuração padrão (cortes/configurações)

Definida em `src/arquitetura_b/config.py`.

| Módulo | Parâmetro | Padrão | Efeito |
|---|---|---:|---|
| Webcam | `sample_fps` | 2.0 | Amostragem da webcam (frames/segundo) |
| Webcam | `min_detection_confidence` | 0.5 | Confiança mínima de detecção facial |
| Webcam | `min_presence_confidence` | 0.5 | Confiança mínima de presença facial |
| Webcam | `min_tracking_confidence` | 0.5 | Confiança mínima de rastreamento |
| Áudio | `asr_model` | `tiny` | Modelo faster-whisper |
| Áudio | `asr_language` | `pt` | Idioma do ASR (`None`/`auto` para detectar) |
| Áudio | `chunk_seconds` | 10.0 | Configuração de chunk (ASR) |
| Áudio | `sample_rate` | 16000 | Taxa de amostragem do áudio |
| Áudio | `prosody_frame_seconds` | 3.0 | Tamanho da janela de prosódia |
| Áudio | `prosody_hop_seconds` | 1.5 | Passo entre janelas de prosódia |
| Áudio | `enable_asr` | `True` | Habilita transcrição |
| Áudio | `enable_prosody` | `True` | Habilita prosódia |
| Screen | `sample_fps` | 0.5 | Amostragem do screen share |
| Screen | `enable_ocr` | `True` | Habilita OCR |
| Screen | `ocr_lang` | `por+eng` | Idiomas do Tesseract |
| Screen | `change_threshold` | 12.0 | Corte para marcar mudança de cena |
| Mouse | `idle_gap_seconds` | 0.5 | Gap mínimo contado como pausa/idle |
| Mouse | `hesitation_pause_*` | 0.1–1.0 s | Pausas de hesitação (UNSW) |
| Mouse | `contemplation_pause_*` | 1.0–5.0 s | Pausas de contemplação (UNSW) |
| Mouse | `pause_before_click_seconds` | 0.2 | Hesitação pré-clique (Arroyo) |
| Mouse | `direction_change_degrees` | 45 | Ângulo mínimo para mudança de direção |
| Fusão | `window_seconds` | 5.0 | Tamanho da janela de fusão |

## 3. Métricas por modalidade

### 3.1 Webcam (`webcam.py`)

Amostragem por tempo real do vídeo (`CAP_PROP_POS_MSEC`, com fallback) a cada `1/sample_fps`.

Métricas/proxies extraídas por amostra:

- `face_detected`: face detectada ou não.
- `gaze_x`, `gaze_y`: proxy de olhar, calculado pela posição média das íris (landmarks 468 e 473) normalizada em relação ao centro (`-0.5`).
- `head_yaw`, `head_pitch`, `head_roll`: estimados a partir da matriz de transformação facial 4x4.
- `blink`: média de `eyeBlinkLeft` e `eyeBlinkRight` (blendshapes).
- `mouth_open`: `jawOpen`.
- `brow_down`: média de `browDownLeft` e `browDownRight`.
- `smile`: média de `mouthSmileLeft` e `mouthSmileRight`.
- `cheek_squint`: média de `cheekSquintLeft` e `cheekSquintRight` (proxy de AU6).

Proxies derivadas:

- **Valência facial proxy** (`valence_proxy`):
  - se `smile`, `brow_down` ou `cheek_squint` existir: `valence_proxy = smile + 0.5 * cheek_squint - brow_down`
  - caso contrário: `None`
  - interpretação: combina AU12 (smile), AU6 (cheek_squint) e AU4 (brow_down); continua sendo proxy heurístico, não medida validada de sentimento.
- **Arousal facial proxy** (`arousal_proxy`):
  - se `mouth_open` ou `blink` existir: `arousal_proxy = mouth_open + 0.5 * blink`
  - caso contrário: `None`

### 3.2 Áudio (`audio.py`)

#### Prosódia
Para cada janela de prosódia (`prosody_frame_seconds`, passo `prosody_hop_seconds`):

- `rms`: média da energia RMS (`librosa.feature.rms`).
- `zcr`: média da taxa de cruzamento por zero.
- `pitch_mean`, `pitch_std`: média e desvio padrão do F0 estimado por `librosa.yin` (`fmin=50`, `fmax=400`), ignorando valores inválidos/<=0.
- `pause_ratio`: fração de frames RMS abaixo do limiar de pausa.

**Corte de pausa**:
- `threshold = 0.2 * percentile(rms, 75)`
- `pause_ratio = mean(rms < threshold)`

**Arousal de áudio proxy**:
- se houver `rms` ou `pitch_std`: `arousal_proxy = min(1.0, 5.0 * rms + 0.5 * (pitch_std / 100.0))`
- caso contrário: `None`

#### ASR (opcional)
Quando habilitado, usa `faster-whisper` com `vad_filter=True`.

- `text`: texto transcrito do segmento.
- `confidence`: `avg_logprob` do segmento (não é probabilidade calibrada).
- `speaking_rate_wps`: `n_palavras / duração_segmento` (palavras por segundo), ou `0.0` se vazio.

#### Merge ASR + prosódia
- Cada segmento ASR é combinado com a janela de prosódia de maior sobreposição temporal.
- Janelas de prosódia sem fala/ASR coberta também são mantidas, para sinal contínuo.
- No estado atual, `valence_proxy` de áudio não é calculada no prosódico; pode ficar `None`.

### 3.3 Screen share (`screen.py`)

Amostragem por tempo real do vídeo a cada `1/sample_fps`. Não captura cliques/teclado.

- `change_score`: média da diferença absoluta entre frames em escala de cinza redimensionados para `320x180`.
- `scene_changed`: `change_score >= change_threshold` (padrão `12.0`).

OCR (opcional):
- Executado no primeiro frame, quando há mudança de cena, ou quando não há features anteriores; caso contrário, reutiliza o último OCR (`raw.ocr="reused"`).
- Pré-processamento: grayscale, upscale 1.5x, Gaussian blur 3x3, Otsu threshold.
- `ocr_confidence`: média das confianças do Tesseract (>=0) dividida por 100.
- `ocr_text`: texto concatenado.

### 3.4 Mouse tracking (`mouse.py`)

Entrada: `.ndjson` com `meta.sessionStartedAt`, eventos `input` (`move`/`down`/`up`/`wheel`) e `browser` (`mousemove`/`click`).

- Tempo relativo: `(ts - sessionStartedAt) / 1000`.
- Preferência cinemática: `input.move` (ignora `browser.mousemove` duplicado quando houver input).
- Cliques: preferência `browser.click`.
- Agregação por janela de fusão (não estende além do último evento — evita idle artificial após o fim do stream).

Métricas por janela:

- Contagens: `move_count`, `click_count`, `wheel_count`, `event_count`
- `path_length_px`, `mean_speed_px_s`, `mean_accel_px_s2`
- `direction_changes` (ângulo ≥ `direction_change_degrees`)
- `pause_ratio` / `idle_ratio` (gaps ≥ `idle_gap_seconds`)
- `hesitation_pauses`, `contemplation_pauses`
- `pauses_before_click` (gap ≥ 0,2 s antes do clique)
- `activity_rate_hz`, `inter_move_interval_std`

## 4. Sincronização e janelas (`sync.py`)

- `build_windows(duration, window_seconds)` cria janelas `[start, end)`, exceto a última, que inclui `end`.
- `assign_to_windows` atribui cada item à primeira janela compatível pelo timestamp.
- Timestamp usado: `timestamp`, ou `start`, ou `window_start`.
- `mean(values)` ignora `None`.

## 5. Agregação por janela (`fusion.py`)

Para cada janela, a fusão calcula resumos por modalidade.

### Webcam
- `face_presence_rate`: média de `1.0/0.0` para `face_detected`.
- Médias: `gaze_x_mean`, `gaze_y_mean`, `head_yaw_mean`, `head_pitch_mean`, `blink_mean`, `smile_mean`, `brow_down_mean`, `cheek_squint_mean`, `valence_proxy_mean`, `arousal_proxy_mean`.

### Áudio
- `segments`: quantidade de segmentos na janela.
- `text`: concatenação dos textos.
- Médias: `rms_mean`, `pitch_mean`, `pitch_std_mean`, `speaking_rate_wps_mean`, `pause_ratio_mean`, `valence_proxy_mean`, `arousal_proxy_mean`.

### Screen
- `samples`: quantidade de amostras.
- `scene_changes`: contagem de `scene_changed=True`.
- `change_score_mean`: média de `change_score`.
- `ocr_text`: textos deduplicados consecutivamente, unidos por ` | `, limitados a 1000 caracteres.

### Mouse
- Contagens somadas na janela; médias de velocidade/idle/pause/activity.
- `available=True` somente se houver features de mouse atribuídas à janela (stream cobre aquele intervalo).

## 6. Regras de fusão e cortes

As regras são aplicadas em `_rule_based_signals` (`fusion.py`). Os sinais são heurísticos e auditáveis.

### 6.1 Sentimento / valência agregada

Entradas: `valence_proxy_mean` da webcam e do áudio (valores não nulos).

- `sentiment_score = mean(valences)`
- Cortes de rótulo (`_sentiment_label`):
  - `>= 0.15` → `positive`
  - `<= -0.15` → `negative`
  - entre -0.15 e 0.15 → `neutral`
  - sem valências → `unknown`

Nota: `sentiment_score` pode ficar `None` quando não há valência disponível.

### 6.2 Engajamento (apenas se webcam disponível)

- `face_presence_rate < 0.4` → `engagement=low`  
  Nota: "Baixa presença facial na janela."
- senão, `abs(gaze_x_mean) > 0.25` → `engagement=medium`  
  Nota: "Desvio de olhar elevado; possível atenção fora da tela/tarefa."
- senão → `engagement=high`

Se webcam indisponível: `engagement=unknown`.

### 6.3 Carga cognitiva (apenas se áudio disponível)

- `pause_ratio_mean > 0.55` → `cognitive_load=high`  
  Nota: "Pausas longas na fala; pode indicar carga cognitiva ou hesitação."
- senão, `speaking_rate_wps_mean > 3.2` → `cognitive_load=medium`  
  Nota: "Fala rápida; pode indicar ativação/carga moderada."
- senão → `cognitive_load=low`

Se áudio indisponível: `cognitive_load=unknown`.

### 6.4 Risco de frustração (screen + mouse)

Screen:

- `scene_changes >= 2` → nota de contexto dinâmico (não altera o nível sozinho).
- OCR com word-boundary: `\b(erro|error|inválido|invalido|invalid|denied)\b` → `high`.
  - **Não** usa mais substring solta nem `falha(s)` (evita “falhas e defeitos” de garantia).
- Senão, `brow_down_mean > 0.45` e sorriso baixo → `medium`.
- Senão → `low`.

Mouse (dificuldade/hesitação):

- `pauses_before_click >= 2` **ou** (`>= 1` e `direction_changes >= 5`) → eleva `low/unknown` → `medium` (ou `medium` → `high` se já medium sem OCR).

### 6.5 Mouse → engajamento e carga cognitiva

Engajamento:

- Se idle mouse ≥ 0,75 e sem moves/clicks: rebaixa `high`→`medium`, ou define `low` se engajamento ainda `unknown`.
- Se webcam ausente: `activity_rate_hz` ≥ 2 → `high`; ≥ 0,4 → `medium`; senão `low`.

Carga cognitiva (apenas se ainda `unknown` após áudio):

- `contemplation_pauses >= 2` ou `pause_ratio >= 0.55` → `high`
- `direction_changes >= 4` e velocidade baixa/ausente → `medium`
- hesitação/contemplação leve → `medium`
- mouse ativo sem pausa forte → `low`

Sentimento/`sentiment_score`: **mouse não altera** (literatura afetiva fraca em campo aberto).

### 6.6 Confiança

A confiança representa **cobertura multimodal** da janela:

- `evidence = número de modalidades disponíveis` entre webcam, áudio, screen e mouse.
- `1` → `low`
- `2` → `medium`
- `3` → `medium-high`
- `4` → `high`

### 6.7 Arousal agregado

- `arousal_proxy_mean = mean([webcam.arousal_proxy_mean, audio.arousal_proxy_mean])` (ignorando `None`).
- `blink_mean` e `cheek_squint_mean` são expostos no sinal quando disponíveis.

### 6.8 Nota padrão

Se nenhuma regra gerar nota: `"Sem sinais fortes detectados pelas regras atuais."`

## 7. Saídas e rastreabilidade

Gerados por `pipeline.py` no diretório de saída:

- `webcam_features.jsonl`
- `audio_features.jsonl`
- `screen_features.jsonl`
- `mouse_features.jsonl`
- `fused_timeline.jsonl`
- `report.json`

Cada registro tem timestamp/janela. A `fused_timeline` inclui resumo por modalidade (incl. `mouse`), sinais e notas explicando as evidências das regras.

## 8. Limitações importantes

- Proxies não são diagnóstico clínico/psicológico.
- Sem ASR, o sentimento depende das proxies disponíveis (atualmente a valência facial da webcam; áudio prosódico não calcula valência).
- OCR pode falhar por qualidade/compressão/fonte; termos agora exigem word-boundary.
- Mouse tracking não altera sentimento/valência; cobre só o intervalo do `.ndjson` (pode ser mais curto que o vídeo).
- Amostragem baixa (2 FPS webcam, 0.5 FPS screen) pode perder eventos rápidos.
- Qualidade de iluminação, câmera, microfone e compressão afeta os resultados.
- Detalhes e referências: `revisao-mouse-tracking.md`.
