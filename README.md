# ETL de Usuários com IA (Gemini)

Exemplo de pipeline **ETL** em Python usando **Pandas** e **Google Gemini** para enriquecimento dos dados.

## Estrutura do projeto

```
ETL/
├── data/
│   ├── usuarios_exemplo.csv      # CSV de entrada (30 registros)
│   └── usuarios_processados.csv  # CSV de saída (gerado pelo ETL)
├── etl_usuarios_ia.py            # Script principal ETL
├── requirements.txt
├── .env.example
└── README.md
```

## O que o ETL faz

| Etapa | Descrição |
|-------|-----------|
| **Extract** | Lê o CSV `usuarios_exemplo.csv` com Pandas. |
| **Transform** | Limpeza (tipos, datas, strings), enriquecimento com **Gemini** (sentimento do comentário e segmento de cliente) e colunas calculadas (ex.: dias desde última compra). |
| **Load** | Salva o resultado em `usuarios_processados.csv`. |

### Uso da IA (Gemini)

- **Sentimento**: classificação do campo `comentario` em **positivo**, **neutro** ou **negativo**.
- **Segmento**: sugestão de segmento (**premium**, **regular**, **novo**) com base em `valor_gasto` e `profissao`.

Se a chave da API não estiver configurada, o script usa regras locais (sem IA) para sentimento e segmento.

## Como rodar

### 1. Ambiente virtual (recomendado)

```bash
python -m venv venv
venv\Scripts\activate
```

### 2. Instalar dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar a chave do Gemini

- Copie `.env.example` para `.env`.
- Obtenha uma API key em [Google AI Studio](https://aistudio.google.com/apikey).
- No `.env`, defina:

```env
GOOGLE_API_KEY=sua_chave_aqui
```

### 4. Executar o ETL

```bash
python etl_usuarios_ia.py
```

O arquivo de saída será gerado em `data/usuarios_processados.csv`.

## Dependências

- **pandas** – leitura/escrita de CSV e transformações.
- **python-dotenv** – carregar `GOOGLE_API_KEY` do `.env`.
- **google-generativeai** – API do Gemini para classificação com IA.

## Campos do CSV de exemplo

| Campo | Descrição |
|-------|-----------|
| id | Identificador |
| nome | Nome do usuário |
| email | E-mail |
| idade | Idade |
| cidade | Cidade |
| profissao | Profissão |
| data_cadastro | Data de cadastro |
| valor_gasto | Valor total gasto |
| ultima_compra | Data da última compra |
| comentario | Comentário livre (usado pela IA para sentimento) |

Campos adicionados pelo ETL:

- `sentimento_ia` – classificação do comentário (positivo/neutro/negativo).
- `segmento_ia` – segmento sugerido (premium/regular/novo).
- `dias_desde_ultima_compra` – dias desde a última compra.
