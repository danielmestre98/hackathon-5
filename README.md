# Threat Modeling com IA (MVP) — Hackathon

Este projeto implementa um MVP que:

1. Recebe uma **imagem** de diagrama de arquitetura.
2. Detecta **componentes** via **YOLOv8** (treinamento supervisionado).
3. Gera **STRIDE + vulnerabilidades + contramedidas** usando a **OpenAI API**.
4. Gera um **relatório em Markdown** e oferece uma **demo via Streamlit**.

> Observação: alguns arquivos que você pode ter enviado anteriormente neste chat podem ter expirado do meu lado. Isso não afeta o funcionamento do repositório local, mas se você quiser que eu revise algum arquivo específico por aqui, talvez precise reenviar.

---

## 1) Requisitos

- Python 3.10+ (recomendado 3.11)
- Chave da OpenAI (`OPENAI_API_KEY`)
- (Opcional) GPU para treinar mais rápido
- Windows / Linux / macOS

---

## 2) Estrutura do projeto

```
hackathon-threat-model/
  README.md
  requirements.txt
  .env.example
  .gitignore

  src/
    config.py
    openai_client.py

    labeling/
      schema_components.py
      pseudo_label.py
      yolo_convert.py
      split_dataset.py

    detector/
      train_yolo.py
      predict_yolo.py

    threat_model/
      schema_stride.py
      analyze_stride.py

    report/
      render_md.py

  app/
    streamlit_app.py

  data/
    raw_images/
    pseudo_labels_json/
    images/
      train/
      val/
      test/
    labels/
      train/
      val/
      test/
    yolo.yaml

  outputs/
    reports/
    debug_labels/
    yolo_train/   (pode variar)
```

## 3) Instalação

### 3.1 Criar e ativar ambiente virtual

PowerShell (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
cd /caminho/para/hackathon
python -m venv .venv
source .venv/bin/activate
```

### 3.2 Instalar dependências

```bash
pip install -U pip
pip install -r requirements.txt
```

## 4) Configurar OpenAI API

Crie um arquivo `.env` na raiz do projeto (copie do `.env.example`):

```
OPENAI_API_KEY=SEU_TOKEN_AQUI
OPENAI_MODEL_VISION=gpt-4.1
OPENAI_MODEL_TEXT=gpt-4.1-mini
```

- `OPENAI_MODEL_VISION` é usado no pseudo-labeling (visão).
- `OPENAI_MODEL_TEXT` é usado na análise STRIDE.

## 5) Preparar imagens do dataset

Coloque suas imagens (PNG/JPG) em:

```
data/raw_images/
```

Recomendação de volume:

- MVP mínimo: 50–150 imagens
- Melhor: 200–600 imagens

## 6) Gerar pseudo-labels com OpenAI (visão)

Este passo cria, para cada imagem, um JSON com bounding boxes e classes:

```bash
python -m src.labeling.pseudo_label
```

Saídas:

- `data/pseudo_labels_json/*.json`
- Debug (resposta bruta): `outputs/debug_labels/*.raw.txt`

Se alguma resposta vier fora do formato, verifique os arquivos em `outputs/debug_labels/`.

## 7) Converter JSON → labels YOLO

Converte os JSONs em `.txt` no formato YOLO:

```bash
python -m src.labeling.yolo_convert
```

## 8) Split do dataset + criar `yolo.yaml`

Organiza o dataset em `train/val/test` e cria o `data/yolo.yaml`:

```bash
python -m src.labeling.split_dataset
```

Você deve ter:

```
data/images/train, data/images/val, data/images/test

data/labels/train, data/labels/val, data/labels/test

data/yolo.yaml
```

## 9) Treinar o YOLOv8

Treino do detector supervisionado:

```bash
python -m src.detector.train_yolo
```

O arquivo `best.pt` pode ser gerado em caminhos diferentes dependendo do ambiente, por exemplo:

- `outputs/yolo_train/weights/best.pt`
- `runs/detect/outputs/yolo_train/weights/best.pt`
- `runs/detect/train/weights/best.pt`

## 10) Rodar a demo (Streamlit)

Execute na raiz do projeto:

```bash
streamlit run app/streamlit_app.py
```

No app:

- Faça upload de uma imagem do diagrama
- Informe o caminho do `best.pt` (se não for o padrão)
- Clique em "Analisar"
- Baixe `report.md`

Exemplo de caminho do peso (caso seu treino tenha salvo em `runs/`):

```
runs/detect/outputs/yolo_train/weights/best.pt
```

## 11) Gerar relatório sem Streamlit (modo script)

Exemplo de pipeline simples em Python:

```python
from src.detector.predict_yolo import predict
from src.threat_model.analyze_stride import analyze
from src.report.render_md import render_md

comps = predict("caminho/diagrama.png", "caminho/best.pt")
analysis = analyze(comps)
render_md(comps, analysis, "outputs/reports/report.md")
```
