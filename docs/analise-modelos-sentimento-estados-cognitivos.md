# Análise técnica de modelos para sentimento e estados cognitivos

Documento com **especificações técnicas**, pontos positivos, pontos negativos.  
**Data da análise:** 2026-11-22.

## 1. Modelos

## 1.1 Qwen2.5-Omni-7B (Não consegui Rodar)

### Especificação técnica

| Campo | Especificação |
|---|---|
| **Nome** | Qwen2.5-Omni-7B |
| **Categoria** | Modelo multimodal omni ponta a ponta |
| **Entradas** | Texto, imagem, áudio, vídeo. Pode usar áudio presente no vídeo. |
| **Saídas** | Texto e fala natural. Pode gerar apenas texto ou texto+áudio. |
| **Vozes de saída** | `Chelsie` (feminina, padrão) e `Ethan` (masculina). |
| **VRAM (GPU)** | Conforme model card (7B, vídeo): FP32 ~93,56 GB para 15s; BF16 ~31,11 GB (15s), ~41,85 GB (30s), ~60,19 GB (60s). |
| **RAM (sistema)** | Estimativa prática: >= 32 GB para testes leves; 64 GB+ recomendado. |
| **Armazenamento (SSD)** | Estimativa prática: 30–100 GB livres |
| **CPU** | CPU moderna multi-core (8+ cores recomendado) para pré-processamento de áudio/vídeo, decodificação e orquestração. |
| **Dispositivo** | CUDA GPU recomendado. |
| **Licença** | Apache 2.0 |

### Pontos positivos
- Aceita **texto, imagem, áudio e vídeo** na mesma arquitetura.
- Gera **texto e fala**; suporta interação em streaming.
- Bom desempenho multimodal geral para o porte.

### Pontos negativos
- Alto custo de GPU/memória para vídeo.
- Inferência afetiva/cognitiva não determinística e dependente de prompt.
- Pode alucinar estados internos sem evidência suficiente.
- Não fornece scores calibrados de AU/emoção/carga cognitiva como ferramenta especializada.
---

## 1.2 OmniHead (Não consegui Rodar)

### Especificação técnica

| Campo | Especificação |
|---|---|
| **Nome** | OmniHead |
| **Categoria** | Modelo de pesquisa unificado para comportamentos faciais não verbais |
| **Entrada** | Clip de vídeo de cabeça/face. |
| **Saída** | Predições densas por frame e por tarefa: gestos de cabeça, blink, sacada/fixação, expressão facial, valência/ativação, AUs, direção do olhar 3D. |
| **VRAM (GPU)** | Estimativa (não oficial): ~4–8 GB para inferência com batch pequeno/clipes 16 frames 224x224; 8–12 GB+ para maior conforto. |
| **RAM (sistema)** | Estimativa (não oficial): 16 GB mínimo; 32 GB recomendado para processamento de vídeo, crop facial e pipelines de pré-processamento. |
| **Armazenamento (SSD)** | Estimativa (não oficial): 10–35 GB livres. |
| **CPU** | Estimativa (não oficial): 4+ cores para decodificação de vídeo e pré-processamento. |
| **Licença** | Não encontrado. |

### Pontos positivos
- Unifica várias tarefas faciais dinâmicas em um único modelo.
- Captura dinâmica temporal, não só frame estático.
- Inclui sinais úteis para comportamento não verbal e atenção.
- Bom potencial para pesquisa em interação humano-computador.

### Pontos negativos
- Código/pesos não estão disponíveis publicamente no momento da análise.
- Apenas modalidade visual facial/cabeça.
- Não analisa áudio, texto, transcrição ou screen share.
- Estados cognitivos exigem camada adicional de interpretação/validação.
---

## 1.3 Py-Feat (Rodei)

### Especificação técnica

| Campo | Especificação |
|---|---|
| **Nome** | Py-Feat (Python Facial Expression Analysis Toolbox) |
| **Categoria** | Toolbox de análise facial por visão computacional |
| **Entrada** | Imagens ou vídeos contendo faces. |
| **Saídas v1** | Face detection, landmarks 68 pontos, AUs, emoções, pose, identidade opcional; componentes configuráveis. |
| **Saídas v2** | 20 AUs, 7 emoções (Neutral, Happy, Sad, Surprise, Fear, Disgust, Anger), valência/ativação contínua, gaze, pose 6-DoF, FaceMesh 3D 478 pontos, 52 blendshapes MediaPipe/ARKit, identidade opcional. |
| **VRAM (GPU)** | Estimativa prática: Pode rodar com ~2–4 GB VRAM para inferência em imagem/batch pequeno; 4–8 GB recomendado para vídeo/batching. |
| **RAM (sistema)** | Estimativa prática: 8 GB mínimo; 16 GB recomendado para vídeos, batching e análise com pandas. |
| **Armazenamento (SSD)** | Estimativa prática: 2–10 GB livres. |
| **CPU** | CPU multi-core; viável em CPU para lotes pequenos. |
| **Licença** | Código MIT. |

### Pontos positivos
- API Python simples e bem documentada.
- Open-source, bom para pesquisa e prototipagem.
- v2 rápido e com saídas ricas (gaze, V/A, mesh, blendshapes).
- Suporta GPU/MPS e batching.
- Saída estruturada facilita análise estatística.

### Pontos negativos
- Não processa áudio, fala, texto ou tela.
- Não é sistema completo de estado cognitivo.
- Sensível a qualidade de imagem, pose, oclusão e viés de dados.

---

## 1.4 MEXCA (Rodei)

### Especificação técnica

| Campo | Especificação |
|---|---|
| **Nome** | MEXCA (Multimodal Emotion eXpression Capture Amsterdam) |
| **Categoria** | Pipeline multimodal open-source para expressão emocional em vídeo |
| **Entrada** | Arquivo de vídeo com áudio. |
| **Saída** | Tabela 2D com features por amostra/frame/segmento: face bbox, identidade, AUs, timestamps de fala, speaker label, features de voz, transcrição, sentimento. |
| **VRAM (GPU)** | Estimativa prática: 8 GB mínimo para uso limitado; 12–24 GB recomendado para pipelines completas com Whisper/pyannote/modelos faciais, dependendo de resolução e duração. |
| **RAM (sistema)** | Estimativa prática: 16 GB mínimo; 32 GB recomendado. |
| **Armazenamento (SSD)** | Estimativa prática: 20–50 GB livres. |
| **CPU** | CPU multi-core (8+ cores recomendado) para decodificação, diarização, extração de features e I/O. |
| **Licença** | Apache 2.0. |

### Pontos positivos
- Pipeline multimodal integrado: face + voz + texto.
- Modular e open-source, bom para pesquisa auditável.
- Identifica speakers/faces ao longo do vídeo.
- Saída estruturada para análise posterior.

### Pontos negativos
- Instalação/configuração pesada (modelos, tokens, dependências).
- Sem compreensão de screen share ou contexto visual da tela.
- Pode errar atribuição de speaker/face em vídeos complexos.
- Sentimento textual não equivale a estado cognitivo/afetivo completo.

---

## 3. Viabilidade para áudio + câmera + screen share

### Requisitos do cenário

| Fluxo | O que capturar | Sinais úteis | Desafios técnicos |
|---|---|---|---|
| **Áudio** | Microfone do participante | Fala, tom, prosódia, pausas, ritmo, emoção vocal | Ruído, eco, diarização, latência, privacidade |
| **Câmera** | Webcam/face do participante | Expressão, AUs, gaze, pose, blink, gestos | Iluminação, oclusão, ângulo, FPS, consentimento |
| **Screen share** | Tela/tarefa | Conteúdo exibido, eventos UI, dificuldade da tarefa, contexto | OCR, taxa de frames, redaction de dados sensíveis, sincronização |

### Matriz de viabilidade

| Modelo | Áudio | Câmera | Screen share | Veredito | Observação técnica |
|---|:---:|:---:|:---:|---|---|
| **Qwen2.5-Omni-7B** | ✅ | ✅ | ✅* | **Viável com orquestração** | Aceita áudio/vídeo/imagens; screen share pode entrar como vídeo/frames. É necessário desenhar prompts, janela temporal, amostragem de frames e sincronização. |
| **OmniHead** | ❌ | ✅ | ❌ | **Não viável** | Especializado em face/cabeça dinâmica. Pode ser componente visual em pipeline maior. |
| **Py-Feat** | ❌ | ✅ | ❌ | **Não viável** | Especializado em face. Bom para extrair AUs/gaze/V-A da webcam. |
| **MEXCA** | ✅ | ✅ | ❌ | **Parcial** | Cobre vídeo com áudio (face+voz+texto). Não interpreta tela; pode ser combinado com LLM/OCR para screen share. |
| **GPT-4o/Gemini/LLM multimodal** | ✅ | ✅ | ✅* | **Viável com orquestração** | Melhor opção quando é necessário entender semanticamente a tela e correlacionar com reação do usuário. |
| **Hume AI** | ✅ | ✅ | ❌ | **Parcial** | Bom para sinais afetivos de face/voz; falta componente nativo de entendimento de tela. |

### Conclusão objetiva

- Entre os **4 analisados**, o único com viabilidade técnica para os **3 fluxos juntos** é **Qwen2.5-Omni-7B**, desde que haja orquestração.
- **MEXCA** resolve bem **áudio + câmera** em vídeo.
- **OmniHead** e **Py-Feat** são excelentes/úteis para **câmera**, mas não cobrem áudio nem screen share.

---

## 4. Recomendações de arquitetura

### Arquitetura A — Protótipo rápido (multimodal LLM)

```text
Microfone ──┐
Webcam ─────┼─> Sincronizador/gravador ─> Amostragem (chunks/frames) ─> LLM multimodal ─> Relatório
Screen share┘
```

**Quando usar:** POC rápida, análise qualitativa, exploração.  
**Riscos:** alucinação, custo por requisição, privacidade, baixa reprodutibilidade.

### Multimodal Sentiment — Pesquisa/produção auditável (híbrida)

```text
Webcam ────────> Py-Feat/OpenFace/OmniHead ──┐
Microfone ─────> ASR + SER/prosódia ──────────┼─> Feature store + timestamps ─> Modelo de fusão/regra ─> Dashboard
Screen share ──> OCR/detecção UI/LLM visual ──┘
```

**Quando usar:** pesquisa, avaliação de UX, estudos comportamentais, necessidade de rastreabilidade.  
**Vantagens:** sinais objetivos, auditoria, menor dependência de um único modelo.