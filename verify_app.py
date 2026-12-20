"""Tests for the repository overlay. No remote hosts are contacted by this file."""
from pathlib import Path
import base64, hashlib, http.client, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parent
SAMPLES = ('1', '6', '18', '21', '26', '39', '62', '69')
FILES = ('app.py', 'encoder.py', 'vision.py', 'index.html', 'rules.js',
         'models/clip.onnx', 'models/heads.npz', 'models/damage.onnx',
         'models/severity.onnx', 'models/presence.npz')

def check(value, msg):
    if not value:
        raise RuntimeError(msg)

def fingerprint():
    digest = hashlib.sha256()
    for name in (*FILES, *(f'samples/{k}.json' for k in SAMPLES)):
        digest.update(name.encode())
        with (ROOT/name).open('rb') as f:
            for chunk in iter(lambda: f.read(1024*1024), b''):
                digest.update(chunk)
    return digest.hexdigest()

def request(port, path, body=None, timeout=15):
    client = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    headers = {'Connection':'close', 'Accept-Encoding':'identity'}
    if body is not None:
        headers['Content-Type'] = 'image/jpeg'
        headers['Origin'] = 'http://127.0.0.1' + ('' if port==80 else ':'+str(port))
    try:
        client.request('GET' if body is None else 'POST', path, body=body, headers=headers)
        r = client.getresponse()
        data = r.read()
        check(r.status==200, f'Port {port} path {path} returned {r.status}')
        return data, r.getheader('X-Autoexpert-Build')
    finally:
        client.close()

def ready(port, expected, child=None):
    until=time.monotonic()+65
    err='no response'
    while time.monotonic()<until:
        if child is not None:
            check(child.poll() is None, 'The local process exited before it was ready.')
        try:
            body, version=request(port,'/healthz',timeout=2)
            check(body==b'OK' and version==expected, 'A different build is running.')
            return
        except (OSError, RuntimeError, http.client.HTTPException) as exc:
            err=str(exc)
            time.sleep(1)
    raise RuntimeError('Readiness timeout: '+err)

def content(port, expected, direct):
    page, version = request(port,'/')
    if direct:
        check(version==expected, 'Unexpected local process')
    rules=(ROOT/'rules.js').read_bytes()
    check(b'<!--INLINE_RULES-->' not in page and rules in page and b'function sample(' in page,
          'The response is not the expected UI with embedded rules.')
    check(page==(ROOT/'index.html').read_bytes().replace(b'<!--INLINE_RULES-->',b'<script>'+rules+b'</script>'),
          'Unexpected page content from the site or proxy')
    for key in (SAMPLES if direct else ('26',)):
        path=f'sample/{key}.json'
        raw,_=request(port,'/'+path)
        check(raw==(ROOT/f'samples/{key}.json').read_bytes(),'Unexpected sample '+key)
        parsed=json.loads(raw)
        check('src' in parsed and 'state' in parsed,'Invalid sample '+key)
        if key=='26':
            car=base64.b64decode(parsed['src'], validate=True)
            check(len(parsed['masks'])==3,'Unexpected stored mask count')
    result=json.loads(request(port,'/analyze',car,timeout=45)[0])
    check(result.get('state')=='possible' and len(result.get('masks',[]))==3,
          'Unexpected model result for 26.jpg')
    area=float(result['union']['area'])
    check(41 < area < 44,'Unexpected mask area for example 26')
    print(f'Port {port}: page, samples and analysis OK. 26.jpg: 3 masks, {area:.2f} percent.')

def local(build):
    child=subprocess.Popen([sys.executable,'-B',str(ROOT/'app.py'),'--test'], cwd=ROOT,
             env=dict(os.environ,AUTOEXPERT_PORT='0'),stdout=subprocess.PIPE,text=True)
    try:
        address=child.stdout.readline().strip()
        check(address.startswith('http://127.0.0.1:'),'Local URL not reported')
        port=int(address.rsplit(':',1)[1])
        ready(port,build,child)
        content(port,build,True)
    finally:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait()
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as stream:
            stream.write('build='+build+'\n')

if __name__=='__main__':
    build=fingerprint()
    if len(sys.argv)==1:
        local(build)
    elif len(sys.argv)==3 and sys.argv[1] in ('--files','--proxy'):
        check(build==sys.argv[2],'The installed files differ from the tested build.')
        if sys.argv[1]=='--proxy':
            port=int(os.getenv('AUTOEXPERT_PORT','8000'))
            ready(port,build)
            content(port,build,True)
            content(int(os.getenv('AUTOEXPERT_PROXY_PORT','80')),build,False)
        else:
            print('Installed files match the tested build.')
    else:
        raise SystemExit('Run python verify_app.py to test the application locally.')


