"""Sistema de arquivos indexado, em memória."""
import posixpath as path
from dataclasses import dataclass, field
from hashlib import sha256

@dataclass
class Node:
    directory: bool
    owner: str = 'root'
    group: str = 'admin'
    mode: int = 0o755
    inode: int = -1
    blocks: list = field(default_factory=list)
    size: int = 0
    digest: str = ''
    encrypted: bool = False

class FileSystem:
    def __init__(self, count=128, block_size=4096):
        self.block_size = block_size
        self.disk = [None]*count
        self.nodes = {'/': Node(True, inode=0)}
        self.disk[0] = ('/', 'INODE', b'')
        self.cwd = '/'
        self.io = None
        self.security = None

    def norm(self, name):
        return '/' + path.normpath(path.join(self.cwd, name)).lstrip('/')

    def check(self, p, action):
        if self.security: self.security.check(p, action)

    def free(self):
        return [i for i,b in enumerate(self.disk) if b is None]

    def create(self, name, directory=False, data=b''):
        p = self.norm(name); parent = path.dirname(p)
        if p in self.nodes: raise ValueError('Objeto já existe')
        if parent not in self.nodes or not self.nodes[parent].directory: raise ValueError('Diretório pai inválido')
        self.check(parent, 'wx')
        data = bytes(data)
        if len(self.free()) < 1 + ((len(data)+self.block_size-1)//self.block_size if not directory else 0): raise ValueError('Disco cheio')
        i = self.free()[0]
        n = Node(directory, mode=0o755 if directory else 0o644, inode=i)
        if self.security: n.owner, n.group = self.security.user, self.security.users[self.security.user]['group']
        self.nodes[p] = n; self.disk[i] = (p,'INODE',b'')
        if not directory: self._write(p,data)
        return p

    def _write(self,p,data):
        n = self.nodes[p]; data = bytes(data)
        chunks = [data[i:i+self.block_size] for i in range(0,len(data),self.block_size)]
        available = sorted(self.free()+n.blocks)
        if len(chunks)>len(available): raise ValueError('Disco cheio')
        for i in n.blocks: self.disk[i]=None
        n.blocks = available[:len(chunks)]
        for i,c in zip(n.blocks,chunks): self.disk[i]=(p,'DADO',c)
        n.size=len(data); n.digest=sha256(data).hexdigest()
        if self.io: self.io.transfer([n.inode]+n.blocks,'write',self.disk)

    def write(self,name,data):
        p=self.norm(name); n=self.nodes[p]; self.check(p,'w')
        if n.directory: raise ValueError('É diretório')
        if n.encrypted: raise ValueError('Descriptografe antes de sobrescrever')
        self._write(p,data)

    def raw(self,p):
        return b''.join(self.disk[i][2] for i in self.nodes[p].blocks)

    def read(self,name):
        p=self.norm(name); self.check(p,'r'); n=self.nodes[p]
        if n.directory: raise ValueError('É diretório')
        if self.io: self.io.transfer([n.inode]+n.blocks,'read',self.disk)
        return self.raw(p)

    def delete(self,name):
        p=self.norm(name)
        if p=='/' or p==self.cwd or self.cwd.startswith(p+'/'): raise ValueError('Diretório em uso')
        self.check(path.dirname(p),'wx'); n=self.nodes[p]
        if any(q.startswith(p+'/') for q in self.nodes): raise ValueError('Diretório não vazio')
        for i in [n.inode]+n.blocks: self.disk[i]=None
        del self.nodes[p]

    def rename(self,name,new):
        p=self.norm(name); q=self.norm(new)
        if p=='/' or q in self.nodes or q.startswith(p+'/'): raise ValueError('Destino inválido')
        parent=path.dirname(q)
        if parent not in self.nodes or not self.nodes[parent].directory: raise ValueError('Pai inválido')
        self.check(path.dirname(p),'wx'); self.check(parent,'wx')
        for old in sorted(list(self.nodes)):
            if old==p or old.startswith(p+'/'):
                dest=q+old[len(p):]; n=self.nodes.pop(old); self.nodes[dest]=n
                for i in [n.inode]+n.blocks:
                    _,kind,data=self.disk[i]; self.disk[i]=(dest,kind,data)
        if self.cwd==p or self.cwd.startswith(p+'/'): self.cwd=q+self.cwd[len(p):]

    def cd(self,name):
        p=self.norm(name); self.check(p,'x')
        if not self.nodes[p].directory: raise ValueError('Não é diretório')
        self.cwd=p

    def tree(self,name='/'):
        p=self.norm(name); self.check(p,'r'); lines=[]
        def visit(q,depth):
            n=self.nodes[q]; lines.append('  '*depth+(path.basename(q) or '/')+(' [DIR]' if n.directory else f' ({n.size} B) [ARQ]'))
            if n.directory:
                self.check(q,'rx')
                for child in sorted(self.nodes):
                    if child!=q and path.dirname(child)==q: visit(child,depth+1)
        visit(p,0); return '\n'.join(lines)

    def status(self):
        if self.security: self.security.root_only()
        lines=['ALOCACÃO INDEXADA | bloco: %d B | total: %d'%(self.block_size,len(self.disk))]
        lines += [' '.join(f'{i:03}:{"." if b is None else "I" if b[1]=="INODE" else "D"}' for i,b in enumerate(self.disk[start:start+16],start)) for start in range(0,len(self.disk),16)]
        for i,b in enumerate(self.disk):
            if b: lines.append(f'{i:03} {b[1]} {b[0]} ({len(b[2])} B)')
        total=0
        for p,n in self.nodes.items():
            if not n.directory:
                waste=len(n.blocks)*self.block_size-n.size; total+=waste
                lines.append(f'{p}: tamanho={n.size} B; blocos={n.blocks}; fragmentação interna={waste} B')
        lines.append(f'Fragmentação interna total: {total} B | externa: não aplicável (indexada) | compactação: NÃO necessária')
        return '\n'.join(lines)
