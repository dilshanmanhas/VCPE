import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
from io import BytesIO

st.set_page_config(page_title="IronGrid Energy | Investor Platform", page_icon="⚡", layout="wide")
NAVY="#17324D"; GREEN="#238636"; ORANGE="#D97706"; BLUE="#2563EB"; MUTED="#64748B"
st.markdown(f"""
<style>
.stApp {{background:#F4F7FB;color:#172B4D}}
[data-testid="stHeader"] {{background:rgba(244,247,251,.92)}}
[data-testid="stSidebar"] {{background:#EAF0F6;border-right:1px solid #D7E0EA}}
[data-testid="stSidebar"] * {{color:#17324D}}
[data-testid="stMetric"] {{background:#fff;padding:15px;border:1px solid #DCE5EF;border-radius:13px}}
.block-container {{padding-top:1.3rem;max-width:1550px}}
h1,h2,h3 {{color:#17324D!important}}
.note {{background:#FFF8E8;border:1px solid #F5D89A;border-left:4px solid {ORANGE};padding:12px 15px;border-radius:8px;color:#704B0B}}
.card {{background:#fff;border:1px solid #DCE5EF;padding:15px;border-radius:13px}}
.small {{font-size:.82rem;color:{MUTED}}}
footer {{visibility:hidden}}
</style>
""", unsafe_allow_html=True)

DATA=Path(__file__).parent/"data"/"IronGrid_FY29_Profitability_Revised_Model.xlsx"
YEARS=["FY27","FY28","FY29","FY30","FY31","FY32","FY33","FY34"]

def header(k,t,sub):
    st.markdown(f'<div style="color:{GREEN};font-size:.78rem;font-weight:750;letter-spacing:2px">{k}</div><h1>{t}</h1><p style="color:#526477">{sub}</p>',unsafe_allow_html=True)
def cr(x): return f"₹{x:,.2f} cr"
def load_bytes(upload):
    if upload is not None: return upload.getvalue()
    if DATA.exists(): return DATA.read_bytes()
    return None
def read_book(blob):
    return pd.ExcelFile(BytesIO(blob)) if blob else None
def sheet(xls,name):
    if xls is None or name not in xls.sheet_names: return pd.DataFrame()
    return pd.read_excel(xls,sheet_name=name,header=None)
def numeric_row(df,label,row_index=None):
    if df.empty:return [np.nan]*8
    matches=df.index[df.iloc[:,0].astype(str).str.strip().str.lower()==label.lower()]
    if len(matches)==0:return [np.nan]*8
    vals=pd.to_numeric(df.iloc[matches[0],1:9],errors="coerce").tolist()
    return (vals+[np.nan]*8)[:8]
def build_financial_view(blob):
    # Use explicit input assumptions to calculate a consistent portal view;
    # Excel remains the authoritative formula workbook and recalculates on open.
    ass=pd.read_excel(BytesIO(blob),sheet_name="Assumptions",header=None)
    def vals(row): return pd.to_numeric(ass.iloc[row-1,2:10],errors="coerce").fillna(0).tolist()
    deliveries=vals(5); price=vals(6); unitcost=vals(7); emp=vals(8); rd=vals(9); other=vals(10)
    sm=vals(11); warranty=vals(12); capex=vals(13); tax=vals(18); debt_draw=vals(20); rate=vals(21)
    revenue=[]; cogs=[]; service=[]; gross=[]; ebitda=[]; dep=[]; interest=[]; pbt=[]; pat=[]; projects=[]
    debt=0; cash=0; debt_close=[]; cash_close=[]; ocf=[]; fcf=[]
    prev_nwc=0; grossfa=0; accumdep=0
    for i in range(8):
        eq=deliveries[i]*1000*price[i]/1e7
        sv=eq*.02
        co=deliveries[i]*1000*unitcost[i]/1e7
        rev=eq+sv; gp=eq-co+sv
        e=gp-emp[i]-rd[i]-other[i]-rev*sm[i]-rev*warranty[i]
        grossfa+=capex[i]
        d=min(grossfa,capex[i]/8 + (accumdep if i==0 else 0)) if i==0 else min(grossfa-accumdep, capex[i]/8)
        # Approximate straight-line depreciation on cumulative capex cohorts
        d=sum(capex[k]/8 for k in range(i+1))
        accumdep=min(grossfa,accumdep+d)
        opening=debt
        draw=debt_draw[i]
        debt=min(50,debt+draw)
        principal=0 if i<2 else min(debt,50/7)
        debt=max(0,debt-principal)
        intr=((opening+debt)/2)*rate[i]
        eb=e; eb_dep=d; pb=eb-eb_dep-intr; taxcost=max(0,pb)*tax[i]; pa=pb-taxcost
        revenue.append(rev); cogs.append(co); service.append(sv); gross.append(gp); ebitda.append(eb); dep.append(eb_dep); interest.append(intr); pbt.append(pb); pat.append(pa); projects.append(deliveries[i]/10 if deliveries[i] else 0)
        # simplified operating cash flow / liquidity proxy for monitoring only
        ar=rev*45/365; inventory=co*45/365; ap=co*30/365; nwc=ar+inventory-ap
        change=nwc-prev_nwc; prev_nwc=nwc
        opcf=pa+eb_dep-change; cap=capex[i]; cf=opcf-cap+([5,2.5,0,0,0,0,0,0][i])+draw-principal
        cash+=cf; ocf.append(opcf); fcf.append(opcf-cap); debt_close.append(debt); cash_close.append(cash)
    df=pd.DataFrame({"Year":YEARS,"Deliveries (MWh)":deliveries,"Projects (10 MWh equiv.)":projects,"Price (₹/kWh)":price,"Revenue (₹cr)":revenue,"COGS (₹cr)":cogs,"Gross profit (₹cr)":gross,"Gross margin":np.divide(gross,revenue,out=np.zeros(8),where=np.array(revenue)!=0),"Employee cost":emp,"R&D":rd,"Other fixed cost":other,"EBITDA (₹cr)":ebitda,"Depreciation (₹cr)":dep,"Interest (₹cr)":interest,"PBT (₹cr)":pbt,"PAT (₹cr)":pat,"Operating cash flow proxy":ocf,"Capex":capex,"FCF proxy":fcf,"Debt closing proxy":debt_close,"Cash closing proxy":cash_close})
    return df,ass

st.sidebar.markdown("## ⚡ IRONGRID ENERGY")
st.sidebar.caption("Finance, fundraising and investor platform")
upload=st.sidebar.file_uploader("Upload revised IronGrid model (optional)",type=["xlsx"],key="model")
blob=load_bytes(upload)
if blob is None:
    st.error("The revised workbook is missing. Keep the supplied data file in the data folder or upload it in the sidebar.")
    st.stop()
xls=read_book(blob)
investor_upload=st.sidebar.file_uploader("Upload Tracxn investor export",type=["xlsx"],key="tracxn")
invest_xls=read_book(investor_upload.getvalue()) if investor_upload else None
page=st.sidebar.radio("NAVIGATION",["Executive overview","FY29 profitability","Financial dashboard","Scenario & sensitivity","Fundraising","Private credit","Valuation","Investor database","Investor portal","Battery simulator","Energy analytics","Model audit"])
st.sidebar.caption("All projections are planning assumptions. Battery telemetry is simulated.")
fin,ass=build_financial_view(blob)

if page=="Executive overview":
    header("LONG-DURATION ENERGY STORAGE · INDIA","Powering the hours beyond sunshine.","IronGrid Energy — proposed Indian iron-air stationary storage venture.")
    st.markdown('<div class="note">Concept-stage business. The 16–100 hour duration is a development target, not independently validated product performance. Battery telemetry below is simulated.</div>',unsafe_allow_html=True)
    cols=st.columns(4)
    cols[0].metric("Equity cap","₹10 cr","Maximum cumulative equity")
    cols[1].metric("Private credit target","₹50 cr","Separate; not committed")
    cols[2].metric("FY29 revenue",cr(fin.loc[2,"Revenue (₹cr)"]))
    cols[3].metric("FY29 PAT",cr(fin.loc[2,"PAT (₹cr)"]))
    left,right=st.columns([1.3,1])
    with left:
        st.subheader("Revenue and EBITDA trajectory")
        fig=go.Figure(); fig.add_bar(x=fin.Year,y=fin["Revenue (₹cr)"],name="Revenue")
        fig.add_scatter(x=fin.Year,y=fin["EBITDA (₹cr)"],name="EBITDA",mode="lines+markers",yaxis="y2")
        fig.update_layout(template="plotly_white",height=370,yaxis_title="Revenue (₹cr)",yaxis2=dict(title="EBITDA (₹cr)",overlaying="y",side="right"))
        st.plotly_chart(fig,use_container_width=True)
    with right:
        st.subheader("Management milestones")
        st.markdown("- FY27: engineering, validation and pilot readiness\n- FY28: initial paid pilots / early commercial delivery\n- FY29: target 40 MWh, four 10 MWh-equivalent projects\n- FY30+: scale only against pipeline, yield and customer acceptance")
        st.warning("FY29 40 MWh delivery target is aggressive and must be supported by a qualified pipeline and contract-manufacturing capacity.")

elif page=="FY29 profitability":
    header("MANAGEMENT TARGET","FY29 first positive PAT","Operating assumptions and profit bridge from the revised Excel model.")
    r=fin.iloc[2]
    cols=st.columns(5)
    for col,label,key,fmt in zip(cols,["Deliveries","Revenue","Gross margin","EBITDA","PAT"],["Deliveries (MWh)","Revenue (₹cr)","Gross margin","EBITDA (₹cr)","PAT (₹cr)"],["{:.0f} MWh","₹{:.2f} cr","{:.1%}","₹{:.2f} cr","₹{:.2f} cr"]):
        col.metric(label,fmt.format(r[key]))
    st.subheader("FY29 profit bridge")
    bridge=pd.DataFrame({"Line":["Revenue","COGS","Gross profit","Employee cost","R&D","Other fixed cost","Sales & marketing + warranty","EBITDA","Depreciation","Interest","PBT","Tax","PAT"],
        "₹ crore":[r["Revenue (₹cr)"],-r["COGS (₹cr)"],r["Gross profit (₹cr)"],-r["Employee cost"],-r["R&D"],-r["Other fixed cost"],-r["Revenue (₹cr)"]*(float(ass.iloc[10,4])+float(ass.iloc[11,4])),r["EBITDA (₹cr)"],-r["Depreciation (₹cr)"],-r["Interest (₹cr)"],r["PBT (₹cr)"],-(r["PBT (₹cr)"]-r["PAT (₹cr)"]),r["PAT (₹cr)"]]})
    st.dataframe(bridge,use_container_width=True,hide_index=True)
    st.subheader("FY27–FY34 profitability")
    fig=go.Figure()
    for col in ["EBITDA (₹cr)","PBT (₹cr)","PAT (₹cr)"]: fig.add_scatter(x=fin.Year,y=fin[col],name=col,mode="lines+markers")
    fig.add_hline(y=0,line_dash="dash",line_color="grey")
    fig.update_layout(template="plotly_white",height=380,yaxis_title="₹ crore")
    st.plotly_chart(fig,use_container_width=True)
    st.caption("The portal calculates a monitoring view from the workbook's editable assumptions. Excel formulas remain the source of truth; recalculate in Excel before investor circulation.")

elif page=="Financial dashboard":
    header("FINANCIAL PERFORMANCE","Integrated financial dashboard","FY27–FY34 model outputs and linked workbook schedules.")
    tabs=st.tabs(["P&L","Cash flow proxy","Balance sheet / debt","Workbook sheets"])
    with tabs[0]:
        st.dataframe(fin[["Year","Revenue (₹cr)","COGS (₹cr)","Gross margin","EBITDA (₹cr)","Depreciation (₹cr)","Interest (₹cr)","PBT (₹cr)","PAT (₹cr)"]].style.format({"Gross margin":"{:.1%}"}),use_container_width=True,hide_index=True)
        fig=px.bar(fin,x="Year",y=["Revenue (₹cr)","EBITDA (₹cr)","PAT (₹cr)"],barmode="group",template="plotly_white")
        st.plotly_chart(fig,use_container_width=True)
    with tabs[1]:
        st.dataframe(fin[["Year","Operating cash flow proxy","Capex","FCF proxy","Cash closing proxy"]],use_container_width=True,hide_index=True)
        st.warning("Cash figures are a simplified portal proxy. Review the workbook Cash Flow and Audit Checks tabs for the formal model; the current workbook has a known funding gap to resolve.")
    with tabs[2]:
        st.dataframe(fin[["Year","Debt closing proxy","Interest (₹cr)"]],use_container_width=True,hide_index=True)
        st.info("Private-credit drawdowns are hypothetical and capped at ₹50 crore; they are not lender commitments.")
    with tabs[3]:
        sh=st.selectbox("Select workbook worksheet",xls.sheet_names)
        st.dataframe(pd.read_excel(xls,sheet_name=sh,header=None),use_container_width=True)

elif page=="Scenario & sensitivity":
    header("WHAT-IF ANALYSIS","Scenario and sensitivity","Adjust FY29 delivery, price, variable cost and fixed operating costs.")
    a1,a2,a3=st.columns(3)
    with a1: mwh=st.slider("FY29 deliveries (MWh)",10,80,40,5)
    with a2: price=st.slider("Selling price (₹/kWh)",18000,27000,22500,500)
    with a3: cost=st.slider("Variable cost (₹/kWh)",12000,21000,16000,500)
    a4,a5,a6=st.columns(3)
    with a4: emp=st.number_input("Employee cost (₹cr)",0.0,20.0,7.5,.5)
    with a5: rd=st.number_input("R&D (₹cr)",0.0,20.0,5.5,.5)
    with a6: other=st.number_input("Other fixed costs (₹cr)",0.0,20.0,3.5,.5)
    rev=mwh*1000*price/1e7*1.02; cogs=mwh*1000*cost/1e7; gp=rev-cogs
    ebitda=gp-emp-rd-other-rev*.065
    dep=float(fin.loc[2,"Depreciation (₹cr)"]); interest=float(fin.loc[2,"Interest (₹cr)"])
    pbt=ebitda-dep-interest; pat=pbt-max(0,pbt)*.2517
    cols=st.columns(5)
    for col,label,val in zip(cols,["Revenue","Gross margin","EBITDA","PBT","PAT"],[rev,gp/rev if rev else 0,ebitda,pbt,pat]):
        col.metric(label, f"{val:.1%}" if label=="Gross margin" else (cr(val) if label!="Revenue" else cr(val)))
    st.subheader("PAT sensitivity: FY29 deliveries vs variable cost")
    grid=[]
    for vol in [20,30,40,50,60,70]:
        row=[]
        for unit in [14000,15000,16000,17000,18000,19000,20000]:
            rr=vol*1000*price/1e7*1.02; cc=vol*1000*unit/1e7
            ee=rr-cc-emp-rd-other-rr*.065
            pp=ee-dep-interest; row.append(pp-max(0,pp)*.2517)
        grid.append(row)
    heat=pd.DataFrame(grid,index=[20,30,40,50,60,70],columns=[14000,15000,16000,17000,18000,19000,20000])
    st.dataframe(heat.style.background_gradient(cmap="RdYlGn").format("{:.2f}"),use_container_width=True)
    st.caption("This sensitivity is a management planning calculation, not a validated production cost or customer price.")

elif page=="Fundraising":
    header("EQUITY STRATEGY","Fundraising dashboard","Maximum cumulative equity raise: ₹10 crore. Private credit remains separate.")
    amount=st.select_slider("Equity raise scenario (₹ crore)",options=[5.0,7.5,10.0],value=7.5)
    pre=st.number_input("Pre-money valuation (₹ crore)",min_value=1.0,value=25.0,step=1.0)
    post=pre+amount; dilution=amount/post
    cols=st.columns(4)
    cols[0].metric("Equity raised",cr(amount)); cols[1].metric("Pre-money",cr(pre)); cols[2].metric("Post-money",cr(post)); cols[3].metric("New investor dilution",f"{dilution:.1%}")
    use=pd.DataFrame({"Use":["R&D and validation","Pilot build / testing","Commercial pilots","Working capital","Contingency"],"Share":[.25,.25,.20,.15,.15]})
    use["Amount (₹cr)"]=use.Share*amount
    st.dataframe(use,use_container_width=True,hide_index=True)
    st.plotly_chart(px.pie(use,names="Use",values="Amount (₹cr)",hole=.55),use_container_width=True)
    st.warning("Raise scenarios are illustrative. The workbook's modelled equity inputs total ₹7.5 crore; verify actual timing and cap-table ownership before use.")

elif page=="Private credit":
    header("PRIVATE CREDIT","₹50 crore facility exploration","A separate financing target, not committed funding and not equity.")
    st.warning("Do not draw the full facility without bankable contracts, collateral, repayment capacity and lender approval.")
    amount=st.slider("Facility amount considered (₹cr)",0,50,20,5)
    rate=st.slider("Interest rate (%)",8.0,24.0,14.0,.5)/100
    mor=st.slider("Principal moratorium (years)",0,4,2)
    tenure=st.slider("Tenor (years)",3,10,7)
    draw=st.slider("Amount drawn now (₹cr)",0,amount,10,1)
    st.metric("Annual interest at selected draw",cr(draw*rate))
    rows=[]; opening=0
    for year in range(1,tenure+1):
        d=draw if year==1 else 0; bal=opening+d
        principal=0 if year<=mor else min(bal,amount/max(1,tenure-mor))
        interest=bal*rate; closing=bal-principal
        rows.append([year,opening,d,principal,interest,closing]); opening=closing
    st.dataframe(pd.DataFrame(rows,columns=["Year","Opening debt","Draw","Principal","Interest","Closing debt"]),use_container_width=True,hide_index=True)
    st.caption("Debt-service capacity must be assessed against contracted cash flows. DSCR shown in the Excel workbook is a proxy, not a lender-grade covenant calculation.")

elif page=="Valuation":
    header("VALUATION","Valuation dashboard","DCF, VC exit and First Chicago methods are retained in the workbook.")
    st.markdown("**Important:** Valuation outputs are sensitive to scale, margins, WACC, terminal growth and exit multiples. No comparable-company or precedent-transaction multiples are populated without sourced evidence.")
    for name in ["DCF Valuation","VC Exit","First Chicago","Valuation Summary","Comps & Deals"]:
        with st.expander(name):
            if name in xls.sheet_names: st.dataframe(pd.read_excel(xls,sheet_name=name,header=None),use_container_width=True)
    st.caption("Use the Excel workbook for formula-level detail and recalculate it in Excel before sharing externally.")

elif page=="Investor database":
    header("INVESTOR SCREENING","Tracxn investor database","Upload the Tracxn export to search its investor, portfolio and team worksheets.")
    if invest_xls is None:
        st.info("Upload TracxnExport-Investors-2026.xlsx using the sidebar. No investor names or contacts are fabricated.")
    else:
        sh=st.selectbox("Tracxn worksheet",invest_xls.sheet_names)
        df=pd.read_excel(invest_xls,sheet_name=sh,header=None)
        q=st.text_input("Search name, sector, portfolio, location or team")
        if q:
            mask=df.astype(str).apply(lambda col:col.str.contains(q,case=False,na=False)).any(axis=1)
            df=df[mask]
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.caption("Search results are from the uploaded export. External fit scores and investment tickets are not inferred unless supported by source evidence.")

elif page=="Investor portal":
    header("INVESTOR RELATIONS","The IronGrid investment case","Proposed Indian iron-air long-duration stationary storage venture.")
    st.markdown('<div class="note">Concept-stage venture. No commercial orders, LOIs, validated prototype performance, patents or financing commitments are represented unless documented separately.</div>',unsafe_allow_html=True)
    st.subheader("Capital plan")
    st.write("Equity: maximum ₹10 crore. Private credit: explore up to ₹50 crore separately, phased against technical and commercial milestones.")
    st.subheader("FY29 management target")
    st.write("The revised model targets 40 MWh of deliveries across four 10 MWh-equivalent projects and positive PAT. This is a management target, not an achieved result.")
    st.subheader("Milestones")
    st.dataframe(pd.DataFrame({"Stage":["Technical validation","Paid pilot","Repeatable manufacturing","Customer acceptance","Scale financing"],"Evidence":["Independent performance and safety tests","Signed pilot scope and payment terms","Yield, BOM and warranty data","Availability / reliability evidence","Lender and investor diligence"]}),use_container_width=True,hide_index=True)

elif page=="Battery simulator":
    header("VIRTUAL OPERATIONS LAB","Battery simulator","Explore a hypothetical iron-air storage system. All readings are simulated.")
    st.markdown('<div class="note">This is a simplified energy-balance simulation, not an electrochemical model or measured IronGrid system data.</div>',unsafe_allow_html=True)
    c=st.columns(3)
    capacity=c[0].slider("Energy capacity (MWh)",1,100,10); power=c[1].slider("Power (MW)",.5,20.,2.,.5); soc=c[2].slider("Starting SOC (%)",0,100,80)
    mode=st.selectbox("Mode",["Discharge","Charge","Idle"]); hours=st.slider("Duration (hours)",1,100,24); eff=st.slider("Assumed one-way efficiency (%)",50,100,75)/100
    initial=capacity*soc/100
    if mode=="Discharge": energy=max(0,initial-power*hours); moved=initial-energy
    elif mode=="Charge": energy=min(capacity,initial+power*hours*eff); moved=energy-initial
    else: energy=initial; moved=0
    st.metric("Final SOC",f"{energy/capacity:.1%}"); st.metric("Energy moved",f"{moved:.2f} MWh")
    x=np.arange(hours+1)
    y=np.maximum(0,initial-power*x) if mode=="Discharge" else (np.minimum(capacity,initial+power*x*eff) if mode=="Charge" else np.full(len(x),initial))
    fig=go.Figure(); fig.add_scatter(x=x,y=y/capacity*100,mode="lines",name="SOC"); fig.update_layout(template="plotly_white",height=350,xaxis_title="Hours",yaxis_title="SOC (%)",yaxis_range=[0,100])
    st.plotly_chart(fig,use_container_width=True)

elif page=="Energy analytics":
    header("GRID INTELLIGENCE","Energy analytics","Illustrative solar and demand profile; not live telemetry.")
    c=st.columns(2); solar_peak=c[0].slider("Solar peak (MW)",1.,10.,6.,.5); demand_peak=c[1].slider("Demand peak (MW)",1.,10.,5.,.5)
    h=np.arange(24); solar=solar_peak*np.maximum(0,np.sin((h-6)/12*np.pi)); demand=demand_peak*(.38+.25*np.exp(-((h-8)/2.5)**2)+.62*np.exp(-((h-19)/3.2)**2))
    fig=go.Figure(); fig.add_scatter(x=h,y=solar,name="Solar"); fig.add_scatter(x=h,y=demand,name="Demand"); fig.add_scatter(x=h,y=np.maximum(demand-solar,0),name="Demand gap")
    fig.update_layout(template="plotly_white",height=370,xaxis_title="Hour",yaxis_title="MW")
    st.plotly_chart(fig,use_container_width=True)

elif page=="Model audit":
    header("MODEL CONTROL","Audit and source workbook","Review checks and source schedules. Formula recalculation should be completed in Excel.")
    audit=pd.read_excel(xls,sheet_name="Audit Checks",header=None) if "Audit Checks" in xls.sheet_names else pd.DataFrame()
    if not audit.empty: st.dataframe(audit,use_container_width=True,hide_index=True)
    st.subheader("Source workbook")
    st.write(f"{len(xls.sheet_names)} worksheets: "+", ".join(xls.sheet_names))
    st.download_button("Download revised financial model",data=blob,file_name="IronGrid_FY29_Profitability_Revised_Model.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.warning("The workbook currently flags a funding gap and balance-sheet reconciliation work. Positive PAT does not imply positive free cash flow.")
