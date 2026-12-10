import json,datetime
o=json.load(open('/tmp/work/inv/plan.json'))
cust={'Northbridge Bank':9,'Aurelia Insurance Group':10,'Helvetia Retail Credit':11,'MediCore Health Systems':12,'Sanjeevani Hospitals':13,'PharmaNova Labs':14,'TerraFuel Energy':15,'Kestrel Manufacturing':16,'BharatMart Retail':17,'Skyline Telecom':18,'Lumen Broadcast':19,'Pinnacle Cloud Services':20}
cur={'USD':1,'GBP':144,'EUR':126,'INR':20}
prod={1:2,2:3,3:4,4:5,5:6,6:7}
# product per so line from earlier listing
slprod={1:2,2:3,3:4,4:5,5:6,6:7,8:2,9:3,10:4,11:5,14:2,15:3,16:4,17:5,18:2,19:3,20:4,21:5,22:6,25:2,26:3,27:4,28:5,29:2,30:3,31:4,32:5,34:2,35:3,36:4,37:5,39:2,40:3,41:5,42:6,7:8,12:8,23:8,24:8,33:8,43:8,13:9,38:9}
sltax={24:24,34:10,35:10,36:10,37:10,43:10}
moves=[];lines=[]
for i,x in enumerate(o):
  mid=i+1
  d=datetime.date.fromisoformat(x['invoice_date'])
  label=x['basis'] if x['basis']!='Timesheet' else 'T&M '+d.strftime('%b %Y')
  if i>0: moves.append({'field_values':[{'field':'move_type','value':'out_invoice'},{'field':'partner_id','value':cust[x['customer']]},{'field':'currency_id','value':cur[x['currency']]},{'field':'invoice_date','value':x['invoice_date']},{'field':'invoice_date_due','value':x['due_date']},{'field':'ref','value':'Plan %s - %s - %s'%(x['number'],x['project'],label)}]})
  for (sl,q,pr) in x['lines']:
    if i==0 and sl==1: continue
    lines.append({'field_values':[{'field':'move_id','value':mid},{'field':'product_id','value':slprod[sl]},{'field':'quantity','value':q},{'field':'price_unit','value':pr},{'field':'tax_ids','value':None,'x2m_link_ids':[sltax.get(sl,116)]},{'field':'sale_line_ids','value':None,'x2m_link_ids':[sl]}]})
json.dump(moves,open('/tmp/work/inv/moves.json','w'),separators=(',',':'))
for k in range(0,len(lines),95):
  json.dump(lines[k:k+95],open('/tmp/work/inv/lines%d.json'%(k//95),'w'),separators=(',',':'))
print(len(moves),len(lines))
