#!/usr/bin/env python3
"""Indian Market Expiry v8 - fallback expiry generator.
Prototype only: weekday rules (NSE Tue / BSE Thu), holiday shift-back.
MCX full near-contract list is a static schedule checked 23 Dec 2026.
NOT live exchange data. Verify NSE/BSE/MCX before trading. MCX options devolve into futures.
v5 Equity Indices: NIFTY weekly Tue, SENSEX weekly Thu; monthly last Tue NSE (BANKNIFTY/FINNIFTY/MIDCPNIFTY/NIFTYNXT50/NIFTYFPI/Stock F&O) and last Thu BSE (BANKEX/SENSEX50/FOCIT/Stock F&O), next 3 months generated, holiday list not loaded.
v4 broker columns: mostActive = liquid non-agri contracts normal brokers most commonly accept;
retailBroker = Zerodha/Groww/Upstox/Angel One/Dhan style group, liquid non-agri MCX/NSE only,
NCDEX agri skipped. Acceptance NOT guaranteed - check broker app, policies change.
v8: holiday calendar Dec2026+2027 with shift-to-previous-trading-day + shiftedFrom; versioned JSON (updatedAt/source) for GitHub-hosted sync; app falls back to bundled data offline. TODO: parse public broker/exchange master CSVs and merge over fallback.
"""
import json, datetime as dt, os
HOLIDAY_LIST = [('2026-12-25', 'Christmas'), ('2027-01-26', 'Republic Day'), ('2027-03-10', 'Id-ul-Fitr (Ramzan Id)'), ('2027-03-22', 'Holi'), ('2027-03-26', 'Good Friday'), ('2027-04-14', 'Dr. Baba Saheb Ambedkar Jayanti'), ('2027-04-15', 'Ram Navami'), ('2027-04-19', 'Mahavir Jayanti'), ('2027-05-17', 'Bakri Id / Eid al-Adha'), ('2027-06-16', 'Muharram'), ('2027-10-29', 'Diwali - Laxmi Pujan (Muhurat trading)')]
HOLIDAYS = {d for d,_ in HOLIDAY_LIST}  # NSE/BSE closed; MCX morning/evening varies, check MCX circular

# (instrument, group, contractType, expiry[, note]) - static schedule checked 23 Dec 2026
MCX_STATIC=[
 ('Gold', 'Bullion', 'Options', '2026-12-31'),
 ('Gold', 'Bullion', 'Futures', '2027-02-05'),
 ('Gold Mini', 'Bullion', 'Options', '2026-12-29'),
 ('Gold Mini', 'Bullion', 'Futures', '2027-01-05'),
 ('Gold Ten', 'Bullion', 'Futures', '2026-12-31'),
 ('Gold Petal', 'Bullion', 'Futures', '2026-12-31'),
 ('Gold Guinea', 'Bullion', 'Futures', '2026-12-31'),
 ('Silver', 'Bullion', 'Options', '2026-12-28'),
 ('Silver', 'Bullion', 'Futures', '2027-03-05'),
 ('Silver Mini', 'Bullion', 'Options', '2026-12-28'),
 ('Silver Mini', 'Bullion', 'Futures', '2027-02-26'),
 ('Silver 100', 'Bullion', 'Futures', '2026-12-31'),
 ('Silver Micro', 'Bullion', 'Futures', '2026-12-31', 'Static date - verify on MCX'),
 ('Crude Oil', 'Energy', 'Options', '2027-01-15'),
 ('Crude Oil', 'Energy', 'Futures', '2027-01-19'),
 ('Crude Oil Mini', 'Energy', 'Options', '2027-01-15'),
 ('Crude Oil Mini', 'Energy', 'Futures', '2027-01-19'),
 ('Natural Gas', 'Energy', 'Options', '2026-12-23'),
 ('Natural Gas', 'Energy', 'Futures', '2026-12-28'),
 ('Natural Gas Mini', 'Energy', 'Options', '2026-12-23'),
 ('Natural Gas Mini', 'Energy', 'Futures', '2026-12-28'),
 ('Natural Gas', 'Energy', 'Options', '2027-01-21'),
 ('Natural Gas', 'Energy', 'Futures', '2027-01-25'),
 ('Natural Gas Mini', 'Energy', 'Options', '2027-01-21'),
 ('Natural Gas Mini', 'Energy', 'Futures', '2027-01-25'),
 ('Natural Gas Lite', 'Energy', 'Futures', '2027-01-25'),
 ('Copper', 'Metals', 'Options', '2026-12-23'),
 ('Copper', 'Metals', 'Futures', '2026-12-31'),
 ('Aluminium', 'Metals', 'Futures', '2026-12-31'),
 ('Aluminium Mini', 'Metals', 'Futures', '2026-12-31'),
 ('Zinc', 'Metals', 'Options', '2026-12-23'),
 ('Zinc', 'Metals', 'Futures', '2026-12-31'),
 ('Zinc Mini', 'Metals', 'Futures', '2026-12-31'),
 ('Lead', 'Metals', 'Futures', '2026-12-31'),
 ('Lead Mini', 'Metals', 'Futures', '2026-12-31'),
 ('Nickel', 'Metals', 'Futures', '2027-01-20'),
 ('Steel Rebar', 'Metals', 'Futures', '2027-04-30', 'Far contract'),
 ('Mentha Oil', 'Agri', 'Futures', '2026-12-31'),
 ('Cotton', 'Agri', 'Futures', '2026-12-31'),
 ('Cotton Oil', 'Agri', 'Futures', '2026-12-31'),
 ('Cardamom', 'Agri', 'Futures', '2026-12-31'),
 ('Sunflower Oil', 'Agri', 'Futures', '2026-12-31'),
 ('MCX Bulldex', 'Indices', 'Options', '2026-12-30'),
 ('MCX Bulldex', 'Indices', 'Futures', '2026-12-30'),
 ('MCX Metaldex', 'Indices', 'Options', '2026-12-23'),
 ('MCX Metaldex', 'Indices', 'Futures', '2026-12-23'),
 ('Electricity (ELECDMBL)', 'Indices', 'Futures', '2026-12-30'),
]
MOST_ACTIVE={"Crude Oil","Crude Oil Mini","Natural Gas","Natural Gas Mini","Gold","Gold Mini",
 "Silver","Silver Mini","Copper","Aluminium","Zinc","Lead","Nickel"}
RETAIL_EXTRA={"Aluminium Mini","Zinc Mini","Lead Mini","Natural Gas Lite"}
RETAIL_BROKERS=["Zerodha","Groww","Upstox","Angel One","Dhan"]
def shift(d):
    orig = d
    while d.isoformat() in HOLIDAYS or d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d, (orig.isoformat() if d != orig else None)
def next_weekday(today, wd):
    return shift(today + dt.timedelta(days=(wd - today.weekday()) % 7))
def last_weekday(year, month, wd):
    d = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    while d.weekday() != wd: d -= dt.timedelta(days=1)
    return shift(d)
EQ_WEEKLY=[("NIFTY","NSE",1,"nifty weekly"),("SENSEX","BSE",3,"sensex weekly")]
EQ_MONTHLY=[("NIFTY","NSE",1,"nifty monthly"),("BANKNIFTY","NSE",1,"bank nifty"),("FINNIFTY","NSE",1,"fin nifty financial"),
 ("MIDCPNIFTY","NSE",1,"midcap nifty"),("NIFTYNXT50","NSE",1,"nifty next 50"),("NIFTYFPI","NSE",1,"nifty fpi - verify on NSE"),
 ("Stock F&O (NSE)","NSE",1,"stock futures options nse"),
 ("SENSEX","BSE",3,"sensex monthly"),("BANKEX","BSE",3,"bankex"),("SENSEX50","BSE",3,"sensex 50"),
 ("FOCIT (BSE IT)","BSE",3,"focit bse it - verify on BSE"),("Stock F&O (BSE)","BSE",3,"stock futures options bse")]
def build(today=None, weeks=20):
    today = today or dt.date.today(); out=[]
    for name,ex,wd,alias in EQ_WEEKLY:
        for i in range(weeks):
            d,shifted_from=next_weekday(today+dt.timedelta(days=7*i),wd)
            if d>=today: out.append({"instrument":name,"exchange":ex,"segment":"Index","group":"Equity Indices","contractType":"Weekly","expiry":d.isoformat(),"source":"fallback-rule","alias":alias,"shiftedFrom":shifted_from,"mostActive":False,"retailBroker":False})
    for name,ex,wd,alias in EQ_MONTHLY:
        for i in range(5):
            y=today.year+(today.month-1+i)//12; m=(today.month-1+i)%12+1
            d,shifted_from=last_weekday(y,m,wd)
            if d>=today: out.append({"instrument":name,"exchange":ex,"segment":"Index","group":"Equity Indices","contractType":"Monthly","expiry":d.isoformat(),"source":"fallback-rule","alias":alias,"note":"Next 5 months, last Tue/Thu rule, holiday shift applied; verify on exchange","shiftedFrom":shifted_from,"mostActive":False,"retailBroker":False})
    for row in MCX_STATIC:
        name,group,ct,exp=row[:4]; note=row[4] if len(row)>4 else ""
        if dt.date.fromisoformat(exp)>=today:
            out.append({"instrument":name,"exchange":"MCX","segment":"Commodity","group":group,"contractType":ct,"expiry":exp,"source":"static-schedule-2026-12-23","shiftedFrom":None,"mostActive":name in MOST_ACTIVE,"retailBroker":name in MOST_ACTIVE|RETAIL_EXTRA,"note":(note+" " if note else "")+"Verify on MCX; broker acceptance not guaranteed, check your broker app; MCX options devolve into futures"})
    out=sorted({(x["instrument"],x["contractType"],x["expiry"]):x for x in out}.values(),key=lambda x:(x["expiry"],x["instrument"]))
    return {"version":"v8","schemaVersion":8,"generated":today.isoformat(),
"updatedAt":dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00","Z"),
"source":"fallback-rules+holiday-calendar+mcx-static-2026-12-23 (ready to host; not live until hosted)",
"syncUrl":"https://raw.githubusercontent.com/syedkhush/Xpiry/main/backend-sync/expiries.json",
"holidays":[{"date":d,"name":n,"exchanges":"NSE/BSE closed","mcx":"Morning/evening varies - check MCX circular"} for d,n in HOLIDAY_LIST],
"prototype":True,"note":"Equity Indices last Tue/Thu rule with holiday shift to previous trading day + MCX static schedule checked 23 Dec 2026. Verify NSE/BSE/MCX before trading. Broker acceptance not guaranteed - check your broker app.","brokerColumns":{"mostActive":sorted(MOST_ACTIVE),"retailBrokers":RETAIL_BROKERS,"retailNote":"Retail discount brokers primarily liquid non-agri MCX/NSE; NCDEX agricultural commodities skipped/not shown in retail group.","counts":{"equityIndices":sum(x["group"]=="Equity Indices" for x in out),"nseIndices":sum(x["group"]=="Equity Indices" and x["exchange"]=="NSE" for x in out),"bseIndices":sum(x["group"]=="Equity Indices" and x["exchange"]=="BSE" for x in out),"mostActive":sum(x["mostActive"] for x in out),"retailBroker":sum(x["retailBroker"] for x in out),"fullMCX":sum(x["exchange"]=="MCX" for x in out)}},"expiries":out}
if __name__=="__main__":
    import argparse; ap=argparse.ArgumentParser(); ap.add_argument("--output"); ap.add_argument("--today"); a=ap.parse_args()
    data=build(dt.date.fromisoformat(a.today) if a.today else None)
    path=a.output or os.path.join(os.path.dirname(__file__),"expiries.json")
    json.dump(data,open(path,"w"),indent=2); print(f"Wrote {len(data['expiries'])} expiries to {path}")
