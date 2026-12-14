import io
from dataclasses import replace, asdict
from datetime import date
import pandas as pd
import streamlit as st
import plotly.express as px
from model import Plan, project, goal

st.set_page_config(page_title='Pension Planner',page_icon='📈',layout='wide')
st.title('Pension Planner')
st.caption('Personal retirement dashboard · ZAR · Starting January 2027')
def money(n): return f'R{n:,.2f}'
def reset():
    for k,v in asdict(Plan()).items(): st.session_state[k]=v
for k,v in asdict(Plan()).items():
    if k not in st.session_state: st.session_state[k]=v
with st.sidebar:
    st.header('Your pension strategy')
    st.button('Reset assumptions',on_click=reset)
    for key,label in [('balance','Current pension balance'),('employer','Monthly employer contribution'),('employee','Monthly employee contribution'),('avc','Monthly AVC'),('target','Retirement goal')]:
        st.number_input(label+' (R)',min_value=1.0 if key=='target' else 0.0,step=100.0,key=key)
    st.subheader('Time until retirement')
    a,b=st.columns(2)
    a.number_input('Years',min_value=0,max_value=50,key='years')
    b.number_input('Months',min_value=0,max_value=11,key='months')
    st.subheader('Growth assumptions')
    for key,label,low,high,step in [('growth','Annual investment return',0.,16.,.5),('raise_rate','Annual employer / employee increase',0.,12.,.5),('avc_raise','Annual AVC increase',0.,20.,.5),('inflation','Annual inflation',0.,12.,.5),('withdrawal','Annual withdrawal rate',2.,8.,.25)]:
        st.slider(label+' (%)',low,high,step=step,key=key)
p=Plan(**{k:st.session_state[k] for k in asdict(Plan())})
balance,paid,rows,points=project(p)
retire=date(2027+p.duration//12,p.duration%12+1,1)
real=balance/(1+p.inflation/100)**(p.duration/12)
income=balance*p.withdrawal/1200
st.metric('Projected retirement fund',money(balance))
st.write(f'Retirement: **{retire:%B %Y}** · {p.duration} monthly contributions')
st.progress(min(1.,balance/p.target),text=f'{balance/p.target:.1%} of {money(p.target)} target')
st.caption(f'{money(abs(p.target-balance))} '+('remaining to target' if balance<p.target else 'above target'))
for col,label,value in zip(st.columns(4),['Today’s money','Monthly income','Real monthly income','Investment growth'],[real,income,real*p.withdrawal/1200,balance-p.balance-paid]): col.metric(label,money(value))
for col,label,value in zip(st.columns(3),['Current monthly contribution','Future contributions','Final monthly contribution'],[p.employer+p.employee+p.avc,paid,rows[-1]['Monthly'] if rows else 0]): col.metric(label,money(value))
t1,t2,t3,t4=st.tabs(['Growth chart','Compare scenarios','Annual breakdown','Goal planner'])
with t1:
    df=pd.DataFrame(points); df['Date']=pd.to_datetime('2027-01-01')+df.Month.map(lambda m:pd.DateOffset(months=m))
    fig=px.line(df,x='Date',y=['Pension','Capital'],labels={'value':'ZAR','variable':'Series'})
    fig.add_hline(y=p.target,line_dash='dash',annotation_text='Retirement target')
    st.plotly_chart(fig,use_container_width=True)
    composition=pd.DataFrame({'Source':['Starting balance','New contributions','Investment growth'],'Amount':[p.balance,paid,balance-p.balance-paid]})
    if balance>0: st.plotly_chart(px.pie(composition,names='Source',values='Amount',hole=.55),use_container_width=True)
with t2:
    scenarios=[]
    for rate in sorted(set([8,9,10,10.5,11,12,p.growth])):
        v=project(replace(p,growth=rate))[0]; scenarios.append({'Return (%)':rate,'Pension':v,'Monthly income':v*p.withdrawal/1200,'Real monthly income':v*p.withdrawal/1200/(1+p.inflation/100)**(p.duration/12)})
    s=pd.DataFrame(scenarios)
    st.plotly_chart(px.bar(s,x='Return (%)',y='Pension',text_auto='.3s'),use_container_width=True)
    st.dataframe(s.style.format({k:'R{:,.2f}' for k in s.columns[1:]}),hide_index=True,use_container_width=True)
with t3:
    annual=pd.DataFrame(rows,columns=['Year','Months','Opening','AVC','Monthly','Contributions','Growth','Closing'])
    st.dataframe(annual.style.format({k:'R{:,.2f}' for k in annual.columns[2:]}),hide_index=True,use_container_width=True)
    st.download_button('Download CSV',annual.to_csv(index=False),'pension_projection.csv','text/csv')
    buffer=io.BytesIO()
    with pd.ExcelWriter(buffer,engine='openpyxl') as writer:
        annual.to_excel(writer,sheet_name='Annual projection',index=False)
        pd.DataFrame(list(asdict(p).items()),columns=['Assumption','Value']).to_excel(writer,sheet_name='Assumptions',index=False)
        s.to_excel(writer,sheet_name='Scenarios',index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width=max(15,min(35,max(len(str(c.value or '')) for c in col)+2))
        for row in writer.book['Annual projection'].iter_rows(min_row=2,min_col=3):
            for cell in row: cell.number_format='"R"#,##0.00'
    st.download_button('Download Excel workbook',buffer.getvalue(),'pension_projection.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
with t4:
    avc,rate=goal(p)
    if avc is None: st.info('Enter a retirement period greater than zero.')
    else:
        a,b,c=st.columns(3); a.metric('Required starting AVC',money(avc)); b.metric('Additional monthly AVC',money(max(0,avc-p.avc))); c.metric('Required annual return',f'{rate:.2f}%' if rate is not None else 'Above 50%')
        st.button('Apply required AVC',on_click=lambda:st.session_state.update(avc=float(round(avc,2))))
    st.caption('Each goal calculation changes only one variable. Required returns are mathematical estimates, not guarantees.')
st.caption('Assumptions: month-end contributions, effective annual returns compounded monthly, annual contribution increases, returns net of fees, no pre-retirement withdrawals. Income before tax. Contribution limits and annuitisation rules are not modelled.')
