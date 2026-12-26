# Downloads the free source files this character is built from. Everything here costs nothing.
import json,os,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__)));[os.makedirs(d,exist_ok=True) for d in('rbx','an','tx')]
g=lambda s:u.urlopen(u.Request(s,headers={'User-Agent':'Mozilla/5.0'}),timeout=120).read()
RB='https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'
tree=[t['path'] for t in json.loads(g('https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/master?recursive=1'))['tree']] if not os.path.exists('tree.txt') else open('tree.txt').read().split('\n')
J=[]
def find(end):
    m=[p for p in tree if p.lower().endswith(end.lower())]
    if not m:print('not found',end)
    return m[0] if m else None
def want(end,out):
    p=find(end)
    if p:J.append((RB+u.quote(p) if hasattr(u,'quote') else RB+p.replace(' ','%20'),out))
for a in('Sports_Male_01','Male_Adult_05'):want(f'/{a}_facial.fbx',f'rbx/{a}_facial.fbx')
for t in('m009_head_color','m009_head_normal','m009_opacity_color','f002_head_color','m021_body_color','m021_body_normal','m021_head_color','m021_head_normal'):want(f'/{t}.tga',f'rbx/{t}.tga')
for a in('m_idle_neutral_01','m_gestic_talk_neutral_01','m_gestic_talk_relaxed_01','m_gestic_listen_neutral_01'):want(f'/{a}.max.fbx',f'an/{a}.fbx')
for n,k in(('rough_linen','diff'),('poly_wool_herringbone','diff'),('brown_leather','albedo')):
    d=json.loads(g('https://api.polyhaven.com/files/'+n));key=[z for z in d if z.lower() in('diffuse','albedo') or 'diff' in z.lower()][0]
    J+=[(d[key]['1k']['jpg']['url'],f'tx/{n}_{k}.jpg'),(d['nor_gl']['1k']['jpg']['url'],f'tx/{n}_nor_gl.jpg')]
def dl(j):
    if not os.path.exists(j[1]):open(j[1],'wb').write(g(j[0]))
    return os.path.getsize(j[1])
with ThreadPoolExecutor(8) as x:print('downloaded',len(J),'files,',round(sum(x.map(dl,J))/1e6,1),'MB')
