from main import OS
import argparse,pprint
p=argparse.ArgumentParser();p.add_argument('--stage',type=int,choices=range(1,6),default=5); a=p.parse_args(); o=OS(a.stage); f=o.fs
f.create('/sistema',True); f.create('/sistema/logs',True); f.create('/sistema/logs/app.log',data=b'A'*10240); print(f.tree()); print(f.status())
if o.io:
    o.io.head=53; print(o.io.schedule([98,183,37,122,14])); o.io.raid.fail(1); assert f.read('/sistema/logs/app.log')==b'A'*10240; o.io.raid.rebuild(1); print('RAID reconstruído')
if o.security:
    s=o.security;s.add_group('devs');s.add_user('carlos','demo','devs');s.chmod('/sistema/logs/app.log',0o600);s.login('carlos','demo')
    try:f.read('/sistema/logs/app.log')
    except PermissionError as e:print(e)
    s.login('root','root');s.encrypt('/sistema/logs/app.log','demo');print(s.scan());s.decrypt('/sistema/logs/app.log','demo')
if o.memory:
    m=o.memory;m.allocate('driver',512*1024,True);m.allocate('net',1024*1024,True);m.allocate('crypto',512*1024,True);m.release('net');pprint.pprint(m.status());print(m.compact());m.allocate('app',40960)
    for pg in range(10):print(m.access('app',pg))
    print(m.access('app',0));m.release('app')
if o.scheduler:
    c=o.scheduler;c.create('Web',8,1,32768,syscalls={3:4});c.create('Render',5,2,32768,syscalls='random');c.create('Outro',4,1,32768);pprint.pprint(c.run());pprint.pprint(c.metrics())
