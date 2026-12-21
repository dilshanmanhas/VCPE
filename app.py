import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
from datetime import datetime

st.set_page_config(page_title='IronGrid Energy | Live Platform', page_icon='⚡', layout='wide')

NAVY = '#0B1623'
PANEL = '#132437'
GREEN = '#A3E635'
ORANGE = '#F59E0B'
BLUE = '#38BDF8'
MUTED = '#9FB0C2'

st.markdown(f"""
<style>
.stApp {{background:linear-gradient(135deg,#08121d 0%,#0d1c2c 55%,#10263a 100%); color:#edf4fa;}}
[data-testid="stSidebar"] {{background:#091522; border-right:1px solid #203449;}}
[data-testid="stMetric"] {{background:{PANEL}; padding:17px 18px; border:1px solid #263c51; border-radius:13px;}}
[data-testid="stMetricLabel"] p {{color:{MUTED} !important;}}
[data-testid="stMetricValue"] {{color:#f7fbff;}}
.block-container {{padding-top:1.4rem; padding-bottom:2.5rem;}}
h1,h2,h3 {{color:#f7fbff !important;}}
.eyebrow {{color:{GREEN}; font-size:0.78rem; font-weight:700; letter-spacing:2px; text-transform:uppercase;}}
.hero {{background:linear-gradient(115deg,#142b40,#102033); border:1px solid #2b465e; padding:24px 28px; border-radius:18px; margin-bottom:18px;}}
.hero h1 {{font-size:2.25rem; margin:4px 0 8px 0;}}
.hero p {{color:#b7c7d7; margin:0; font-size:1rem;}}
.note {{background:#182b3d; border-left:4px solid {ORANGE}; padding:12px 15px; border-radius:8px; color:#d6e1eb;}}
.card {{background:{PANEL}; border:1px solid #263c51; padding:16px; border-radius:13px;}}
.small {{font-size:0.82rem;color:{MUTED};}}
footer {{visibility:hidden;}}
</style>
""", unsafe_allow_html=True)

DATA_PATH = Path(__file__).parent / 'IronGrid_Financial_Model.xlsx'

@st.cache_data
def load_financials(path, file_bytes=None):
    source = file_bytes if file_bytes is not None else path
    xl = pd.ExcelFile(source)
    def read_sheet(name):
        return pd.read_excel(source, sheet_name=name, header=None)
    inc = read_sheet('Income Statement')
    cf = read_sheet('Cash Flow')
    bs = read_sheet('Balance Sheet')
    ass = read_sheet('Assumptions')
    val = read_sheet('Valuation')
    years = [str(x) for x in inc.iloc[0,1:7].tolist()]
    def row(df, label):
        idx = df.index[df.iloc[:,0].astype(str).str.strip().eq(label)]
        if len(idx)==0: return [np.nan]*6
        return pd.to_numeric(df.iloc[idx[0],1:7], errors='coerce').tolist()
    data = pd.DataFrame({
        'Year': years,
        'Revenue': row(inc,'Revenue'),
        'COGS': row(inc,'Cost of goods sold'),
        'Gross profit': row(inc,'Gross profit'),
        'Fixed operating cost': row(inc,'Fixed operating cost'),
        'EBITDA': row(inc,'EBITDA'),
        'Depreciation': row(inc,'Depreciation'),
        'Interest': row(inc,'Interest'),
        'PAT': row(inc,'Profit after tax'),
        'Operating cash flow': row(cf,'Operating cash flow'),
        'Capex': [-x for x in row(cf,'Capex')],
        'Equity raised': row(cf,'Equity raised'),
        'Net borrowing': row(cf,'Net borrowing'),
        'Closing cash': row(cf,'Closing cash (negative = funding gap)'),
        'Debt': row(bs,'Debt'),
        'MWh sold': row(ass,'Base volume (MWh sold)'),
        'Price ₹/kWh': row(ass,'Base price (₹/kWh)'),
        'Gross margin assumption': row(ass,'Gross margin'),
    })
    vals = {str(val.iloc[i,0]): pd.to_numeric(val.iloc[i,1], errors='coerce') for i in range(1,9)}
    return data, vals, ass

try:
    uploaded = st.sidebar.file_uploader('Replace financial model (optional)', type=['xlsx'])
    if uploaded:
        fin, valuation, assumptions = load_financials(DATA_PATH, uploaded.getvalue())
        st.sidebar.success('Using uploaded workbook')
    else:
        fin, valuation, assumptions = load_financials(DATA_PATH)
except Exception as e:
    st.error(f'Could not read the financial workbook: {e}')
    st.stop()

pages = ['Executive overview','Battery simulator','Energy analytics','Financial dashboard','Investor portal']
page = st.sidebar.radio('IRON GRID PLATFORM', pages, index=0)
st.sidebar.markdown('---')
st.sidebar.markdown('<div class="small">DEMO ENVIRONMENT · SIMULATED BATTERY TELEMETRY</div>', unsafe_allow_html=True)
st.sidebar.caption('Financial outputs are loaded from the supplied IronGrid workbook.')


def header(kicker, title, subtitle):
    st.markdown(f'<div class="eyebrow">{kicker}</div><div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)

def chart_layout(fig, height=340):
    fig.update_layout(height=height, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font_color='#dce7f0', margin=dict(l=20,r=20,t=45,b=20),
                      legend=dict(orientation='h',y=1.12,x=0))
    fig.update_xaxes(gridcolor='#263b50', zerolinecolor='#31475b')
    fig.update_yaxes(gridcolor='#263b50', zerolinecolor='#31475b')
    return fig

if page == 'Executive overview':
    header('LONG-DURATION ENERGY STORAGE · INDIA','Powering the hours beyond sunshine.','IronGrid Energy — proposed Indian iron-air battery platform | Interactive investor and operating demo')
    st.markdown('<div class="note">DEMO NOTICE: Battery readings and operating charts in this application are simulated. They are not measurements from a physical IronGrid battery installation.</div>',unsafe_allow_html=True)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric('Illustrative system capacity','10 MWh')
    c2.metric('Available energy','8.4 MWh','84% state of charge')
    c3.metric('Current output','2.1 MW','Discharging')
    c4.metric('Target duration','16–100 hours','Development target')
    left,right=st.columns([1.35,1])
    with left:
        st.subheader('Energy system at a glance')
        fig=go.Figure(go.Indicator(mode='gauge+number',value=84,title={'text':'State of charge · simulated'},number={'suffix':'%'},gauge={'axis':{'range':[0,100]},'bar':{'color':GREEN},'bgcolor':PANEL,'bordercolor':'#35516a','steps':[{'range':[0,20],'color':'#492b2b'},{'range':[20,50],'color':'#554522'},{'range':[50,100],'color':'#1c493d'}]}))
        st.plotly_chart(chart_layout(fig,300),use_container_width=True)
    with right:
        st.subheader('Platform modules')
        for name,desc in [('Battery simulator','Charge and discharge a configurable virtual system.'),('Energy analytics','Explore solar, demand and storage flows.'),('Financial dashboard','Review the six-year model from Excel.'),('Investor portal','Review the raise, valuation and milestones.')]:
            st.markdown(f'<div class="card" style="margin-bottom:9px"><b>{name}</b><div class="small">{desc}</div></div>',unsafe_allow_html=True)
    st.subheader('Financial trajectory from supplied model')
    fig=go.Figure(); fig.add_bar(x=fin.Year,y=fin.Revenue,name='Revenue',marker_color=BLUE); fig.add_scatter(x=fin.Year,y=fin.EBITDA,name='EBITDA',mode='lines+markers',line=dict(color=GREEN,width=3),yaxis='y2')
    fig.update_layout(yaxis=dict(title='Revenue · ₹ crore'),yaxis2=dict(title='EBITDA · ₹ crore',overlaying='y',side='right'),barmode='group')
    st.plotly_chart(chart_layout(fig,340),use_container_width=True)

elif page == 'Battery simulator':
    header('VIRTUAL OPERATIONS LAB','Battery simulator','Change system parameters and observe how a hypothetical iron-air storage system charges and discharges.')
    st.markdown('<div class="note">All values below are generated by a simplified simulation. They do not represent validated IronGrid chemistry, efficiency, degradation or hardware performance.</div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    with a: capacity=st.slider('Installed energy capacity (MWh)',1,100,10)
    with b: power=st.slider('Charge / discharge power (MW)',0.5,20.0,2.0,0.5)
    with c: soc0=st.slider('Starting state of charge (%)',0,100,80)
    d,e=st.columns(2)
    with d: mode=st.selectbox('Operating mode',['Discharge','Charge','Idle'])
    with e: hours=st.slider('Simulation duration (hours)',1,100,24)
    eff=st.slider('Assumed one-way efficiency (%)',50,100,75)/100
    rate=power/capacity
    energy0=capacity*soc0/100
    if mode=='Discharge': energy_end=max(0,energy0-power*hours); delta=energy0-energy_end; delivered=delta*eff; status='Discharging'
    elif mode=='Charge': energy_end=min(capacity,energy0+power*hours*eff); delta=energy_end-energy0; delivered=delta; status='Charging'
    else: energy_end=energy0; delta=0; delivered=0; status='Idle'
    soc_end=energy_end/capacity*100
    x=np.arange(hours+1)
    if mode=='Discharge': y=np.maximum(0,energy0-power*x)/capacity*100
    elif mode=='Charge': y=np.minimum(capacity,energy0+power*x*eff)/capacity*100
    else: y=np.full(len(x),soc0)
    m1,m2,m3,m4=st.columns(4)
    m1.metric('Final state of charge',f'{soc_end:.1f}%',f'{soc_end-soc0:+.1f} pp')
    m2.metric('Energy in system',f'{energy_end:.2f} MWh')
    m3.metric('Energy moved',f'{delta:.2f} MWh')
    m4.metric('Operating mode',status)
    fig=go.Figure(); fig.add_scatter(x=x,y=y,mode='lines',name='State of charge',line=dict(color=GREEN,width=4),fill='tozeroy',fillcolor='rgba(163,230,53,.10)')
    fig.update_layout(xaxis_title='Elapsed time (hours)',yaxis_title='State of charge (%)',yaxis_range=[0,100])
    st.plotly_chart(chart_layout(fig,380),use_container_width=True)
    st.info(f'Illustrative result: {mode.lower()} mode over {hours} hours at {power:.1f} MW. The simulation applies the selected efficiency assumption; it is not an electrochemical model.')

elif page == 'Energy analytics':
    header('GRID INTELLIGENCE','Energy analytics','Illustrative daily energy profile showing how storage can shift renewable electricity across time.')
    st.markdown('<div class="note">Illustrative profiles only — not live grid telemetry or a forecast for a named site.</div>',unsafe_allow_html=True)
    col1,col2=st.columns(2)
    with col1: solar_peak=st.slider('Solar peak generation (MW)',1.0,10.0,6.0,0.5)
    with col2: demand_peak=st.slider('Peak demand (MW)',1.0,10.0,5.0,0.5)
    hour=np.arange(0,24)
    solar=solar_peak*np.maximum(0,np.sin((hour-6)/12*np.pi))
    demand= demand_peak*(0.38+0.25*np.exp(-((hour-8)/2.5)**2)+0.62*np.exp(-((hour-19)/3.2)**2))
    surplus=np.maximum(solar-demand,0)
    gap=np.maximum(demand-solar,0)
    fig=go.Figure(); fig.add_scatter(x=hour,y=solar,name='Solar generation',mode='lines',line=dict(color=ORANGE,width=3)); fig.add_scatter(x=hour,y=demand,name='Electricity demand',mode='lines',line=dict(color=BLUE,width=3)); fig.add_scatter(x=hour,y=gap,name='Demand gap before storage',mode='lines',line=dict(color='#FB7185',dash='dot'))
    fig.update_layout(xaxis_title='Hour of day',yaxis_title='Power (MW)')
    st.plotly_chart(chart_layout(fig,400),use_container_width=True)
    surplus_mwh=float(surplus.sum()); gap_mwh=float(gap.sum())
    x1,x2,x3=st.columns(3); x1.metric('Illustrative solar surplus',f'{surplus_mwh:.1f} MWh/day'); x2.metric('Illustrative demand gap',f'{gap_mwh:.1f} MWh/day'); x3.metric('Peak demand',f'{demand.max():.1f} MW')
    st.subheader('How storage could help')
    st.write('A storage system can absorb some excess generation and discharge later when renewable output is low. Actual usable energy depends on system sizing, operating limits, losses, availability and the customer duty cycle.')

elif page == 'Financial dashboard':
    header('FINANCIAL PERFORMANCE','Six-year financial dashboard','Figures are read from the uploaded IronGrid_Financial_Model.xlsx workbook. Amounts are in ₹ crore unless stated otherwise.')
    st.markdown('<div class="note">Model outputs are illustrative assumptions, not audited results, committed financing, customer orders or guaranteed investor returns.</div>',unsafe_allow_html=True)
    c1,c2,c3,c4=st.columns(4)
    c1.metric('FY33 revenue',f"₹{fin.Revenue.iloc[-1]:,.0f} Cr")
    c2.metric('FY33 EBITDA',f"₹{fin.EBITDA.iloc[-1]:,.1f} Cr")
    c3.metric('FY33 closing cash',f"₹{fin['Closing cash'].iloc[-1]:,.1f} Cr")
    c4.metric('FY33 debt',f"₹{fin.Debt.iloc[-1]:,.0f} Cr")
    tab1,tab2,tab3=st.tabs(['Performance','Cash flow & funding','Valuation'])
    with tab1:
        fig=go.Figure(); fig.add_bar(x=fin.Year,y=fin.Revenue,name='Revenue',marker_color=BLUE); fig.add_scatter(x=fin.Year,y=fin.EBITDA,name='EBITDA',mode='lines+markers',line=dict(color=GREEN,width=3),yaxis='y2')
        fig.update_layout(yaxis_title='Revenue (₹ Cr)',yaxis2=dict(title='EBITDA (₹ Cr)',overlaying='y',side='right'))
        st.plotly_chart(chart_layout(fig,370),use_container_width=True)
        fig2=go.Figure(); fig2.add_scatter(x=fin.Year,y=fin['Gross margin assumption']*100,name='Gross margin',mode='lines+markers',line=dict(color=ORANGE,width=3)); fig2.update_layout(yaxis_title='Gross margin (%)',yaxis_ticksuffix='%')
        st.plotly_chart(chart_layout(fig2,280),use_container_width=True)
        st.dataframe(fin[['Year','MWh sold','Price ₹/kWh','Revenue','Gross profit','EBITDA','PAT']],hide_index=True,use_container_width=True)
    with tab2:
        fig=go.Figure(); fig.add_bar(x=fin.Year,y=fin['Operating cash flow'],name='Operating cash flow',marker_color=BLUE); fig.add_bar(x=fin.Year,y=-fin.Capex,name='Capex (outflow)',marker_color=ORANGE); fig.add_scatter(x=fin.Year,y=fin['Closing cash'],name='Closing cash',mode='lines+markers',line=dict(color=GREEN,width=3),yaxis='y2')
        fig.update_layout(barmode='group',yaxis_title='Cash flow (₹ Cr)',yaxis2=dict(title='Closing cash (₹ Cr)',overlaying='y',side='right'))
        st.plotly_chart(chart_layout(fig,370),use_container_width=True)
        st.dataframe(fin[['Year','Operating cash flow','Capex','Equity raised','Net borrowing','Closing cash','Debt']],hide_index=True,use_container_width=True)
    with tab3:
        keys=['Exit enterprise value (FY33)','Less: net debt','Exit equity value','Seed investor proceeds','Seed multiple (MOIC)','Seed IRR (6 years)','VC method: exit equity discounted to today','Supportable post-money after dilution','Proposed seed post-money']
        for label in keys:
            if label in valuation and pd.notna(valuation[label]):
                v=valuation[label]
                if 'MOIC' in label: st.metric(label,f'{v:.2f}x')
                elif 'IRR' in label: st.metric(label,f'{v:.2%}')
                else: st.metric(label,f'₹{v:,.2f} Cr')
        fig=go.Figure(go.Bar(x=['EV','Net debt','Equity value'],y=[valuation.get('Exit enterprise value (FY33)',0),-valuation.get('Less: net debt',0),valuation.get('Exit equity value',0)],marker_color=[BLUE,ORANGE,GREEN]))
        fig.update_layout(yaxis_title='₹ crore')
        st.plotly_chart(chart_layout(fig,300),use_container_width=True)
        st.caption('The model uses a 3.0x FY33 revenue exit multiple, 14.0625% seed stake after later rounds and a 6-year return period. Returns are scenario outputs, not promises.')
    st.download_button('Download source financial workbook',data=DATA_PATH.read_bytes(),file_name='IronGrid_Financial_Model.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

elif page == 'Investor portal':
    header('INVESTOR RELATIONS','The IronGrid investment case','A proposed Indian long-duration energy storage platform — concept-stage business seeking technical and commercial validation.')
    st.markdown('<div class="note">This is a proposed venture. No commercial traction, operating battery installation, signed customer contract or investor commitment is represented in this demo.</div>',unsafe_allow_html=True)
    c1,c2,c3=st.columns(3); c1.metric('Illustrative funding ask','₹35 Cr'); c2.metric('Model proposed seed post-money','₹100 Cr'); c3.metric('Model supportable post-money','₹118.34 Cr')
    st.subheader('Use of proposed ₹35 crore')
    uses=pd.DataFrame({'Category':['R&D and cell validation','Pilot line and tooling','Engineering and certification','Working capital and field pilots','Contingency'],'₹ crore':[10.5,10.5,7,5.6,1.4]})
    fig=px.pie(uses,values='₹ crore',names='Category',hole=.58)
    fig.update_traces(textposition='outside',textinfo='percent+label')
    st.plotly_chart(chart_layout(fig,420),use_container_width=True)
    st.subheader('Milestones to earn commercial readiness')
    milestones=pd.DataFrame({'Stage':['Lab validation','Prototype','Field pilot','Pilot manufacturing','First repeat orders'],'Target window':['0–6 months','6–18 months','18–30 months','30–48 months','36–60 months'],'Proof required':['Electrochemistry and safety data','Independent cell test results','Availability, efficiency and degradation data','Yield and cost validation','Paid orders and repeat procurement']})
    st.dataframe(milestones,hide_index=True,use_container_width=True)
    st.subheader('Investment risks to resolve')
    risks=pd.DataFrame({'Risk':['Technical performance','Manufacturing economics','Customer bankability','Capital intensity','Competition'],'What must be proven':['Efficiency, cycle life, degradation and safety','Repeatable yield and competitive cost/MWh','Pilot results, warranty and service capability','Adequate funding and staged capex','Defensible IP, differentiation and customer value']})
    st.dataframe(risks,hide_index=True,use_container_width=True)
    st.subheader('Investor enquiry')
    with st.form('investor_enquiry'):
        name=st.text_input('Name')
        organisation=st.text_input('Organisation')
        email=st.text_input('Email')
        interest=st.selectbox('Area of interest',['Investment discussion','Pilot partnership','Technology collaboration','Other'])
        submitted=st.form_submit_button('Prepare enquiry')
        if submitted:
            if not name or not email:
                st.warning('Please enter at least your name and email.')
            else:
                st.success('Enquiry details captured in this demo session. No email has been sent or data stored.')
                st.code(f'Name: {name}\nOrganisation: {organisation}\nEmail: {email}\nInterest: {interest}')

st.markdown('---')
st.markdown('<div class="small">IRONGRID ENERGY · INTERACTIVE CONCEPT DEMO · SIMULATED BATTERY DATA · FINANCIAL MODEL LINKED TO PROVIDED WORKBOOK</div>',unsafe_allow_html=True)
