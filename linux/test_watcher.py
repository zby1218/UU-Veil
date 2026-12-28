import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import watcher

class TestSession(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.latch=self.root/'handled'
        self.s=watcher.Sessions(self.latch)
        self.send={'4690-90516'}
    def test_arrival_then_no_retrigger_after_manual_restore(self):
        self.assertFalse(self.s.observe(set(),set(),1))
        self.assertFalse(self.s.observe(self.send,set(),2))
        self.assertTrue(self.s.observe(self.send,self.send,3))
        for i in range(4,105):
            self.assertFalse(self.s.observe(self.send,self.send,i))
        self.assertFalse(self.s.observe(self.send,set(),105))
        self.assertFalse(self.s.observe(self.send,self.send,106))
    def test_manual_first(self):
        mark=self.root/'active'
        mark.touch()
        with patch.object(watcher,'MARK',mark),patch.object(watcher.subprocess,'run') as ctl:
            self.assertTrue(self.s.observe(self.send,self.send,1))
            self.assertEqual(watcher.activate(),'already')
            self.assertFalse(self.s.observe(set(),set(),2))
            self.assertFalse(self.s.observe(set(),set(),4))
            self.assertTrue(mark.exists())
            ctl.assert_not_called()
    def test_restore_mid_session_and_restart(self):
        self.assertTrue(self.s.observe(self.send,self.send,1))
        self.s=watcher.Sessions(self.latch)
        self.assertFalse(self.s.observe(self.send,self.send,2))
        self.assertFalse(self.s.observe(set(),set(),3))
        self.assertFalse(self.s.observe(self.send,self.send,3.3))
        self.assertFalse(self.s.observe(set(),set(),4))
        self.assertFalse(self.s.observe(set(),set(),5.2))
        self.assertTrue(self.s.observe(self.send,self.send,6))
    def test_fast_reconnect(self):
        self.assertTrue(self.s.observe(self.send,self.send,1))
        new={'4690-90777'}
        self.assertTrue(self.s.observe(new,new,1.3))
        self.assertFalse(self.s.observe(new,new,1.5))
    def test_observed_threads(self):
        p=self.root/'4690'
        p.mkdir()
        (p/'comm').write_text('uuyc_server\n')
        d=p/'task'
        d.mkdir()
        def add(tid,name):
            path=d/str(tid)
            path.mkdir()
            (path/'comm').write_text(name+'\n')
        with patch.object(watcher,'PROC',self.root):
            add(4690,'uuyc_server')
            add(4934,'Streamer IO')
            self.assertEqual(watcher.sample(4690),(set(),False))
            add(90516,'rtp_send_contro')
            self.assertEqual(watcher.sample(4690),(self.send,False))
            add(90548,'XShmCapture')
            self.assertEqual(watcher.sample(4690),(self.send,True))
            (p/'comm').write_text('uuyc\n')
            self.assertEqual(watcher.sample(4690),(set(),False))
if __name__=='__main__':unittest.main()
