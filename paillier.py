import os, math, random, time
from dataclasses import dataclass
from typing import Dict, List, Any

# ---------- Primality & Keygen ----------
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
class Pub: n:int; g:int; n2:int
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

# ---------- Server ----------
class Server:
    def __init__(self): self.registry={}; self.verified={}; self.messages=[]
    def register(self,name,pub):
        print(f"[Server] Register {name}, n={pub.n.bit_length()} bits")
        self.registry[name]=pub; self.verified[name]=True
    def get_pub(self,name): return self.registry.get(name)
    def store_message(self,env): self.messages.append(env)
    def fetch(self,name):
        out=[m for m in self.messages if m['to']==name or (isinstance(m['to'],list) and name in m['to'])]
        self.messages=[m for m in self.messages if m not in out]; return out

# ---------- Client ----------
class Client:
    def __init__(self,name,server,keybits=1024):
        self.name=name; self.server=server
        print(f"\n[{self.name}] Generating keypair {keybits} bits...")
        t0=time.perf_counter()
        self.pub,self.priv=paillier_keygen(keybits)
        t1=time.perf_counter()
        self.times={'keygen_ms':(t1-t0)*1000,'enc':[],'dec':[]}
        print(f"[{self.name}] Keygen took {self.times['keygen_ms']:.2f} ms")
        self.server.register(self.name,self.pub)

    def send_pairwise(self,to,msg:str):
        pub_to=self.server.get_pub(to)
        if not pub_to: return
        m_int=int.from_bytes(msg.encode(),'big')
        maxb=(pub_to.n.bit_length()-1)//8
        if len(msg.encode())>maxb: 
            print(f"[{self.name}] msg too big!"); return
        t0=time.perf_counter()
        c=paillier_encrypt(pub_to,m_int)
        t1=time.perf_counter()
        self.times['enc'].append((t1-t0)*1000)
        self.server.store_message({'from':self.name,'to':to,'cipher':c,'len':len(msg.encode())})
        print(f"[{self.name}] Encrypted to {to} in {(t1-t0)*1000:.2f} ms")

    def fetch_and_process(self):
        envs=self.server.fetch(self.name)
        for e in envs:
            t0=time.perf_counter()
            m_int=paillier_decrypt(self.priv,e['cipher'])
            t1=time.perf_counter()
            self.times['dec'].append((t1-t0)*1000)
            text=m_int.to_bytes(e['len'],'big').decode()
            print(f"[{self.name}] Decrypted from {e['from']} in {(t1-t0)*1000:.2f} ms: {text!r}")

    def summary(self):
        avg_enc=sum(self.times['enc'])/len(self.times['enc']) if self.times['enc'] else 0
        avg_dec=sum(self.times['dec'])/len(self.times['dec']) if self.times['dec'] else 0
        return {
            'name':self.name,
            'keygen_ms':self.times['keygen_ms'],
            'avg_enc_ms':avg_enc,
            'avg_dec_ms':avg_dec,
            'enc_ops':len(self.times['enc']),
            'dec_ops':len(self.times['dec'])
        }

# ---------- Demo ----------
def demo():
    srv=Server()
    alice=Client("Alice",srv); bob=Client("Bob",srv)
    alice.send_pairwise("Bob","Oi Bob, teste!")
    bob.send_pairwise("Alice","Olá Alice, recebido.")
    alice.fetch_and_process(); bob.fetch_and_process()
    print("\n=== Métricas ===")
    for c in [alice,bob]:
        s=c.summary()
        print(f"{s['name']}: keygen {s['keygen_ms']:.1f} ms, "
              f"enc avg {s['avg_enc_ms']:.2f} ms ({s['enc_ops']} ops), "
              f"dec avg {s['avg_dec_ms']:.2f} ms ({s['dec_ops']} ops)")

if __name__=="__main__":
    demo()
