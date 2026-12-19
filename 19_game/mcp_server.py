import sqlite3,sys
from mcp.server.mcpserver import MCPServer
from config import GAMES,ROOT

server=MCPServer('games')
db=sqlite3.connect(sys.argv[1] if __name__=='__main__' and len(sys.argv)>1 else ROOT/'wishlist.sqlite',check_same_thread=False)
db.execute('CREATE TABLE IF NOT EXISTS wishlist(id TEXT PRIMARY KEY)')

@server.tool()
def wishlist()->list[str]:
    return [r[0] for r in db.execute('SELECT id FROM wishlist ORDER BY id')]

# Positive evidence only: campaign, complementary roles or joint activities.
COOP={'620','582500','677160','865360','1426210','448510','728880','413150'}
def matching(f):
    saved=set(wishlist()) if f['unseen'] else set()
    for g in GAMES:
        if f.get('coop') and g['id'] not in COOP: continue
        if g['id'] in f.get('blocked',[]): continue
        if f.get('exact_two') and any(v!=[2] for v in g['modes'].values()): continue
        if not set(f.get('required',[])).issubset(g['activities']): continue
        if set(f.get('exclude',[])).intersection(g['activities']): continue
        if f.get('no_voice') and f['n']!=1 and g['voice']!='alternative': continue
        if g['id'] in saved or not set(f['tags']).issubset(g['tags']): continue
        if any(f[k] and not g[k] for k in ('ui','sub')): continue
        if not any((not f['mode'] or k==f['mode']) and (not f['n'] or f['n'] in (ns or []))
                   and (not f['coop'] or k!='싱글') for k,ns in g['modes'].items()): continue
        yield g

@server.tool()
def get_game(game_id:str,filters:dict)->list[dict]:
    return [g for g in matching(filters) if g['id']==game_id]

@server.tool()
def find_games(filters:dict)->list[dict]:
    return list(matching(filters))

@server.tool()
def add_game(game_id:str,approved:bool)->str:
    if approved is not True or not any(g['id']==game_id for g in GAMES):
        raise ValueError('승인 또는 ID 확인 필요')
    with db:
        row=db.execute('INSERT OR IGNORE INTO wishlist VALUES (?)',(game_id,))
    return '추가' if row.rowcount else '이미 등록됨'

if __name__=='__main__':
    server.run(transport='stdio')
