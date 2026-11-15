# Siren Sky Backend

API backend do Siren Sky. O projeto oferece análise de imagens para identificar
resíduos e uma API de gerenciamento de usuários com persistência em PostgreSQL.

## Funcionalidades

- Detecção de resíduos em imagens usando YOLO e o modelo hospedado no Hugging Face.
- Conversão das imagens recebidas para RGB antes da inferência.
- Cadastro, consulta, listagem, atualização e exclusão de usuários.
- Login por e-mail e senha.
- Hash de senhas com PBKDF2-HMAC-SHA256, sem armazenamento de senha em texto puro.
- Documentação interativa gerada automaticamente pelo FastAPI.

## Tecnologias

- Python
- FastAPI
- Uvicorn
- PostgreSQL
- `psycopg2-binary`
- Pillow
- Pandas
- Ultralytics YOLO
- Hugging Face Hub

## Estrutura do projeto

```text
.
├── ai_model.py          # Download do modelo e execução da inferência
├── image_process.py     # Conversão e transformações de imagem
├── main.py              # Aplicação FastAPI e rotas HTTP
├── usuarios.py          # Schemas, regras e acesso ao PostgreSQL
├── index.html           # Cliente HTML simples para teste manual
├── teste.js             # Envio de imagem e desenho das detecções
├── requirements.txt     # Dependências Python
└── README.md
```

## Pré-requisitos

- Python 3.9 ou superior.
- PostgreSQL em execução.
- Acesso à internet na primeira análise de imagem, para baixar o modelo do Hugging Face.

## Instalação

### 1. Criar e ativar um ambiente virtual

No PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

No Linux ou macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 3. Criar o banco PostgreSQL

Crie um banco vazio, por exemplo:

```sql
CREATE DATABASE siren_sky;
```

A tabela `usuarios` é criada automaticamente quando a API inicia. O usuário do
PostgreSQL precisa ter permissão para criar tabelas no banco informado.

### 4. Configurar a conexão

A aplicação usa a variável de ambiente `DATABASE_URL`.

No PowerShell:

```powershell
$env:DATABASE_URL = "postgresql://usuario:senha@localhost:5432/siren_sky"
```

No Linux ou macOS:

```bash
export DATABASE_URL="postgresql://usuario:senha@localhost:5432/siren_sky"
```

Formato da URL:

```text
postgresql://USUARIO:SENHA@HOST:PORTA/BANCO
```

## Executar a API

```bash
uvicorn main:app --reload
```

Por padrão, a API fica disponível em `http://127.0.0.1:8000`.

Documentação interativa:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Endpoints

### Verificar uma imagem

`POST /verificar_imagem`

Recebe uma imagem no campo multipart `image` e retorna as detecções encontradas.

Exemplo com cURL:

```bash
curl -X POST "http://127.0.0.1:8000/verificar_imagem" \
	-F "image=@./imagem.jpg"
```

Resposta:

```json
{
	"results": [
		{
			"classe": "trash",
			"confianca": 0.9412,
			"tempo_inferencia": 0.183,
			"x1": 42.1,
			"y1": 18.5,
			"x2": 310.7,
			"y2": 244.2
		}
	]
}
```

As coordenadas `x1`, `y1`, `x2` e `y2` representam a caixa delimitadora em
pixels. `confianca` varia de `0` a `1`.

### Criar usuário

`POST /usuarios`

Corpo:

```json
{
	"nome": "Maria Silva",
	"email": "maria@example.com",
	"senha": "uma-senha-segura"
}
```

Resposta `201 Created`:

```json
{
	"id": 1,
	"nome": "Maria Silva",
	"email": "maria@example.com",
	"criado_em": "2026-11-14T12:00:00+00:00"
}
```

O nome deve ter entre 2 e 120 caracteres, o e-mail entre 3 e 254 caracteres e
a senha entre 8 e 128 caracteres. E-mails são normalizados para minúsculas e
precisam ser únicos.

### Listar usuários

`GET /usuarios`

Retorna uma lista de usuários. O hash da senha nunca é retornado.

### Buscar usuário

`GET /usuarios/{id}`

Exemplo:

```bash
curl "http://127.0.0.1:8000/usuarios/1"
```

Retorna `404 Not Found` quando o usuário não existe.

### Atualizar usuário

`PATCH /usuarios/{id}`

Todos os campos são opcionais:

```json
{
	"nome": "Maria Souza",
	"senha": "outra-senha-segura"
}
```

### Excluir usuário

`DELETE /usuarios/{id}`

Retorna `204 No Content` quando a exclusão é realizada e `404 Not Found` se o
usuário não existe.

### Fazer login

`POST /usuarios/login`

Corpo:

```json
{
	"email": "maria@example.com",
	"senha": "uma-senha-segura"
}
```

Retorna os dados públicos do usuário autenticado. Credenciais inválidas
retornam `401 Unauthorized`.

### Verificar se a API está funcionando

`POST /teste`

Resposta:

```json
{
	"message": "API funcionando corretamente!"
}
```

## Cliente de teste no navegador

O arquivo `index.html` permite selecionar uma imagem e exibir as caixas de
detecção em um canvas. Com a API em execução, abra o arquivo no navegador e
selecione uma imagem.

O cliente usa `http://127.0.0.1:8000/image` na implementação atual. Para usar a
rota disponível no backend, altere esse endereço em `teste.js` para:

```javascript
http://127.0.0.1:8000/verificar_imagem
```

## Segurança e produção

Esta versão é adequada para desenvolvimento. Antes de publicar em produção:

- configurar CORS para domínios específicos, em vez de `allow_origins=["*"]`;
- usar uma variável de ambiente segura para a URL do banco;
- adicionar autenticação por token, como JWT, caso as rotas precisem de proteção;
- usar HTTPS;
- adicionar migrations para controlar alterações no schema;
- configurar limites de tamanho e tipo dos arquivos de imagem;
- adicionar logs, monitoramento e tratamento específico para falhas do modelo.

## Solução de problemas

### `Defina a variável de ambiente DATABASE_URL`

Configure `DATABASE_URL` no mesmo terminal usado para iniciar o Uvicorn.

### Erro de conexão com PostgreSQL

Confirme se o PostgreSQL está em execução, se o banco existe e se usuário,
senha, host e porta da URL estão corretos.

### `Import psycopg2 could not be resolved`

Ative o ambiente virtual e instale as dependências:

```bash
pip install -r requirements.txt
```

### O modelo não é baixado

A primeira chamada a `/verificar_imagem` baixa o arquivo do repositório
`FathomNet/trash-detector`. Verifique a conexão com a internet e o acesso ao
Hugging Face.