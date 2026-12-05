"""Minimal MCP stdio server for tools. No HTTP transport or SDK dependency."""
import json
import sys
from . import __version__
from . import core

VERSIONS = {'2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25'}
def schema(props, required): return {'type': 'object', 'properties': props, 'required': required, 'additionalProperties': False}
TOOLS = [
    {'name':'search_footage','description':'Search Commons video footage by keyword; defaults to candidates with recognizable reuse license. Results may be fewer than requested.', 'inputSchema':schema({'query':{'type':'string'},'resolution':{'type':'string','enum':['any','1080p','2k','4k'],'default':'any'},'aspect':{'type':'string','enum':['any','16:9','9:16','1:1','4:3'],'default':'any'},'limit':{'type':'integer','minimum':1,'maximum':30,'default':10},'candidates_only':{'type':'boolean','default':True}},['query']), 'annotations':{'readOnlyHint':True,'openWorldHint':True}},
    {'name':'get_asset','description':'Refresh source, license, author, resolution, and preview URL for a Commons video ID.', 'inputSchema':schema({'asset_id':{'type':'string'}},['asset_id']), 'annotations':{'readOnlyHint':True,'openWorldHint':True}},
    {'name':'download_footage','description':'Download one candidate to configured local folder ONLY after explicit user request/confirmation; preserve license JSON; never overwrite. No charge, no bulk download.', 'inputSchema':schema({'asset_id':{'type':'string'},'confirmed':{'type':'boolean','description':'True only if user explicitly confirmed this download.'}},['asset_id','confirmed']), 'annotations':{'readOnlyHint':False,'destructiveHint':False,'idempotentHint':False,'openWorldHint':True}},
]
FUNCTIONS = {'search_footage':core.search,'get_asset':core.get_asset,'download_footage':core.download}

def response(msg):
    if not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0':
        return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid Request'}}
    if 'id' not in msg: return None  # notifications get no response
    ident = msg['id']
    def ok(result): return {'jsonrpc':'2.0','id':ident,'result':result}
    def err(code,message): return {'jsonrpc':'2.0','id':ident,'error':{'code':code,'message':message}}
    method, params = msg.get('method'), msg.get('params', {})
    if not isinstance(params,dict): return err(-32602,'Invalid params')
    if method == 'initialize':
        v = params.get('protocolVersion')
        return ok({'protocolVersion':v if isinstance(v,str) and v in VERSIONS else '2025-11-25','capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'FreeFootage','version':__version__},'instructions':'Inspect source and rights before publishing. Only download on explicit user request.'})
    if method == 'ping': return ok({})
    if method == 'tools/list': return ok({'tools':TOOLS})
    if method == 'tools/call':
        name, args = params.get('name'), params.get('arguments',{})
        if not isinstance(name,str) or name not in FUNCTIONS or not isinstance(args,dict): return err(-32602,'Unknown tool or invalid arguments')
        allowed = next(t['inputSchema'] for t in TOOLS if t['name']==name)
        if set(args)-set(allowed['properties']) or set(allowed['required'])-set(args): return err(-32602,'Missing or unexpected argument')
        try:
            result = FUNCTIONS[name](**args)
            return ok({'content':[{'type':'text','text':json.dumps(result,ensure_ascii=False)}],'isError':False})
        except Exception as e:
            return ok({'content':[{'type':'text','text':str(e)}],'isError':True})
    return err(-32601,'Method not found')

def main():
    for line in sys.stdin:
        if not line.strip(): continue
        try: out = response(json.loads(line))
        except json.JSONDecodeError: out = {'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if out is not None: print(json.dumps(out,ensure_ascii=False),flush=True)

if __name__=='__main__': main()
