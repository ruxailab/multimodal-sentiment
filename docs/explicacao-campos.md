# Guia campos (Multimodal Sentiment)

Este arquivo explica **cada campo** dos arquivos gerados pela pipeline:

- `webcam_features.jsonl` (webcam)
- `audio_features.jsonl` (áudio)
- `screen_features.jsonl` (tela/screen share)
- `fused_timeline.jsonl` (fusão por janela)
- `report.json` (relatório da execução)

A ideia aqui é explicar de forma, como se fosse para alguém que nunca viu o projeto.

> **Aviso importante:** vários valores são **proxies heurísticas**. Isso quer dizer: são "chutes calculados por regra simples", úteis para análise e comparação, **não** são diagnóstico médico, psicológico ou verdade absoluta sobre a pessoa.

---

## 1) Campos do `webcam_features.jsonl` (Webcam)

Cada linha desse arquivo representa **uma amostra de um frame/momento** do vídeo da webcam.

### Campos

| Campo | Tipo | O que significa | Como é calculado / valores possíveis | Quando pode ser `null`/vazio |
|---|---|---|---|---|
| `timestamp` | número (segundos) | O momento do vídeo em que essa amostra foi tirada. | Vem do tempo do frame no vídeo. Ex.: `0.0`, `1.5`, `10.2`. | Normalmente não é `null`. |
| `face_detected` | booleano (`true/false`) | Diz se o sistema achou um rosto nesse momento. | `true` se achou rosto; `false` se não achou. | Normalmente não é `null`. |
| `detection_score` | número ou `null` | Quão "confiante" foi a detecção. | No código atual, quando detecta rosto vira `1.0`; quando não detecta, fica `null`. Não é um score fino do modelo, é um proxy simples. | `null` quando não há rosto detectado. |
| `gaze_x` | número ou `null` | Para onde o olhar parece estar no eixo horizontal (esquerda/direita), de forma aproximada. | Calculado pela posição média das íris no frame normalizado, menos `0.5`. Valor perto de `0` = mais ao centro. Valor negativo = mais para um lado; positivo = mais para o outro. | `null` se não detectou rosto ou não tinha landmarks suficientes. |
| `gaze_y` | número ou `null` | Para onde o olhar parece estar no eixo vertical (cima/baixo), de forma aproximada. | Mesmo raciocínio do `gaze_x`, mas no eixo Y. | `null` se não detectou rosto. |
| `head_yaw` | número ou `null` | Rotação da cabeça para esquerda/direita (virar o rosto). | Estimado a partir da matriz de transformação facial (ângulo de Euler). Em radianos (não graus). | `null` se não detectou rosto/matriz. |
| `head_pitch` | número ou `null` | Rotação da cabeça para cima/baixo (levantar/abaixar o queixo). | Estimado da matriz facial, em radianos. | `null` se não detectou rosto/matriz. |
| `head_roll` | número ou `null` | Inclinação da cabeça para o lado (encostar orelha no ombro). | Estimado da matriz facial, em radianos. | `null` se não detectou rosto/matriz. |
| `blink` | número ou `null` | O quanto os olhos parecem estar piscando/fechados. | Média dos blendshapes `eyeBlinkLeft` e `eyeBlinkRight`. Vai normalmente de 0 a 1 (aprox.). Quanto maior, mais fechado/piscando. | `null` se não deu para calcular. |
| `mouth_open` | número ou `null` | O quanto a boca parece estar aberta. | Vem do blendshape `jawOpen`. Normalmente 0 a 1 (aprox.). | `null` se não disponível. |
| `brow_down` | número ou `null` | O quanto as sobrancelhas estão "para baixo"/contraídas. | Média de `browDownLeft` e `browDownRight`. Normalmente 0 a 1. | `null` se não disponível. |
| `smile` | número ou `null` | O quanto a pessoa parece estar sorrindo. | Média de `mouthSmileLeft` e `mouthSmileRight`. Normalmente 0 a 1. | `null` se não disponível. |
| `cheek_squint` | número ou `null` | O quanto as bochechas estão elevadas/olhos apertados (proxy de AU6). | Média de `cheekSquintLeft` e `cheekSquintRight`. Normalmente 0 a 1. | `null` se não disponível. |
| `valence_proxy` | número ou `null` | Proxy simples de "valência" (tendência mais positiva ou negativa na expressão facial). | Fórmula: `smile + 0.5 * cheek_squint - brow_down` (usando 0 quando algum componente falta, mas só calcula se pelo menos um existir). Combina AU12 (smile), AU6 (cheek_squint) e AU4 (brow_down). | `null` se não havia `smile`, `cheek_squint` nem `brow_down`. |
| `arousal_proxy` | número ou `null` | Proxy simples de "ativação/agitação" facial. | Fórmula: `mouth_open + 0.5 * blink`. Maior = mais boca aberta e/ou piscada forte. | `null` se não havia `mouth_open` nem `blink`. |
| `blendshapes_top` | objeto/dicionário | Os blendshapes (sinais faciais) mais fortes encontrados naquele frame. | O código pega os 8 blendshapes com maior valor e guarda como `nome: valor`. Pode incluir, por exemplo, `cheekSquintLeft/Right` quando estiverem entre os mais fortes. | Pode ser `{}` vazio quando não há rosto/blendshapes. |
| `raw` | objeto/dicionário | Espaço para dados brutos extras. | No código atual, normalmente fica vazio. Serve para guardar detalhes extras sem quebrar o formato. | Pode ser `{}`. |

### Exemplo real (do projeto)

```json
{
  "timestamp": 0.0,
  "face_detected": false,
  "detection_score": null,
  "gaze_x": null,
  "gaze_y": null,
  "head_yaw": null,
  "head_pitch": null,
  "head_roll": null,
  "blink": null,
  "mouth_open": null,
  "brow_down": null,
  "smile": null,
  "cheek_squint": null,
  "valence_proxy": null,
  "arousal_proxy": null,
  "blendshapes_top": {},
  "raw": {}
}
```

**Leitura simples:** no segundo 0.0, o sistema não achou rosto, então quase tudo ficou vazio/`null`.

---

## 2) Campos do `audio_features.jsonl` (Áudio)

Cada linha representa **um segmento de áudio** (um pedaço de tempo). Pode vir de prosódia (características do som), de ASR (fala transcrita), ou da junção dos dois.

### Campos

| Campo | Tipo | O que significa | Como é calculado / valores possíveis | Quando pode ser `null`/vazio |
|---|---|---|---|---|
| `start` | número (segundos) | Quando o segmento começa. | Tempo inicial do trecho. | Normalmente não é `null`. |
| `end` | número (segundos) | Quando o segmento termina. | Tempo final do trecho. | Normalmente não é `null`. |
| `timestamp` | número (segundos) | Atalho para o tempo do segmento. | No modelo, é igual ao `start`. | Normalmente não é `null`. |
| `text` | texto (string) | O que foi falado, se o ASR/transcrição estiver ligado. | Vem do `faster-whisper` quando ASR está habilitado. | Pode ser `""` (vazio) se não houve fala reconhecida ou ASR desligado. |
| `confidence` | número ou `null` | Confiança da transcrição do ASR. | No código, recebe `avg_logprob` do segmento do Whisper. **Atenção:** não é porcentagem certinha de 0 a 100. | `null` quando veio só de prosódia (sem ASR). |
| `rms` | número ou `null` | "Volume/energia" do áudio no trecho. | Média do RMS (`librosa.feature.rms`). Valores maiores = som mais forte/energia maior. | `null` se não deu para calcular prosódia. |
| `zcr` | número ou `null` | Taxa de cruzamento por zero: o quanto o sinal muda de sinal rapidamente. | Média do `zero_crossing_rate`. Pode estar relacionado a ruído/fricativas, mas aqui é só uma medida técnica do som. | `null` se não deu para calcular. |
| `pitch_mean` | número ou `null` | Altura média da voz (tom), em Hz, aproximada. | Média do F0 estimado com `librosa.yin` (50-400 Hz), ignorando valores inválidos. | `null` se não conseguiu estimar pitch no trecho. |
| `pitch_std` | número ou `null` | Variação do tom da voz no trecho. | Desvio padrão do F0. Valor alto = tom variou bastante; baixo = tom mais estável. | `null` se não conseguiu estimar pitch. |
| `speaking_rate_wps` | número ou `null` | Velocidade da fala em palavras por segundo. | `quantidade de palavras / duração do segmento`. | `null` em segmentos só de prosódia; pode ser `0.0` se segmento ASR veio sem palavras. |
| `pause_ratio` | número ou `null` | Quanto do trecho parece ser pausa/silêncio relativo. | Fração de frames com RMS abaixo de `0.2 * percentil75(RMS)`. Vai de 0 a 1. Perto de 1 = muita pausa; perto de 0 = pouca pausa. | `null` se não deu para calcular. |
| `valence_proxy` | número ou `null` | Proxy de valência pelo áudio. | Existe no modelo, mas a prosódia atual **não calcula** esse valor; ele costuma vir `null`. | Frequentemente `null` no estado atual. |
| `arousal_proxy` | número ou `null` | Proxy simples de ativação pelo áudio. | Fórmula: `min(1.0, 5.0 * rms + 0.5 * (pitch_std / 100))`. Combina energia e variação de tom. Limitado a 1.0. | `null` se não havia RMS nem pitch_std. |
| `raw` | objeto/dicionário | Dados brutos/extras. | Pode guardar metadados, ex.: idioma detectado pelo ASR. | Pode ser `{}`. |

### Exemplo real

```json
{
  "start": 0.0,
  "end": 3.0,
  "text": "",
  "confidence": null,
  "rms": 0.0011862557148560882,
  "zcr": 0.0647492104388298,
  "pitch_mean": 78.39668586484339,
  "pitch_std": 46.763488812486735,
  "speaking_rate_wps": null,
  "pause_ratio": 0.0,
  "valence_proxy": null,
  "arousal_proxy": 0.23974872263671412,
  "raw": {},
  "timestamp": 0.0
}
```

**Leitura simples:** do segundo 0 ao 3, não teve texto transcrito, mas o áudio tinha energia e tom medidos; a ativação estimada (`arousal_proxy`) foi ~0.24.

---

## 3) Campos do `screen_features.jsonl` (Screen share / Tela)

Cada linha representa **uma amostra da tela** capturada do vídeo de compartilhamento de tela.

### Campos

| Campo | Tipo | O que significa | Como é calculado / valores possíveis | Quando pode ser `null`/vazio |
|---|---|---|---|---|
| `timestamp` | número (segundos) | Momento do vídeo da tela em que a amostra foi tirada. | Tempo do frame. | Normalmente não é `null`. |
| `frame_index` | número inteiro | Número do frame lido no vídeo. | Contador de frames lidos pelo OpenCV. | Normalmente não é `null`. |
| `change_score` | número ou `null` | O quanto a tela mudou em relação à amostra anterior. | Média da diferença absoluta entre o frame atual e o anterior, em cinza e reduzido (320x180). Quanto maior, mais mudança visual. | `null` no primeiro frame amostrado (não há frame anterior para comparar). |
| `scene_changed` | booleano | Diz se houve "mudança de cena/tela" relevante. | `true` se `change_score >= change_threshold`; senão `false`. O padrão de `change_threshold` é `12.0`. | Normalmente não é `null`. |
| `ocr_text` | texto | Texto que o OCR conseguiu ler na tela. | Usa Tesseract/Pillow quando OCR está habilitado. Para economizar, o OCR é feito no primeiro frame, quando muda cena, ou quando necessário; em outros casos pode reutilizar o texto anterior. | Pode ser `""` se OCR desligado, falhou, ou não achou texto. |
| `ocr_confidence` | número ou `null` | Confiança média do OCR. | Média das confianças do Tesseract (>=0), dividida por 100. Então costuma ficar entre 0 e 1. | `null` se não houve OCR válido. |
| `raw` | objeto/dicionário | Informação extra sobre o OCR. | Exemplos: `{"ocr": "ok"}`, `{"ocr": "disabled"}`, `{"ocr": "reused"}`, `{"ocr": "unavailable", "reason": ...}`, `{"ocr": "error", "reason": ...}`. | Pode ser `{}`, mas normalmente tem status. |

### Exemplo real

```json
{
  "timestamp": 0.0,
  "frame_index": 0,
  "change_score": null,
  "scene_changed": false,
  "ocr_text": "É Chrome File EdR View History...",
  "ocr_confidence": 0.8263636363636364,
  "raw": {
    "ocr": "ok"
  }
}
```

**Leitura simples:** na primeira amostra, não tem comparação com frame anterior (`change_score = null`), o OCR rodou e conseguiu ler texto com confiança ~0.83.

---

## 4) Campos do `fused_timeline.jsonl` (Fusão)

Cada linha representa **uma janela de tempo** (por padrão, 5 segundos) com o resumo de webcam, áudio, tela e os sinais finais gerados por regras.

Este é o arquivo mais importante quando você quer ver "o que aconteceu naquela janela".

### Estrutura geral

| Campo | Tipo | O que significa |
|---|---|---|
| `window_start` | número | Início da janela, em segundos. |
| `window_end` | número | Fim da janela, em segundos. |
| `webcam` | objeto | Resumo da webcam dentro da janela. |
| `audio` | objeto | Resumo do áudio dentro da janela. |
| `screen` | objeto | Resumo da tela dentro da janela. |
| `signals` | objeto | Sinais finais calculados pelas regras de fusão. |
| `notes` | lista de textos | Explicações em texto do porquê as regras deram aquele resultado. |

---

### 4.1) `webcam` (resumo da webcam na janela)

| Campo | Tipo | O que significa | Como é calculado | Quando pode ser `null` |
|---|---|---|---|---|
| `available` | booleano | Diz se existiu alguma amostra de webcam nessa janela. | `true` se havia itens; `false` se não havia. | Não fica `null`. |
| `samples` | número inteiro | Quantas amostras de webcam caíram nessa janela. | Contagem de itens. | Só aparece quando `available=true`. |
| `face_presence_rate` | número ou `null` | Quanto do tempo da janela a face apareceu. | Média de `1.0` (face detectada) e `0.0` (não detectada). Vai de 0 a 1. Ex.: `0.9` = face detectada em 90% das amostras. | Pode ser `null` se não calculável; se `available=false`, esse campo nem vem (vem só `available`). |
| `gaze_x_mean` | número ou `null` | Média do olhar horizontal na janela. | Média de `gaze_x`. | `null` se não houve valores válidos. |
| `gaze_y_mean` | número ou `null` | Média do olhar vertical na janela. | Média de `gaze_y`. | `null` se não houve valores válidos. |
| `head_yaw_mean` | número ou `null` | Média da rotação horizontal da cabeça. | Média de `head_yaw`. | `null` se sem valores. |
| `head_pitch_mean` | número ou `null` | Média da rotação vertical da cabeça. | Média de `head_pitch`. | `null` se sem valores. |
| `blink_mean` | número ou `null` | Média de piscada/fechamento dos olhos. | Média de `blink`. | `null` se sem valores. |
| `smile_mean` | número ou `null` | Média de sorriso. | Média de `smile`. | `null` se sem valores. |
| `brow_down_mean` | número ou `null` | Média de sobrancelha contraída. | Média de `brow_down`. | `null` se sem valores. |
| `cheek_squint_mean` | número ou `null` | Média de elevação/aperto das bochechas (AU6 proxy). | Média de `cheek_squint`. | `null` se sem valores. |
| `valence_proxy_mean` | número ou `null` | Média da valência facial proxy na janela. | Média de `valence_proxy`. | `null` se sem valores. |
| `arousal_proxy_mean` | número ou `null` | Média da ativação facial proxy na janela. | Média de `arousal_proxy`. | `null` se sem valores. |

**Se a webcam não estiver disponível na janela**, o resumo pode ser só:

```json
{ "available": false }
```

---

### 4.2) `audio` (resumo do áudio na janela)

| Campo | Tipo | O que significa | Como é calculado | Quando pode ser `null` |
|---|---|---|---|---|
| `available` | booleano | Diz se havia segmentos de áudio na janela. | `true/false`. | Não fica `null`. |
| `segments` | número inteiro | Quantos segmentos de áudio caíram na janela. | Contagem. | Só aparece se `available=true`. |
| `text` | texto | Texto juntado dos segmentos com fala/texto. | Concatena textos dos segmentos com espaço. | Pode ser `""`. |
| `rms_mean` | número ou `null` | Média da energia/volume do áudio. | Média de `rms`. | `null` se sem valores. |
| `pitch_mean` | número ou `null` | Média do tom da voz (Hz). | Média de `pitch_mean` dos segmentos. | `null` se sem valores. |
| `pitch_std_mean` | número ou `null` | Média da variação de tom. | Média de `pitch_std`. | `null` se sem valores. |
| `speaking_rate_wps_mean` | número ou `null` | Média da velocidade de fala (palavras/segundo). | Média de `speaking_rate_wps`. | `null` se não houve ASR/valores. |
| `pause_ratio_mean` | número ou `null` | Média da proporção de pausa. | Média de `pause_ratio`. 0 a 1. | `null` se sem valores. |
| `valence_proxy_mean` | número ou `null` | Média da valência proxy do áudio. | Média de `valence_proxy` do áudio. | Frequentemente `null` (áudio atual não calcula valência). |
| `arousal_proxy_mean` | número ou `null` | Média da ativação proxy do áudio. | Média de `arousal_proxy`. | `null` se sem valores. |

---

### 4.3) `screen` (resumo da tela na janela)

| Campo | Tipo | O que significa | Como é calculado | Quando pode ser `null` |
|---|---|---|---|---|
| `available` | booleano | Diz se havia amostras de tela na janela. | `true/false`. | Não fica `null`. |
| `samples` | número inteiro | Quantas amostras de tela na janela. | Contagem. | Só aparece se `available=true`. |
| `scene_changes` | número inteiro | Quantas vezes a tela mudou de forma relevante. | Soma de `scene_changed=true`. | Só aparece se `available=true`. |
| `change_score_mean` | número ou `null` | Média do quanto a tela mudou. | Média de `change_score`. | `null` se sem valores. |
| `ocr_text` | texto | Texto lido na tela, resumido. | Junta textos de OCR, remove repetições consecutivas iguais, separa por ` \| ` e corta em 1000 caracteres. | Pode ser `""`. |

---

### 4.4) `signals` (sinais finais da fusão)

Esses campos são o "resultado" das regras. São heurísticos.

| Campo | Tipo | O que significa | Como é decidido |
|---|---|---|---|
| `sentiment` | texto | Sentimento geral estimado. | Vem do `sentiment_score`: `>= 0.15` = `positive`, `<= -0.15` = `negative`, entre eles = `neutral`, sem score = `unknown`. |
| `sentiment_score` | número ou `null` | Número do sentimento/valência agregada. | Média das valências disponíveis (`valence_proxy_mean` da webcam e do áudio). Ignora `null`. |
| `engagement` | texto | Nível estimado de engajamento/atenção. | Só calcula com webcam disponível. Regras: `face_presence_rate < 0.4` => `low`; senão se `abs(gaze_x_mean) > 0.25` => `medium`; senão => `high`. Sem webcam => `unknown`. |
| `cognitive_load` | texto | Nível estimado de carga cognitiva (esforço mental), de forma bem aproximada. | Só calcula com áudio disponível. Regras: `pause_ratio_mean > 0.55` => `high`; senão se `speaking_rate_wps_mean > 3.2` => `medium`; senão => `low`. Sem áudio => `unknown`. |
| `frustration_risk` | texto | Risco estimado de frustração. | Só calcula com tela disponível. Se OCR tem palavras como `erro/error/falha/inválido/invalid/denied` => `high`. Senão se `brow_down_mean > 0.45` e sorriso baixo/ausente (`smile_mean is None` ou `< 0.2`) => `medium`. Senão => `low`. Sem tela => `unknown`. |
| `confidence` | texto | Confiança pela cobertura de dados (quantas modalidades tinham dados). | Conta quantas modalidades estão disponíveis: 1 => `low`, 2 => `medium`, 3 => `medium-high`. **Não é** certeza estatística do modelo. |
| `arousal_proxy_mean` | número (pode faltar) | Ativação média agregada. | Média das arousals disponíveis: webcam e áudio. O campo só aparece se houver pelo menos um valor. |
| `blink_mean` | número (pode faltar) | Média de piscada, copiada para facilitar leitura. | Vem de `webcam.blink_mean`. Só aparece se não for `null`. |
| `cheek_squint_mean` | número (pode faltar) | Média de AU6/cheek squint, copiada para facilitar leitura. | Vem de `webcam.cheek_squint_mean`. Só aparece se não for `null`. |

#### Valores possíveis (resumo rápido)

- `sentiment`: `positive`, `negative`, `neutral`, `unknown`
- `engagement`: `high`, `medium`, `low`, `unknown`
- `cognitive_load`: `high`, `medium`, `low`, `unknown`
- `frustration_risk`: `high`, `medium`, `low`, `unknown`
- `confidence`: `low`, `medium`, `medium-high`

---

### 4.5) `notes` (notas explicativas)

| Campo | Tipo | O que significa |
|---|---|---|
| `notes` | lista de strings | Frases explicando o que as regras perceberam. Serve para auditoria: você consegue entender por que o sinal saiu daquele jeito. |

Exemplos de notas que podem aparecer:
- `"Sentimento proxy: neutral (score=-0.048)."`
- `"Baixa presença facial na janela."`
- `"Desvio de olhar elevado; possível atenção fora da tela/tarefa."`
- `"Pausas longas na fala; pode indicar carga cognitiva ou hesitação."`
- `"Fala rápida; pode indicar ativação/carga moderada."`
- `"Múltiplas mudanças na tela; contexto de tarefa dinâmico."`
- `"OCR detectou termos associados a erro/falha."`
- `"Sobrancelhas contraídas com pouco sorriso; possível frustração."`
- `"Sem sinais fortes detectados pelas regras atuais."`

---

## 5) Campos do `report.json` (Relatório)

O `report.json` é o resumo da execução inteira. Ele diz quais arquivos entraram, quanto tempo durou, quantas amostras foram geradas, onde foram salvos os outputs e qual configuração foi usada.

### Campos principais

| Campo | Tipo | O que significa | Exemplo / observação |
|---|---|---|---|
| `architecture` | texto | Nome/identificador da arquitetura usada. | No projeto atual: `"B"`. |
| `description` | texto | Descrição curta do que a pipeline faz. | Ex.: pipeline híbrida auditável com webcam + áudio + screen share. |
| `inputs` | objeto | Os arquivos de entrada usados na execução. | Contém os caminhos de webcam, áudio e tela. |
| `duration_seconds` | número | Duração total considerada na análise, em segundos. | O pipeline tenta inferir pela duração dos arquivos. |
| `counts` | objeto | Contagem de quantos itens foram gerados. | Útil para saber se saiu dado mesmo. |
| `outputs` | objeto | Caminhos dos arquivos gerados. | Aponta para os JSONL. |
| `notes` | lista de textos | Avisos importantes sobre interpretação e reprodutibilidade. | Lembra que são proxies heurísticas, que screen é vídeo sem clique etc. |
| `config` | objeto | A configuração usada nessa execução. | Muito importante para reproduzir o mesmo resultado. |
| `report_path` | texto (às vezes) | Caminho do próprio `report.json`. | No código, esse campo é adicionado ao objeto retornado pela função; dependendo de como foi salvo/usado, pode aparecer no retorno. |

---

### 5.1) `inputs`

| Campo | Tipo | O que significa |
|---|---|---|
| `webcam_video` | texto ou `null` | Caminho do vídeo da webcam. `null` se não foi passado. |
| `audio_source` | texto ou `null` | Caminho do áudio/vídeo usado como fonte de áudio. `null` se não foi passado. |
| `screen_video` | texto ou `null` | Caminho do vídeo do screen share. `null` se não foi passado. |

### 5.2) `counts`

| Campo | Tipo | O que significa |
|---|---|---|
| `webcam_samples` | número inteiro | Quantas linhas/amostras foram geradas em `webcam_features.jsonl`. |
| `audio_segments` | número inteiro | Quantos segmentos foram gerados em `audio_features.jsonl`. |
| `screen_samples` | número inteiro | Quantas amostras foram geradas em `screen_features.jsonl`. |
| `fused_windows` | número inteiro | Quantas janelas foram geradas em `fused_timeline.jsonl`. |

### 5.3) `outputs`

| Campo | Tipo | O que significa |
|---|---|---|
| `webcam_jsonl` | texto | Caminho do arquivo de features da webcam. |
| `audio_jsonl` | texto | Caminho do arquivo de features de áudio. |
| `screen_jsonl` | texto | Caminho do arquivo de features da tela. |
| `fused_jsonl` | texto | Caminho do arquivo da timeline fundida. |

---

### 5.4) `config` (configuração usada)

A config mostra "as regras do jogo" daquela execução.

#### `config.output_dir`
- **O que é:** pasta onde os arquivos foram salvos.

#### `config.webcam`

| Campo | O que significa | Padrão comum |
|---|---|---:|
| `sample_fps` | Quantos frames por segundo da webcam serão analisados. | 2.0 |
| `max_frames` | Limite máximo de frames; `null` = sem limite. | `null` |
| `min_detection_confidence` | Confiança mínima para detectar rosto. | 0.5 |
| `min_presence_confidence` | Confiança mínima para considerar rosto presente. | 0.5 |
| `min_tracking_confidence` | Confiança mínima para rastrear rosto entre frames. | 0.5 |
| `model_url` | URL de onde baixar o modelo do MediaPipe se faltar. | URL do face_landmarker |
| `model_path` | Caminho local do modelo; `null` = usar local padrão/cache. | `null` |

#### `config.audio`

| Campo | O que significa | Padrão comum |
|---|---|---|
| `asr_model` | Tamanho/modelo do Whisper para transcrição. | `tiny` |
| `asr_language` | Idioma forçado do ASR. | `pt` |
| `asr_beam_size` | Parâmetro de busca do ASR; afeta qualidade/custo. | 1 |
| `chunk_seconds` | Configuração de chunk/tamanho de bloco para ASR. | 10.0 |
| `sample_rate` | Taxa de amostragem usada ao carregar áudio. | 16000 |
| `prosody_frame_seconds` | Tamanho da janela de prosódia. | 3.0 |
| `prosody_hop_seconds` | De quanto em quanto a janela de prosódia anda. | 1.5 |
| `enable_asr` | Se a transcrição de fala está ligada. | `false` no exemplo real; padrão no código pode ser `true` |
| `enable_prosody` | Se a análise de prosódia está ligada. | `true` |

#### `config.screen`

| Campo | O que significa | Padrão comum |
|---|---|---|
| `sample_fps` | Quantos frames por segundo da tela serão analisados. | 0.5 |
| `max_frames` | Limite de frames; `null` = sem limite. | `null` |
| `ocr_lang` | Idiomas do OCR/Tesseract. | `por+eng` |
| `enable_ocr` | Se o OCR está ligado. | `true` |
| `change_threshold` | Corte para decidir se a tela "mudou bastante". | 12.0 |

#### `config.fusion`

| Campo | O que significa | Padrão comum |
|---|---|---|
| `window_seconds` | Tamanho da janela de fusão em segundos. | 5.0 |

---

## 6) Resumo rápido: qual arquivo olhar?

| Se você quer saber... | Olhe este arquivo |
|---|---|
| O que a webcam detectou frame a frame | `webcam_features.jsonl` |
| O que o áudio mediu por trecho | `audio_features.jsonl` |
| O que apareceu/mudou na tela | `screen_features.jsonl` |
| O resultado combinado por janela de tempo | `fused_timeline.jsonl` |
| O que entrou, o que saiu, contagens e configuração | `report.json` |

---

## 7) Observações importantes (para não interpretar errado)

1. **Não é diagnóstico.** Os sinais são heurísticos e auditáveis.
2. **`unknown` não é erro.** Só quer dizer que não tinha dado suficiente para aquela regra.
3. **`null` não é zero.** Zero é um valor medido; `null` é ausência de valor.
4. **Screen share é vídeo.** O sistema não recebe clique de mouse nem tecla digitada; ele analisa o que aparece na imagem.
5. **OCR pode errar.** Texto ruim, fonte pequena, compressão ou idioma podem atrapalhar.
6. **Amostragem é reduzida por padrão.** Webcam em 2 FPS e tela em 0.5 FPS para ser mais leve; eventos muito rápidos podem passar batido.
7. **Valência do áudio pode estar ausente.** No estado atual, a prosódia de áudio preenche `arousal_proxy`, mas `valence_proxy` do áudio costuma ficar `null`.
8. **Confiança da fusão é cobertura.** `low/medium/medium-high` indica quantas modalidades estavam disponíveis, não "certeza matemática".
