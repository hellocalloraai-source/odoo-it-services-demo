import csv,json,collections,glob
S='/tmp/seed.OJR8/'
plan=list(csv.DictReader(open(S+'05_invoice_plan.csv')))
# project name -> (project id, so id)
proj={'Core Banking Modernization':2,'Fraud Analytics Platform':4,'Customer 360 Data Lake':5,'Claims Automation (GenAI)':3,'Policy Admin Support':6,'Regulatory Reporting Suite':7,'EHR Integration Program':8,'Patient Portal Revamp':9,'Hospital ERP Migration':10,'Clinical Trials Data Hub':11,'Pipeline Monitoring IoT':12,'Smart Factory Analytics':13,'Omnichannel Retail Platform':14,'Network Ops Automation':15,'Streaming QA Automation':16,'Cloud Cost Optimization':17}
price={1:28,2:40,3:58,4:78,5:96,6:120,8:28,9:40,10:58,11:78,14:25.76,15:36.8,16:53.36,17:71.76,18:28,19:40,20:58,21:78,22:96,25:22.12,26:31.6,27:45.82,28:61.62,29:28,30:40,31:58,32:78,34:2352,35:3360,36:4872,37:6552,39:22.12,40:31.6,41:61.62,42:75.84}
mp={}
for r in json.load(open('/tmp/work/map.json')):
  d={f['field']:f['value'] for f in r['field_values']}; mp[(d['project_id'],d['employee_id'])]=d['sale_line_id']
hrs=collections.defaultdict(float)
for f in sorted(glob.glob('/tmp/work/tsm/*.json')):
  for r in json.load(open(f)):
    d={x['field']:x['value'] for x in r['field_values']}
    k=(d['project_id'],d['employee_id'])
    if k in mp: hrs[(d['project_id'],d['date'][:7],mp[k])]+=d['unit_amount']
msl={4:7,3:12,9:23,10:24,13:33,17:43}; ret={6:13,15:38}
out=[];bad=0
for x in plan:
  p=proj[x['project']]; lines=[]
  if x['basis']=='Timesheet':
    m=x['invoice_date'][:7]
    for (pp,mm,sl),h in sorted(hrs.items()):
      if pp==p and mm==m: lines.append((sl,round(h,2),price[sl]))
  elif x['basis'].startswith('Milestone'):
    pct={'Kickoff':0.2,'Design':0.3,'UAT':0.3,'Go-live':0.2}[x['basis'].split(': ')[1].split()[0]]
    lines.append((msl[p],pct,round(float(x['amount_untaxed'])/pct,2)))
  else: lines.append((ret[p],1,float(x['amount_untaxed'])))
  tot=round(sum(q*pr for _,q,pr in lines),2)
  if abs(tot-float(x['amount_untaxed']))>0.05: bad+=1; print('MISMATCH',x['number'],tot,x['amount_untaxed'])
  out.append(dict(x,p=p,lines=lines))
json.dump(out,open('/tmp/work/inv/plan.json','w'))
print('invoices',len(out),'lines',sum(len(o['lines']) for o in out),'mismatch',bad)
