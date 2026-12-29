# Multimodal Sentiment — Pipeline híbrida auditável

Implementação da **Multimodal Sentiment** descrita em `analise-modelos-sentimento-estados-cognitivos.md`, voltada para análise multimodal com rastreabilidade.

## Visão geral

```text
Webcam ────────> MediaPipe Face Landmarker (leve) ──┐
Microfone ─────> faster-whisper + prosódia librosa ─┼─> Feature store + timestamps ─> Fusão por regras ─> Relatório
Screen share ──> Amostragem de frames + OCR opcional ┘
```

### Decisões de implementação

- **Webcam (leve)**: [MediaPipe Face Landmarker](https://developers.google.com/mediapipe/solutions/vision/face_landmarker). Extrai landmarks, blendshapes, pose e proxies auditáveis (olhar, piscada, sorriso, sobrancelha, abertura da boca). O modelo `.task` é baixado automaticamente no primeiro uso.
- **Microfone/áudio (leve)**: `faster-whisper` com modelo padrão `tiny` para ASR e `librosa` para prosódia (RMS, ZCR, pitch, pausa, taxa de fala). Ambos podem ser desativados separadamente.
- **Screen share (apenas vídeo, sem cliques)**: amostragem de frames por FPS, detecção simples de mudança de cena e OCR opcional via `pytesseract`. Não há captura de eventos de mouse/teclado.
- **Fusão auditável**: alinhamento por janelas temporais, sumarização por modalidade e regras heurísticas explícitas. Os sinais gerados são **proxies**, não diagnóstico clínico.

## Estrutura

```text
implementacao_arquitetura_b/
├── README.md
├── pyproject.toml
├── requirements.txt
├── src/arquitetura_b/
│   ├── audio.py      # ASR + prosódia
│   ├── cli.py        # Interface de linha de comando
│   ├── config.py     # Configurações
│   ├── fusion.py     # Fusão por janelas e regras
│   ├── models.py     # Esquemas de dados
│   ├── pipeline.py   # Orquestração e feature store
│   ├── screen.py     # Screen share em vídeo + OCR opcional
│   ├── sync.py       # Alinhamento temporal
│   └── webcam.py     # Features faciais com MediaPipe
└── tests/
```

> O documento de análise original fica em [`../analise-modelos-sentimento-estados-cognitivos.md`](../analise-modelos-sentimento-estados-cognitivos.md). A API HTTP que consome esta pipeline fica na raiz do repositório (`README.md`).

## Instalação

Requer Python >= 3.10.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

### Dependências externas opcionais

- **ffmpeg**: recomendado para extrair áudio de vídeos (`.mp4`, `.mkv`, etc.).
- **Tesseract OCR**: necessário apenas se OCR do screen share estiver habilitado.

Exemplo Ubuntu/Debian:

```bash
sudo apt-get install ffmpeg tesseract-ocr tesseract-ocr-por
```

## Uso

### CLI

```bash
arquitetura-b \
  --webcam data/webcam.mp4 \
  --audio data/audio.wav \
  --screen data/screen_share.mp4 \
  --output output/run-01
```

O mesmo arquivo pode ser reutilizado quando ele contiver as modalidades necessárias. Exemplo com vídeo de webcam que também tem áudio:

```bash
arquitetura-b --webcam data/participante.mp4 --audio data/participante.mp4 --screen data/screen_share.mp4
```

### Opções úteis

```bash
arquitetura-b --help
```

Opções principais:

- `--window 5`: janela de fusão em segundos.
- `--webcam-fps 2`: amostragem da webcam (default leve: 2 FPS).
- `--screen-fps 0.5`: amostragem do screen share (default leve: 0.5 FPS).
- `--asr-model tiny`: modelo faster-whisper (`tiny`, `base`, `small`...).
- `--no-asr`: desativa transcrição.
- `--no-prosody`: desativa prosódia.
- `--no-ocr`: desativa OCR do screen share.

### Uso como biblioteca

```python
from pathlib import Path
from arquitetura_b.config import PipelineConfig
from arquitetura_b.pipeline import run_pipeline

cfg = PipelineConfig(output_dir=Path("output/run-01"))
cfg.audio.asr_model = "tiny"  # leve
cfg.webcam.sample_fps = 2.0
cfg.screen.sample_fps = 0.5

report = run_pipeline(
    webcam_video="data/webcam.mp4",
    audio_source="data/webcam.mp4",
    screen_video="data/screen_share.mp4",  # vídeo, sem cliques
    config=cfg,
)
print(report["report_path"])
```

## Saídas (feature store)

O pipeline gera artefatos auditáveis no diretório de saída:

- `webcam_features.jsonl` / `.csv`
- `audio_features.jsonl` / `.csv`
- `screen_features.jsonl` / `.csv`
- `fused_timeline.jsonl` / `.csv`
- `report.json`

Cada linha/janela inclui timestamps para rastreabilidade. A timeline fundida contém:

- resumo por modalidade;
- sinais heurísticos (`sentiment`, `sentiment_score`, `engagement`, `cognitive_load`, `frustration_risk`, `confidence`);
- notas explicando quais evidências dispararam a regra.

## Limitações

- Não é diagnóstico clínico, psicológico ou de verdade.
- Proxies de valência/arousal são heurísticos e dependem da qualidade do sinal.
- OCR em tela pode falhar com baixa resolução, compressão ou fontes pequenas.
- Screen share é tratado como vídeo; sem eventos de clique/teclado, o contexto de interação é inferido visualmente.
- ASR e OCR podem expor dados sensíveis; use consentimento, redaction e armazenamento seguro.
