# Multimodal Sentiment API

API Flask para a **Multimodal Sentiment** (webcam + áudio + screen share + mouse tracking), integrada ao Firebase do RUXAILAB. Processa **uma task** por requisição: lê Firestore, baixa mídias do Storage, executa a pipeline e devolve o resultado na resposta HTTP.

Documentação, relatórios, assets locais e a implementação CLI legada estão em [`docs/`](docs/).

## Requisitos

- Python 3.10–3.12
- [Poetry](https://python-poetry.org/)
- Conta de serviço Firebase com acesso a Firestore e Storage
- `tesseract-ocr` no host (OCR do screen share), se rodar fora do Docker

## Configuração

```bash
cp .env.example .env
# Preencha FIREBASE_STORAGE_BUCKET e coloque service-account.json na raiz
poetry install
```

## Executar localmente

```bash
poetry run python app.py
# ou
poetry run gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 1 --timeout 0 app:app
```

## Endpoints

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/hello` | Health check |
| `POST` | `/process_task` | Pipeline por task |

### `POST /process_task`

Corpo JSON:

```json
{
  "study_id": "TMpTRuAThCwcvb60fXyl",
  "answers_doc_id": "J6Eyh5OYdzSWlKPLaFae",
  "user_doc_id": "<chave em taskAnswers>",
  "task_id": "0"
}
```

- `task_id` é a **chave** em `taskAnswers[user_doc_id].tasks` (ex.: `"0"`, `"1"`), não `task_0`.
- `user_doc_id` é o id do avaliador/respondente dentro de `answers.taskAnswers` (o mesmo usado pelas Cloud Functions de sentimento facial).

Exemplo:

```bash
curl -s -X POST http://localhost:5000/process_task \
  -H "Content-Type: application/json" \
  -d '{
    "study_id": "TMpTRuAThCwcvb60fXyl",
    "answers_doc_id": "J6Eyh5OYdzSWlKPLaFae",
    "user_doc_id": "Marc",
    "task_id": "0"
  }'
```

Resposta (200): metadados, `report` (sem paths de disco), `fused_timeline` (lista de janelas), `features` (`webcam`, `audio`, `screen`, `mouse` — as séries que antes iam para os JSONL), `counts`, `modalities_present`. Arquivos temporários são removidos após a resposta.

Códigos de erro: `400` validação, `404` estudo/resposta/task, `412` sem mídia, `500` falha interna.

## Docker

```bash
docker build -t multimodal-sentiment-api .
docker run --env-file .env -p 8080:8080 multimodal-sentiment-api
```

## Testes

```bash
poetry run pytest
```

Pipeline unitária legada: `cd docs/implementacao_arquitetura_b && pytest`.

## Estrutura

```text
app.py
routes/
services/
  data/          # Firebase Admin
  study/         # Resolução Firestore
  assets/        # Download Storage
  pipeline/      # run_pipeline (pacote docs/implementacao_arquitetura_b)
docs/            # Pesquisa, reports, assets, CLI arquitetura_b
```