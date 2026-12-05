import argparse
import json
import sys
from . import core, mcp

def main():
    p = argparse.ArgumentParser(description='FreeFootage: discover video with license evidence')
    sub = p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('mcp',help='Serve MCP over stdio')
    s = sub.add_parser('search'); s.add_argument('query'); s.add_argument('--resolution',choices=['any','1080p','2k','4k'],default='any'); s.add_argument('--aspect',choices=['any','16:9','9:16','1:1','4:3'],default='any'); s.add_argument('--limit',type=int,default=10); s.add_argument('--include-review',action='store_true')
    g=sub.add_parser('get'); g.add_argument('asset_id')
    d=sub.add_parser('download'); d.add_argument('asset_id'); d.add_argument('--confirm',action='store_true'); d.add_argument('--output-dir')
    a=p.parse_args()
    try:
        if a.cmd=='mcp': return mcp.main()
        if a.cmd=='search': result=core.search(a.query,a.resolution,a.aspect,a.limit,not a.include_review)
        elif a.cmd=='get': result=core.get_asset(a.asset_id)
        else: result=core.download(a.asset_id,a.confirm,a.output_dir)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except Exception as e:
        print(f'FreeFootage: {e}',file=sys.stderr); sys.exit(1)

if __name__=='__main__': main()
