# server_fastapi.py
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, List, Any

app = FastAPI()

# --- Modelos de Dados (Pydantic) ---
class PublicKeyModel(BaseModel):
    n: str
    g: str
    n2: str

class RegistrationRequest(BaseModel):
    name: str
    pub_key: PublicKeyModel

# Modelo para envio individual (continua existindo)
class MessageEnvelope(BaseModel):
    from_user: str
    to_user: str
    cipher: str
    len: int

# <<< 1. NOVO MODELO PARA ENVIO EM GRUPO
# Recebe uma lista de destinatários e um dicionário de cifras
class GroupMessageEnvelope(BaseModel):
    from_user: str
    to_users: List[str]
    # O dicionário mapeia cada destinatário à sua cifra específica
    ciphers: Dict[str, str] 
    len: int

# --- Armazenamento em Memória ---
user_registry: Dict[str, PublicKeyModel] = {}
message_box: Dict[str, List[Dict[str, Any]]] = {}

@app.post("/register")
def register_user(req: RegistrationRequest):
    if req.name in user_registry:
        raise HTTPException(status_code=400, detail="Usuário já registrado.")
    
    user_registry[req.name] = req.pub_key
    message_box[req.name] = []
    print(f"[Servidor] Usuário '{req.name}' registrado.")
    return {"message": f"Usuário {req.name} registrado."}

@app.get("/pubkey/{name}", response_model=PublicKeyModel)
def get_public_key(name: str):
    if name not in user_registry:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return user_registry[name]

# O endpoint de envio individual continua funcionando
@app.post("/send")
def store_message(envelope: MessageEnvelope):
    if envelope.to_user not in user_registry:
        raise HTTPException(status_code=404, detail=f"Destinatário '{envelope.to_user}' não encontrado.")
    
    message_data = {'from': envelope.from_user, 'cipher': envelope.cipher, 'len': envelope.len}
    message_box[envelope.to_user].append(message_data)
    print(f"[Servidor] Mensagem de '{envelope.from_user}' para '{envelope.to_user}' armazenada.")
    return {"message": "Mensagem enviada com sucesso."}

# <<< 2. NOVO ENDPOINT PARA ENVIO EM GRUPO
@app.post("/send-group")
def store_group_message(envelope: GroupMessageEnvelope):
    print(f"[Servidor] Recebendo mensagem em grupo de '{envelope.from_user}' para {envelope.to_users}.")
    
    # Loop para distribuir a cifra correta para cada destinatário
    for user in envelope.to_users:
        if user not in user_registry:
            print(f"[Servidor] AVISO: Destinatário '{user}' do grupo não encontrado. Pulando.")
            continue
        
        # Pega a cifra específica para este usuário
        cipher_for_user = envelope.ciphers.get(user)
        if not cipher_for_user:
            print(f"[Servidor] AVISO: Cifra para '{user}' não encontrada no payload. Pulando.")
            continue

        message_data = {
            'from': envelope.from_user,
            'cipher': cipher_for_user,
            'len': envelope.len
        }
        message_box[user].append(message_data)
    
    print(f"[Servidor] Mensagem em grupo de '{envelope.from_user}' distribuída.")
    return {"message": "Mensagem de grupo enviada com sucesso."}


@app.get("/messages/{name}")
def fetch_messages(name: str):
    if name not in message_box:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    
    messages = message_box[name]
    message_box[name] = []
    
    if messages:
        print(f"[Servidor] Entregando {len(messages)} mensagem(ns) para '{name}'.")
    return messages

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)