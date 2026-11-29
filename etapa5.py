"""Integração das cinco etapas."""
import re, shlex
from etapa4 import CompleteSystem, main as old_main
import etapa4
from process_scheduler import Scheduler
from simulador import FSError, parse_size

class FullSystem(CompleteSystem):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.cpu=Scheduler(self.memory,self.security.system)
    def command(self,line,password_prompt=None):
        args=shlex.split(line)
        if not args: return ''
        cmd,*a=args
        def opt(k,d=None): return a[a.index(k)+1] if k in a else d
        def ms(v): return int(v.removesuffix('ms'))
        if cmd=='help': return super().command(line,password_prompt)+'\nETAPA 5: create_process --name N --burst 8ms --priority 1 [--size 32KB] [--syscall "read_disk at 3ms (duration: 4ms)"] [--mutex "lock Buffer at 1ms"] [--mutex "unlock Buffer at 4ms"] | schedule --algorithm Priority_RR --quantum 2ms | run_simulation --steps 3 | process_status | metrics'
        if cmd=='create_process' and '--burst' in a:
            self.security._logged(); name=opt('--name'); kind=opt('--type','normal'); burst=ms(opt('--burst')); priority=int(opt('--priority','2'))
            if kind=='critical': self.security._root(cmd)
            if not name or name in self.cpu.tasks or burst<=0 or priority<0: raise FSError('Perfil inválido')
            events={}
            def add(t,op,v):
                if not 1<=t<=burst: raise FSError('Evento fora do burst')
                events.setdefault(t,[]).append((op,v))
            for i,k in enumerate(a):
                if k=='--syscall':
                    spec=a[i+1]
                    if spec=='random': add(self.cpu.rng.randint(1,burst),'io',self.cpu.rng.randint(1,4))
                    else:
                        m=re.fullmatch(r'read_disk at (\d+)ms \(duration: (\d+)ms\)',spec)
                        if not m or int(m[2])<1: raise FSError('Syscall inválida')
                        add(int(m[1]),'io',int(m[2]))
                if k=='--mutex':
                    m=re.fullmatch(r'(lock|unlock) (\S+) at (\d+)ms',a[i+1])
                    if not m: raise FSError('Evento mutex inválido')
                    add(int(m[3]),m[1],m[2])
            if any(len(v)>1 for v in events.values()): raise FSError('Use um evento por instante de CPU')
            result=self.memory.create(name,parse_size(opt('--size','32KB')),kind)
            p=self.cpu.add(name,burst,priority,self.security.current,events)
            self.security._log(cmd,name)
            return result+f'\nPID {p.pid} NOVO -> PRONTO | burst={burst}ms | prioridade={priority} | eventos={events}'
        if cmd in ('schedule','run_simulation','process_status','metrics'):
            self.security._logged()
            # CPU global e métricas são operações administrativas.
            self.security._root(cmd)
            if cmd in ('metrics','process_status'): return self.cpu.metrics()
            if opt('--algorithm','Priority_RR')!='Priority_RR': raise FSError('Algoritmo disponível: Priority_RR')
            if '--process' in a: raise FSError('CPU global: omita --process para respeitar as filas')
            q=ms(opt('--quantum',str(self.cpu.quantum))); steps=int(opt('--steps','100000' if cmd=='schedule' else '1'))
            if q<=0 or steps<=0: raise FSError('Quantum e passos devem ser positivos')
            self.cpu.quantum=q
            return self.cpu.run(steps)+'\n'+self.cpu.metrics()
        if cmd=='terminate_process' and opt('--name') in self.cpu.tasks: raise FSError('Processo escalonado: execute até concluir')
        return super().command(line,password_prompt)

if __name__=='__main__':
    etapa4.CompleteSystem=FullSystem
    old_main()
