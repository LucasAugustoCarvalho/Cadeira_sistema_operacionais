"""RAM híbrida, paginação sob demanda, LRU global e swap simulado."""
class Memory:
    def __init__(self,io,reserved=4096,kernel=1024,frames=8,page=4096):
        self.io=io; self.reserved=reserved; self.page=page; self.static={'kernel':(0,kernel)}; self.frames=[None]*frames; self.tables={}; self.sizes={}; self.swap={}; self.clock=0; self.faults=0; self.events=[]
    def gaps(self):
        end=0; gaps=[]
        for start,size in sorted(self.static.values()):
            if start>end: gaps.append((end,start-end))
            end=start+size
        if end<self.reserved: gaps.append((end,self.reserved-end))
        return gaps
    def allocate(self,pid,size,critical=False):
        if size<=0 or pid in self.sizes: raise ValueError('Alocação inválida')
        if critical:
            kb=(size+1023)//1024
            for start,length in self.gaps():
                if length>=kb: self.static[pid]=(start,kb); break
            else: raise ValueError('Sem região contígua suficiente')
        else: self.tables[pid]={p:None for p in range((size+self.page-1)//self.page)}
        self.sizes[pid]=size
    def compact(self):
        end=0; moves=[]
        for pid,(start,size) in sorted(self.static.items(),key=lambda x:x[1][0]):
            self.static[pid]=(end,size)
            if start!=end: moves.append((pid,start,end))
            end+=size
        return moves
    def release(self,pid):
        self.static.pop(pid,None); self.tables.pop(pid,None); self.sizes.pop(pid,None)
        for i,f in enumerate(self.frames):
            if f and f[0]==pid: self.frames[i]=None
        for key in list(self.swap):
            if key[0]==pid: del self.swap[key]
    def access(self,pid,p,offset=0):
        if not 0<=offset<self.page or p<0 or p*self.page+offset>=self.sizes[pid]: raise ValueError('Endereço inválido')
        if pid in self.static: return {'endereco':self.static[pid][0]*1024+p*self.page+offset,'estado':'FIXO'}
        table=self.tables[pid]; self.clock+=1; i=table[p]; event={'pid':pid,'pagina':p,'estado':'HIT'}
        if i is None:
            self.faults+=1; event['estado']='PAGE FAULT'
            if None in self.frames: i=self.frames.index(None)
            else:
                i=min(range(len(self.frames)),key=lambda j:self.frames[j][2]); old,pg,_=self.frames[i]; self.tables[old][pg]=None; self.swap[(old,pg)]=True; self.io.transfer([128+i],'swap_write'); event['vitima']=(old,pg)
            if (pid,p) in self.swap: self.io.transfer([128+i],'swap_read'); del self.swap[(pid,p)]
            table[p]=i
        self.frames[i]=(pid,p,self.clock); event.update(moldura=i,endereco=self.reserved*1024+i*self.page+offset); self.events.append(event); return event
    def status(self):
        gaps=self.gaps(); free=sum(s for _,s in gaps); largest=max((s for _,s in gaps),default=0)
        return {'reservada_KiB':self.reserved,'ocupacoes_KiB':self.static,'lacunas_KiB':gaps,'livre_KiB':free,'maior_lacuna_KiB':largest,'fragmentacao_externa_KiB':free-largest,'compactacao_recomendada':len(gaps)>1,'molduras':self.frames,'ocupadas':sum(f is not None for f in self.frames),'virtual_bytes':sum(self.sizes[p] for p in self.tables),'fragmentacao_interna_bytes':sum(len(t)*self.page-self.sizes[p] for p,t in self.tables.items()),'swap':list(self.swap),'page_faults':self.faults,'tabelas':self.tables}
