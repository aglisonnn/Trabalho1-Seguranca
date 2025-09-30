# client_app.py (versão com Abordagem 2 - envio em grupo eficiente)
# ... (todo o código de criptografia e a definição das classes permanecem iguais) ...
import os, math, random, time, sys, threading, requests
from dataclasses import dataclass
from typing import Dict, List, Any

def is_probable_prime(n, k=8):
    if n < 2: return False
    small = [2,3,5,7,11,13,17,19,23,29]
    for p in small:
        if n % p == 0: return n == p
    s, d = 0, n-1
    while d % 2 == 0:
        d//=2; s+=1
    for _ in range(k):
        a = random.randrange(2, n-1)
        x = pow(a, d, n)
        if x==1 or x==n-1: continue
        for __ in range(s-1):
            x = pow(x, 2, n)
            if x == n-1: break
        else: return False
    return True

def gen_prime(bits):
    while True:
        p = random.getrandbits(bits) | (1 << (bits-1)) | 1
        if is_probable_prime(p):
            return p

def lcm(a,b): return a//math.gcd(a,b)*b

@dataclass
class Pub:
    n: int
    g: int
    n2: int
    def to_dict(self):
        return {"n": str(self.n), "g": str(self.g), "n2": str(self.n2)}

@dataclass
class Priv: lam:int; mu:int; pub:Pub

def paillier_keygen(bits=1024):
    p = gen_prime(bits//2); q = gen_prime(bits//2)
    while q==p: q = gen_prime(bits//2)
    n = p*q; n2 = n*n
    lam = lcm(p-1,q-1); g = n+1
    def L(u): return (u-1)//n
    mu = pow(L(pow(g,lam,n2)),-1,n)
    return Pub(n,g,n2), Priv(lam,mu,Pub(n,g,n2))

def paillier_encrypt(pub:Pub,m:int):
    if not (0<=m<pub.n): raise ValueError("m out of range")
    r = random.randrange(1,pub.n)
    while math.gcd(r,pub.n)!=1: r=random.randrange(1,pub.n)
    return (pow(pub.g,m,pub.n2)*pow(r,pub.n,pub.n2))%pub.n2

def paillier_decrypt(priv:Priv,c:int):
    n=priv.pub.n; n2=priv.pub.n2
    def L(u): return (u-1)//n
    return (L(pow(c,priv.lam,n2))*priv.mu)%n

class RegistrationError(Exception):
    pass

class MessagingClient:
    # ... (__init__ e get_user_pubkey permanecem iguais) ...
    def __init__(self, name: str, server_url: str, keybits=1024):
        self.name = name
        self.server_url = server_url
        
        print(f"[{self.name}] Gerando par de chaves de {keybits} bits...")
        self.pub, self.priv = paillier_keygen(keybits)
        print(f"[{self.name}] Chaves geradas. Tentando registrar no servidor...")
        
        try:
            req_data = {"name": self.name, "pub_key": self.pub.to_dict()}
            response = requests.post(f"{self.server_url}/register", json=req_data)
            
            if response.status_code == 400:
                raise RegistrationError("Nome de usuário já está em uso.")
            
            response.raise_for_status()
            
        except requests.exceptions.RequestException as e:
            raise RegistrationError(f"Não foi possível conectar ao servidor: {e}")

    def get_user_pubkey(self, name: str) -> Pub:
        try:
            response = requests.get(f"{self.server_url}/pubkey/{name}")
            response.raise_for_status()
            key_data = response.json()
            return Pub(n=int(key_data['n']), g=int(key_data['g']), n2=int(key_data['n2']))
        except requests.exceptions.RequestException as e:
            print(f"ERRO: Não foi possível obter a chave pública de '{name}': {e}")
            return None
    
    def send_message(self, to_name: str, msg: str):
        # ... (send_message para envio individual permanece igual) ...
        print(f"[{self.name}] Preparando envio para '{to_name}'...")
        pub_to = self.get_user_pubkey(to_name)
        if not pub_to: return
        max_bytes = (pub_to.n.bit_length() - 1) // 8
        if len(msg.encode()) > max_bytes:
            print(f"ERRO: Mensagem muito longa para a chave de '{to_name}'."); return
        m_int = int.from_bytes(msg.encode(), 'big')
        c = paillier_encrypt(pub_to, m_int)
        envelope = {"from_user": self.name, "to_user": to_name, "cipher": str(c), "len": len(msg.encode())}
        try:
            response = requests.post(f"{self.server_url}/send", json=envelope)
            response.raise_for_status()
            print(f"[{self.name}] Mensagem enviada para '{to_name}' com sucesso.")
        except requests.exceptions.RequestException as e:
            print(f"ERRO: Falha ao enviar mensagem para '{to_name}': {e}")

    # <<< 3. NOVA FUNÇÃO PARA GERENCIAR O ENVIO EM GRUPO
    def send_group_message(self, to_names: List[str], msg: str):
        print(f"\n[{self.name}] Iniciando envio em grupo para {to_names}...")
        ciphers = {}
        
        # Passo 1: Criptografar a mensagem para cada destinatário
        for name in to_names:
            pub_to = self.get_user_pubkey(name)
            if not pub_to:
                print(f"AVISO: Não foi possível encontrar a chave para '{name}'. Ele não receberá a mensagem.")
                continue
            
            max_bytes = (pub_to.n.bit_length() - 1) // 8
            if len(msg.encode()) > max_bytes:
                print(f"ERRO: Mensagem muito longa para a chave de '{name}'. Abortando envio em grupo.")
                return
            
            m_int = int.from_bytes(msg.encode(), 'big')
            c = paillier_encrypt(pub_to, m_int)
            ciphers[name] = str(c)

        if not ciphers:
            print("ERRO: Nenhum destinatário válido encontrado. Envio cancelado.")
            return

        # Passo 2: Montar o payload e enviar uma única requisição
        envelope = {
            "from_user": self.name,
            "to_users": list(ciphers.keys()), # Envia apenas para quem conseguimos criptografar
            "ciphers": ciphers,
            "len": len(msg.encode())
        }
        
        try:
            response = requests.post(f"{self.server_url}/send-group", json=envelope)
            response.raise_for_status()
            print(f"[{self.name}] Mensagem de grupo enviada com sucesso para {list(ciphers.keys())}.")
        except requests.exceptions.RequestException as e:
            print(f"ERRO: Falha ao enviar mensagem de grupo: {e}")

    def fetch_and_process_messages(self):
        # ... (função para buscar mensagens permanece igual) ...
        try:
            response = requests.get(f"{self.server_url}/messages/{self.name}")
            response.raise_for_status()
            messages = response.json()
            
            for msg_data in messages:
                c = int(msg_data['cipher'])
                m_int = paillier_decrypt(self.priv, c)
                text = m_int.to_bytes(msg_data['len'], 'big').decode()
                print(f"\n[NOVA MENSAGEM de {msg_data['from']}]: {text}\n> ", end="")
        except requests.exceptions.RequestException:
            pass
        
def message_checker(client: MessagingClient, stop_event: threading.Event):
    while not stop_event.is_set():
        client.fetch_and_process_messages()
        time.sleep(5)

# ---------- Execução Principal ----------
if __name__ == "__main__":
    # ... (lógica de registro do usuário permanece igual) ...
    server_address = "http://127.0.0.1:8000"
    client = None
    
    while client is None:
        chosen_name = ""
        if len(sys.argv) > 1:
            chosen_name = sys.argv[1]
            sys.argv.pop()
        else:
            chosen_name = input("Por favor, escolha um nome de usuário: ")
        if not chosen_name: continue
        try:
            client = MessagingClient(name=chosen_name, server_url=server_address)
            print(f"\nBem-vindo, {chosen_name}! Você está online.")
        except RegistrationError as e:
            print(f"ERRO: {e}\nPor favor, tente um nome diferente.")

    stop_event = threading.Event()
    checker_thread = threading.Thread(target=message_checker, args=(client, stop_event))
    checker_thread.daemon = True
    checker_thread.start()
    
    print("\nUse 'send <destinatario(s)> <mensagem>' para enviar.")
    print("Para múltiplos destinatários, separe os nomes por vírgula (ex: Bob,Charlie).")
    print("Use 'quit' para sair.")
    
    try:
        while True:
            cmd = input("> ")
            if cmd.lower() == 'quit': break
            parts = cmd.split(" ", 2)
            if len(parts) == 3 and parts[0].lower() == 'send':
                recipients_str, message = parts[1], parts[2]
                recipient_names = [name.strip() for name in recipients_str.split(',') if name.strip()]
                
                # <<< 4. DECIDE QUAL MÉTODO DE ENVIO USAR
                if len(recipient_names) > 1:
                    # Se for mais de um, usa o novo método de grupo
                    client.send_group_message(recipient_names, message)
                elif len(recipient_names) == 1:
                    # Se for apenas um, usa o método de envio individual
                    client.send_message(recipient_names[0], message)
                else:
                    print("Comando inválido. Nenhum destinatário especificado.")
            else:
                print("Comando inválido. Use: send <destinatario(s)> <mensagem>")
    finally:
        print("Encerrando...")
        stop_event.set()
        checker_thread.join(timeout=2)