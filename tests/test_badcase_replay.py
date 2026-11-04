import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('replay',Path(__file__).resolve().parents[1]/'scripts/replay_badcases.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)

class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'repo';self.root.mkdir();(self.root/'badcases').mkdir()
        self.assets={}
        for name in ['brief.txt','ref.png','first.png','second.png','qa.json']:
            p=self.root/name;p.write_bytes(('test '+name).encode())
            self.assets[name]={'bytes':p.stat().st_size,'sha256':r.sha256(p)}
        run={'id':'first','parent_ids':[],'output':'first.png','inputs':['ref.png'],
             'prompt':'<script>must be escaped</script>','model':None,'seed':None,'parameters':{},
             'engine':'unknown','unknowns':['model unrecorded'],'reason':'wrong hem',
             'status':'known_defect','judged_by':'operator','evidence':['qa.json']}
        child={**run,'id':'second','output':'second.png','parent_ids':['first'],'inputs':['first.png','ref.png']}
        self.data={'schema_version':1,'replay_mode':'recorded_artifacts','assets':self.assets,
                   'cases':[{'id':'test-case','brief':'brief.txt','reference_assets':['ref.png'],
                             'scope_note':'fixture','runs':[run,child]}]}
        self.write()
    def write(self):
        (self.root/r.CATALOG).write_text(json.dumps(self.data))
    def test_offline_deterministic_portable_replay(self):
        with patch.object(socket,'socket',side_effect=AssertionError('network forbidden')):
            data=r.load_catalog(self.root)
            a=Path(self.tmp.name)/'a';b=Path(self.tmp.name)/'b'
            r.replay(self.root,data,data['cases'],a);r.replay(self.root,data,data['cases'],b)
            for f in a.rglob('*'):
                if f.is_file():self.assertEqual(f.read_bytes(),(b/f.relative_to(a)).read_bytes())
            exported=r.load_catalog(a);self.assertEqual(len(r.verify(a,exported,exported['cases'])),5)
            text=(a/'index.html').read_text();self.assertIn('&lt;script&gt;',text);self.assertNotIn('<script>',text)
            requests=json.loads((a/'requests.json').read_text());self.assertIsNone(requests[0]['seed'])
            self.assertFalse(requests[0]['inference_supported'])
    def test_corruption_missing_and_lfs_fail_before_output(self):
        for mode in ['corrupt','missing','lfs']:
            with self.subTest(mode=mode):
                p=self.root/'ref.png';p.write_bytes(b'corrupt')
                if mode=='missing':p.unlink()
                if mode=='lfs':p.write_text('version https://git-lfs.github.com/spec/v1\noid sha256:abc\n')
                dest=Path(self.tmp.name)/mode
                with self.assertRaises(ValueError):r.replay(self.root,self.data,self.data['cases'],dest)
                self.assertFalse(dest.exists())
    def test_no_overwrite(self):
        dest=Path(self.tmp.name)/'existing';dest.mkdir();(dest/'review.json').write_text('keep')
        with self.assertRaises(FileExistsError):r.replay(self.root,self.data,self.data['cases'],dest)
        self.assertEqual((dest/'review.json').read_text(),'keep')
    def test_traversal_and_symlink(self):
        for name in ['../escape','/tmp/file','http://example.com/x','a\\..\\x']:
            with self.assertRaises(ValueError):r.safe_path(self.root,name)
        (self.root/'outside').symlink_to(Path(self.tmp.name))
        with self.assertRaises(ValueError):r.safe_path(self.root,'outside/file')
    def test_revision_edges(self):
        self.data['cases'][0]['runs'][1]['parent_ids']=[];self.write()
        with self.assertRaisesRegex(ValueError,'explicit parent'):r.load_catalog(self.root)
        self.data['cases'][0]['runs'][1]['parent_ids']=['second'];self.write()
        with self.assertRaisesRegex(ValueError,'precede'):r.load_catalog(self.root)
    def test_cli_unknown_case_nonzero(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(r.main(['verify','--root',str(self.root),'--case','missing']),2)
    def test_duplicate_and_unregistered(self):
        self.data['cases'].append(copy.deepcopy(self.data['cases'][0]));self.write()
        with self.assertRaisesRegex(ValueError,'duplicate case'):r.load_catalog(self.root)
        self.data['cases'].pop();del self.data['assets']['qa.json'];self.write()
        with self.assertRaisesRegex(ValueError,'Unregistered'):r.load_catalog(self.root)

if __name__=='__main__':unittest.main()
