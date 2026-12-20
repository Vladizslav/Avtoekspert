"""Автоэксперт. Локальный сервер, фотографии обрабатываются в памяти."""
from http.server import HTTPServer,BaseHTTPRequestHandler
from pathlib import Path
import webbrowser,sys,json,threading,re,os
from vision import Vision,ROOT
from verify_app import fingerprint
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,content,typ='text/plain'):
        self.send_response(code)
        self.send_header('Content-Type',typ+'; charset=utf-8')
        self.send_header('Content-Length',str(len(content)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Autoexpert-Build',build)
        self.end_headers();self.wfile.write(content)
    def do_GET(self):
        if self.headers.get('Host')!=host:return self.send_error(403)
        if self.path=='/':return self.reply(200,html,'text/html')
        if self.path=='/healthz':return self.reply(200,b'OK')
        match=re.fullmatch(r'/sample/([0-9]{1,3}\.json)', self.path)
        if match:
            sample=ROOT/'samples'/match.group(1)
            if sample.is_file():return self.reply(200,sample.read_bytes(),'application/json')
        if self.path=='/rules.js':return self.reply(200,(ROOT/'rules.js').read_bytes(),'text/javascript')
        self.send_error(404)
    def do_POST(self):
        if self.path!='/analyze' or self.headers.get('Host')!=host or self.headers.get('Origin')!=url:return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=15*1024**2:return self.send_error(413)
            result=engine.analyze(self.rfile.read(n))
        except Exception as e:
            print(type(e).__name__,str(e));return self.send_error(400)
        self.reply(200,json.dumps(result).encode(),'application/json')
if __name__=='__main__':
    html=(ROOT/'index.html').read_bytes().replace(b'<!--INLINE_RULES-->',b'<script>'+ (ROOT/'rules.js').read_bytes()+b'</script>')
    build=fingerprint()
    engine=Vision()
    with HTTPServer(('127.0.0.1',int(os.getenv('AUTOEXPERT_PORT','8000'))),Handler) as server:
        host='127.0.0.1:'+str(server.server_port);url='http://'+host
        print(url,flush=True)
        if '--test' not in sys.argv and (os.name=='nt' or os.environ.get('DISPLAY')):threading.Timer(.5,webbrowser.open,args=[url]).start()
        try:server.serve_forever()
        except KeyboardInterrupt:pass

