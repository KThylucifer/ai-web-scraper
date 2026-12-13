import unittest, io, json
from unittest.mock import patch
from app import PageText, public_target, PageError, summarize, scrape, permit, Handler, ThreadingHTTPServer
import threading
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from urllib.error import HTTPError
class Tests(unittest.TestCase):
    def test_extract(self):
        p=PageText(); p.feed('<nav>Menu</nav><main><h1>Article</h1><p>'+'Readable text. '*12+'</p><script>SECRET</script></main>'); self.assertIn('Article',p.text()); self.assertNotIn('Menu',p.text()); self.assertNotIn('SECRET',p.text())
    def test_local(self):
        for url in ['http://localhost','http://127.0.0.1','http://169.254.169.254','http://224.0.0.1','file:///etc/passwd','https://example.com:444','https://user:pw@example.com']:
            with self.subTest(url=url), self.assertRaises(PageError): public_target(url)
    @patch('app.socket.getaddrinfo',return_value=[(2,1,6,'',('93.184.215.14',443))])
    def test_public(self,mock): self.assertEqual(public_target('https://example.com')[3],'93.184.215.14')
    @patch.dict('os.environ',{'GEMINI_API_KEY':''})
    def test_no_key(self):
        with self.assertRaises(PageError): summarize('sample')
    @patch.dict('os.environ',{'GEMINI_API_KEY':'test-only-not-a-real-key'})
    @patch('app.urlopen')
    def test_provider_response(self,mock):
        mock.return_value=io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'Example summary.'}]}}]}).encode())
        self.assertEqual(summarize('Example content'),'Example summary.')
    def test_title(self):
        p=PageText(); p.feed('<title>Example &amp; Article</title><main><p>Body text.</p></main>')
        self.assertEqual(p.title(),'Example & Article')
        self.assertNotIn('Example & Article',p.text())
    def test_input_limit(self):
        p=PageText(); p.feed('<article>'+('word '*25000)+'</article>')
        self.assertGreater(len(p.full_text()),len(p.text()))
        self.assertEqual(len(p.text()),100000)
    @patch.dict('os.environ',{'GEMINI_API_KEY':'test-only-not-a-real-key'})
    @patch('app.urlopen')
    def test_summary_length(self,mock):
        mock.return_value=io.BytesIO(json.dumps({'candidates':[{'content':{'parts':[{'text':'Short summary.'}]}}]}).encode())
        self.assertEqual(summarize('Example content','brief'),'Short summary.')
        request=mock.call_args.args[0]
        self.assertIn('2–3 concise sentences',json.loads(request.data)['systemInstruction']['parts'][0]['text'])
    def test_api_contract(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        url=f'http://127.0.0.1:{server.server_port}'
        try:
            with urlopen(url+'/healthz',timeout=3) as response:
                self.assertEqual(json.load(response),{'status':'ok'})
            with urlopen(url+'/',timeout=3) as response:
                self.assertIn('PageBrief',response.read().decode())
            req=Request(url+'/api/summarize',data=json.dumps({'url':'https://example.com','length':'brief'}).encode(),headers={'Content-Type':'application/json'})
            with patch('app.permit',return_value=True), patch('app.scrape',return_value={'text':'example text words','title':'Example','source_url':'https://example.com','source_words':3,'truncated':False}), patch('app.summarize',return_value='Short summary') as ai:
                with urlopen(req,timeout=3) as response: data=json.load(response)
                self.assertEqual(data['summary_words'],2);self.assertEqual(data['source_words'],3);self.assertEqual(data['title'],'Example');self.assertEqual(data['length'],'brief')
                ai.assert_called_once_with('example text words','brief')
            req=Request(url+'/api/summarize',data=json.dumps({'url':'https://example.com','length':'invalid'}).encode(),headers={'Content-Type':'application/json'})
            with self.assertRaises(HTTPError) as err: urlopen(req,timeout=3)
            self.assertEqual(err.exception.code,400)
        finally: server.shutdown();server.server_close();worker.join(timeout=3)
    @patch('app.public_target',return_value=(urlsplit('https://example.com'),'example.com',443,'93.184.215.14'))
    @patch('app.PinnedHTTPS')
    def test_large_html(self,connection,target):
        response=connection.return_value.getresponse.return_value
        response.status=200;response.getheader.return_value='text/html'
        response.read.return_value=b'<script>'+b'x'*1100000+b'</script><main>'+b'Readable article text. '*15+b'</main>'
        self.assertIn('Readable article',scrape('https://example.com'))
        response.read.assert_called_once_with(5000001)
        response.read.return_value=b'x'*5000001
        with self.assertRaisesRegex(PageError,'5 MB'): scrape('https://example.com')
    @patch('app.public_target',return_value=(urlsplit('https://example.com'),'example.com',443,'93.184.215.14'))
    @patch('app.PinnedHTTPS')
    def test_blocked_source(self,connection,target):
        response=connection.return_value.getresponse.return_value
        for code,message in [(403,'restricts automated access'),(404,'not found'),(429,'rate-limiting'),(503,'temporarily unavailable')]:
            response.status=code
            with self.subTest(code=code), self.assertRaisesRegex(PageError,message): scrape('https://example.com')
    def test_demo_rate_limit(self):
        with patch('app.calls',[]), patch('app.time.monotonic',return_value=100000):
            self.assertTrue(permit())
            self.assertTrue(permit())
            self.assertTrue(permit())
            self.assertFalse(permit())
        with patch('app.calls',[100000-i*61 for i in range(1,51)]), patch('app.time.monotonic',return_value=100000):
            self.assertFalse(permit())
        with patch('app.calls',[100000-86401]*50), patch('app.time.monotonic',return_value=100000):
            self.assertTrue(permit())
if __name__=='__main__': unittest.main()
