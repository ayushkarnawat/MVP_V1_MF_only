import httpx
_a=httpx.AsyncClient.send
async def a(self,req,**k):
    if req.url.host!='127.0.0.1': raise httpx.ConnectError('offline',request=req)
    return await _a(self,req,**k)
httpx.AsyncClient.send=a
_s=httpx.Client.send
def s(self,req,**k):
    if req.url.host!='127.0.0.1': raise httpx.ConnectError('offline',request=req)
    return _s(self,req,**k)
httpx.Client.send=s
# outside sites are off in the lab: do not sit through their retry waits
import asyncio,time
_as,_ts=asyncio.sleep,time.sleep
async def _na(x,*a): return await _as(0 if x>=1 else x,*a)
asyncio.sleep=_na; time.sleep=lambda x:_ts(0 if x>=1 else x)
