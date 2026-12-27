"""Host-neutral standalone synthetic transport contract. No A imports or native wake.
Host is responsible for trusted authentication, atomic transaction and durable storage.
"""
from dataclasses import dataclass,asdict
from typing import Protocol,Callable
import hashlib,json,re
class Refused(ValueError):pass
@dataclass(frozen=True)
class Scope:
    project:str;seat:str;generation:int;epoch:int
    def __post_init__(self):
        if not all(isinstance(x,str) and x for x in (self.project,self.seat)) or type(self.generation) is not int or self.generation<1 or type(self.epoch) is not int or self.epoch<0:raise Refused('scope')
class Port(Protocol):
    def transact(self,capability,operation:str,scope:Scope,fn:Callable,*,evidence=None):...
    def emit(self,payload:dict):...
# Extracted semantic subset from original FixtureAdapter.path/_hint_matches/emit.
def ident(rid):
    if not isinstance(rid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{2,80}',rid):raise Refused('request id')
    return rid
def hint(rid):return {'request_id':ident(rid)}
def hint_name(rid):return hashlib.sha256(ident(rid).encode()).hexdigest()+'.json'
def verify_hint(payload,rid):return isinstance(payload,dict) and payload==hint(rid)
def bound_ttl(ttl):
    if type(ttl) is not int or not 1<=ttl<=30:raise Refused('finite ttl')
    return ttl
def body_digest(s):
    if not isinstance(s,str) or not s or len(s)>4000:raise Refused('body')
    return hashlib.sha256(s.encode()).hexdigest()
class Direct:
    def __init__(self,port:Port):self.port=port
    def send(self,cap,s:Scope,rid,body,now,ttl=30):
        ident(rid);digest=body_digest(body);bound_ttl(ttl)
        def commit(rows):
            old=rows.get(rid)
            if old:
                if old['scope']!=asdict(s) or old['body_digest']!=digest:raise Refused('collision')
                return {'id':rid,'duplicate':True,'delivery':old['delivery']}
            rows[rid]={'scope':asdict(s),'body':body,'body_digest':digest,'delivery':'UNKNOWN','state':'PENDING','expires':now+ttl,'attempt':0,'reply':None}
            return {'id':rid,'duplicate':False,'delivery':'UNKNOWN'}
        out=self.port.transact(cap,'send',s,commit)
        if out['duplicate']:return out
        # Commit before emit; any ambiguity stays UNKNOWN, never automatically retried.
        try:self.port.emit(hint(rid))
        except OSError:return out
        def marked(rows):
            rows[rid]['delivery']='SAVED';return {'id':rid,'duplicate':False,'delivery':'SAVED'}
        try:return self.port.transact(cap,'send',s,marked)
        except Refused:return out
    def claim(self,cap,s:Scope,rid,payload,now,lease=30):
        ident(rid);bound_ttl(lease)
        if not verify_hint(payload,rid):raise Refused('hint mismatch')
        def take(rows):
            r=rows.get(rid)
            if not r or r['scope']!=asdict(s) or r['state']!='PENDING' or now>=r['expires']:raise Refused('no eligible request')
            if any(x['scope']['seat']==s.seat and x['scope']['generation']==s.generation and x['state']=='ACTIVE' for x in rows.values()):raise Refused('already active')
            first=next((k for k,x in rows.items() if x['scope']==asdict(s) and x['state']=='PENDING' and now<x['expires']),None)
            if first!=rid:raise Refused('FIFO')
            r['state']='ACTIVE';r['attempt']=1;r['claimed']=now;r['lease_until']=min(now+lease,r['expires']);return {'request_id':rid,'scope':asdict(s),'attempt':1,'body':r['body'],'lease_until':r['lease_until']}
        return self.port.transact(cap,'claim',s,take,evidence=payload)
    def reply(self,cap,s:Scope,rid,reply_id,attempt,body,now):
        ident(rid);ident(reply_id);digest=body_digest(body)
        if type(attempt) is not int or attempt<1:raise Refused('attempt')
        def save(rows):
            r=rows.get(rid)
            if not r or r['scope']!=asdict(s) or r['attempt']!=attempt:raise Refused('scope or attempt')
            rep={'id':reply_id,'digest':digest,'body':body,'attempt':attempt}
            if r['state']=='REPLIED':
                if r['reply']!=rep:raise Refused('reply collision')
                return {'stored':True,'duplicate':True}
            if r['state']!='ACTIVE' or not r['claimed']<=now<r['lease_until']:raise Refused('lease')
            if any(x['reply'] and x['reply']['id']==reply_id for x in rows.values()):raise Refused('reply id collision')
            r['reply']=rep;r['state']='REPLIED';return {'stored':True,'duplicate':False}
        return self.port.transact(cap,'reply',s,save)
    def next_hint(self,cap,s,now):
        """One authenticated, receipt-checked head evaluation; caller chooses finite wait."""
        def head(rows):
            if any(r['scope']['seat']==s.seat and r['scope']['generation']==s.generation and r['state']=='ACTIVE' for r in rows.values()):return None
            rid=next((k for k,r in rows.items() if r['scope']==asdict(s) and r['state']=='PENDING' and now<r['expires']),None)
            return hint(rid) if rid else None
        return self.port.transact(cap,'next',s,head)
    def observation(self,cap,s,rid,now):
        def observe(rows):
            r=rows.get(ident(rid))
            if not r or r['scope']!=asdict(s):raise Refused('scope')
            return {'delivery':r['delivery'],'work':r['state'],'lease_expired':r['state']=='ACTIVE' and now>=r['lease_until']}
        return self.port.transact(cap,'status',s,observe)
    def status(self,cap,s,rid,now):
        def observe(rows):
            r=rows.get(ident(rid))
            if not r or r['scope']!=asdict(s):raise Refused('scope')
            if r['delivery']=='UNKNOWN' or r['state']=='ACTIVE' and now>=r['lease_until']:return 'UNKNOWN'
            if r['state']=='PENDING' and now>=r['expires']:return 'EXPIRED'
            return r['state']
        return self.port.transact(cap,'status',s,observe)

