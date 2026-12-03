"""Identidade, permissões POSIX, autenticação e auditoria."""
import hashlib, hmac, os, posixpath
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64

def derive_key(password, salt):
    """PBKDF2-SHA256 compatível com Python nativo e Pyodide."""
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=200000).derive(password.encode())

class Security:
    def __init__(self,fs,password='root'):
        self.fs=fs; self.users={}; self.groups={'admin'}; self.audit=[]; self.user='root'; self.add_user('root',password,'admin'); fs.security=self
    @property
    def mode(self): return 'KERNEL' if self.user=='root' else 'USUARIO'
    def root_only(self):
        if self.user!='root': raise PermissionError('Operação exclusiva do root')
    def add_group(self,group): self.root_only(); self.groups.add(group)
    def add_user(self,user,password,group):
        self.root_only()
        if user in self.users or group not in self.groups: raise ValueError('Usuário existente ou grupo inválido')
        salt=os.urandom(16); self.users[user]={'salt':salt,'hash':derive_key(password,salt),'group':group}
    def login(self,user,password):
        u=self.users.get(user)
        if not u or not hmac.compare_digest(u['hash'],derive_key(password,u['salt'])):
            self.audit.append(f'Login negado: {user}'); raise PermissionError('Credenciais inválidas')
        self.user=user; self.fs.cwd='/'; self.audit.append(f'Login: {user}'); return self.mode
    def check(self,p,action):
        if self.user=='root': return
        def verify(q,acts):
            n=self.fs.nodes[q]; shift=6 if n.owner==self.user else 3 if n.group==self.users[self.user]['group'] else 0
            bits=(n.mode>>shift)&7
            if any(not bits & {'r':4,'w':2,'x':1}[a] for a in acts):
                self.audit.append(f'NEGADO {self.user} {acts} {q}'); raise PermissionError(f'Acesso negado: {q}')
        parent=posixpath.dirname(p)
        while parent and parent!=p:
            verify(parent,'x')
            if parent=='/': break
            parent=posixpath.dirname(parent)
        verify(p,action)
    def chmod(self,name,mode):
        p=self.fs.norm(name); n=self.fs.nodes[p]
        if self.user not in ('root',n.owner): raise PermissionError('Somente proprietário ou root')
        if not 0<=mode<=0o777: raise ValueError('Modo inválido')
        n.mode=mode
    def chown(self,name,user,group):
        self.root_only()
        if user not in self.users or group not in self.groups: raise ValueError('Identidade inválida')
        n=self.fs.nodes[self.fs.norm(name)]; n.owner=user; n.group=group
    def cipher(self,password,salt):
        return Fernet(base64.urlsafe_b64encode(derive_key(password,salt)))
    def encrypt(self,name,password):
        p=self.fs.norm(name); self.check(p,'rw'); n=self.fs.nodes[p]
        if n.directory or n.encrypted: raise ValueError('Objeto inválido')
        salt=os.urandom(16); self.fs._write(p,salt+self.cipher(password,salt).encrypt(self.fs.read(p))); n.encrypted=True
    def decrypt(self,name,password):
        p=self.fs.norm(name); self.check(p,'rw'); n=self.fs.nodes[p]
        if not n.encrypted: raise ValueError('Arquivo não criptografado')
        data=self.fs.read(p); plain=self.cipher(password,data[:16]).decrypt(data[16:]); self.fs._write(p,plain); n.encrypted=False
    def scan(self,name='/'):
        self.root_only(); p=self.fs.norm(name); out=[]
        for q,n in self.fs.nodes.items():
            if n.directory or not (q==p or q.startswith(p.rstrip('/')+'/')): continue
            data=self.fs.raw(q); alerts=[]
            if hashlib.sha256(data).hexdigest()!=n.digest: alerts.append('HASH DIVERGENTE')
            if not n.encrypted and any(s in data for s in (b'EICAR',b'MALWARE_TEST')): alerts.append('ASSINATURA SIMULADA')
            out.append((q,', '.join(alerts) if alerts else 'OK - criptografado' if n.encrypted else 'OK'))
        return out
