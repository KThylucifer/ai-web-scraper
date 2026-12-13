import unittest, io, json
from unittest.mock import patch
from app import PageText, public_target, PageError, summarize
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
if __name__=='__main__': unittest.main()
