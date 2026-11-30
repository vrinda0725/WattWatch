import subprocess, sys, unittest
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
ROOT=Path(__file__).resolve().parents[1]
class ServerTest(unittest.TestCase):
    def test_local_dashboard(self):
        proc=subprocess.Popen([sys.executable,str(ROOT/'app/server.py'),'--port','0','--no-browser'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            url=proc.stdout.readline().strip().split('ready at: ',1)[1]
            self.assertTrue(url.startswith('http://127.0.0.1:'))
            with urlopen(url,timeout=5) as response:
                self.assertEqual(response.status,200)
                self.assertIn(b'WattWatch',response.read())
            with self.assertRaises(HTTPError):urlopen(url+'template.html',timeout=5)
        finally:
            proc.terminate()
            proc.communicate(timeout=5)
if __name__=='__main__':unittest.main()
