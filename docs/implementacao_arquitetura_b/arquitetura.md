# Multimodal Sentiment

## 1. Objetivo

A pipeline **Multimodal Sentiment** é híbrida e auditável para análise multimodal de participantes em tarefas com:

- **Webcam**: sinais faciais/comportamentais.
- **Microfone/áudio**: fala e prosódia.
- **Screen share**: contexto visual da tela (neste projeto, **apenas vídeo**, sem cliques/eventos de UI).

O resultado não é diagnóstico clínico. A saída são features com timestamp, resumos por janela e sinais heurísticos explicáveis.

## 2. Visão geral

```text
Webcam (vídeo) ────────> Extrator facial leve (MediaPipe) ──────────────┐
Microfone/áudio ───────> ASR (faster-whisper) + prosódia (librosa) ────┼─> Sincronização por janelas
Screen share (vídeo) ──> Amostragem de frames + mudança de cena + OCR ──┘            │
                                                                                     v
                                                                Feature store (JSONL/CSV)
                                                                                     │
                                                                                     v
                                                                Fusão por regras auditáveis
                                                                                     │
                                                                                     v
                                                                Timeline + report.json
```

A montagem é **multimodal** porque cada modalidade é processada por um extrator especializado, e depois os resultados são alinhados no tempo e fundidos.

## 3. Como a arquitetura é montada

### 3.1. Princípio de montagem

Em vez de usar um único modelo grande para tudo, a arquitetura separa responsabilidades:

1. **Captura/entrada**: recebe arquivos de webcam, áudio e screen share.
2. **Extração por modalidade**: cada módulo gera features objetivas e com timestamp.
3. **Feature store**: salva as features brutas por modalidade em JSONL/CSV.
4. **Sincronização**: agrupa as features em janelas temporais.
5. **Fusão/avaliação**: aplica regras explícitas para gerar sinais e notas de evidência.
6. **Relatório**: grava timeline fundida e metadados da execução.

Essa separação facilita auditoria, substituição de componentes e validação.

### 3.2. Mapeamento para código

| Parte | Arquivo | Função principal |
|---|---|---|
| Configuração | `src/arquitetura_b/config.py` | `PipelineConfig`, `WebcamConfig`, `AudioConfig`, `ScreenConfig`, `FusionConfig` |
| Esquemas de dados | `src/arquitetura_b/models.py` | `WebcamFeature`, `AudioSegment`, `ScreenFeature`, `FusedWindow` |
| Webcam | `src/arquitetura_b/webcam.py` | `extract_webcam_features()` |
| Áudio | `src/arquitetura_b/audio.py` | `extract_audio_features()` |
| Screen share | `src/arquitetura_b/screen.py` | `extract_screen_features()` |
| Sincronização | `src/arquitetura_b/sync.py` | `build_windows()`, `assign_to_windows()` |
| Fusão/avaliação | `src/arquitetura_b/fusion.py` | `fuse_features()` |
| Orquestração | `src/arquitetura_b/pipeline.py` | `run_pipeline()` |
| CLI | `src/arquitetura_b/cli.py` | `main()` |

## 4. Parte 1 — Webcam (detecção facial multimodal visual)

**Arquivo:** `src/arquitetura_b/webcam.py`

### Entrada
- Vídeo da face/webcam do participante.

### Ferramentas/modelos usados
- **OpenCV (`cv2`)**: abrir vídeo, ler FPS, amostrar frames.
- **MediaPipe Face Landmarker**: modelo leve de detecção facial/landmarks/blendshapes, executado em CPU. O arquivo `face_landmarker.task` é baixado automaticamente na primeira execução.

### Como funciona
1. Abre o vídeo e calcula a taxa de amostragem (`sample_fps`, padrão 2 FPS).
2. Para cada frame amostrado, converte BGR -> RGB e cria um `mp.Image`.
3. Executa `FaceLandmarker.detect_for_video(...)` com timestamp em ms.
4. Extrai:
   - **Blendshapes**: sinais como `eyeBlinkLeft/Right`, `jawOpen`, `browDownLeft/Right`, `mouthSmileLeft/Right`.
   - **Pose da cabeça**: aproxima yaw/pitch/roll a partir da matriz de transformação facial.
   - **Olhar aproximado**: usa landmarks de íris (quando disponíveis) para gerar `gaze_x/gaze_y`.
5. Calcula proxies auditáveis:
   - `valence_proxy = smile + 0.5 * cheek_squint - brow_down`
   - `arousal_proxy = mouth_open + 0.5 * blink`

### Saída
Cada amostra vira um `WebcamFeature` com timestamp, presença facial, gaze, pose, blendshapes principais e proxies. É salvo em `webcam_features.jsonl/.csv`.

## 5. Parte 2 — Microfone/Áudio (fala + prosódia)

**Arquivo:** `src/arquitetura_b/audio.py`

### Entrada
- Arquivo de áudio, ou vídeo com faixa de áudio.

### Ferramentas/modelos usados
- **librosa/soundfile**: carregar áudio e extrair prosódia.
- **ffmpeg** (fallback): extrair áudio quando o formato não é lido diretamente.
- **faster-whisper**: ASR leve (padrão `tiny`, `int8`, CPU) para transcrever fala.

### Como funciona
1. **Carregamento**: `load_audio()` tenta `librosa.load`; se falhar, extrai WAV com `ffmpeg` e carrega.
2. **Prosódia**: `extract_prosody_segments()` divide o áudio em janelas e calcula:
   - `rms`: energia.
   - `zcr`: taxa de cruzamento por zero.
   - `pitch_mean/pitch_std`: estimativa de pitch com `librosa.yin`.
   - `pause_ratio`: proporção de frames de baixa energia.
   - `arousal_proxy`: proxy simples baseado em energia e variação de pitch.
3. **ASR**: `extract_asr_segments()` usa `faster-whisper` com VAD para gerar texto, tempos de início/fim e taxa de fala (`speaking_rate_wps`).
4. **Fusão interna do áudio**: `_merge_audio()` alinha segmentos ASR com prosódia por sobreposição; mantém também janelas de prosódia sem fala.

### Saída
Cada segmento vira um `AudioSegment` com `start/end`, texto, prosódia e proxies. É salvo em `audio_features.jsonl/.csv`.

## 6. Parte 3 — Screen share (vídeo da tela, sem cliques)

**Arquivo:** `src/arquitetura_b/screen.py`

### Entrada
- Vídeo do compartilhamento de tela. **Não usa cliques, teclado ou eventos de UI**.

### Ferramentas/modelos usados
- **OpenCV (`cv2`)**: leitura, amostragem, redimensionamento e diferença entre frames.
- **pytesseract + Pillow/Tesseract** (opcional): OCR do conteúdo visível da tela.

### Como funciona
1. Amostra frames com `sample_fps` baixo (padrão 0.5 FPS) para leveza.
2. Calcula `change_score` pela diferença média absoluta entre frames em escala de cinza reduzidos.
3. Marca `scene_changed` quando a mudança passa do limiar (`change_threshold`).
4. Executa OCR apenas quando faz sentido (primeiro frame, cena mudou ou não há OCR anterior). Se a cena não mudou, reutiliza o último OCR.
5. Se OCR estiver indisponível/desativado, registra o status em `raw`.

### Saída
Cada amostra vira um `ScreenFeature` com timestamp, índice do frame, mudança de cena, texto OCR e confiança. É salvo em `screen_features.jsonl/.csv`.

## 7. Parte 4 — Sincronização e Feature Store

**Arquivos:** `src/arquitetura_b/sync.py`, `src/arquitetura_b/pipeline.py`

### Sincronização (`sync.py`)
- `build_windows(duration, window_seconds)`: cria janelas temporais `[start, end)`.
- `assign_to_windows(items, windows)`: coloca cada feature na janela correta pelo timestamp.
- `mean(...)`: agrega valores numéricos ignorando `None`.

### Feature store (`pipeline.py`)
- `run_pipeline()` executa os extratores disponíveis.
- Salva cada modalidade em **JSONL** (auditável, 1 objeto por linha) e **CSV** (fácil de analisar).
- Calcula duração total a partir dos arquivos de entrada.
- Gera `report.json` com inputs, configuração efetiva, contagens e caminhos de saída.

## 8. Parte 5 — Fusão e avaliação

**Arquivo:** `src/arquitetura_b/fusion.py`

### Entrada
- Features de webcam, áudio e screen share.
- Duração da sessão e tamanho da janela.

### Como funciona
1. Converte itens para dict e distribui por janelas.
2. Resume cada modalidade por janela (`_summarize_webcam`, `_summarize_audio`, `_summarize_screen`).
3. Aplica regras heurísticas em `_rule_based_signals()`:

| Sinal | Base usada | Regra resumida |
|---|---|---|
| `sentiment` | `valence_proxy_mean` da webcam/áudio | score >= 0.15 positivo; <= -0.15 negativo; senão neutro |
| `engagement` | presença facial, desvio de olhar | face baixa => low; olhar desviado => medium; senão high |
| `cognitive_load` | pausas e taxa de fala no áudio | pausa alta => high; fala rápida => medium; senão low |
| `frustration_risk` | OCR com termos de erro, ou brow alto com pouco smile | erro/falha no OCR => high; brow alto + pouco smile => medium; senão low |
| `confidence` | quantidade de modalidades disponíveis | 1 modalidade => low; 2 => medium; 3 => medium-high |

4. Registra `notes` com as evidências que dispararam as regras.

### Saída
Cada janela vira um `FusedWindow` em `fused_timeline.jsonl/.csv`, contendo resumo por modalidade, sinais e notas.

## 9. Parte 6 — CLI e uso

**Arquivo:** `src/arquitetura_b/cli.py`

A CLI expõe a pipeline:

```bash
arquitetura-b --webcam webcam.mp4 --audio audio.wav --screen screen.mp4 --output output/run-01
```

Parâmetros importantes:
- `--window`: tamanho da janela de fusão.
- `--webcam-fps`, `--screen-fps`: amostragem para controle de custo.
- `--asr-model`: modelo faster-whisper (`tiny` por padrão).
- `--no-asr`, `--no-prosody`, `--no-ocr`: desativa componentes específicos.

## 10. Limitações

- **Heurístico, não clínico**: sentimento, carga cognitiva e frustração são proxies.
- **Dependência de qualidade do sinal**: iluminação, ruído, oclusão, compressão e resolução afetam o resultado.
- **Screen share sem cliques**: o contexto é inferido pelo vídeo/OCR, não por eventos reais de interação.
- **Carga cognitiva depende mais do áudio**: sem áudio, pode ficar `unknown`.
- **OCR sensível**: telas com fonte pequena, baixa resolução ou UI complexa podem gerar texto ruim.
- **Validação necessária**: para uso científico/produção, comparar com ground truth (rótulos humanos, NASA-TLX etc.).
