# Chat Seguro com Criptografia Paillier (E2EE)

Este projeto implementa um chat de ponta a ponta (E2EE) utilizando o criptossistema Paillier, permitindo que mensagens sejam enviadas de forma segura entre usuários sem que o servidor consiga ler o conteúdo.

## Funcionalidades

### Criptografia de Ponta a Ponta (E2EE)
As mensagens são criptografadas no dispositivo do remetente e só podem ser descriptografadas pelo destinatário. O servidor atua apenas como intermediário "cego".

### Criptossistema Paillier
Utilizamos Paillier, um algoritmo de chave pública (assimétrica) que garante segurança das mensagens.

### Arquitetura Cliente-Servidor

*Servidor (server_fastapi.py):*
Uma API FastAPI que funciona como catálogo de chaves públicas e caixa de mensagens criptografadas.

*Cliente (client_app.py):*
Aplicativo de linha de comando que gera o par de chaves, guarda a chave privada localmente e realiza criptografia/decriptografia.

## Guia de Uso

1. Pré-requisitos

- **Python 3.7 ou superior**

2. Instalação

- Clone o projeto:

git clone <link-do-repositorio>
cd <nome-do-projeto>

- Instale as dependências:

````bash
pip install -r requirements.txt 
````

## 3. Executando a Aplicação

**Backend - FastAPI**

```bash
cd backend
uvicorn server_fastapi:app --reload
```

***O servidor estará disponível em: http://127.0.0.1:8000***

*Deixe este terminal aberto.*

## Passo 2: Inicie os Clientes

**Para cada usuário, abra um novo terminal:**

```bash
python client_app.py <nome_usuario>
```

### Exemplo:

```bash
python client_app.py Guilherme
python client_app.py Oziel
```

***Para parar de executar do client ou do backend, basta apertar CTRL+C no terminal***  


## 5. Utilizando o Chat

***Enviar mensagem para um usuário:***

> send <usuario> <mensagem>

### Exemplo:

> send Oziel Olá Bob, como vai?

***Enviar mensagem para múltiplos usuários:***

> send <usuario1>,<usuario2> <mensagem> 

(sem espaço após a vírgula)

### Exemplo:

> send Oziel,Guilherme Reunião amanhã!

***Sair do chat:***

> quit

*** Observações**.

***As mensagens são armazenadas de forma transitória no servidor e permanecem criptografadas.***

***Limites de caracteres ou mensagens muito grandes podem afetar a performance.***