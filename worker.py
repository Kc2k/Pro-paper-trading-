import json,os,urllib.request,urllib.parse
from datetime import datetime,timezone
API='https://api.binance.com/api/v3';cfg=json.load(open('config.json'));symbols=cfg['symbols'];active=cfg.get('active_strategy','EMA Crossover');strategies=['EMA Crossover','RSI Mean Reversion','MACD Momentum','Donchian Breakout'];fee=.0004;initial=5000
def api(path,params):
 u=API+path+'?'+urllib.parse.urlencode(params);req=urllib.request.Request(u,headers={'User-Agent':'PaperLabV3'})
 with urllib.request.urlopen(req,timeout=25) as r:return json.loads(r.read())
def ema(a,n):
 k=2/(n+1);v=a[0];out=[]
 for x in a:v=x*k+v*(1-k);out.append(v)
 return out
def rsi(a,n=14):
 d=[a[i]-a[i-1] for i in range(len(a)-n,len(a))];g=sum(max(x,0) for x in d)/n;l=sum(max(-x,0) for x in d)/n
 return 100 if not l else 100-100/(1+g/l)
def atr(cs):
 t=[]
 for i in range(1,len(cs)):
  h,l,pr=float(cs[i][2]),float(cs[i][3]),float(cs[i-1][4]);t.append(max(h-l,abs(h-pr),abs(l-pr)))
 return sum(t[-14:])/14
def signal(c,h,l,i,s):
 if i<60:return 0
 if s=='EMA Crossover':
  a,b=ema(c[:i+1],12),ema(c[:i+1],26);return 1 if a[-2]<=b[-2] and a[-1]>b[-1] else -1 if a[-2]>=b[-2] and a[-1]<b[-1] else 0
 if s=='RSI Mean Reversion':
  x=rsi(c[:i+1]);return 1 if x<30 else -1 if x>70 else 0
 if s=='MACD Momentum':
  a,b=ema(c[:i+1],12),ema(c[:i+1],26);m=[x-y for x,y in zip(a,b)];q=ema(m,9);return 1 if m[-2]<=q[-2] and m[-1]>q[-1] else -1 if m[-2]>=q[-2] and m[-1]<q[-1] else 0
 if s=='Donchian Breakout':return 1 if c[i]>max(h[i-20:i]) else -1 if c[i]<min(l[i-20:i]) else 0
 return 0
def backtest(sym,cs,s):
 c=[float(x[4]) for x in cs];h=[float(x[2]) for x in cs];l=[float(x[3]) for x in cs];cash=initial;peak=cash;dd=0;wins=0;gp=gl=0;ps=[];i=60
 while i<len(cs)-2:
  z=signal(c,h,l,i,s)
  if not z:i+=1;continue
  en=float(cs[i+1][1]);dist=max(atr(cs[:i+1])*1.5,en*.003);qty=min(cash*.005/dist,cash*2/en);sl=en-z*dist;tp=en+z*dist*2;ex=c[-1];reason='END';end=len(cs)-1
  for j in range(i+1,len(cs)):
   hi,lo=float(cs[j][2]),float(cs[j][3])
   if (lo<=sl if z==1 else hi>=sl):ex=sl;reason='STOP';end=j;break
   if (hi>=tp if z==1 else lo<=tp):ex=tp;reason='TARGET';end=j;break
  p=(ex-en)*qty*z-(en+ex)*qty*fee;cash+=p;ps.append(p)
  if p>0:wins+=1;gp+=p
  else:gl+=abs(p)
  peak=max(peak,cash);dd=max(dd,(peak-cash)/peak*100);i=end+1
 return {'symbol':sym,'strategy':s,'trades':len(ps),'win_rate':round(wins/len(ps)*100,2) if ps else 0,'net_pnl':round(cash-initial,2),'profit_factor':round(gp/gl,2) if gl else round(gp,2),'max_drawdown':round(dd,2),'candles_tested':len(cs),'period_start':datetime.fromtimestamp(cs[60][0]/1000,timezone.utc).strftime('%Y-%m-%d'),'period_end':datetime.fromtimestamp(cs[-1][0]/1000,timezone.utc).strftime('%Y-%m-%d')}
def alert(msg):
 token=os.getenv('TELEGRAM_BOT_TOKEN');chat=os.getenv('TELEGRAM_CHAT_ID')
 if not token or not chat:return
 data=urllib.parse.urlencode({'chat_id':chat,'text':msg}).encode();url='https://api.telegram.org/bot'+token+'/sendMessage'
 try:urllib.request.urlopen(urllib.request.Request(url,data=data),timeout=20).read()
 except Exception as e:print('Telegram error',e)
def main():
 try:d=json.load(open('data/state.json'))
 except:d={'balance':initial,'realized_pnl':0,'positions':[],'history':[],'last_alerts':{}}
 for k,v in {'balance':initial,'realized_pnl':0,'positions':[],'history':[],'last_alerts':{}}.items():d.setdefault(k,v)
 now=datetime.now(timezone.utc).isoformat(timespec='seconds');markets=[];backs=[];cache={}
 for sym in symbols:
  try:
   cs=api('/klines',{'symbol':sym,'interval':'1h','limit':500});cache[sym]=cs;c=[float(x[4]) for x in cs];h=[float(x[2]) for x in cs];l=[float(x[3]) for x in cs];price=float(api('/ticker/price',{'symbol':sym})['price']);z=signal(c,h,l,len(c)-2,active);sg='LONG' if z==1 else 'SHORT' if z==-1 else 'WAIT';markets.append({'symbol':sym,'price':price,'trend':'BULLISH' if ema(c,20)[-1]>ema(c,50)[-1] else 'BEARISH','rsi':round(rsi(c),2),'signal':sg})
   for st in strategies:backs.append(backtest(sym,cs,st))
   key=sym+'|'+active+'|'+str(cs[-2][0])
   if sg!='WAIT' and d['last_alerts'].get(sym)!=key:alert('PAPER SIGNAL '+sg+' '+sym+' '+active+' price '+str(price)+' — SIMULATION ONLY');d['last_alerts'][sym]=key
  except Exception as e:print('Pair skipped',sym,e)
 mm={x['symbol']:x for x in markets};left=[]
 for p in d['positions']:
  if p['symbol'] not in mm:left.append(p);continue
  bar=cache[p['symbol']][-2];hi,lo=float(bar[2]),float(bar[3]);z=1 if p['side']=='LONG' else -1;why='STOP' if (lo<=p['stop'] if z==1 else hi>=p['stop']) else 'TARGET' if (hi>=p['target'] if z==1 else lo<=p['target']) else None
  if why:
   ex=p['stop'] if why=='STOP' else p['target'];v=(ex-p['entry'])*p['qty']*z-(ex+p['entry'])*p['qty']*fee;d['balance']+=v;d['realized_pnl']+=v;d['history'].append({'symbol':p['symbol'],'side':p['side'],'entry':p['entry'],'exit':ex,'pnl':round(v,2),'reason':why,'closed_at':now});alert('PAPER CLOSE '+p['symbol']+' '+why+' simulated PnL '+str(round(v,2)))
  else:p['unrealized_pnl']=round((mm[p['symbol']]['price']-p['entry'])*p['qty']*z,2);left.append(p)
 d['positions']=left
 for x in markets:
  if x['signal']=='WAIT' or any(p['symbol']==x['symbol'] for p in left) or len(left)>=6:continue
  cs=cache[x['symbol']];z=1 if x['signal']=='LONG' else -1;en=x['price'];dist=max(atr(cs[:-1])*1.5,en*.003);qty=min(d['balance']*.005/dist,d['balance']*2/en);p={'symbol':x['symbol'],'side':x['signal'],'entry':en,'stop':en-z*dist,'target':en+z*dist*2,'qty':qty,'unrealized_pnl':0};left.append(p);alert('PAPER OPEN '+x['symbol']+' '+x['signal']+' entry '+str(en)+' virtual SL '+str(p['stop'])+' TP '+str(p['target']))
 d.update({'positions':left,'markets':markets,'backtests':backs,'updated_at':now,'mode':'PAPER ONLY — NO REAL ORDERS'});d['history']=d['history'][-100:];json.dump(d,open('data/state.json','w'),indent=2)
if __name__=='__main__':main()
