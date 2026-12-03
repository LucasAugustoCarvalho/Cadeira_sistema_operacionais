"""Escalonador discreto de CPU, prioridade preemptiva e RR por nível."""
from dataclasses import dataclass,field
from collections import deque
import random
@dataclass
class Process:
    pid:int; name:str; burst:int; priority:int; size:int; critical:bool; arrival:int; syscalls:dict; owner:str
    state:str='NOVO'; used:int=0; wait:int=0; blocked:int=0; until:int=0; finish:int|None=None; mutex_wait:str|None=None; actions:dict=field(default_factory=dict)
class Scheduler:
    def __init__(self,memory,io,security,quantum=2):
        self.memory=memory; self.io=io; self.security=security; self.quantum=quantum; self.time=0; self.processes={}; self.ready={}; self.current=None; self.slice=0; self.trace=[]; self.switches=0; self.last=None; self.busy=0; self.random=random.Random(42); self.mutex={}
    def enqueue(self,p):
        p.state='PRONTO'; self.ready.setdefault(p.priority,deque()).append(p.pid)
    def create(self,name,burst,priority,size=32768,critical=False,syscalls=None,actions=None):
        if critical:self.security.root_only()
        if min(burst,priority,size)<=0: raise ValueError('Parâmetros positivos obrigatórios')
        pid=101+len(self.processes); calls={self.random.randrange(1,burst):3} if syscalls=='random' and burst>1 else {} if syscalls=='random' else dict(syscalls or {})
        if any(not 0<t<burst or d<=0 for t,d in calls.items()): raise ValueError('Syscall fora do burst ou duração inválida')
        p=Process(pid,name,burst,priority,size,critical,self.time,calls,self.security.user,actions=actions or {}); self.memory.allocate(pid,size,critical); self.processes[pid]=p; self.trace.append((self.time,pid,'NOVO')); self.enqueue(p); return pid
    def create_thread(self,parent,name,burst,actions=None):
        base=self.processes[parent]
        if base.finish is not None: raise ValueError('Processo encerrado')
        if self.security.user not in ('root',base.owner): raise PermissionError('Processo de outro usuário')
        pid=101+len(self.processes)
        p=Process(pid,name,burst,base.priority,base.size,base.critical,self.time,{},base.owner,actions=actions or {})
        if burst<=0: raise ValueError('Burst inválido')
        p.address_space=getattr(base,'address_space',parent)
        self.processes[pid]=p; self.trace.append((self.time,pid,'NOVA THREAD',parent)); self.enqueue(p); return pid
    def release_mutex(self,pid,key):
        if self.mutex.get(key)!=pid: return
        del self.mutex[key]
        for p in self.processes.values():
            if p.mutex_wait==key: p.mutex_wait=None; self.enqueue(p); break
    def step(self):
        for p in self.processes.values():
            if p.state=='BLOQUEADO' and p.mutex_wait is None and p.until<=self.time: self.enqueue(p)
        priorities=[k for k,q in self.ready.items() if q]
        if self.current is not None and priorities and min(priorities)<self.processes[self.current].priority:
            p=self.processes[self.current]; p.state='PRONTO'; self.ready[p.priority].appendleft(p.pid); self.current=None
        if self.current is None and priorities:
            self.current=self.ready[min(priorities)].popleft(); self.slice=0
        pid=self.current
        if pid!=self.last and pid is not None and self.last is not None:self.switches+=1
        self.last=pid
        if pid is not None:
            p=self.processes[pid]; p.state='EXECUTANDO'
            action=p.actions.get(p.used)
            if action:
                op,key=action
                if op=='lock' and key in self.mutex and self.mutex[key]!=pid:
                    p.state='BLOQUEADO'; p.mutex_wait=key; self.current=None; self.trace.append((self.time,pid,'MUTEX BLOQUEADO',key)); pid=None
                elif op=='lock': self.mutex[key]=p.pid
                elif op=='unlock': self.release_mutex(p.pid,key)
        for q in self.processes.values():
            if q.state=='PRONTO':q.wait+=1
            elif q.state=='BLOQUEADO':q.blocked+=1
        if pid is not None:
            p=self.processes[pid]; page=self.random.randrange((p.size+self.memory.page-1)//self.memory.page); event=self.memory.access(getattr(p,"address_space",pid),page); p.used+=1; self.slice+=1; self.busy+=1; self.trace.append((self.time,pid,event))
            if p.used==p.burst:
                p.state='CONCLUÍDO'; p.finish=self.time+1; self.current=None
                space=getattr(p,"address_space",pid)
                if not any(q.finish is None and getattr(q,"address_space",q.pid)==space for q in self.processes.values()): self.memory.release(space)
                for key in list(self.mutex): self.release_mutex(pid,key)
            elif p.used in p.syscalls:
                p.state='BLOQUEADO'; p.until=self.time+1+p.syscalls.pop(p.used); self.io.transfer([self.random.randrange(128)],'syscall'); self.current=None; self.trace.append((self.time+1,pid,'SYSCALL',p.until))
            elif self.slice>=self.quantum: self.enqueue(p); self.current=None
        self.time+=1
    def run(self,steps=None):
        self.security.root_only(); start=len(self.trace)
        if self.quantum<=0: raise ValueError('Quantum inválido')
        for _ in range(steps if steps is not None else 100000):
            if all(p.finish is not None for p in self.processes.values()):break
            active=[p for p in self.processes.values() if p.finish is None]
            if active and all(p.mutex_wait is not None for p in active): raise RuntimeError('Deadlock de mutex')
            self.step()
        return self.trace[start:]
    def metrics(self):
        rows=[{'pid':p.pid,'nome':p.name,'estado':p.state,'WT':p.wait,'TAT':None if p.finish is None else p.finish-p.arrival,'bloqueado':p.blocked,'CPU':p.used} for p in self.processes.values()]; done=[r for r in rows if r['TAT'] is not None]
        return {'processos':rows,'AWT':sum(r['WT'] for r in done)/len(done) if done else None,'ATT':sum(r['TAT'] for r in done)/len(done) if done else None,'trocas':self.switches,'CPU_percent':100*self.busy/self.time if self.time else 0,'tempo':self.time}
