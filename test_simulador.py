import unittest
import hashlib
from cryptography.fernet import InvalidToken
from etapa3 import derive_key
from web_bridge import BrowserTerminal
from main import OS
class Tests(unittest.TestCase):
    def test_fs(self):
        o=OS(1); f=o.fs; f.create('/a',True);f.cd('/a');f.create('x',data=b'x'*10240); self.assertEqual(len(f.nodes['/a/x'].blocks),3);self.assertIn('2048 B',f.status());f.rename('x','y');self.assertEqual(f.read('y'),b'x'*10240);f.delete('y')
    def test_io(self):
        o=OS(2); o.io.head=53; self.assertEqual(o.io.schedule([98,183,37,122,14])['deslocamento'],208);o.fs.create('/x',data=b'a'*8000);o.io.raid.fail(1);self.assertEqual(o.fs.read('/x'),b'a'*8000);o.io.raid.rebuild(1);o.io.medium='SSD';o.fs.write('/x',b'hi');self.assertTrue(o.io.wear)
    def test_security(self):
        o=OS(3);s=o.security;f=o.fs;f.create('/x',data=b'secret');s.chmod('/x',0o600);s.add_group('dev');s.add_user('u','p','dev');s.login('u','p');self.assertRaises(PermissionError,f.read,'/x');s.login('root','root');s.encrypt('/x','key');self.assertNotEqual(f.raw('/x'),b'secret');s.decrypt('/x','key');self.assertEqual(f.read('/x'),b'secret');f.write('/x',b'MALWARE_TEST');self.assertIn('ASSINATURA',s.scan()[0][1])
    def test_web_without_hashlib_pbkdf2(self):
        original = hashlib.pbkdf2_hmac
        salt = bytes(range(16))
        expected = original('sha256', b'senha', salt, 200000)
        del hashlib.pbkdf2_hmac
        try:
            self.assertEqual(derive_key('senha', salt), expected)
            for stage in range(1, 6):
                t = BrowserTerminal(stage)
                self.assertIn('help', t.execute('help'))
            s = t.os.security
            f = t.os.fs
            s.add_group('dev'); s.add_user('carlos','senha','dev')
            self.assertRaises(PermissionError, s.login, 'carlos', 'errada')
            s.login('carlos','senha'); s.login('root','root')
            f.create('/segredo', data=b'conteudo')
            s.encrypt('/segredo','chave')
            self.assertRaises(InvalidToken,s.decrypt,'/segredo','errada')
            s.decrypt('/segredo','chave')
            self.assertEqual(f.read('/segredo'),b'conteudo')
        finally:
            hashlib.pbkdf2_hmac = original
    def test_memory(self):
        m=OS(4).memory;m.allocate('a',512*1024,True);m.allocate('b',1024*1024,True);m.allocate('c',512*1024,True);m.release('b');self.assertEqual(m.status()['maior_lacuna_KiB'],1024);m.compact();self.assertEqual(m.status()['maior_lacuna_KiB'],2048);m.allocate('p',40960)
        for i in range(9):m.access('p',i)
        self.assertIn(('p',0),m.swap);self.assertEqual(m.access('p',0)['estado'],'PAGE FAULT')
    def test_cpu(self):
        c=OS().scheduler;c.create('a',8,1,syscalls={3:4});c.create('b',5,2);c.create('c',4,1);c.run();self.assertEqual(c.busy,17)
        for p in c.processes.values():self.assertEqual(p.finish-p.arrival,p.wait+p.blocked+p.used)
    def test_threads(self):
        c=OS().scheduler; parent=c.create('parent',4,1,actions={0:('lock','x'),3:('unlock','x')}); tid=c.create_thread(parent,'T2',2,{0:('lock','x')});c.run();self.assertEqual(c.processes[tid].address_space,parent);self.assertTrue(any('MUTEX BLOQUEADO' in e for e in c.trace));self.assertNotIn(parent,c.memory.sizes)
    def test_mutex(self):
        c=OS().scheduler;c.create('a',4,1,actions={0:('lock','x'),3:('unlock','x')});c.create('b',2,1,actions={0:('lock','x')});c.run();self.assertTrue(any('MUTEX BLOQUEADO' in e for e in c.trace))
if __name__=='__main__':unittest.main()
