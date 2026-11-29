import unittest
from etapa5 import FullSystem

class TestCPU(unittest.TestCase):
    def setUp(self):
        self.s=FullSystem('demo123',dynamic_kb=8)
        self.s.command('login --user root --password demo123')
    def test_rr_io(self):
        self.s.command('create_process --name A --burst 5ms --priority 1 --syscall "read_disk at 2ms (duration: 4ms)"')
        self.s.command('create_process --name B --burst 4ms --priority 1')
        self.s.command('schedule --quantum 2ms')
        a,b=self.s.cpu.tasks.values()
        self.assertEqual(a.blocked,4)
        self.assertEqual(self.s.cpu.busy,9)
        for p in (a,b): self.assertEqual(p.end-p.arrival,p.used+p.wait+p.blocked)
        self.assertGreater(a.faults,0)
    def test_mutex(self):
        self.s.command('create_process --name T1 --burst 5ms --mutex "lock X at 1ms" --mutex "unlock X at 4ms"')
        self.s.command('create_process --name T2 --burst 4ms --mutex "lock X at 1ms" --mutex "unlock X at 3ms"')
        self.s.command('schedule --quantum 1ms')
        self.assertGreater(self.s.cpu.tasks['T2'].blocked,0)
        self.assertTrue(all(p.end is not None for p in self.s.cpu.tasks.values()))
    def test_priority(self):
        self.s.command('create_process --name Low --burst 3ms --priority 2')
        self.s.command('create_process --name High --burst 2ms --priority 1')
        self.s.command('schedule')
        self.assertEqual(self.s.cpu.tasks['High'].end,2)
        self.assertEqual(self.s.cpu.tasks['Low'].wait,2)
