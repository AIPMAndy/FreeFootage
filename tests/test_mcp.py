import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from freefootage import mcp

class MCPTests(unittest.TestCase):
    def test_stdio_process(self):
        reqs=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'test','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'download_footage','arguments':{'asset_id':'101','confirmed':False}}},{'jsonrpc':'2.0','id':4,'method':'ping'}]
        p=subprocess.run([sys.executable,'-m','freefootage','mcp'],input='\n'.join(map(json.dumps,reqs))+'\n',text=True,capture_output=True,timeout=10,check=True)
        output=[json.loads(l) for l in p.stdout.splitlines()]
        self.assertEqual([m['id'] for m in output],[1,2,3,4]); self.assertEqual(output[0]['result']['protocolVersion'],'2025-06-18'); self.assertEqual(len(output[1]['result']['tools']),3); self.assertTrue(output[2]['result']['isError']); self.assertEqual(p.stderr,'')
    def test_unknown_tool(self):
        r=mcp.response({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'fake'}})
        self.assertEqual(r['error']['code'],-32602)
    def test_unknown_argument(self):
        r=mcp.response({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'download_footage','arguments':{'asset_id':'1','confirmed':True,'output_dir':'/'}}})
        self.assertEqual(r['error']['code'],-32602)
    def test_tool_result(self):
        with patch.dict(mcp.FUNCTIONS,{'search_footage':lambda query:{'results':[]}}):
            r=mcp.response({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'search_footage','arguments':{'query':'ocean'}}})
        self.assertEqual(json.loads(r['result']['content'][0]['text']),{'results':[]})
    def test_bad_version(self):
        r=mcp.response({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'future'}})
        self.assertIn(r['result']['protocolVersion'],mcp.VERSIONS)

if __name__=='__main__': unittest.main()
