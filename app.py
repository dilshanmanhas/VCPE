import streamlit as st
import pandas as pd, numpy as np
import plotly.express as px, plotly.graph_objects as go
from io import BytesIO
from pathlib import Path

st.set_page_config(page_title="IronGrid | Investor & Finance Portal", page_icon="⚡", layout="wide")
NAVY="#14283F"; RUST="#C45B32"; BLUE="#47799B"; BG="#F6F8FB"
st.markdown(f"""<style>
[data-testid="stAppViewContainer"]{{background:{BG};color:{NAVY}}}
[data-testid="stSidebar"]{{background:{NAVY}}}[data-testid="stSidebar"] *{{color:white!important}}
h1,h2,h3{{color:{NAVY}}}.block-container{{padding-top:1.6rem}}
.metric-card{{background:white;border:1px solid #e3e9ef;border-radius:14px;padding:15px 17px;min-height:100px}}
.metric-label{{font-size:.82rem;color:#64758a}}.metric-value{{font-size:1.6rem;font-weight:750;color:{NAVY}}}
.small-note{{font-size:.78rem;color:#64758a}}
</style>""",unsafe_allow_html=True)

YEARS=["FY27","FY28","FY29","FY30","FY31","FY32","FY33","FY34"]
def card(label,value,note=""):
    st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="small-note">{note}</div></div>',unsafe_allow_html=True)
def cr(x): return f"₹{x:,.2f} cr"
def read_xlsx(upload, default):
    if upload is not None: b=upload.getvalue()
    elif Path(default).exists(): b=Path(default).read_bytes()
    else: return None
    try: return pd.ExcelFile(BytesIO(b))
    except Exception: return None
def sheet_df(xls,name):
    if xls is None or name not in xls.sheet_names: return pd.DataFrame()
    return pd.read_excel(xls, sheet_name=name, header=None)
def find_sheet_value(df, terms, default=None):
    if df.empty:return default
    for _,r in df.iterrows():
        label=str(r.iloc[0]).strip().lower()
        if any(t in label for t in terms):
            vals=[v for v in r.iloc[1:].tolist() if pd.notna(v) and isinstance(v,(int,float,np.integer,np.floating))]
            if vals:return vals
    return default
def workbook_summary(xls):
    if xls is None:return {}
    out={}
    for sh in ["Inputs","Demand","IS","CF","BS","DCF","Scenarios","Sources"]:
        out[sh]=sheet_df(xls,sh)
    return out

st.sidebar.markdown("## ⚡ IRONGRID ENERGY")
st.sidebar.caption("Finance, fundraising & investor portal")
fin_upload=st.sidebar.file_uploader("Latest IronGrid financial model",type=["xlsx"],key="fin")
invest_upload=st.sidebar.file_uploader("Tracxn investor export",type=["xlsx"],key="invest")
fin_xls=read_xlsx(fin_upload,"data/IronGrid_Full_Model.xlsx")
inv_xls=read_xlsx(invest_upload,"data/TracxnExport-Investors-2026.xlsx")
page=st.sidebar.radio("NAVIGATION",["Executive Dashboard","Integrated Forecast","Fundraising","Private Credit","Valuation","Investor Database","Investor Portal","Battery Simulator","Energy Analytics","Model Audit"])
st.sidebar.caption("Forecasts and analytical estimates are not actual operating results or financing commitments.")

# Editable operating assumptions: illustrative framework, not falsely claimed as workbook actuals.
with st.sidebar.expander("Forecast assumptions",expanded=False):
    default_rev=[0,8,20,45,90,160,260,390]
    rev=st.session_state.get("rev",default_rev)
    start_rev=st.number_input("FY28 pilot revenue (₹ cr)",min_value=0.0,value=float(rev[1]),step=1.0)
    growth=st.slider("Annual revenue growth after FY28",0.0,2.0,0.65,0.05)
    gm=st.slider("FY28 gross margin",0.05,0.70,0.20,0.01)
    gm_step=st.slider("Annual gross margin improvement",0.0,0.10,0.04,0.005)
    fixed=st.number_input("FY27 fixed operating cost (₹ cr)",min_value=0.0,value=12.0)
    capex=st.number_input("FY27/FY28 initial capex (₹ cr)",min_value=0.0,value=8.0)

def build_forecast():
    revenue=[0.0]
    for i in range(1,8): revenue.append(start_rev*((1+growth)**(i-1)))
    margin=[0]+[min(.65,gm+gm_step*(i-1)) for i in range(1,8)]
    cogs=[r*(1-m) for r,m in zip(revenue,margin)]
    gross=[r-c for r,c in zip(revenue,cogs)]
    fixed_cost=[fixed, fixed*1.12, fixed*1.24, fixed*1.38, fixed*1.53, fixed*1.70, fixed*1.88, fixed*2.08]
    rd=[fixed*.35,fixed*.40,fixed*.45,fixed*.50,fixed*.55,fixed*.60,fixed*.65,fixed*.70]
    ebitda=[gross[i]-fixed_cost[i]-rd[i] for i in range(8)]
    dep=[0,capex*.10,capex*.15,capex*.22,capex*.30,capex*.38,capex*.45,capex*.52]
    interest=[0]*8
    pat=[ebitda[i]-dep[i]-interest[i] for i in range(8)]
    wc=[0]+[revenue[i]*.12 for i in range(1,8)]
    ocf=[pat[i]+dep[i]-(wc[i]-(wc[i-1] if i else 0)) for i in range(8)]
    cx=[capex,capex*1.5,capex*1.2,capex*2.5,capex*3,capex*3.5,capex*4,capex*4.5]
    fcf=[ocf[i]-cx[i] for i in range(8)]
    return pd.DataFrame({"Year":YEARS,"Revenue (₹ cr)":revenue,"Gross margin":margin,"COGS (₹ cr)":cogs,"Gross profit (₹ cr)":gross,"Fixed opex (₹ cr)":fixed_cost,"R&D (₹ cr)":rd,"EBITDA (₹ cr)":ebitda,"Depreciation (₹ cr)":dep,"PAT proxy (₹ cr)":pat,"Working capital (₹ cr)":wc,"Operating cash flow (₹ cr)":ocf,"Capex (₹ cr)":cx,"FCF (₹ cr)":fcf})
forecast=build_forecast()

if page=="Executive Dashboard":
    st.title("IronGrid Energy | Executive Dashboard")
    st.caption("Indian iron-air long-duration energy storage venture — investor and management view")
    c=st.columns(4)
    with c[0]:card("Equity fundraising cap","₹10 cr","Maximum next-round equity ask")
    with c[1]:card("Private credit explored","₹50 cr","Separate, milestone-linked facility")
    with c[2]:card("First revenue","FY28","Pilot and early B2B commercialisation")
    with c[3]:card("Forecast horizon","FY27–FY34","FY27 base/pre-commercial year")
    st.markdown("### Strategic priorities")
    a,b=st.columns(2)
    with a:
        st.markdown("**Commercialisation**")
        st.write("FY27 product development and validation → FY28 paid pilots → FY29 customer expansion → FY30 onwards manufacturing scale-up.")
        st.markdown("**Capital strategy**")
        st.write("Raise no more than ₹10 crore equity. Explore up to ₹50 crore of private credit separately, with drawdowns conditional on contracts, collateral and debt-service capacity.")
    with b:
        st.markdown("**Technology**")
        st.write("Iron-air chemistry uses a reversible iron/iron-oxide reaction. The 16–100 hour duration remains a development target and must not be represented as validated product performance.")
        st.markdown("**Current status discipline**")
        st.warning("No customer LOIs, commercial deployments, validated prototype performance or committed financing should be claimed unless independently documented.")
    st.markdown("### Illustrative forecast")
    fig=go.Figure()
    fig.add_trace(go.Bar(x=forecast.Year,y=forecast["Revenue (₹ cr)"],name="Revenue"))
    fig.add_trace(go.Scatter(x=forecast.Year,y=forecast["EBITDA (₹ cr)"],name="EBITDA",mode="lines+markers",yaxis="y2"))
    fig.update_layout(template="plotly_white",height=380,yaxis_title="Revenue (₹ cr)",yaxis2=dict(title="EBITDA (₹ cr)",overlaying="y",side="right"))
    st.plotly_chart(fig,use_container_width=True)
    st.caption("Illustrative editable management assumptions in this portal; replace with an approved integrated model before investor circulation.")

elif page=="Integrated Forecast":
    st.title("Integrated Forecast | FY27–FY34")
    st.info("This page provides a transparent editable planning forecast. It does not silently overwrite the uploaded source workbook. The revised assumptions should be approved and then incorporated into the formal integrated Excel model.")
    st.dataframe(forecast.style.format({"Gross margin":"{:.1%}"}),use_container_width=True,hide_index=True)
    tabs=st.tabs(["Revenue & EBITDA","Cash flow","Source workbook"])
    with tabs[0]:
        fig=px.bar(forecast,x="Year",y=["Revenue (₹ cr)","EBITDA (₹ cr)"],barmode="group",template="plotly_white")
        st.plotly_chart(fig,use_container_width=True)
    with tabs[1]:
        fig=go.Figure()
        for col in ["Operating cash flow (₹ cr)","Capex (₹ cr)","FCF (₹ cr)"]:fig.add_trace(go.Bar(x=forecast.Year,y=forecast[col],name=col))
        fig.update_layout(barmode="group",template="plotly_white")
        st.plotly_chart(fig,use_container_width=True)
    with tabs[2]:
        if fin_xls:
            st.write("Available source workbook sheets:",", ".join(fin_xls.sheet_names))
            sh=st.selectbox("Inspect source sheet",fin_xls.sheet_names)
            st.dataframe(pd.read_excel(fin_xls,sheet_name=sh,header=None),use_container_width=True)
        else:st.warning("Upload the latest IronGrid workbook in the sidebar.")

elif page=="Fundraising":
    st.title("Equity Fundraising | Maximum ₹10 crore")
    st.caption("Equity and private credit are separate funding instruments.")
    amount=st.select_slider("Equity raise scenario (₹ crore)",options=[5.0,7.5,10.0],value=7.5)
    pre=st.number_input("Pre-money valuation (₹ crore)",min_value=1.0,value=60.0,step=1.0)
    post=pre+amount; dilution=amount/post
    c=st.columns(4)
    with c[0]:card("Equity raise",cr(amount))
    with c[1]:card("Pre-money",cr(pre))
    with c[2]:card("Post-money",cr(post))
    with c[3]:card("New investor ownership",f"{dilution:.1%}")
    st.markdown("### Illustrative cap table immediately after this round")
    st.dataframe(pd.DataFrame({"Holder":["Existing shareholders (collectively)","New investor"],"Ownership":[1-dilution,dilution]}).assign(Ownership=lambda d:d.Ownership.map(lambda x:f"{x:.1%}")),hide_index=True,use_container_width=True)
    st.markdown("### Use of proceeds")
    weights={"R&D and engineering":.25,"Pilot build and testing":.25,"Commercialisation and customer pilots":.20,"Working capital":.15,"Contingency":.15}
    allocation=pd.DataFrame({"Use":list(weights),"Share":list(weights.values()),"Amount (₹ cr)":[amount*v for v in weights.values()]})
    st.dataframe(allocation,use_container_width=True,hide_index=True)
    st.plotly_chart(px.pie(allocation,names="Use",values="Amount (₹ cr)",hole=.55),use_container_width=True)
    runway=st.slider("Monthly net cash burn after funding (₹ lakh)",5,150,45,5)
    st.metric("Simple gross runway",f"{amount*100/runway:.1f} months")
    st.caption("Runway is a simple cash/ burn estimate before revenue, debt service and timing effects. It is not a cash-flow forecast.")
    st.markdown("### Staged capitalisation illustration")
    st.write("Model 2–3 future rounds only after milestone achievement. Future valuations and rounds are hypothetical, not historical funding.")
    r1=st.number_input("Illustrative next tranche (₹ cr)",0.0,20.0,2.5,.5)
    v1=st.number_input("Illustrative pre-money for tranche (₹ cr)",1.0,500.0,80.0,5.0)
    st.metric("Tranche dilution",f"{r1/(v1+r1):.1%}" if r1 else "0.0%")

elif page=="Private Credit":
    st.title("Private Credit Strategy | Up to ₹50 crore")
    st.warning("₹50 crore is a financing target to explore, not committed or assumed to be immediately available. Draw only against bankable milestones and repayment capacity.")
    c=st.columns(3)
    with c[0]:card("Target facility","₹50 cr","Separate from equity")
    with c[1]:card("Illustrative interest","14%","Editable planning assumption")
    with c[2]:card("Suggested approach","Phased","Milestone-linked drawdown")
    amt=st.slider("Facility amount considered (₹ cr)",0,50,20,5)
    rate=st.slider("Annual interest rate (%)",8.0,24.0,14.0,.5)/100
    mor=st.slider("Principal moratorium (months)",0,36,12,3)
    tenure=st.slider("Total tenure (years)",2,7,5)
    draw_year=st.selectbox("Drawdown profile",["All at close (not recommended by default)","₹10cr tranches against milestones","Project-specific drawdowns"])
    annual_interest=amt*rate
    st.metric("Annual interest at full drawn amount",cr(annual_interest))
    st.metric("Monthly interest-only equivalent",cr(annual_interest/12))
    st.markdown("### Illustrative debt schedule")
    years=list(range(1,tenure+1))
    opening=amt; rows=[]
    annual_principal=amt/max(1,tenure-(mor/12))
    for y in years:
        principal=0 if y<=mor/12 else min(opening,annual_principal)
        interest=opening*rate
        rows.append({"Year":f"Year {y}","Opening debt":opening,"Interest":interest,"Principal":principal,"Closing debt":opening-principal})
        opening-=principal
    debt=pd.DataFrame(rows)
    st.dataframe(debt.style.format("{:.2f}"),use_container_width=True,hide_index=True)
    dscr_cash=st.number_input("Annual cash available for debt service (₹ cr)",0.0,200.0,8.0)
    service=float(debt.iloc[0]["Interest"]+debt.iloc[0]["Principal"])
    st.metric("Illustrative first-year DSCR",f"{dscr_cash/service:.2f}x" if service else "N/M")
    st.markdown("### Instrument suitability")
    st.dataframe(pd.DataFrame([
      ["Equipment finance","Against eligible equipment","Asset purchase and installation"],
      ["Project finance","Contracted project cash flows","After bankable offtake / EPC arrangements"],
      ["Working-capital facility","Receivables / inventory","After repeatable sales and collections"],
      ["Venture debt","Usually alongside equity","Only with credible runway and covenants"],
      ["Structured private credit","Negotiated collateral / cash sweep","Potentially expensive; covenant review essential"]
    ],columns=["Instrument","Typical basis","Potential use"]),hide_index=True,use_container_width=True)
    st.caption("DSCR, interest and repayment are illustrative. Obtain lender terms and legal/tax advice before treating them as financing commitments.")

elif page=="Valuation":
    st.title("Valuation Dashboard")
    st.caption("Early-stage valuation is highly assumption-sensitive. These are analytical estimates, not a fairness opinion.")
    ebitda=float(forecast.loc[forecast.Year=="FY34","EBITDA (₹ cr)"].iloc[0]); revenue=float(forecast.loc[forecast.Year=="FY34","Revenue (₹ cr)"].iloc[0])
    st.markdown("### DCF")
    wacc=st.slider("WACC (%)",12.0,35.0,21.0,.5)/100
    tg=st.slider("Terminal growth (%)",1.0,6.0,4.0,.25)/100
    fcfs=forecast.loc[1:,"FCF (₹ cr)"].tolist()
    pv=sum(fcfs[i]/((1+wacc)**(i+1)) for i in range(len(fcfs)))
    tv=(fcfs[-1]*(1+tg)/(wacc-tg)) if wacc>tg else np.nan
    dcf_ev=pv+(tv/((1+wacc)**len(fcfs)) if np.isfinite(tv) else 0)
    st.metric("Illustrative DCF enterprise value",cr(dcf_ev))
    st.caption("This simplified DCF uses the editable forecast FCF proxy. Replace with audited FCFF, a reconciled debt schedule and tax/terminal assumptions for formal valuation.")
    st.markdown("### Exit / VC method")
    x1,x2=st.columns(2)
    with x1: rev_mult=st.slider("FY34 EV / Revenue",0.5,8.0,3.0,.25)
    with x2: target_irr=st.slider("Investor target IRR (%)",20,60,40)/100
    holding=st.slider("Holding period (years)",3,8,5)
    exit_ev=revenue*rev_mult
    current_ev=exit_ev/(1+target_irr)**holding
    st.metric("Exit enterprise value",cr(exit_ev))
    st.metric("VC-method implied current value",cr(current_ev))
    st.markdown("### First Chicago")
    scenarios=st.data_editor(pd.DataFrame({"Case":["Bull","Base","Bear"],"Probability":[.2,.5,.3],"Exit EV (₹ cr)":[exit_ev*1.6,exit_ev,exit_ev*.45]}),hide_index=True,use_container_width=True)
    if abs(scenarios["Probability"].sum()-1)>1e-6:st.error("Scenario probabilities must total 100%.")
    else:
        weighted=(scenarios.Probability*scenarios["Exit EV (₹ cr)"]).sum()
        st.metric("Probability-weighted exit EV",cr(weighted))
    st.markdown("### Comparable company / precedent analysis")
    st.info("Comparable-company and precedent-transaction multiples require verified current market and transaction data. No fabricated multiples are inserted here. Add sourced comparables and disclosed transaction values before relying on these methods.")
    st.markdown("### Valuation method coverage")
    st.dataframe(pd.DataFrame({"Method":["DCF","VC / Exit Multiple","First Chicago","Comparable Companies","Precedent Transactions","Berkus / Scorecard"],"Portal status":["Illustrative calculator","Illustrative calculator","Probability-weighted calculator","Requires sourced comps","Requires verified transactions","Qualitative support only"]}),hide_index=True,use_container_width=True)

elif page=="Investor Database":
    st.title("Investor Database | Tracxn")
    if inv_xls is None:
        st.warning("Upload TracxnExport-Investors-2026.xlsx in the sidebar to activate investor screening.")
    else:
        st.write("Worksheets found:",", ".join(inv_xls.sheet_names))
        chosen=st.selectbox("Investor data worksheet",inv_xls.sheet_names)
        df=pd.read_excel(inv_xls,sheet_name=chosen)
        st.caption(f"{len(df):,} rows • {len(df.columns)} columns")
        search=st.text_input("Search investor, portfolio company, sector or team member")
        if search:
            mask=df.astype(str).apply(lambda col:col.str.contains(search,case=False,na=False)).any(axis=1)
            df=df[mask]
        st.dataframe(df,use_container_width=True,hide_index=True)
        st.download_button("Download filtered investor list",df.to_csv(index=False).encode(),file_name="IronGrid_investor_shortlist.csv",mime="text/csv")
        st.info("Investor fit scores and prioritisation require mapping the export's actual column names and portfolio evidence. No investor commitment or ticket size is inferred.")

elif page=="Investor Portal":
    st.title("IronGrid Fundraising Opportunities")
    st.markdown("### Equity opportunity")
    st.metric("Maximum equity raise","₹10 crore")
    st.write("Scenarios: ₹5 crore, ₹7.5 crore and ₹10 crore. Pre-money, post-money and dilution are adjustable in Fundraising.")
    st.markdown("### Private credit opportunity")
    st.metric("Private credit target","Up to ₹50 crore")
    st.write("Separate, potentially phased financing subject to lender diligence, collateral, contracted cash flows and debt-service capacity.")
    st.markdown("### Company information")
    st.write("IronGrid is developing an iron-air long-duration storage proposition for stationary applications. Product performance, customer adoption, manufacturing economics and financing remain subject to validation.")
    with st.form("contact"):
        n=st.text_input("Name"); em=st.text_input("Email"); org=st.text_input("Organisation"); msg=st.text_area("Message")
        ok=st.form_submit_button("Submit enquiry")
        if ok:
            if not n.strip() or "@" not in em:st.error("Enter your name and a valid email.")
            else:st.success("Enquiry captured in this session. No email is sent unless an email integration is configured.")

elif page=="Battery Simulator":
    st.title("Battery Simulator")
    st.caption("Illustrative model only — not real IronGrid prototype data.")
    cap=st.number_input("Capacity (MWh)",1.0,1000.0,100.0)
    soc=st.slider("Initial SOC (%)",0,100,50)
    power=st.number_input("Charge/discharge power (MW)",.1,300.0,10.0)
    hrs=st.slider("Operating duration (hours)",1,100,16)
    eff=st.slider("Assumed round-trip efficiency (%)",10,90,45)
    energy=cap*soc/100
    delivered=min(energy,power*hrs)*eff/100
    st.metric("Illustrative deliverable energy",f"{delivered:.1f} MWh")
    st.metric("Duration at selected power",f"{delivered/power:.1f} hours")
    st.info("Efficiency is a user-selected assumption, not a validated IronGrid specification.")

elif page=="Energy Analytics":
    st.title("Energy Analytics")
    hours=np.arange(0,24,.5); solar=np.maximum(0,np.sin((hours-6)/12*np.pi))*5
    load=2+0.7*np.sin((hours-7)/24*2*np.pi)+.3*np.maximum(0,np.sin((hours-17)/7*np.pi))
    df=pd.DataFrame({"Hour":hours,"Renewable generation (MW)":solar,"Load (MW)":load})
    st.plotly_chart(px.line(df,x="Hour",y=["Renewable generation (MW)","Load (MW)"],template="plotly_white"),use_container_width=True)
    st.caption("Generated demonstration profile, not site telemetry.")

else:
    st.title("Model Audit & Source Workbook")
    if fin_xls is None:st.warning("Upload the latest financial workbook.")
    else:
        st.write("Workbook sheets:",", ".join(fin_xls.sheet_names))
        required=["Inputs","Scenarios","Demand","IS","CF","BS","DCF","Sources"]
        missing=[x for x in required if x not in fin_xls.sheet_names]
        if missing:st.error("Missing required sheets: "+", ".join(missing))
        else:st.success("All eight expected source sheets are present.")
        sh=st.selectbox("Inspect sheet",fin_xls.sheet_names,key="audit_sheet")
        st.dataframe(pd.read_excel(fin_xls,sheet_name=sh,header=None),use_container_width=True)
        st.info("The uploaded workbook is displayed as source data. Formula recalculation is not performed by Streamlit; recalculate and save the Excel workbook in Excel/LibreOffice before upload if formula cached values need refreshing.")
