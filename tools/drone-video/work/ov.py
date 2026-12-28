import sys,io,requests,concurrent.futures as cf,re,time
import pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc
B='https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
R='release/2026-12-16.0/'
s=requests.Session(); s.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=24,max_retries=3))
class H(io.RawIOBase):
    def __init__(f,k,size): f.k,f.size,f.p,f.c=k,size,0,{}
    def seekable(f): return True
    def readable(f): return True
    def tell(f): return f.p
    def seek(f,o,w=0): f.p=o if w==0 else (f.p+o if w==1 else f.size+o); return f.p
    def read(f,n=-1):
        if n<0: n=f.size-f.p
        if n==0: return b''
        r=s.get(B+f.k,headers={'Range':f'bytes={f.p}-{f.p+n-1}'},timeout=60); r.raise_for_status(); f.p+=len(r.content); return r.content
    def readinto(f,b): d=f.read(len(b)); b[:len(d)]=d; return len(d)
def ls(pre):
    out=[];tok=None
    while 1:
        r=s.get(B,params={'list-type':'2','prefix':pre,**({'continuation-token':tok} if tok else {})},timeout=30).text
        out+=[(k,int(z)) for k,z in re.findall(r'<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>',r)]
        m=re.search(r'<NextContinuationToken>([^<]+)',r)
        if not m: return out
        tok=m.group(1)
def groups(k,z,bb):
    f=pq.ParquetFile(pa.PythonFile(H(k,z)),pre_buffer=False); md=f.metadata
    ix={md.row_group(0).column(i).path_in_schema:i for i in range(md.num_columns)}
    g=[]
    for r in range(md.num_row_groups):
        rg=md.row_group(r); st=lambda n:rg.column(ix[n]).statistics
        if st('bbox.xmin').min<=bb[2] and st('bbox.xmax').max>=bb[0] and st('bbox.ymin').min<=bb[3] and st('bbox.ymax').max>=bb[1]: g.append(r)
    return k,z,g
def run(t,cols,bb,out):
    t0=time.time(); fs=[x for x in ls(R+t+'/') if x[0].endswith('.parquet')]
    with cf.ThreadPoolExecutor(20) as ex: gs=[x for x in ex.map(lambda a:groups(*a,bb),fs) if x[2]]
    print(t,len(fs),'files; hits',[(k[-40:-30],g) for k,z,g in gs],round(time.time()-t0),'s',flush=True)
    def rd(a):
        k,z,r=a; f=pq.ParquetFile(pa.PythonFile(H(k,z)),pre_buffer=True); tb=f.read_row_group(r,columns=cols+['bbox','geometry'])
        b=tb['bbox'].combine_chunks()
        m=pc.and_(pc.and_(pc.less_equal(b.field('xmin'),bb[2]),pc.greater_equal(b.field('xmax'),bb[0])),pc.and_(pc.less_equal(b.field('ymin'),bb[3]),pc.greater_equal(b.field('ymax'),bb[1])))
        return tb.filter(m)
    with cf.ThreadPoolExecutor(6) as ex: ts=list(ex.map(rd,[(k,z,r) for k,z,g in gs for r in g]))
    tb=pa.concat_tables(ts); pq.write_table(tb,out); print(t,tb.num_rows,'rows',round(time.time()-t0),'s',flush=True)
bb=(128.60,35.04,129.22,35.26) if sys.argv[1]!='w' else (128.5,34.95,129.4,35.35)
J={'b':('theme=buildings/type=building',['id','height','num_floors','class','subtype','names','has_parts']),
'r':('theme=transportation/type=segment',['id','class','subtype','names','road_flags']),
'w':('theme=base/type=water',['id','class','subtype']),
'p':('theme=places/type=place',['id','names','categories','addresses'])}
t,c=J[sys.argv[1]]; run(t,c,bb,sys.argv[2])
