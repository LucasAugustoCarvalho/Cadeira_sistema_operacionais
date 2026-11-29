"""CPU discreta: uma instrução por ms, prioridades preemptivas e RR."""
from dataclasses import dataclass, field
from collections import defaultdict, deque
import random
from simulador import FSError

@dataclass
class Task:
    name: str
    pid: int
    burst: int
    priority: int
    arrival: int
    owner: str
    events: dict
    state: str = 'NOVO'
    used: int = 0
    wait: int = 0
    blocked: int = 0
    end: int | None = None
    first: int | None = None
    wake: int | None = None
    mutex: str | None = None
    faults: int = 0
    threads: list = field(default_factory=list)

class Scheduler:
    def __init__(self, memory, io, seed=42):
        self.memory, self.io = memory, io
        self.rng = random.Random(seed)
        self.tasks = {}
        self.ready = defaultdict(deque)
        self.time = self.busy = self.switches = 0
        self.current = self.last = None
        self.quantum = 2
        self.slice = 0
        self.locks = {}
        self.waiters = defaultdict(deque)
        self.trace = []

    def emit(self, msg):
        self.trace.append(f'[t={self.time}ms] {msg}')

    def enqueue(self, p):
        p.state = 'PRONTO'
        self.ready[p.priority].append(p.name)

    def add(self, name, burst, priority, owner, events):
        if name in self.tasks or burst <= 0 or priority < 0: raise FSError('Processo, burst ou prioridade inválidos')
        p = Task(name, self.memory.processes[name].pid, burst, priority, self.time, owner, events)
        self.tasks[name] = p
        self.emit(f'PID {p.pid}: NOVO -> PRONTO')
        self.enqueue(p)
        return p

    def release(self, lock, name):
        if self.locks.get(lock) != name: raise FSError('Mutex não pertence à tarefa')
        self.locks.pop(lock)
        while self.waiters[lock]:
            n = self.waiters[lock].popleft()
            p = self.tasks[n]
            if p.state == 'BLOQUEADO' and p.mutex == lock:
                self.locks[lock] = n
                p.mutex = None
                self.enqueue(p)
                self.emit(f'{n}: recebeu mutex {lock} -> PRONTO')
                break

    def finish(self, p):
        p.state = 'CONCLUÍDO'; p.end = self.time
        for lock in list(self.locks):
            if self.locks[lock] == p.name: self.release(lock, p.name)
        self.memory.terminate(p.name)
        self.emit(f'{p.name}: CONCLUÍDO; memória liberada')
        if self.current == p.name: self.current = None

    def step(self):
        for p in self.tasks.values():
            if p.state == 'BLOQUEADO' and p.wake is not None and p.wake <= self.time:
                p.wake = None
                if p.used == p.burst: self.finish(p)
                else: self.enqueue(p)
                self.emit(f'{p.name}: E/S concluída -> {p.state}')
        priorities = [k for k,v in self.ready.items() if v]
        if self.current and priorities and min(priorities) < self.tasks[self.current].priority:
            p = self.tasks[self.current]; p.state = 'PRONTO'; self.ready[p.priority].appendleft(p.name); self.current = None
        if not self.current and priorities:
            self.current = self.ready[min(priorities)].popleft(); self.slice = 0
        p = self.tasks[self.current] if self.current else None
        if p and p.used == p.burst:
            self.finish(p)
            return self.step()
        if p:
            if self.last is not None and self.last != p.name: self.switches += 1
            self.last = p.name
            p.state = 'EXECUTANDO'
            if p.first is None: p.first = self.time
        for q in self.tasks.values():
            if q.state == 'PRONTO': q.wait += 1
            elif q.state == 'BLOQUEADO': q.blocked += 1
        self.time += 1
        if not p:
            self.emit('CPU OCIOSA'); return
        self.busy += 1; self.slice += 1; p.used += 1
        self.emit(f'CPU PID {p.pid} {p.name}: {p.used}/{p.burst}ms')
        m = self.memory.processes[p.name]
        if m.kind == 'normal':
            page = self.rng.randrange(len(m.pages)); before = self.memory.faults
            self.emit(self.memory.translate(p.name, page)); p.faults += self.memory.faults-before
        else: self.emit(f'RAM reservada: endereço {m.start + (p.used-1)%m.size}')
        for event in p.events.get(p.used, []):
            op, value = event
            if op == 'io':
                self.io._record('READ', f'[SYSCALL]/{p.name}', [p.pid % self.io.fs.blocks])
                p.wake = self.time + value; p.state = 'BLOQUEADO'
                self.emit(f'SYSCALL read_disk: EXECUTANDO -> BLOQUEADO até {p.wake}ms')
            elif op == 'lock':
                if value not in self.locks: self.locks[value] = p.name; self.emit(f'{p.name} adquiriu {value}')
                elif self.locks[value] != p.name:
                    p.mutex = value; p.state = 'BLOQUEADO'; self.waiters[value].append(p.name)
                    self.emit(f'{p.name}: BLOQUEADO por mutex {value}')
            elif op == 'unlock':
                if self.locks.get(value) == p.name: self.release(value,p.name)
                else: self.emit(f'{p.name}: liberação de mutex sem posse ignorada')
        if p.state == 'BLOQUEADO': self.current = None
        elif p.used >= p.burst: self.finish(p)
        elif self.slice >= self.quantum:
            self.enqueue(p); self.current = None; self.emit('Quantum expirou -> PRONTO')
        self.emit('RAM: '+ ' | '.join(f'F{i}=PID{k[0]}/P{k[1]} LRU#{self.memory.last_used[k]}' if k else f'F{i}=livre' for i,k in enumerate(self.memory.frames)))

    def run(self, steps=None):
        start = len(self.trace)
        for _ in range(steps if steps is not None else 100000):
            active = [p for p in self.tasks.values() if p.state != 'CONCLUÍDO']
            if not active: break
            if not self.current and not any(self.ready.values()) and not any(p.wake is not None for p in active):
                self.emit('IMPASSE: tarefas aguardando mutex; nenhuma tarefa executável'); break
            self.step()
        return '\n'.join(self.trace[start:])

    def metrics(self):
        lines=['PID | Nome | Estado | Prioridade | Chegada | WT | TAT | Bloqueio | Resposta | Faults']
        done=[]
        for p in self.tasks.values():
            tat = p.end-p.arrival if p.end is not None else None
            if tat is not None: done.append((p.wait,tat))
            lines.append(f'{p.pid} | {p.name} | {p.state} | {p.priority} | {p.arrival} | {p.wait} | {tat if tat is not None else "-"} | {p.blocked} | {p.first-p.arrival if p.first is not None else "-"} | {p.faults}')
        if done: lines.append(f'AWT={sum(x[0] for x in done)/len(done):.2f}ms | ATT={sum(x[1] for x in done)/len(done):.2f}ms')
        lines.append(f'Trocas de contexto={self.switches} | CPU={100*self.busy/max(1,self.time):.2f}% | Tempo={self.time}ms | Throughput={len(done)/max(1,self.time):.3f} processos/ms')
        return '\n'.join(lines)
