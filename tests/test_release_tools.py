"""Package/connection checks using synthetic PE input; no game image or launch."""
from pathlib import Path
import ast, importlib.util, json, os, shutil, subprocess, sys, tempfile, textwrap, unittest, zipfile
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
ENGINE=ROOT/'segagenesisrecomp'
sys.path.insert(0,str(ENGINE/'tests/tools'))
sys.path.insert(0,str(ENGINE/'tools'))
from test_genesis_release import pe
from test_genesis_tcp import Server
from genesis_tcp import request
spec=importlib.util.spec_from_file_location('rka_payload',ROOT/'tools/release/stage_payload.py')
payload=importlib.util.module_from_spec(spec);spec.loader.exec_module(payload)

def head(path):return subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()

def build_fixture(root):
    build=root/'build';build.mkdir()
    pe(build/'RKARecomp.exe',['SDL2.dll','VCRUNTIME140.dll'])
    with (build/'RKARecomp.exe').open('ab') as stream:stream.write(b'Rocket Knight Adventures\0' + b'1.0.3\0')
    shutil.copy2(ENGINE/'runner/external/SDL2/SDL2-2.28.5/lib/x64/SDL2.dll',build/'SDL2.dll')
    pe(build/'VCRUNTIME140.dll')
    fonts=build/'assets/fonts';fonts.mkdir(parents=True)
    shutil.copy2(ROOT/'recomp-ui/assets/common/fonts/LatoLatin-Regular.ttf',fonts)
    images=build/'assets/img';images.mkdir()
    shutil.copy2(ROOT/'boxart.tga',images/'boxart.tga')
    info=dict(version='1.0.3',trace='OFF',reverse_debug='OFF',dev_trace='OFF',system='Windows',source_commit=head(ROOT),engine_commit=head(ENGINE),ui_commit=head(ROOT/'recomp-ui'))
    (build/'build-info.json').write_text(json.dumps(info))
    return build,info

@unittest.skipUnless(os.name=='nt','Windows release wrapper')
class ReleaseTests(unittest.TestCase):
    def test_actual_wrapper_and_title_layout(self):
        with tempfile.TemporaryDirectory(prefix='rka-release-') as work:
            build,_=build_fixture(Path(work))
            result=subprocess.run(['powershell.exe','-NoProfile','-File',str(ROOT/'tools/make_release.ps1'),'-Version','1.0.3','-BuildDir',str(build),'-Python',sys.executable,'-RuntimeBinDir',str(build)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            self.assertEqual(result.returncode,0,result.stdout)
            archive=ROOT/'release-stage/RocketKnightAdventuresRecomp-windows-x64-v1.0.3.zip'
            with zipfile.ZipFile(archive) as packaged:
                names=packaged.namelist()
                for required in ['RKARecomp.exe','SDL2.dll','VCRUNTIME140.dll','LICENSE','PERMISSIONS.md','build-info.json','docs/PLAYER_FEEDBACK.md','tools/replay_diagnostic.py','licenses/LuaCoco.txt','assets/fonts/LatoLatin-Regular.ttf','assets/img/boxart.tga']:
                    self.assertIn(required,names)
                self.assertFalse(any('\\' in name or name.startswith('/') or '..' in Path(name).parts for name in names))
                self.assertFalse(any(Path(name).suffix.lower() in ('.bin','.gen','.smd','.srm','.sav','.log') for name in names))
                self.assertEqual(packaged.read('RKARecomp.exe'),(build/'RKARecomp.exe').read_bytes())
                self.assertEqual(json.loads(packaged.read('build-info.json'))['engine_commit'],head(ENGINE))

    def test_existing_production_and_provenance_guards(self):
        with tempfile.TemporaryDirectory(prefix='rka-guards-') as work:
            root=Path(work);build,info=build_fixture(root)
            for field,value in [('trace','ON'),('reverse_debug','ON'),('dev_trace','ON'),('engine_commit','0'*40),('source_commit','0'*40),('ui_commit','0'*40),('version','9.9.9')]:
                (build/'build-info.json').write_text(json.dumps(dict(info,**{field:value})))
                with self.subTest(field=field),self.assertRaises(AssertionError):payload.stage(build,root/field,'1.0.3')
            (build/'build-info.json').write_text(json.dumps(info))
            forbidden=build/'assets/retail.bin';forbidden.write_bytes(b'synthetic forbidden fixture')
            with self.assertRaises(AssertionError):payload.stage(build,root/'forbidden','1.0.3')
            forbidden.unlink()
            font=build/'assets/fonts/LatoLatin-Regular.ttf';font.rename(font.with_suffix('.held'))
            with self.assertRaises(AssertionError):payload.stage(build,root/'missing-font','1.0.3')

class ConnectionTests(unittest.TestCase):
    def query_function(self,transport):
        module=ast.parse((ROOT/'tools/capture_rka.py').read_text())
        function=next(node for node in ast.walk(module) if isinstance(node,ast.FunctionDef) and node.name=='query')
        scope=dict(process=mock.Mock(poll=lambda:None),port=1234,request=transport,time=mock.Mock())
        exec(compile(ast.Module(body=[function],type_ignores=[]),str(ROOT/'tools/capture_rka.py'),'exec'),scope)
        return scope

    def test_capture_query_retries_transport_without_process_control(self):
        transport=mock.Mock(side_effect=[ConnectionRefusedError('fixture retry'),dict(ok=True,width=398)])
        scope=self.query_function(transport)
        self.assertEqual(scope['query']('custom_video'),dict(ok=True,width=398))
        self.assertEqual(transport.call_count,2)
        transport.assert_called_with(1234,dict(id=1,cmd='custom_video'),timeout=5)
        self.assertFalse(scope['process'].kill.called)
        self.assertFalse(scope['process'].terminate.called)

    def test_capture_query_uses_shared_frame_connection(self):
        def handler(client):
            self.assertEqual(json.loads(client.makefile('rb').readline()),dict(id=1,cmd='custom_video_history',since=9))
            reply=json.dumps(dict(ok=True,history='x'*90000)).encode()+b'\n'
            client.sendall(reply[:200]);client.sendall(reply[200:])
        with Server(handler) as server:
            scope=self.query_function(request);scope['port']=server.port
            self.assertEqual(len(scope['query']('custom_video_history',since=9)['history']),90000)

if __name__=='__main__':unittest.main()
