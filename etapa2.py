"""E/S de disco: SSTF, FCFS, SSD e RAID 5 com paridade rotativa."""
class RAID5:
    def __init__(self, disks=3, block_size=4096):
        if disks<3: raise ValueError('RAID 5 exige >=3 discos')
        self.disks=[{} for _ in range(disks)]; self.failed=set(); self.block_size=block_size
    def xor(self, blocks):
        out=bytearray(self.block_size)
        for b in blocks:
            for i,v in enumerate(b): out[i]^=v
        return bytes(out)
    def layout(self,block):
        stripe,slot=divmod(block,len(self.disks)-1); parity=stripe%len(self.disks)
        data=[i for i in range(len(self.disks)) if i!=parity]
        return stripe,data[slot],parity
    def get(self,d,s):
        if len(self.failed)>1: raise ValueError('RAID 5 indisponível: múltiplas falhas')
        zero=bytes(self.block_size)
        if d not in self.failed: return self.disks[d].get(s,zero)
        return self.xor(self.disks[i].get(s,zero) for i in range(len(self.disks)) if i!=d)
    def write(self,block,data):
        s,d,p=self.layout(block); data=data.ljust(self.block_size,b'\0')
        values={i:self.get(i,s) for i in range(len(self.disks)) if i!=p}; values[d]=data
        if d not in self.failed: self.disks[d][s]=data
        if p not in self.failed: self.disks[p][s]=self.xor(values.values())
    def read(self,block):
        s,d,_=self.layout(block); return self.get(d,s)
    def fail(self,d):
        if not 0<=d<len(self.disks): raise ValueError('Disco inválido')
        self.failed.add(d); self.disks[d].clear()
    def rebuild(self,d):
        if self.failed!={d}: raise ValueError('Reconstrução requer exatamente um disco falho')
        stripes=set().union(*(x.keys() for x in self.disks))
        self.disks[d]={s:self.get(d,s) for s in stripes}; self.failed.remove(d)

class DiskIO:
    def __init__(self, block_size=4096, algorithm='SSTF'):
        self.head=0; self.algorithm=algorithm; self.raid=RAID5(block_size=block_size); self.log=[]; self.wear={}; self.ssd_map={}; self.medium='HDD'; self.queue=[]
    def schedule(self,tracks):
        pending=list(tracks); start=self.head; order=[]; movement=0
        while pending:
            t=min(pending,key=lambda x:abs(x-self.head)) if self.algorithm=='SSTF' else pending[0]
            pending.remove(t); movement+=abs(t-self.head); self.head=t; order.append(t)
        return {'inicio':start,'ordem':order,'deslocamento':movement}
    def transfer(self,blocks,action,disk=None):
        if self.medium=='HDD': result=self.schedule(blocks)
        else:
            result={'ordem':list(blocks),'deslocamento':0,'SSD':True}
            if action=='write':
                for b in blocks:
                    old=self.ssd_map.get(b); used=set(self.ssd_map.values())-{old}; candidates=[i for i in range(512) if i not in used]
                    if not candidates: raise ValueError('SSD cheio')
                    p=min(candidates,key=lambda i:(self.wear.get(i,0),i)); self.ssd_map[b]=p; self.wear[p]=self.wear.get(p,0)+1
        if disk is not None:
            for b in blocks:
                if action=='write': self.raid.write(b,disk[b][2] if disk[b] else b'')
                elif action=='read':
                    expected=disk[b][2] if disk[b] else b''
                    if self.raid.read(b)[:len(expected)]!=expected: raise ValueError('Divergência entre RAID e disco lógico')
        result['acao']=action; self.log.append(result); return result
