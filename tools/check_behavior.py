"""Behavior checks against simulated Ford replies. Needs only the Python standard library.

Home Assistant and aiohttp are stubbed, so this does not prove the integration works in a live system.
"""
import sys,types,asyncio,json,time,os,stat,tempfile,importlib.util,logging
from unittest.mock import MagicMock
class F:
    def find_spec(s,n,p=None,t=None):
        if n.split('.')[0] in('homeassistant','probatio','aiohttp'):
            return importlib.util.spec_from_loader(n,s)
    def create_module(s,spec):
        m=types.ModuleType(spec.name); m.__path__=[]
        def ga(k):
            if k.startswith('__'): raise AttributeError(k)
            return type(k,(Exception,) if k.endswith(('Error','Exception','Failed','NotReady','Disconnected')) else (),{'__class_getitem__':classmethod(lambda c,i:c),'__init__':lambda s,*a,**k:None}) if k[0].isupper() and not k.isupper() else MagicMock(name=k)
        m.__getattr__=ga; return m
    def exec_module(s,m): pass
sys.meta_path.insert(0,F())
ex=types.ModuleType('homeassistant.exceptions')
class HAE(Exception): pass
class SVE(HAE): pass
class CENR(HAE): pass
ex.HomeAssistantError=HAE; ex.ServiceValidationError=SVE; ex.ConfigEntryNotReady=CENR
en=types.ModuleType('fp.entity'); en.CustomFriendlyNameEntity=type('CFE',(),{}); sys.modules['fp.entity']=en; import homeassistant; sys.modules['homeassistant.exceptions']=ex
hs=types.ModuleType('homeassistant.helpers.storage'); hs.STORAGE_DIR='.storage'
hc=types.ModuleType('homeassistant.const')
hc.__getattr__=lambda k:(_ for _ in ()).throw(AttributeError(k)) if k.startswith('__') else {'CONF_REGION':'region','CONF_USERNAME':'username'}.get(k, MagicMock(name=k))
ct=types.ModuleType('fp.const_tags'); ct.__getattr__=lambda k:(_ for _ in ()).throw(AttributeError(k)) if k.startswith('__') else MagicMock(name=k); sys.modules['fp.const_tags']=ct; sys.modules['homeassistant.helpers.storage']=hs; sys.modules['homeassistant.const']=hc
root=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'custom_components','ford_remote'); new=True
import importlib
spec=importlib.util.spec_from_file_location('fp',root+'/__init__.py',submodule_search_locations=[root])
pk=importlib.util.module_from_spec(spec); sys.modules['fp']=pk
try: spec.loader.exec_module(pk)
except Exception:
    import traceback; traceback.print_exc(); sys.exit(1)
b=sys.modules['fp.fordpass_bridge']
from pathlib import Path
class R:
    def __init__(s,st,d): s.status=st;s.d=d;s.request_info=types.SimpleNamespace(method='POST',url='x');s.real_url='x'
    async def json(s): return dict(s.d)
    async def text(s): return json.dumps(s.d)
class S:
    closed=False
    def __init__(s): s.calls=[]; s.main=[]; s.auto=[]
    async def post(s,url,data=None,headers=None,**k):
        kind='auto' if 'autonomic' in url else 'main'
        s.calls.append((kind,data)); q=getattr(s,kind)
        return q.pop(0) if len(q)>1 else q[0]
real=asyncio.sleep
async def fast(*a): await real(0)
asyncio.sleep=fast
V=b.ConnectedFordPassVehicle
def region(): return next(iter(b.REGIONS))
V=b.ConnectedFordPassVehicle
C=types.SimpleNamespace(remote_unlock_allowed=False)
def ready(d,vin='VIN1'):
    s=S(); v=V(s,'u',vin,region(),storage_path=d); v.access_token=v.auto_access_token='t'; v.refresh_token='r'; v.expires_at=v.auto_expires_at=time.time()+9999
    v.use_token_data_from_memory=True; v.ws_connected=True; v.coordinator=C; v._remote_climate_control_supported=False; return s,v
async def tryit(c):
    try: return repr(await c)
    except HAE as e: return 'ERROR SHOWN: '+str(e)
def st(v,cmd,to,**x): v._data_container['states']={cmd+'Command':{'commandId':'c1','value':{'toState':to,**x}}}
ok=0;bad=0
def chk(n,c,info=''):
    global ok,bad
    ok+=bool(c); bad+=not c; print('PASS' if c else 'FAIL',n,info)
async def main():
    d=Path(tempfile.mkdtemp()); os.umask(0o022)
    s,v=ready(d); _,v2=ready(d,'VIN2')
    chk('separate diagnostics per car', v.api_response_data is not v2.api_response_data)
    s=S(); v=V(s,'u','VINT',region(),storage_path=d); v.coordinator=None
    await v._write_token_to_storage({'access_token':'A','refresh_token':'GOOD','expiry_date':time.time()-10})
    s.main=[R(401,{'message':'temporary'}),R(200,{'access_token':'N','refresh_token':'NR','expires_in':999})]
    s.auto=[R(200,{'access_token':'AA','refresh_token':'AR','expires_in':999})]
    e=v._ConnectedFordPassVehicle__ensure_valid_tokens
    op=s.post
    async def strict(url,data=None,**k):
        if 'autonomic' in url and not data.get('subject_token'): return R(400,{})
        return await op(url,data=data,**k)
    s.post=strict
    for _ in range(5): await e()
    chk('recovers from one rejected refresh', v.access_token=='N' and v.auto_access_token=='AA' and not v.require_reauth)
    s=S(); v=V(s,'u','VINR',region(),storage_path=d)
    await v._write_token_to_storage({'access_token':'A','refresh_token':'DEAD','expiry_date':1})
    s.main=[R(400,{'message':'Invalid or Expired Token'})]; s.auto=[R(401,{})]
    e=v._ConnectedFordPassVehicle__ensure_valid_tokens
    for n in range(1,15):
        await e()
        if v.require_reauth: break
    chk('dead login still asks for sign-in', v.require_reauth, f'after {n} tries')
    s,v=ready(d); s.auto=[R(200,{'id':'c1'})]; st(v,'remoteStart','SUCCESS'); r=await tryit(v.remote_start()); chk('remote start success',r=='True',r)
    st(v,'remoteStart','COMMAND_FAILED_ON_DEVICE'); r=await tryit(v.remote_start()); chk('car rejects start','ERROR' in r,r)
    s,v=ready(d); s.auto=[R(200,{'id':'c1'})]
    clk=[0]; real_m=time.monotonic; b.time=types.SimpleNamespace(time=time.time,monotonic=lambda:clk.__setitem__(0,clk[0]+1) or clk[0])
    r=await tryit(v.remote_start()); b.time=time; chk('no answer times out','ERROR' in r,r)
    s,v=ready(d); s.auto=[R(403,{})]; r=await tryit(v.lock()); chk('Ford refuses lock','ERROR' in r,r)
    s,v=ready(d); v.ws_connected=False; r=await tryit(v.remote_start()); chk('disconnected start','ERROR' in r and not s.calls,r)
    s,v=ready(d); s.auto=[R(200,{'id':'c1'})]; st(v,'unlock','SUCCESS'); r=await tryit(v.unlock()); chk('unlock blocked by default, nothing sent','ERROR' in r and not s.calls,r)
    C.remote_unlock_allowed=True; r=await tryit(v.unlock()); chk('unlock works once allowed',r=='True',r); C.remote_unlock_allowed=False
    async def post(*a,**k): raise asyncio.CancelledError()
    s,v=ready(d); s.post=post
    try: await v.lock(); c=False
    except asyncio.CancelledError: c=True
    except HAE: c=False
    chk('cancellation respected',c)
    v._LOCAL_LOGGING=True; await v._local_logging(None,'ws',{'p':1}); f=[p for p in d.rglob('*.json')][0]; chk('raw logs owner-only',stat.S_IMODE(f.stat().st_mode)==0o600)
    sent=[]
    class G:
        status=200; headers={'content-type':'image/png'}
        async def __aenter__(s): return s
        async def __aexit__(s,*a): pass
        async def read(s): return b'x'
    s.get=lambda u,headers=None,**k:(sent.append('auth-token' in headers),G())[1]
    for u in('https://api.vehicle.ford.com/i','https://evilford.com/i','http://a.ford.com/i','https://cdn.example.net/i'): await v.request_vehicle_image_bytes(u)
    chk('login only sent to Ford image hosts',sent==[True,False,False,False],sent)
    if new:
        class SV:
            def __init__(s): s.d={}
            def has_service(s,a,n): return n in s.d
            def async_register(s,a,n,f): s.d[n]=f
            def async_remove(s,a,n): s.d.pop(n)
        E=lambda i,vin:types.SimpleNamespace(entry_id=i,data={'vin':vin,'username':'u','region':'usa'})
        h=types.SimpleNamespace(services=SV()); hit=[]
        a,c2=E('1','AAA'),E('2','BBB')
        def H(n):
            async def f(call): hit.append(n)
            return f
        call=lambda **k:types.SimpleNamespace(data=k)
        pk._register_service(h,a,'poll_api',H('A')); await h.services.d['poll_api'](call())
        pk._register_service(h,c2,'poll_api',H('B')); await h.services.d['poll_api'](call(vin='bbb')); r=await tryit(h.services.d['poll_api'](call()))
        chk('actions reach the right car',hit==['A','B'] and 'ERROR' in r,hit)
        pk._unregister_services(h,c2); k=h.services.has_service(0,'poll_api'); pk._unregister_services(h,a); chk('actions survive removing one car',k and not h.services.d)
        sd=d/'.storage'/'ford_remote'; sd.mkdir(parents=True); t=sd/'u_access_token@usa.txt'; t.write_text('x')
        h.config=types.SimpleNamespace(config_dir=str(d))
        async def ej(f,*a): return f(*a)
        h.async_add_executor_job=ej
        ents=[a,c2]; h.config_entries=types.SimpleNamespace(async_entries=lambda dom:ents)
        await pk.async_remove_entry(h,a); k=t.exists(); ents.remove(a); await pk.async_remove_entry(h,c2); chk('login deleted with last car',k and not t.exists())
        dg=importlib.import_module('fp.diagnostics'); chk('VIN scrubbed inside text',dg._scrub({'x':['my vin1 car']},['VIN1'])=={'x':['my **REDACTED** car']})
    print(ok,'passed',bad,'failed')
    sys.exit(1 if bad or ok<17 else 0)
logging.disable(50); asyncio.run(main())
