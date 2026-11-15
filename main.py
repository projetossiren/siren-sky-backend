from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from io import BytesIO
from ai_model import predict, load_model
from PIL import Image
from image_process import transform_image
from usuarios import (
    UsuarioAtualizacao,
    UsuarioCriacao,
    UsuarioLogin,
    UsuarioResposta,
    atualizar_usuario,
    autenticar_usuario,
    buscar_usuario,
    criar_usuario,
    excluir_usuario,
    listar_usuarios,
    inicializar_banco,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def iniciar_banco():
    inicializar_banco()

REPO_ID = "FathomNet/trash-detector"
FILENAME = "trash_mbari_09072023_640imgsz_50epochs_yolov8.pt"

@app.post("/verificar_imagem")
async def verificar_imagem(image: UploadFile = File(...)):
    conteudo = await image.read()
    model = load_model(REPO_ID, FILENAME)
    converted_image = transform_image(conteudo)
    results = predict(model, converted_image)

    return {
        "results": results.to_dict(orient="records")
    }

@app.post("/cadastrar_usuario", response_model=UsuarioResposta, status_code=status.HTTP_201_CREATED)
async def criar_usuario_endpoint(dados: UsuarioCriacao):
    try:
        return criar_usuario(dados)
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro))


@app.get("/usuarios", response_model=list[UsuarioResposta])
async def listar_usuarios_endpoint():
    return listar_usuarios()


@app.post("/usuarios/login", response_model=UsuarioResposta)
async def login_usuario(dados: UsuarioLogin):
    usuario = autenticar_usuario(dados.email, dados.password)
    if not usuario:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="E-mail ou senha inválidos")
    return usuario


@app.get("/usuarios/{usuario_id}", response_model=UsuarioResposta)
async def buscar_usuario_endpoint(usuario_id: int):
    usuario = buscar_usuario(usuario_id)
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
    return usuario


@app.patch("/usuarios/{usuario_id}", response_model=UsuarioResposta)
async def atualizar_usuario_endpoint(usuario_id: int, dados: UsuarioAtualizacao):
    try:
        usuario = atualizar_usuario(usuario_id, dados)
    except ValueError as erro:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(erro))
    if not usuario:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
    return usuario


@app.delete("/usuarios/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def excluir_usuario_endpoint(usuario_id: int):
    if not excluir_usuario(usuario_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

@app.post("/teste")
async def teste():
    return {
        "message": "API funcionando corretamente!"
    }