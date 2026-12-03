"""Terminal integrado. Execute python main.py --stage 1..5."""
import argparse,shlex,pprint,getpass
from etapa1 import FileSystem
from etapa2 import DiskIO
from etapa3 import Security
from etapa4 import Memory
from etapa5 import Scheduler
class OS:
    def __init__(self,stage=5):
        self.stage=stage; self.fs=FileSystem(); self.io=DiskIO() if stage>=2 else None; self.fs.io=self.io
        self.security=Security(self.fs) if stage>=3 else None
        self.memory=Memory(self.io) if stage>=4 else None
        self.scheduler=Scheduler(self.memory,self.io,self.security) if stage>=5 else None
    def root(self):
        if self.security:self.security.root_only()
    def execute(self,line):
        cmd,*a=shlex.split(line); f=self.fs; s=self.security; m=self.memory; cpu=self.scheduler; io=self.io
        if cmd=='help':return HELP
        if cmd=='mkdir':return f.create(a[0],True)
        if cmd=='create':return f.create(a[0],data=bytes(int(a[1])) if len(a)>1 else b'')
        if cmd=='write_file':return f.write(a[0],a[1].encode())
        if cmd=='read_file':return f.read(a[0])
        if cmd=='rm':return f.delete(a[0])
        if cmd=='mv':return f.rename(*a)
        if cmd=='cd':return f.cd(a[0])
        if cmd=='tree':return f.tree(*a)
        if cmd=='fs_status':return f.status()
        if cmd=='pwd':return f.cwd
        if io:
            if cmd=='io_status':self.root(); return io.log
            if cmd=='disk_schedule':self.root(); io.head=int(a[0]); return io.schedule(list(map(int,a[1:])))
            if cmd=='disk_algorithm':
                self.root(); assert a[0] in ('SSTF','FCFS'); io.algorithm=a[0]; return io.algorithm
            if cmd=='medium':
                self.root(); assert a[0] in ('HDD','SSD'); io.medium=a[0]; return io.medium
            if cmd=='ssd_status':self.root(); return {'mapa':io.ssd_map,'desgaste':io.wear}
            if cmd=='raid_fail':self.root(); return io.raid.fail(int(a[0]))
            if cmd=='raid_rebuild':self.root(); return io.raid.rebuild(int(a[0]))
            if cmd=='raid_status':self.root(); return {'falhas':io.raid.failed,'stripes_por_disco':[sorted(d) for d in io.raid.disks]}
        if s:
            if cmd=='groupadd':return s.add_group(a[0])
            if cmd=='useradd':return s.add_user(a[0],getpass.getpass('Senha: '),a[1])
            if cmd=='login':return s.login(a[0],getpass.getpass('Senha: '))
            if cmd=='whoami':return (s.user,s.mode)
            if cmd=='chmod':return s.chmod(a[0],int(a[1],8))
            if cmd=='chown':return s.chown(*a)
            if cmd=='encrypt_file':return s.encrypt(a[0],getpass.getpass('Chave: '))
            if cmd=='decrypt_file':return s.decrypt(a[0],getpass.getpass('Chave: '))
            if cmd=='antivirus_scan':return s.scan(*a)
            if cmd=='audit':self.root(); return s.audit
        if m:
            if cmd=='memory_status':self.root(); return m.status()
            if cmd=='memory_compact':self.root(); return m.compact()
            if cmd=='mem_create':self.root(); return m.allocate(a[0],int(a[1]),len(a)>2 and a[2]=='critical')
            if cmd=='mem_release':self.root(); return m.release(a[0])
            if cmd=='translate_address':self.root(); return m.access(a[0],int(a[1]),int(a[2]) if len(a)>2 else 0)
        if cpu:
            if cmd=='create_process':
                calls='random' if len(a)>5 and a[5]=='random' else dict(tuple(map(int,x.split(':'))) for x in a[5].split(',')) if len(a)>5 else {}
                return cpu.create(a[0],int(a[1]),int(a[2]),int(a[3]),a[4]=='critical',calls)
            if cmd=='schedule':self.root(); cpu.quantum=int(a[0]); return cpu.run(int(a[1]) if len(a)>1 else None)
            if cmd=='thread_create':
                actions={int(t):(op,key) for t,op,key in (x.split(':') for x in a[3].split(','))} if len(a)>3 else {}
                return cpu.create_thread(int(a[0]),a[1],int(a[2]),actions)
            if cmd=='mutex_action':
                self.root(); target=cpu.processes[int(a[0])]; target.actions[int(a[1])]=(a[2],a[3]); return target.actions
            if cmd=='metrics':self.root(); return cpu.metrics()
        raise ValueError('Comando desconhecido ou indisponível nesta etapa')
HELP='''Etapa 1: mkdir CAMINHO | create CAMINHO [BYTES] | write_file CAMINHO "TEXTO" | read_file CAMINHO | rm CAMINHO | mv ORIGEM DESTINO | cd CAMINHO | pwd | tree [CAMINHO] | fs_status
Etapa 2: io_status | disk_schedule CABECA TRILHAS... | disk_algorithm SSTF/FCFS | medium HDD/SSD | ssd_status | raid_fail DISCO | raid_rebuild DISCO | raid_status
Etapa 3: groupadd GRUPO | useradd USUARIO GRUPO | login USUARIO | whoami | chmod CAMINHO OCTAL | chown CAMINHO USUARIO GRUPO | encrypt_file CAMINHO | decrypt_file CAMINHO | antivirus_scan [CAMINHO] | audit
Etapa 4: mem_create ID BYTES [critical] | mem_release ID | translate_address ID PAGINA [OFFSET] | memory_status | memory_compact
Etapa 5: create_process NOME BURST PRIORIDADE BYTES normal/critical [3:4,5:2 ou random] | schedule QUANTUM [PASSOS] | thread_create PID NOME BURST [0:lock:buffer,2:unlock:buffer] | mutex_action PID INSTRUCAO lock/unlock NOME | metrics
help | exit'''
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--stage',type=int,choices=range(1,6),default=5); args=parser.parse_args(); os=OS(args.stage)
    print(f'Simulador SO | Etapa {args.stage} | help para comandos')
    while True:
        try:
            line=input(f'{os.fs.cwd}> ').strip()
            if line in ('exit','quit'):break
            if not line:continue
            result=os.execute(line)
            if result is not None: print(result) if isinstance(result,str) else pprint.pprint(result)
        except (EOFError,KeyboardInterrupt):break
        except Exception as e:print(f'ERRO: {e}')
