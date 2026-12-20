from pathlib import Path
import streamlit as st
import pandas as pd, gzip, json
import plotly.express as px
st.set_page_config(page_title="Medicare | 2024",layout="wide")
st.markdown("""<style>
[data-testid=stSidebar]{background:#102942}
[data-testid=stSidebar] label p,[data-testid=stSidebar] h2,[data-testid=stSidebar] [data-testid=stCaptionContainer] p{color:#e4f5fa!important}
[data-testid=stSidebar] [data-baseweb=select]>div,[data-testid=stSidebar] input{background:white;color:#102942}
[data-testid=stMetric]{background:#123550;padding:16px;border-radius:14px;border-top:4px solid #2dc2ad}
[data-testid=stMetric] *{color:white!important}
[data-testid=stMetricValue]{font-size:clamp(17px,2vw,30px)}
[data-testid=stColumn]:nth-child(2) [data-testid=stMetric]{background:#086862}
[data-testid=stColumn]:nth-child(3) [data-testid=stMetric]{background:#324881;border-color:#96bafa}
</style>""",unsafe_allow_html=True)
st.sidebar.header("Medicare insights")
st.caption("ESTHER IBRAHIM    /    MEDICARE PART B    /    2024")
page=st.sidebar.radio("Analysis",["Overview","Peer benchmarks","Anomaly detection","Review queue","Data quality","Methodology"])
st.title(page)
st.sidebar.caption('2024  /  FILTERS')

@st.cache_data
def load():
    with gzip.open(Path(__file__).with_name('dashboard_summary.json.gz'),'rt') as f:return json.load(f)
data=load()
dims={'National':'National','Provider state':'state','Provider type':'provider_type','Setting':'place_of_service'}
dim=dims[st.sidebar.selectbox('Filter by',list(dims))]
options=data[dim]
key='All' if dim=='National' else st.sidebar.selectbox('Selection',sorted(options))
d=options[key]
def table(name):return pd.DataFrame(d.get(name,[]))
st.sidebar.caption('Public summary · One filter at a time. Only groups with at least 30 NPIs are selectable. Breakdowns omit groups below 10 NPIs. Flags cannot establish fraud or overpayment.')
def bar(df,x,y,title):
    if len(df):
        fig=px.bar(df.iloc[::-1],x=x,y=y,orientation='h',title=title,color_discrete_sequence=['#087c76'])
        fig.update_yaxes(type='category',title=None)
        fig.update_layout(height=max(280,len(df)*31+105),xaxis_title=None,margin=dict(l=5,r=20,t=58,b=30))
        if x=='payments':fig.update_xaxes(tickprefix='$',tickformat='.2s')
        if x=='flagged_pct':fig.update_xaxes(ticksuffix='%')
        st.plotly_chart(fig,use_container_width=True)
if page=='Overview':
    x=table('summary').iloc[0]
    if x.n:
        a,b,c=st.columns(3)
        a.metric('NPIs',f'{x.providers:,.0f}');b.metric('Service units',f'{x.units:,.0f}');c.metric('Estimated payments',f'${x.paid:,.0f}')
        labels={'Provider type':'provider_type','Procedure':'procedure_code','State':'state'}
        group=labels[st.radio('Compare by',list(labels),horizontal=True)]
        top=table(group)
        if top.empty:st.info('No groups meet the display minimum.');st.stop()
        if group=='procedure_code':st.caption('Top 15 by payments or service units among displayed groups.')
        if x.paid>0:
            st.info(f"{top.category.iloc[0]} leads displayed groups with {top.payments.iloc[0]/x.paid:.1%} of estimated payments across {x.n:,.0f} published rows.")
        left,right=st.columns(2)
        with left:bar(top.head(10),'payments','category','Highest estimated payments')
        with right:bar(top.nlargest(10,'units'),'units','category','Most service units')
        st.subheader("Payment geography")
        st.caption("Each tile represents a state or DC. Blank values indicate no matching data. Other jurisdictions appear in the state table.")
        geo=table('state').rename(columns={'category':'state','payments':'dollars'})
        if geo.empty:st.info('No state groups meet the display minimum.');st.stop()
        tiles=["AK - - - - - - - - - - ME","- - - - - - - - - VT NH -","WA ID MT ND MN WI MI - NY MA RI -","OR NV WY SD IA IL IN OH PA NJ CT -","CA UT CO NE MO KY WV VA MD DE - -","- AZ NM KS AR TN NC SC DC - - -","- - - OK LA MS AL GA - - - -","HI - - TX - - - - FL - - -"]
        import plotly.graph_objects as go
        rates=dict(zip(geo.state,geo.dollars))
        z=[[rates.get(k) for k in row.split()] for row in tiles]
        chart=go.Figure(go.Heatmap(z=z,colorscale=['#ddf6ed','#51bca9','#087675','#123550'],xgap=4,ygap=4,
            colorbar=dict(tickprefix='$',tickformat='.2s'),customdata=[row.split() for row in tiles],
            hovertemplate='%{customdata} · $%{z:,.0f}<extra></extra>',hoverongaps=False))
        peak=max([v for v in rates.values() if v==v]+[1])
        for y,row in enumerate(tiles):
            for x0,k in enumerate(row.split()):
                if k!='-':
                    chart.add_annotation(x=x0,y=y,text=k,showarrow=False,font=dict(color='white' if (rates.get(k) or 0)>peak*.55 else '#153456' if k in rates else '#8796a3'))
        chart.update_xaxes(visible=False)
        chart.update_yaxes(visible=False,autorange='reversed')
        chart.update_layout(height=390,margin=dict(l=0,r=0,t=0,b=0),plot_bgcolor='#f2f6fa')
        st.plotly_chart(chart,use_container_width=True)
        with st.expander("State totals"):st.dataframe(geo,hide_index=True)
        with st.expander("Displayed breakdown"):st.dataframe(top,hide_index=True)
    else:st.info('No matching rows. Clear a filter.')
elif page=='Methodology':
    st.markdown("""
### What does one row represent?
A provider, procedure and service setting in the 2024 CMS Medicare Physician & Other Practitioners public file. Published aggregates can omit low-volume observations. A provider can appear multiple times.

### How are dollars calculated?
The average Medicare payment per service times service units estimates the payment for each row. Rounding can affect totals. Service units vary by procedure. Beneficiary counts overlap across rows.

### Which rows enter screening?
The peer comparison uses the same provider type, state, procedure and setting. It requires valid data, at least 20 units, at least 30 distinct providers in the group and a positive median. The group includes the provider under review. A high rate must exceed both 125% of the median and the third quartile plus 1.5 times the interquartile range.

### What does the model add?
Isolation Forest looks at relative payment and volume together. The cutoff comes from the 99th percentile of a separate calibration sample. Scoring includes training records. Without confirmed outcomes, the flag rate measures review workload. It cannot establish accuracy, fraud or savings.

### How should a reviewer use this?
Check the procedure, units, setting and reimbursement context before drawing conclusions. Filters preserve the original benchmarks. Keep provider-level exports local.
""")
elif page=='Data quality':
    st.write('Peer eligibility only. Within screen includes rows flagged by the model alone.')
    frame=table('quality')
    if len(frame):
        eligible=frame.loc[frame.result.isin(['Within screen','Review']),'rows_in_group'].sum()
        st.info(f"{eligible:,} of {frame.rows_in_group.sum():,} rows qualify for comparison ({eligible/frame.rows_in_group.sum():.1%}).")
    bar(frame,'rows_in_group','result','Benchmark eligibility and results')
    st.dataframe(frame,hide_index=True)
else:
    st.caption("Comparable rows only. Filters change the display, while original peer groups and model thresholds stay fixed.")
    if 'screen' not in d:st.info('No comparable records.');st.stop()
    x=table('screen').iloc[0]
    hist=table('hist')
    counts=hist.groupby('reason',as_index=False).records.sum().sort_values('records',ascending=False)
    a,b,c=st.columns(3)
    a.metric('Scored rows',f'{x.n:,}');b.metric('Rows flagged by either screen',f'{x.flagged:,}');c.metric('Flagged NPIs',f'{x.npis:,}')
    if x.n:st.caption(f"{x.flagged/x.n:.2%} of comparable rows were flagged for review by at least one method.")
    if not x.n:st.info('No comparable rows. Check Data quality or clear a filter.')
    elif page=='Peer benchmarks':
        frame=table('peers')
        if frame.empty:st.info('No peer groups meet the display minimum.');st.stop()
        bar(frame.head(15).sort_values('flagged_pct',ascending=False),'flagged_pct','provider_type','Peer flags (%) among the largest groups')
        st.dataframe(frame,hide_index=True)
    elif page=='Anomaly detection':
        st.write('Isolation Forest scores reflect unusual combinations of relative payment and service volume. Higher scores indicate more unusual patterns.')
        st.plotly_chart(px.bar(hist,x='score',y='records',color='reason',title='Score distribution by screening result'),use_container_width=True)
        st.dataframe(counts,hide_index=True)
    else:
        mix=counts[counts.reason!='Neither']
        bar(mix,'records','reason','Review workload by screening method')
        reason=st.selectbox("Include",['All flagged','Both screens','Peer only','Model only'])
        if reason!='All flagged':mix=mix[mix.reason==reason]
        st.write(f"{mix.records.sum():,} matching rows")
        st.dataframe(mix,hide_index=True)
        st.caption('Review both screens first, then peer only, then model only. Individual review records remain local.')
        st.download_button('Download summary',mix.to_csv(index=False),'review_counts.csv','text/csv')
