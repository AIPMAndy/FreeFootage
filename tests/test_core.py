import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from email.message import Message
from io import BytesIO
from freefootage import core


def fixture(pageid=101, width=3840, height=2160, name='CC BY 4.0', url='https://creativecommons.org/licenses/by/4.0/', author='<a href="/wiki/User:Alice">Alice</a>', restrictions='', media='https://upload.wikimedia.org/wikipedia/commons/a/ab/Example.webm'):
    return {'pageid': pageid,'title':'File:Example.webm','index':pageid,'imageinfo':[{'url':media,'descriptionurl':'https://commons.wikimedia.org/wiki/File:Example.webm','mime':'video/webm','width':width,'height':height,'size':8,'duration':5,'extmetadata':{k:{'value':v} for k,v in {'LicenseShortName':name,'LicenseUrl':url,'Artist':author,'Restrictions':restrictions,'AttributionRequired':'true'}.items()}}]}

class CoreTests(unittest.TestCase):
    def test_ccby(self):
        a = core.normalize(fixture())
        self.assertEqual(a['reuse_status'],'candidate'); self.assertEqual(a['author'],'Alice'); self.assertIn('CC BY 4.0',core.attribution(a))
    def test_cc0(self):
        self.assertEqual(core.normalize(fixture(name='CC0 1.0',url='https://creativecommons.org/publicdomain/zero/1.0/',author=''))['reuse_status'],'candidate')
    def test_license_mismatch(self):
        self.assertEqual(core.normalize(fixture(url='https://creativecommons.org/licenses/by-nc/4.0/'))['reuse_status'],'review')
    def test_sharealike(self):
        self.assertEqual(core.normalize(fixture(name='CC BY-SA 4.0',url='https://creativecommons.org/licenses/by-sa/4.0/'))['reuse_status'],'review')
    def test_missing_author(self):
        self.assertEqual(core.normalize(fixture(author=''))['reuse_status'],'review')
    def test_restrictions(self):
        self.assertEqual(core.normalize(fixture(restrictions='Personality rights'))['reuse_status'],'review')
    def test_unrecognized_license(self):
        self.assertEqual(core.normalize(fixture(name='Public domain',url=''))['reuse_status'],'review')
    def test_host_spoof(self):
        self.assertIsNone(core.normalize(fixture(media='https://upload.wikimedia.org.example.com/wikipedia/commons/video.webm')))
        self.assertFalse(core.safe_media('https://upload.wikimedia.org@evil.test/wikipedia/commons/video.webm'))
    @patch('freefootage.core.api')
    def test_filters(self, api):
        api.return_value=[fixture(101,3840,2160),fixture(102,1920,1080),fixture(103,2160,3840),fixture(104,name='Unknown',url='')]
        self.assertEqual([a['id'] for a in core.search('ocean','4k','16:9')['results']],['101'])
        self.assertEqual([a['id'] for a in core.search('ocean','4k','9:16')['results']],['103'])
        self.assertEqual(len(core.search('ocean',candidates_only=False)['results']),4)
        self.assertEqual(api.call_args.args[0]['gsrsearch'],'filetype:video ocean')
    @patch('freefootage.core.api',return_value=[])
    def test_empty(self, api):
        self.assertEqual(core.search('nothing')['results'],[])
    @patch('freefootage.core.api')
    def test_validation(self, api):
        for args in [('',),('x','bad'),('x','any','bad'),('x','any','any',0),('x','any','any',True)]:
            with self.assertRaises(ValueError): core.search(*args)
        with self.assertRaises(ValueError): core.get_asset('../etc')
        api.assert_not_called()
    @patch('freefootage.core.get_asset')
    def test_no_confirmation(self, get):
        with self.assertRaises(ValueError): core.download('101',False)
        get.assert_not_called()
    @patch('freefootage.core.get_asset')
    @patch('freefootage.core.build_opener')
    def test_review_no_download(self, opener, get):
        get.return_value=core.normalize(fixture(name='Unknown',url=''))
        with self.assertRaises(ValueError): core.download('101',True)
        opener.assert_not_called()
    @patch('freefootage.core.get_asset')
    @patch('freefootage.core.build_opener')
    def test_download_sidecar_and_no_overwrite(self, opener, get):
        get.return_value=core.normalize(fixture())
        class FakeResponse(BytesIO):
            def geturl(self): return get.return_value['preview_url']
        response=FakeResponse(b'testdata'); response.headers=Message(); response.headers['Content-Type']='video/webm'; response.headers['Content-Length']='8'
        opener.return_value.open.return_value=response
        with tempfile.TemporaryDirectory() as folder:
            result=core.download('101',True,folder)
            self.assertEqual(Path(result['path']).read_bytes(),b'testdata')
            self.assertEqual(json.loads(Path(result['license_record']).read_text())['license'],'CC BY 4.0')
            with self.assertRaises(FileExistsError): core.download('101',True,folder)
    @patch('freefootage.core.get_asset')
    @patch('freefootage.core.build_opener')
    def test_download_wrong_content_type(self, opener, get):
        get.return_value=core.normalize(fixture())
        class FakeResponse(BytesIO):
            def geturl(self): return get.return_value['preview_url']
        response=FakeResponse(b'<html>'); response.headers=Message(); response.headers['Content-Type']='text/html'
        opener.return_value.open.return_value=response
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError): core.download('101',True,folder)
            self.assertEqual(list(Path(folder).iterdir()),[])
    def test_redirect_refused(self):
        with self.assertRaises(ValueError): core.SafeRedirect().redirect_request(None,None,302,'',{},'https://evil.test/x.webm')

if __name__=='__main__': unittest.main()
